"""
mr_pdf_kundli.py — MeraRashifal Sovereign Design System Builders for:
  - basic-horoscope (5 A4 pages)
  - medium-horoscope (12 A4 pages)
  - large-horoscope (24 A4 pages)
All data is computed dynamically from real Swiss Ephemeris / Parashari / Jaimini engines.
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Tuple

from core.ashtakvarga import calculate_ashtakvarga
from core.charts import PLANET_SHORT, PLANET_SHORT_HI, get_chart_data
from core.dashas import calculate_vimshottari_timeline, get_current_dasha_details
from core.doshas import check_kaalsarp_dosha, check_mangal_dosha
from core.ephemeris import SIGNS_EN
from core.matching import SIGN_LORDS
from core.extended_kundli import calculate_divisional_charts, calculate_extended_kundli_details
from core.horoscope_reports import HOUSE_SIGNIFICATIONS, ZODIAC_PROFILE
from core.jaimini import calculate_arudha_padas, calculate_jaimini_karakas
from core.mr_gemini_service import generate_kundali_editorial
from core.mr_pdf_design import (
    build_base_css,
    esc,
    prepare_design_ctx,
    render_bottom_synthesis,
    render_cover_page,
    render_dasha_pathway_svg,
    render_diamond_kundali_svg,
    render_footer,
    render_header,
    render_sacred_mandala_watermark_svg,
    render_shadbala_bars_svg,
    render_symbol_guide,
    render_varga_card_svg,
)
from core.panchang import calculate_panchang
from core.pitra import check_pitra_dosha
from core.planets import calculate_planet_details
from core.recommendations import calculate_gem_suggestion, calculate_rudraksh_suggestion
from core.sadesati import calculate_sade_sati
from core.shadbala import calculate_shadbala, MIN_REQUIRED_BALA
from core.yogas import calculate_yoga_list

DASHA_LIFE_THEMES = {
    "Sun": "Vitality, institutional leadership, father/mentor alignment, public dignity.",
    "Moon": "Emotional intelligence, home anchoring, travel, intuitive creativity.",
    "Mars": "Courage, real-estate enterprise, technical execution, decisive expansion.",
    "Rahu": "Unconventional breakthroughs, foreign/digital scaling, rapid reinvention.",
    "Jupiter": "Wisdom, spiritual fortune, children, advisory authority, compounding wealth.",
    "Saturn": "Structured systems, endurance, karmic rewards through disciplined service.",
    "Mercury": "Communication, commerce, analytical systems, publishing and alliances.",
    "Ketu": "Inner mastery, research depth, spiritual discernment, karmic detachment.",
    "Venus": "Harmony, luxury assets, creative prestige, marriage and treasury growth.",
}

PLANET_COLOR_HEX = {
    "Sun": "#B91C1C",
    "Moon": "#1D4ED8",
    "Mars": "#C45738",
    "Mercury": "#059669",
    "Jupiter": "#B45309",
    "Venus": "#047857",
    "Saturn": "#374151",
    "Rahu": "#4B5563",
    "Ketu": "#6B7280",
}


def _sun_sign_tropical(dob: str) -> str:
    try:
        d, m, _ = [int(x) for x in dob.replace("-", "/").split("/")]
    except Exception:
        return "Capricorn"
    cuts = [
        (1, 19, "Capricorn"), (2, 18, "Aquarius"), (3, 20, "Pisces"), (4, 19, "Aries"),
        (5, 20, "Taurus"), (6, 20, "Gemini"), (7, 22, "Cancer"), (8, 22, "Leo"),
        (9, 22, "Virgo"), (10, 22, "Libra"), (11, 21, "Scorpio"), (12, 21, "Sagittarius"),
    ]
    for mm, dd, sname in cuts:
        if m == mm:
            if d <= dd:
                return sname
            nxt = [c[2] for c in cuts][(cuts.index((mm, dd, sname)) + 1) % 12]
            return nxt
    return "Capricorn"


def _div_dict_to_chart_data(div_res: Dict[str, Any], lang: str = "en") -> Dict[str, Any]:
    asc_rasi = int(div_res.get("0", {}).get("rasi_no", 1) or 1)
    houses: Dict[int, Dict[str, Any]] = {
        h: {"rasi_no": ((asc_rasi - 1 + (h - 1)) % 12) + 1, "planets": []}
        for h in range(1, 13)
    }
    pmap = PLANET_SHORT_HI if lang == "hi" else PLANET_SHORT
    for pid in [str(i) for i in range(1, 10)]:
        p = div_res.get(pid)
        if not isinstance(p, dict):
            continue
        h = int(p.get("house", 1) or 1)
        fn = p.get("full_name", "Sun")
        houses[h]["planets"].append({
            "name": fn,
            "display_name": pmap.get(fn, fn[:2]),
            "degree": round(float(p.get("local_degree", 0.0)), 2),
            "rasi_no": p.get("rasi_no", 1),
            "retro": bool(p.get("retro", False)),
        })
    return {"div": div_res.get("chart", "D9"), "lagna_rasi": asc_rasi, "houses": houses}


def _relative_chart(p_details: Dict[str, Any], ref_rasi: int, title_code: str, lang: str = "en") -> Dict[str, Any]:
    houses: Dict[int, Dict[str, Any]] = {
        h: {"rasi_no": ((ref_rasi - 1 + (h - 1)) % 12) + 1, "planets": []}
        for h in range(1, 13)
    }
    pmap = PLANET_SHORT_HI if lang == "hi" else PLANET_SHORT
    for pid in [str(i) for i in range(1, 10)]:
        p = p_details.get(pid)
        if not isinstance(p, dict):
            continue
        r_no = int(p.get("rasi_no", 1) or 1)
        h = ((r_no - ref_rasi) % 12) + 1
        fn = p.get("full_name", "Sun")
        houses[h]["planets"].append({
            "name": fn,
            "display_name": pmap.get(fn, fn[:2]),
            "degree": round(float(p.get("local_degree", 0.0)), 2),
            "rasi_no": r_no,
            "retro": bool(p.get("retro", False)),
        })
    return {"div": title_code, "lagna_rasi": ref_rasi, "houses": houses}


def collect_kundli_bundle(
    dob: str, tob: str, lat: float, lon: float, tz: float,
    name: str, gender: str, place: str, style: str, lang: str,
    full_vargas: bool = False,
) -> Dict[str, Any]:
    planets = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    ext = calculate_extended_kundli_details(dob, tob, lat, lon, tz)
    panchang = calculate_panchang(dob, tob, lat, lon, tz, lang=lang)["response"]
    d1_chart = get_chart_data(dob, tob, lat, lon, tz, "D1", lang)
    d9_chart = get_chart_data(dob, tob, lat, lon, tz, "D9", lang)

    moon_rasi = int(planets["2"].get("rasi_no", 1) or 1)
    sun_rasi = int(planets["1"].get("rasi_no", 1) or 1)
    asc_rasi = int(planets["0"].get("rasi_no", 1) or 1)
    chandra_chart = _relative_chart(planets, moon_rasi, "Moon", lang)
    surya_chart = _relative_chart(planets, sun_rasi, "Sun", lang)

    # Bhav Chalit approximation shifting planets within ±15 deg of cusp midpoints
    asc_g = float(planets["0"].get("global_degree", 0.0))
    chalit_houses: Dict[int, Dict[str, Any]] = {
        h: {"rasi_no": ((asc_rasi - 1 + (h - 1)) % 12) + 1, "planets": []}
        for h in range(1, 13)
    }
    pmap = PLANET_SHORT_HI if lang == "hi" else PLANET_SHORT
    for pid in [str(i) for i in range(1, 10)]:
        p = planets.get(pid, {})
        gdeg = float(p.get("global_degree", 0.0))
        rel = (gdeg - asc_g + 15.0) % 360.0
        ch_h = int(rel / 30.0) + 1
        fn = p.get("full_name", "Sun")
        chalit_houses[ch_h]["planets"].append({
            "name": fn,
            "display_name": pmap.get(fn, fn[:2]),
            "degree": round(float(p.get("local_degree", 0.0)), 2),
            "rasi_no": p.get("rasi_no", 1),
            "retro": bool(p.get("retro", False)),
        })
    chalit_chart = {"div": "Chalit", "lagna_rasi": asc_rasi, "houses": chalit_houses}

    dashas = calculate_vimshottari_timeline(dob, tob, lat, lon, tz, lang)["response"]
    curr_dasha = get_current_dasha_details(dob, tob, lat, lon, tz, lang)["response"]
    manglik = check_mangal_dosha(dob, tob, lat, lon, tz, lang)["response"]
    kaalsarp = check_kaalsarp_dosha(dob, tob, lat, lon, tz, lang)["response"]
    pitra = check_pitra_dosha(dob, tob, lat, lon, tz, lang)["response"]
    sadesati = calculate_sade_sati(dob, tob, lat, lon, tz, lang)["response"]
    gem = calculate_gem_suggestion(dob, tob, lat, lon, tz, lang)["response"]
    rud = calculate_rudraksh_suggestion(dob, tob, lat, lon, tz, lang)["response"]
    ashtak = calculate_ashtakvarga(dob, tob, lat, lon, tz, lang)["response"]
    shadbala = calculate_shadbala(dob, tob, lat, lon, tz, lang)["response"]
    jaimini = calculate_jaimini_karakas(dob, tob, lat, lon, tz, lang)["response"]
    arudha = calculate_arudha_padas(dob, tob, lat, lon, tz, lang)["response"]
    yogas = calculate_yoga_list(dob, tob, lat, lon, tz, lang)["response"]

    varga_keys = ["D2", "D3", "D4", "D7", "D10", "D12", "D16", "D20", "D24", "D27", "D30", "D60"] if full_vargas else ["D2", "D3", "D4", "D10"]
    vargas = {vk: _div_dict_to_chart_data(calculate_divisional_charts(dob, tob, lat, lon, tz, vk), lang) for vk in varga_keys}

    # Build house -> planet list map for bhava analysis
    house_map: Dict[int, List[Dict[str, Any]]] = {h: [] for h in range(1, 13)}
    for pid in [str(i) for i in range(1, 10)]:
        p = planets.get(pid)
        if isinstance(p, dict):
            house_map[int(p.get("house", 1) or 1)].append(p)

    md_obj = curr_dasha.get("mahadasha", {})
    ad_obj = curr_dasha.get("antardasha", {})
    top_y_names = ", ".join(y.get("yoga", "") for y in (yogas.get("yogas_list") or [])[:3] if y.get("yoga")) or "Classical Planetary Balance"
    editorial = generate_kundali_editorial(name, {
        "lagna": f"{planets['0'].get('zodiac', 'Aries')} ({_p_deg_fmt(planets['0'])})",
        "moon": f"{planets['2'].get('zodiac', 'Taurus')} ({ext.get('nakshatra', '')})",
        "sun": f"{planets['1'].get('zodiac', 'Leo')}",
        "dasha": f"{md_obj.get('name', '-')} Mahadasha / {ad_obj.get('name', '-')} Antardasha",
        "atmakaraka": jaimini.get("Atma", {}).get("planet", "Sun"),
        "amatyakaraka": jaimini.get("Amatya", {}).get("planet", "Moon"),
        "yogas": top_y_names,
        "manglik": f"{int(round(float(manglik.get('percentage_present', 0) or 0)))}% ({'Present' if manglik.get('is_dosha_present') else 'Mitigated'})",
    })

    return {
        "name": name, "gender": gender, "dob": dob, "tob": tob, "lat": lat, "lon": lon, "tz": tz,
        "place": place, "style": style, "lang": lang,
        "planets": planets, "ext": ext, "panchang": panchang,
        "d1": d1_chart, "d9": d9_chart, "chandra": chandra_chart, "surya": surya_chart, "chalit": chalit_chart,
        "vargas": vargas, "dashas": dashas, "curr_dasha": curr_dasha,
        "manglik": manglik, "kaalsarp": kaalsarp, "pitra": pitra, "sadesati": sadesati,
        "gem": gem, "rud": rud, "ashtak": ashtak, "shadbala": shadbala,
        "jaimini": jaimini, "arudha": arudha, "yogas": yogas, "house_map": house_map,
        "tropical_sun": _sun_sign_tropical(dob),
        "editorial": editorial,
    }


def _p_deg_fmt(p: Dict[str, Any]) -> str:
    d = float(p.get("local_degree", 0.0))
    deg_i = int(d)
    min_i = int((d - deg_i) * 60.0)
    return f"{deg_i:02d}°{min_i:02d}'"


def _dignity_label(p: Dict[str, Any]) -> Tuple[str, str]:
    st = str(p.get("lord_status", "Neutral") or "Neutral")
    low = st.lower()
    if "exalt" in low:
        return st, "#C45738"
    if "own" in low or "mool" in low or "friend" in low:
        return st, "#047857"
    if "debilit" in low or "enemy" in low:
        return st, "#B91C1C"
    return st, "#4B5563"


# ---------------------------------------------------------------------------
# MODULAR PAGE RENDERERS (Sovereign Design System)
# ---------------------------------------------------------------------------
def _page_cover(ctx: Dict[str, Any], b: Dict[str, Any], edition_title: str, total_pages: int) -> str:
    asc = b["planets"]["0"]
    moon = b["planets"]["2"]
    ext = b["ext"]
    cd = b["curr_dasha"]
    md = cd.get("mahadasha", {})
    ad = cd.get("antardasha", {})
    lagna_sign = asc.get("zodiac", ext.get("ascendant_sign", "Aries"))
    lagna_lord = SIGN_LORDS.get(lagna_sign, "Mars")
    moon_sign = moon.get("zodiac", ext.get("rasi", "Cancer"))
    nak = ext.get("nakshatra", moon.get("nakshatra", "Rohini"))
    pada = ext.get("nakshatra_pada", moon.get("nakshatra_pada", 1))
    md_name = md.get("name", "-")
    ad_name = ad.get("name", "-")
    top_yoga = (b["yogas"].get("yogas_list") or [{}])[0].get("yoga", "Planetary Strength Alignment")
    mang_pct = b["manglik"].get("percentage_present", 0)
    doc_id = "ASTRO-" + hashlib.md5(f"{b['name']}{b['dob']}{b['tob']}".encode()).hexdigest()[:8].upper()

    ed = b.get("editorial") or {}
    return render_cover_page(
        ctx,
        invocation="॥ Authentic Sidereal Vedic Astronomical Report · Lahiri Ayanamsha ॥",
        title=edition_title,
        motto=ed.get("destiny_motto") or f"Clarity in planetary cycles empowers disciplined action for {b['name']}.",
        triple_pills=[
            ("Western Sun", b["tropical_sun"]),
            ("Vedic Moon", f"{moon_sign} · {nak} {pada}"),
            ("Ascendant (Lagna)", f"{lagna_sign} {_p_deg_fmt(asc)}"),
        ],
        prepared_label="Confidential Horoscope Dossier Prepared For",
        subject_name=b["name"],
        meta_pairs=[
            ("Date of Birth", b["dob"]),
            ("Time & Zone", f"{b['tob']} (UTC+{b['tz']})"),
            ("Place of Birth", f"{b['place']} ({b['lat']:.2f}, {b['lon']:.2f})"),
            ("Gender", str(b["gender"]).capitalize()),
            ("Birth Nakshatra", f"{nak} (Pada {pada})"),
            ("Lagna Lord", f"{lagna_lord} (Ruler of {lagna_sign})"),
        ],
        highlight_pills=[
            ("Active Dasha", f"{md_name} / {ad_name}"),
            ("Primary Yoga", str(top_yoga)),
            ("Manglik Quotient", f"{mang_pct}%"),
        ],
        executive_heading="Executive Natal Synthesis",
        executive_summary=ed.get("executive_synthesis") or (
            f"Guided by {lagna_sign} Ascendant ({lagna_lord} lordship) and {moon_sign} Moon in {nak}, "
            f"the native navigates {md_name} Mahadasha and {ad_name} Antardasha with {top_yoga} active."
        ),
        doc_id=doc_id,
        total_pages=total_pages,
    )


def _page_toc(ctx: Dict[str, Any], b: Dict[str, Any], chapters: List[Tuple[str, int]], page_num: int, total_pages: int) -> str:
    mid = (len(chapters) + 1) // 2
    col1, col2 = chapters[:mid], chapters[mid:]

    def _rows(lst: List[Tuple[str, int]]) -> str:
        return "".join(
            f"<tr style='border-bottom:1px solid #F2ECE3;'><td style='padding:4px 0; font-weight:700; color:var(--text-main);'>{esc(t)}</td>"
            f"<td style='text-align:right; font-weight:800; color:var(--hdr-col);'>{p:02d}</td></tr>"
            for t, p in lst
        )

    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Table of Contents & Navigation")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">01 · Guide &amp; Contents</div>
            <h1 class="mr-page-h1">Table of Contents &amp; How to Read This Report</h1>
            <div class="mr-page-sub">Your {total_pages}-page structured Vedic blueprint covering charts, planetary potencies, timing, and remedies</div>

            <div class="mr-grid-2col" style="margin-top:4px;">
                <div>
                    <div style="font-family:var(--font-head); font-size:13px; font-weight:800; color:var(--hdr-col); text-transform:uppercase; border-bottom:1.5px solid var(--hdr-col); padding-bottom:3px; margin-bottom:5px;">
                        Part I: Natal Charts &amp; Foundational Matrix
                    </div>
                    <table style="width:100%; border-collapse:collapse; font-size:11.3px;"><tbody>{_rows(col1)}</tbody></table>
                </div>
                <div>
                    <div style="font-family:var(--font-head); font-size:13px; font-weight:800; color:#047857; text-transform:uppercase; border-bottom:1.5px solid #047857; padding-bottom:3px; margin-bottom:5px;">
                        Part II: Strength, Timing, Domains &amp; Remedies
                    </div>
                    <table style="width:100%; border-collapse:collapse; font-size:11.3px;"><tbody>{_rows(col2)}</tbody></table>
                </div>
            </div>

            <div class="mr-card" style="margin-top:12px; padding:10px 14px;">
                <div style="font-family:var(--font-head); font-size:13px; font-weight:700; color:var(--text-main); margin-bottom:6px;">
                    Three-Step Framework for Interpreting Your Horoscope
                </div>
                <div class="mr-grid-3col" style="font-size:11.2px; color:var(--text-muted); line-height:1.42;">
                    <div><strong style="color:var(--hdr-col);">1. Foundational Chart (D1 &amp; Vargas):</strong> Establish rising ascendant potentials, house placements, and harmonic confirmation in D9 Navamsha &amp; D10 Dashamsha.</div>
                    <div><strong style="color:#047857;">2. Quantitative Strength &amp; Dashas:</strong> Cross-check Shadbala ratios and Ashtakvarga bindus against active Vimshottari Mahadasha and Antardasha timelines.</div>
                    <div><strong style="color:var(--acc-col);">3. Remedies &amp; Balanced Action:</strong> Align intentional effort with gemstone, mantra, and lifestyle harmonization guidance without fatalism.</div>
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Always evaluate D1 natal chart placements alongside D9 Navamsha dignity before drawing final conclusions on planetary strength.",
                "Houses holding 30 or more Sarvashtakvarga bindus consistently deliver peak manifestation during favorable planetary transits.",
                "Active Mahadasha and Antardasha rulers unlock latent yogas mapped inside your birth chart at specific chronological windows.",
                "Prescribed Vedic remedies act as gentle recalibration supports paired with ethical judgment and disciplined personal execution.",
            ], "Strategic Reading Guide")}
            {render_footer(ctx, page_num, total_pages, "Table of Contents & Reading Guide")}
        </div>
    </div>
    """


def _page_snapshot_d1(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    asc = b["planets"]["0"]
    moon = b["planets"]["2"]
    lagna_sign = asc.get("zodiac", "Aries")
    moon_sign = moon.get("zodiac", "Cancer")
    l_prof = ZODIAC_PROFILE.get(lagna_sign, ZODIAC_PROFILE["Aries"])
    m_prof = ZODIAC_PROFILE.get(moon_sign, ZODIAC_PROFILE["Cancer"])
    lagna_lord = SIGN_LORDS.get(lagna_sign, "Mars")
    lord_pid = {"Sun": "1", "Moon": "2", "Mars": "3", "Mercury": "4", "Jupiter": "5", "Venus": "6", "Saturn": "7"}.get(lagna_lord, "1")
    ll_data = b["planets"].get(lord_pid, {})

    chart_svg = render_diamond_kundali_svg(
        b["d1"], size=340, style=b["style"], header_col=ctx["hdr"], accent_col=ctx["acc"], transparent_bg=True
    )
    watermark = render_sacred_mandala_watermark_svg(ctx["acc"], size=245)

    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Birth Snapshot & D1 Chart")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Foundational Birth Snapshot</div>
            <h1 class="mr-page-h1">Birth Snapshot &amp; Core Janma Kundali (D1 Chart)</h1>
            <div class="mr-page-sub">Core sidereal ascendant chart ({esc(b['style'].capitalize())} Indian style), degrees, and life temperament</div>

            <div style="position:relative; width:340px; height:340px; margin:2px auto 6px auto;">
                <div style="position:absolute; top:0; left:0; width:100%; height:100%; display:flex; align-items:center; justify-content:center; pointer-events:none; z-index:1;">
                    {watermark}
                </div>
                <div style="position:relative; z-index:2;">{chart_svg}</div>
            </div>
            <div style="text-align:center; font-size:10.8px; color:var(--text-muted); font-weight:700; margin-bottom:8px; text-transform:uppercase; letter-spacing:0.06em;">
                Primary Lagna Kundali (D1) · {esc(lagna_sign)} Lagna ({esc(_p_deg_fmt(asc))}) · Moon in {esc(moon_sign)}
            </div>

            <div class="mr-grid-2col">
                <div class="mr-card">
                    <div style="font-family:var(--font-head); font-size:12.4px; font-weight:700; color:var(--hdr-col); margin-bottom:3px;">
                        Ascendant Archetype: {esc(lagna_sign)} ({esc(l_prof['symbol'])})
                    </div>
                    <div style="font-size:11px; color:var(--text-main); line-height:1.4;">
                        Rising in {esc(lagna_sign)} ({esc(l_prof['char'])}), the native carries core traits of <strong>{esc(l_prof['qualities'])}</strong>.
                        Ascendant Nakshatra is {esc(asc.get('nakshatra', '-'))} (Pada {esc(asc.get('nakshatra_pada', 1))}), shaping physical vitality and instinctive approach toward opportunities.
                    </div>
                </div>
                <div class="mr-card">
                    <div style="font-family:var(--font-head); font-size:12.4px; font-weight:700; color:#047857; margin-bottom:3px;">
                        Lagna Lord ({esc(lagna_lord)}) &amp; Lunar Core ({esc(moon_sign)})
                    </div>
                    <div style="font-size:11px; color:var(--text-main); line-height:1.4;">
                        Chart ruler <strong>{esc(lagna_lord)}</strong> is stationed in House {esc(ll_data.get('house', '-'))} ({esc(ll_data.get('zodiac', '-'))}) with {esc(ll_data.get('lord_status', 'Neutral'))} dignity.
                        Meanwhile Moon in {esc(moon_sign)} ({esc(m_prof['qualities'])}) anchors emotional rhythm and intuition.
                    </div>
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_symbol_guide({
                "D1 Lagna": "Physical & Situational Reality",
                "Lagna Lord": "Governing Planet of Life Path",
                "Rasi": "Lunar Emotional Sign",
                "(R)": "Retrograde Motion",
            }, "Vedic Chart Terms")}
            {render_bottom_synthesis([
                f"{lagna_sign} rising gives a {l_prof['char']} foundation centered on {l_prof['qualities'].lower()}.",
                f"Placement of Lagna Lord {lagna_lord} in House {ll_data.get('house', 1)} ({ll_data.get('zodiac', '')}) directs primary life focus.",
                f"Lunar residency in {moon_sign} ({moon.get('nakshatra', '')}) governs mental receptivity and domestic harmony.",
                f"Recommended Lagna keynote: {l_prof['gem']} harmony & {l_prof['fasting']} mindfulness discipline.",
            ], "Core Janma Kundali Takeaways")}
            {render_footer(ctx, page_num, total_pages, "Foundational Birth Snapshot · D1 Chart")}
        </div>
    </div>
    """


def _page_panchang_ephemeris(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    pan = b["panchang"]
    ext = b["ext"]
    planets = b["planets"]
    karaka_by_planet = {}
    for kcode, kd in (b["jaimini"] or {}).items():
        if isinstance(kd, dict):
            karaka_by_planet[kd.get("planet", "")] = kd.get("name", kcode)

    rows_html = []
    for idx_i, pid in enumerate([str(i) for i in range(0, 10)]):
        p = planets.get(pid, {})
        fn = p.get("full_name", "Planet")
        st_lbl, st_col = _dignity_label(p)
        p_col = PLANET_COLOR_HEX.get(fn, "#111827")
        combust = " · Combust" if p.get("is_combust") else ""
        retro = " (R)" if p.get("retro") else ""
        state = karaka_by_planet.get(fn) or ("Lagna Cusp" if pid == "0" else ("Chaya Graha" if fn in ("Rahu", "Ketu") else p.get("basic_avastha", "Active")))
        rows_html.append(
            f"<tr>"
            f"<td style='font-weight:700; color:{p_col};'>{esc(fn)}{esc(retro)}</td>"
            f"<td style='text-align:center;'>{esc(p.get('zodiac', '-'))}</td>"
            f"<td style='text-align:center; font-weight:700;'>{esc(_p_deg_fmt(p))}</td>"
            f"<td>{esc(p.get('nakshatra', '-'))} · P{esc(p.get('nakshatra_pada', 1))}</td>"
            f"<td style='text-align:center;'>House {esc(p.get('house', 1))}</td>"
            f"<td style='text-align:center; font-weight:700; color:{st_col};'>{esc(st_lbl)}{esc(combust)}</td>"
            f"<td style='text-align:center;'>{esc(state)}</td>"
            f"</tr>"
        )

    tithi_str = pan.get("tithi", {}).get("name", ext.get("tithi", "-"))
    nak_str = pan.get("nakshatra", {}).get("name", ext.get("nakshatra", "-"))
    yoga_str = pan.get("yoga", {}).get("name", ext.get("yoga", "-"))
    karana_str = pan.get("karana", {}).get("name", ext.get("karana", "-"))

    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Vedic Panchang & Ephemeris")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Panchang &amp; Planetary Ephemeris</div>
            <h1 class="mr-page-h1">Vedic Birth Panchang &amp; Planetary Positions</h1>
            <div class="mr-page-sub">Five classical calendar limbs, Avakhada attributes, and exact sidereal longitudes (Ayanamsha {float(ext.get('ayanamsa', 24.0)):.2f}°)</div>

            <div class="mr-grid-4col">
                <div class="mr-card" style="text-align:center; padding:6px 8px;">
                    <div style="font-size:9.5px; font-weight:700; color:#8C7B6B; text-transform:uppercase;">Tithi</div>
                    <div style="font-family:var(--font-head); font-size:13px; font-weight:800; color:var(--hdr-col);">{esc(tithi_str)}</div>
                    <div style="font-size:9.5px; color:var(--text-muted);">{esc(pan.get('tithi', {}).get('type', 'Lunar Day'))}</div>
                </div>
                <div class="mr-card" style="text-align:center; padding:6px 8px;">
                    <div style="font-size:9.5px; font-weight:700; color:#8C7B6B; text-transform:uppercase;">Nakshatra &amp; Pada</div>
                    <div style="font-family:var(--font-head); font-size:13px; font-weight:800; color:#047857;">{esc(nak_str)} · P{esc(ext.get('nakshatra_pada', 1))}</div>
                    <div style="font-size:9.5px; color:var(--text-muted);">Lord: {esc(ext.get('nakshatra_lord', '-'))}</div>
                </div>
                <div class="mr-card" style="text-align:center; padding:6px 8px;">
                    <div style="font-size:9.5px; font-weight:700; color:#8C7B6B; text-transform:uppercase;">Yoga</div>
                    <div style="font-family:var(--font-head); font-size:13px; font-weight:800; color:var(--acc-col);">{esc(yoga_str)}</div>
                    <div style="font-size:9.5px; color:var(--text-muted);">Luni-Solar Union</div>
                </div>
                <div class="mr-card" style="text-align:center; padding:6px 8px;">
                    <div style="font-size:9.5px; font-weight:700; color:#8C7B6B; text-transform:uppercase;">Karana</div>
                    <div style="font-family:var(--font-head); font-size:13px; font-weight:800; color:var(--text-main);">{esc(karana_str)}</div>
                    <div style="font-size:9.5px; color:var(--text-muted);">Half-Tithi Phase</div>
                </div>
            </div>

            <div style="background:var(--card-bg); border:1px solid var(--border); border-radius:6px; padding:5px 12px; margin:6px 0; display:flex; justify-content:space-between; font-size:10.5px;">
                <span><strong>Gana:</strong> {esc(str(ext.get('gana', '-')).capitalize())}</span><span>•</span>
                <span><strong>Yoni:</strong> {esc(str(ext.get('yoni', '-')).capitalize())}</span><span>•</span>
                <span><strong>Nadi:</strong> {esc(ext.get('nadi', '-'))}</span><span>•</span>
                <span><strong>Varna:</strong> {esc(ext.get('varna', '-'))}</span><span>•</span>
                <span><strong>Tatwa:</strong> {esc(ext.get('tatva', '-'))}</span><span>•</span>
                <span><strong>Paya:</strong> {esc(ext.get('paya', '-'))}</span>
            </div>

            <table class="mr-kundali-table" style="font-size:10.4px; margin-top:4px;">
                <colgroup>
                    <col style="width:15%;"><col style="width:15%;"><col style="width:10%;"><col style="width:20%;">
                    <col style="width:10%;"><col style="width:15%;"><col style="width:15%;">
                </colgroup>
                <thead>
                    <tr>
                        <th style="text-align:left;">Planet</th><th>Sign (Rasi)</th><th>Degree</th>
                        <th style="text-align:left;">Nakshatra · Pada</th><th>House</th><th>Dignity</th><th>Karaka / State</th>
                    </tr>
                </thead>
                <tbody>{''.join(rows_html)}</tbody>
            </table>

            <div class="mr-grid-2col" style="margin-top:8px;">
                <div class="mr-card">
                    <div style="font-family:var(--font-head); font-size:11.6px; font-weight:700; color:var(--hdr-col); margin-bottom:2px;">Avakhada Syllables &amp; Elemental Nature</div>
                    <div style="font-size:10.5px; color:var(--text-muted); line-height:1.38;">
                        Recommended auspicious naming syllable is <strong>“{esc(ext.get('name_start', 'A'))}”</strong>.
                        Your lunar element ({esc(ext.get('tatva', '-'))}) and {esc(ext.get('gana', '-'))} temperament shape emotional instincts and social alignment.
                    </div>
                </div>
                <div class="mr-card">
                    <div style="font-family:var(--font-head); font-size:11.6px; font-weight:700; color:#047857; margin-bottom:2px;">Atmakaraka &amp; Planetary Dignity Core</div>
                    <div style="font-size:10.5px; color:var(--text-muted); line-height:1.38;">
                        Highest-degree Atmakaraka <strong>{esc(b['jaimini'].get('Atma', {}).get('planet', 'Sun'))}</strong> anchors soul purpose,
                        paired with Amatyakaraka <strong>{esc(b['jaimini'].get('Amatya', {}).get('planet', 'Moon'))}</strong> directing vocational advancement.
                    </div>
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_symbol_guide({
                "AK": "Atmakaraka (Highest Degree Soul Planet)",
                "AmK": "Amatyakaraka (Career Signifier)",
                "Ucha/Exalt": "Peak Planetary Potency",
                "R/Combust": "Motion or Solar Proximity",
            }, "Ephemeris Terms")}
            {render_bottom_synthesis([
                f"Birth Tithi {tithi_str} and {nak_str} Nakshatra (Pada {ext.get('nakshatra_pada', 1)}) set baseline instinctive resilience.",
                f"Avakhada signature combines {ext.get('varna', '')} Varna, {ext.get('nadi', '')} Nadi, and {ext.get('yoni', '')} Yoni compatibility traits.",
                "Planets occupying own, friendly, or exalted signs radiate reliable support across career and family milestones.",
                "Combust or retrograde planets indicate internalized lessons requiring deliberate pacing and mindful review.",
            ], "Panchang & Ephemeris Summary")}
            {render_footer(ctx, page_num, total_pages, "Vedic Panchang & Ephemeris")}
        </div>
    </div>
    """


def _page_harmonics_4lens(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    st = b["style"]
    hc, ac = ctx["hdr"], ctx["acc"]
    c1 = render_varga_card_svg(b["d9"], "D9 Navamsha (Inner Dharma & Marriage)", style=st, header_col=hc, accent_col=ac)
    c2 = render_varga_card_svg(b["chandra"], "Chandra Kundali (Mind & Emotions)", style=st, header_col=hc, accent_col=ac)
    c3 = render_varga_card_svg(b["surya"], "Surya Kundali (Vitality & Status)", style=st, header_col=hc, accent_col=ac)
    c4 = render_varga_card_svg(b["chalit"], "Bhav Chalit (Cuspal Power)", style=st, header_col=hc, accent_col=ac)

    d9_lagna = SIGNS_EN[(int(b["d9"]["lagna_rasi"]) - 1) % 12]
    ch_lagna = SIGNS_EN[(int(b["chandra"]["lagna_rasi"]) - 1) % 12]
    su_lagna = SIGNS_EN[(int(b["surya"]["lagna_rasi"]) - 1) % 12]

    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Harmonic Cross-Verification")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Deep Chart Verification (4 Lenses)</div>
            <h1 class="mr-page-h1">Harmonic Cross-Verification: D9, Moon, Sun &amp; Chalit</h1>
            <div class="mr-page-sub">Evaluating soul essence, emotional mind, solar authority, and astronomical house cusps side by side</div>

            <div class="mr-grid-2x2-charts" style="margin:2px 0 8px 0;">
                {c1}{c2}{c3}{c4}
            </div>

            <div class="mr-grid-2col" style="gap:8px 14px;">
                <div class="mr-card" style="padding:7px 11px;">
                    <div style="font-family:var(--font-head); font-size:11.6px; font-weight:700; color:var(--hdr-col); margin-bottom:2px;">D9 Navamsha ({esc(d9_lagna)} Lagna)</div>
                    <div style="font-size:10.3px; color:var(--text-muted); line-height:1.35;">Confirms the inner stamina of D1 planets, marital harmony, and ripening of fortune after age 30.</div>
                </div>
                <div class="mr-card" style="padding:7px 11px;">
                    <div style="font-family:var(--font-head); font-size:11.6px; font-weight:700; color:#047857; margin-bottom:2px;">Chandra Kundali ({esc(ch_lagna)} Reference)</div>
                    <div style="font-size:10.3px; color:var(--text-muted); line-height:1.35;">Maps emotional resilience, transit Gochar receptivity, and instinctive decision patterns under pressure.</div>
                </div>
                <div class="mr-card" style="padding:7px 11px;">
                    <div style="font-family:var(--font-head); font-size:11.6px; font-weight:700; color:var(--acc-col); margin-bottom:2px;">Surya Kundali ({esc(su_lagna)} Reference)</div>
                    <div style="font-size:10.3px; color:var(--text-muted); line-height:1.35;">Measures personal will, public prestige, institutional leadership, and executive endurance.</div>
                </div>
                <div class="mr-card" style="padding:7px 11px;">
                    <div style="font-family:var(--font-head); font-size:11.6px; font-weight:700; color:var(--text-main); margin-bottom:2px;">Bhav Chalit (Cuspal Alignment)</div>
                    <div style="font-size:10.3px; color:var(--text-muted); line-height:1.35;">Verifies degree-level house boundaries so borderline planets yield results through their active house cusp.</div>
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"D9 Navamsha anchors with {d9_lagna} Lagna, testing every natal promise for long-term sustainability.",
                f"Chandra chart ({ch_lagna}) sets the baseline for judging planetary transits (Saturn, Jupiter, Rahu/Ketu).",
                f"Surya chart ({su_lagna}) reflects outward public recognition and career authority trajectory.",
                "Bhav Chalit alignment clarifies subtle house shifts near cuspal borders without negating Rasi strength.",
            ], "Four-Lens Harmonic Takeaways")}
            {render_footer(ctx, page_num, total_pages, "Harmonic Cross-Verification")}
        </div>
    </div>
    """


def _page_varga_quad(
    ctx: Dict[str, Any], b: Dict[str, Any], tag: str, h1: str, sub: str,
    specs: List[Tuple[str, str, str]], page_num: int, total_pages: int,
) -> str:
    st, hc, ac = b["style"], ctx["hdr"], ctx["acc"]
    cards_svg = []
    notes = []
    for key, title, desc in specs:
        cd = b["vargas"].get(key) or _div_dict_to_chart_data(calculate_divisional_charts(b["dob"], b["tob"], b["lat"], b["lon"], b["tz"], key), b["lang"])
        cards_svg.append(render_varga_card_svg(cd, title, style=st, header_col=hc, accent_col=ac))
        v_sign = SIGNS_EN[(int(cd["lagna_rasi"]) - 1) % 12]
        notes.append(
            f"<div class='mr-card' style='padding:7px 11px;'>"
            f"<div style='font-family:var(--font-head); font-size:11.5px; font-weight:700; color:var(--hdr-col); margin-bottom:2px;'>{esc(title)} · {esc(v_sign)} Rising</div>"
            f"<div style='font-size:10.3px; color:var(--text-muted); line-height:1.35;'>{esc(desc)}</div></div>"
        )
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Divisional Varga Suite")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">{esc(tag)}</div>
            <h1 class="mr-page-h1">{esc(h1)}</h1>
            <div class="mr-page-sub">{esc(sub)}</div>
            <div class="mr-grid-2x2-charts" style="margin:2px 0 8px 0;">{''.join(cards_svg)}</div>
            <div class="mr-grid-2col" style="gap:8px 14px;">{''.join(notes)}</div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Divisional charts isolate specific life domains to reveal precision strengths hidden inside the main D1 chart.",
                "Benefic occupancy in Kendra (1, 4, 7, 10) or Trikona (5, 9) inside a Varga strengthens that domain significantly.",
                "Cross-referencing D1 lords inside specialized Vargas confirms when wealth, property, or status matures effortlessly.",
                "Strong harmonics compensate for minor friction points and steady outcomes across changing planetary cycles.",
            ], "Harmonic Varga Synthesis")}
            {render_footer(ctx, page_num, total_pages, h1)}
        </div>
    </div>
    """


def _page_bhavas_half(ctx: Dict[str, Any], b: Dict[str, Any], start_h: int, end_h: int, page_num: int, total_pages: int) -> str:
    asc_idx = (int(b["planets"]["0"].get("rasi_no", 1) or 1) - 1) % 12
    cards = []
    for h in range(start_h, end_h + 1):
        sign_name = SIGNS_EN[(asc_idx + (h - 1)) % 12]
        lord = SIGN_LORDS.get(sign_name, "Mars")
        pls = [p.get("full_name", "") for p in b["house_map"].get(h, [])]
        occ_txt = ", ".join(pls) if pls else "Unoccupied (Governed by Lord & Aspects)"
        sav_list = b["ashtak"].get("ashtakvarga_total", [28] * 12)
        bindu = sav_list[(asc_idx + (h - 1)) % 12]
        badge_cls = "mr-badge-good" if bindu >= 29 else ("mr-badge-warn" if bindu >= 25 else "mr-badge-high")
        cards.append(
            f"<div class='mr-card' style='padding:8px 12px;'>"
            f"<div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:3px;'>"
            f"<strong style='font-family:var(--font-head); font-size:12px; color:var(--hdr-col);'>House {h}: {esc(sign_name)} (Lord: {esc(lord)})</strong>"
            f"<span class='mr-badge {badge_cls}'>{bindu} SAV</span></div>"
            f"<div style='font-size:10.4px; color:var(--text-main); font-weight:600; margin-bottom:2px;'>Occupants: {esc(occ_txt)}</div>"
            f"<div style='font-size:10.3px; color:var(--text-muted); line-height:1.35;'>Domains: {esc(HOUSE_SIGNIFICATIONS.get(h, ''))}.</div>"
            f"</div>"
        )
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · 12 Bhavas Audit (Houses {start_h}–{end_h})")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Bhava Life Audit · Houses {start_h} to {end_h}</div>
            <h1 class="mr-page-h1">The 12 Bhavas Life Audit (Houses {start_h}–{end_h})</h1>
            <div class="mr-page-sub">Sign ruler, planetary occupancy, and Ashtakvarga transit support for Houses {start_h} through {end_h}</div>
            <div class="mr-grid-2col" style="gap:10px 14px; margin-top:4px;">{''.join(cards)}</div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Houses {start_h} through {end_h} respond both to resident planets and the strength of each sign's governing lord.",
                "Bindu scores of 29+ indicate natural ease and buoyant gains whenever beneficial transits cross that zodiac sector.",
                "Empty houses are far from inactive: they activate during Dashas of the house lord or planets casting Parashari Drishti.",
                "Balancing Kendra stability with Trikona fortune sustains steady growth across personal and material responsibilities.",
            ], f"Houses {start_h}–{end_h} Takeaways")}
            {render_footer(ctx, page_num, total_pages, f"12 Bhavas Audit (Houses {start_h}–{end_h})")}
        </div>
    </div>
    """


def _page_shadbala(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    sb = b["shadbala"]
    tot_b = sb.get("total_balas", {})
    ratio = sb.get("ratio", {})
    planet_names = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    ranked = sorted(
        [(p, float(tot_b.get(p) or 0.0), float(ratio.get(p) or 1.0) * 100.0, MIN_REQUIRED_BALA.get(p, 360.0)) for p in planet_names],
        key=lambda x: x[2],
        reverse=True,
    )
    bars = [
        {"label": p[:3], "pct": pct, "sub": f"{int(round(v))}V", "color": PLANET_COLOR_HEX.get(p, ctx["hdr"])}
        for p, v, pct, _ in ranked
    ]
    bars_svg = render_shadbala_bars_svg(bars, ctx["hdr"])
    rows_html = []
    for idx, (p, val, pct, req) in enumerate(ranked, 1):
        status_col = "#047857" if pct >= 100 else "#D97706"
        status_note = "Exceeds classical threshold; dependable operational potency." if pct >= 100 else "Below baseline threshold; benefits from steady discipline."
        rows_html.append(
            f"<tr>"
            f"<td style='font-weight:700; color:{PLANET_COLOR_HEX.get(p, '#111827')};'>{esc(p)}</td>"
            f"<td style='text-align:center; font-weight:700;'>{val:.1f}</td>"
            f"<td style='text-align:center;'>{val / 60.0:.2f}</td>"
            f"<td style='text-align:center;'>{int(req)}</td>"
            f"<td style='text-align:center; font-weight:800; color:{status_col};'>{int(round(pct))}%</td>"
            f"<td style='text-align:center; font-weight:700;'>Rank {idx}</td>"
            f"<td>{esc(status_note)}</td>"
            f"</tr>"
        )
    top_p, _, top_pct, _ = ranked[0]
    sec_p, _, sec_pct, _ = ranked[1]
    low_p, _, low_pct, _ = ranked[-1]

    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Sixfold Shadbala Strength")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Planetary Strength Audit</div>
            <h1 class="mr-page-h1">Sixfold Shadbala Planetary Strength Matrix</h1>
            <div class="mr-page-sub">Quantitative measurement across positional, directional, temporal, motional, natural, and aspectual strengths</div>
            {bars_svg}
            <table class="mr-kundali-table" style="font-size:10.4px; margin-top:8px;">
                <colgroup><col style="width:13%;"><col style="width:11%;"><col style="width:9%;"><col style="width:10%;"><col style="width:10%;"><col style="width:10%;"><col style="width:37%;"></colgroup>
                <thead>
                    <tr><th style="text-align:left;">Planet</th><th>Virupas</th><th>Rupas</th><th>Req. Min</th><th>Score</th><th>Rank</th><th style="text-align:left;">Practical Strength Verdict</th></tr>
                </thead>
                <tbody>{''.join(rows_html)}</tbody>
            </table>
            <div class="mr-grid-2col" style="margin-top:8px;">
                <div class="mr-card">
                    <div style="font-family:var(--font-head); font-size:11.8px; font-weight:700; color:var(--hdr-col); margin-bottom:2px;">Dominant Powerhouses: {esc(top_p)} &amp; {esc(sec_p)}</div>
                    <div style="font-size:10.5px; color:var(--text-muted); line-height:1.38;">{esc(top_p)} leads at <strong>{int(round(top_pct))}%</strong> and {esc(sec_p)} follows at <strong>{int(round(sec_pct))}%</strong> of required Virupas, acting as your chart's primary engines of execution.</div>
                </div>
                <div class="mr-card">
                    <div style="font-family:var(--font-head); font-size:11.8px; font-weight:700; color:#047857; margin-bottom:2px;">Calibration Focus: {esc(low_p)} ({int(round(low_pct))}%)</div>
                    <div style="font-size:10.5px; color:var(--text-muted); line-height:1.38;">{esc(low_p)} ranks seventh numerically and responds well to consistent routine, mindful speech, and targeted remedies during its Dasha periods.</div>
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"{top_p} achieves Rank 1 Shadbala potency ({int(round(top_pct))}%), reinforcing initiatives tied to its house rulerships.",
                "Sixty Virupas equal one Rupa; ratios above 100% confirm reliable planetary stamina even under transit stress.",
                f"Balancing {low_p} through structured habits keeps decision-making sharp across slower planetary cycles.",
                "Combining Shadbala with Ashtakvarga bindus distinguishes lasting capability from brief transit spikes.",
            ], "Shadbala Potency Takeaways")}
            {render_footer(ctx, page_num, total_pages, "Sixfold Shadbala Matrix")}
        </div>
    </div>
    """


def _page_ashtakvarga(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    ak = b["ashtak"]
    pts = ak.get("ashtakvarga_points", [[4] * 12 for _ in range(7)])
    sav = ak.get("ashtakvarga_total", [28] * 12)
    asc_idx = (int(b["planets"]["0"].get("rasi_no", 1) or 1) - 1) % 12
    total_samudaya = sum(sav)
    peak_idx = max(range(12), key=lambda s: sav[s])
    low_idx = min(range(12), key=lambda s: sav[s])

    rows = []
    for s in range(12):
        h_no = ((s - asc_idx) % 12) + 1
        sc = sav[s]
        if sc >= 31:
            verdict, col = f"Powerhouse ({sc}) · Strong Support", "#047857"
        elif sc >= 28:
            verdict, col = "Balanced · Smooth Transit", "#111827"
        elif sc >= 25:
            verdict, col = "Moderate · Measured Pacing", "#D97706"
        else:
            verdict, col = "Conserve Reserves · Avoid Risk", "#DC2626"
        cells = "".join(f"<td style='text-align:center;'>{pts[p_i][s]}</td>" for p_i in range(7))
        rows.append(
            f"<tr><td style='font-weight:700;'>{esc(SIGNS_EN[s])}</td><td style='text-align:center;'>H{h_no}</td>"
            f"{cells}<td style='text-align:center; font-weight:800; color:{col};'>{sc}</td>"
            f"<td style='color:{col}; font-weight:600;'>{esc(verdict)}</td></tr>"
        )

    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Ashtakvarga Energy Matrix")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Ashtakvarga Energy Grid</div>
            <h1 class="mr-page-h1">Sarvashtakvarga: {total_samudaya}-Point Transit Energy Grid</h1>
            <div class="mr-page-sub">Evaluating benefic transit support across all 12 zodiac signs and houses (28+ points = favorable threshold)</div>
            <table class="mr-kundali-table" style="font-size:10.3px;">
                <thead>
                    <tr><th style="text-align:left; width:15%;">Sign</th><th>House</th><th>Su</th><th>Mo</th><th>Ma</th><th>Me</th><th>Ju</th><th>Ve</th><th>Sa</th><th>SAV</th><th style="text-align:left; width:28%;">Transit Assessment</th></tr>
                </thead>
                <tbody>{''.join(rows)}</tbody>
            </table>
            <div class="mr-grid-2col" style="margin-top:8px;">
                <div class="mr-card">
                    <div style="font-family:var(--font-head); font-size:11.8px; font-weight:700; color:var(--hdr-col); margin-bottom:2px;">Peak Sign: {esc(SIGNS_EN[peak_idx])} ({sav[peak_idx]} Bindus)</div>
                    <div style="font-size:10.5px; color:var(--text-muted); line-height:1.38;">Located in your House {((peak_idx - asc_idx) % 12) + 1}, {esc(SIGNS_EN[peak_idx])} holds your highest Sarvashtakvarga energy, turning Jupiter or Saturn transits here into high-yield milestones.</div>
                </div>
                <div class="mr-card">
                    <div style="font-family:var(--font-head); font-size:11.8px; font-weight:700; color:#047857; margin-bottom:2px;">Conservative Zone: {esc(SIGNS_EN[low_idx])} ({sav[low_idx]} Bindus)</div>
                    <div style="font-size:10.5px; color:var(--text-muted); line-height:1.38;">When slow-moving planets cross {esc(SIGNS_EN[low_idx])} (House {((low_idx - asc_idx) % 12) + 1}), prioritize cash discipline, contract checks, and steady risk control.</div>
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Total Samudaya Ashtakvarga score equals {total_samudaya} points distributed across 12 cosmic sectors.",
                f"{SIGNS_EN[peak_idx]} ({sav[peak_idx]} bindus) anchors peak material & transit manifestation whenever activated.",
                "Houses above 28 bindus buffer challenging transits and accelerate tangible career/financial opportunities.",
                f"Lower-bindu transits in {SIGNS_EN[low_idx]} ({sav[low_idx]} bindus) reward patience over speculative risk.",
            ], "Ashtakvarga Transit Playbook")}
            {render_footer(ctx, page_num, total_pages, "Ashtakvarga Energy Matrix")}
        </div>
    </div>
    """


def _page_vimshottari(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    tl = b["dashas"].get("timeline", [])
    cd = b["curr_dasha"]
    curr_md = cd.get("mahadasha", {}).get("name", "")
    rows = []
    for item in tl:
        pl = item.get("planet_name") or item.get("planet", "")
        is_curr = pl.lower() == str(curr_md).lower()
        tag = " ★ ACTIVE" if is_curr else ""
        p_col = PLANET_COLOR_HEX.get(pl, "#111827")
        theme = DASHA_LIFE_THEMES.get(pl, "Karmic evolution and strategic realignment.")
        bg = " style='background:var(--hdr-soft); font-weight:700;'" if is_curr else ""
        rows.append(
            f"<tr{bg}><td style='font-weight:700; color:{p_col};'>{esc(item.get('planet', pl))}{tag}</td>"
            f"<td style='text-align:center;'>{item.get('duration_years', '')} yrs</td>"
            f"<td style='text-align:center;'>{esc(item.get('start', '-'))} – {esc(item.get('end', '-'))}</td>"
            f"<td>{esc(theme)}</td></tr>"
        )
    ad = cd.get("antardasha", {})
    pd = cd.get("pratyantardasha", {})
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · 120-Year Vimshottari Timeline")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Planetary Timing Roadmap</div>
            <h1 class="mr-page-h1">Complete 120-Year Vimshottari Dasha Lifeline</h1>
            <div class="mr-page-sub">Chronological planetary chapters calibrated from natal Moon longitude (Birth Balance: {esc(b['dashas'].get('dasha_remaining_at_birth', '-'))})</div>

            <table class="mr-kundali-table" style="font-size:10.6px; margin-top:4px;">
                <colgroup><col style="width:20%;"><col style="width:12%;"><col style="width:24%;"><col style="width:44%;"></colgroup>
                <thead><tr><th style="text-align:left;">Mahadasha Lord</th><th>Duration</th><th>Effective Dates</th><th style="text-align:left;">Core Evolutionary Theme</th></tr></thead>
                <tbody>{''.join(rows)}</tbody>
            </table>

            <div class="mr-callout-box" style="margin-top:10px;">
                <div style="font-family:var(--font-head); font-size:12.4px; font-weight:700; color:var(--hdr-col); margin-bottom:3px;">
                    Currently Active Planetary Tri-Cycle
                </div>
                <div style="font-size:11.2px; color:var(--text-main); line-height:1.45;">
                    <strong>Mahadasha:</strong> {esc(curr_md)} ({esc(cd.get('mahadasha', {}).get('start', '-'))} to {esc(cd.get('mahadasha', {}).get('end', '-'))}) &nbsp;|&nbsp;
                    <strong>Antardasha:</strong> {esc(ad.get('name', '-'))} ({esc(ad.get('start', '-'))} to {esc(ad.get('end', '-'))}) &nbsp;|&nbsp;
                    <strong>Pratyantardasha:</strong> {esc(pd.get('name', '-'))} ({esc(pd.get('start', '-'))} to {esc(pd.get('end', '-'))})
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"You were born in {b['dashas'].get('dasha_start_planet', '-')} Mahadasha with {b['dashas'].get('dasha_remaining_at_birth', '')} remaining.",
                f"Current Mahadasha of {curr_md} sets your macro strategic theme until {cd.get('mahadasha', {}).get('end', '-')}.",
                f"Sub-period lord {ad.get('name', '-')} shapes immediate projects, partnerships, and financial execution.",
                "Plan major launches during harmonious Pratyantardasha transitions supported by favorable Gochar transits.",
            ], "Dasha Timing Takeaways")}
            {render_footer(ctx, page_num, total_pages, "120-Year Vimshottari Timeline")}
        </div>
    </div>
    """


def _page_jaimini_yogas(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    j = b["jaimini"] or {}
    j_rows = "".join(
        f"<tr><td style='font-weight:700; color:var(--hdr-col);'>{esc(kd.get('name', k))}</td>"
        f"<td style='font-weight:700;'>{esc(kd.get('planet', '-'))}</td>"
        f"<td style='text-align:center;'>{esc(kd.get('zodiac', '-'))} (H{esc(kd.get('house', 1))})</td>"
        f"<td style='text-align:center;'>{float(kd.get('local_degree', 0)):.2f}°</td>"
        f"<td>{esc(kd.get('siginfier', '-'))}</td></tr>"
        for k, kd in j.items() if isinstance(kd, dict)
    )
    y_list = b["yogas"].get("yogas_list", [])[:6]
    y_cards = "".join(
        f"<div class='mr-card' style='padding:7px 11px;'>"
        f"<div style='display:flex; justify-content:space-between; margin-bottom:2px;'>"
        f"<strong style='font-size:11.6px; color:var(--hdr-col);'>{esc(y.get('yoga', 'Yoga'))}</strong>"
        f"<span class='mr-badge mr-badge-good'>{y.get('strength_in_percentage', 80)}% Potency</span></div>"
        f"<div style='font-size:10.3px; color:var(--text-muted); line-height:1.35;'>{esc(y.get('meaning', ''))}</div></div>"
        for y in y_list
    ) or "<div class='mr-card'>Planetary dignity maintains balanced equilibrium across life sectors.</div>"

    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Jaimini Karakas & Classical Yogas")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Jaimini &amp; Classical Yogas</div>
            <h1 class="mr-page-h1">Jaimini 7 Chara Karakas &amp; Natal Raja/Dhana Yogas</h1>
            <div class="mr-page-sub">Variable soul signifiers ordered by longitudinal degree alongside auspicious planetary combinations</div>
            <table class="mr-kundali-table" style="font-size:10.4px;">
                <thead><tr><th style="text-align:left;">Karaka Role</th><th style="text-align:left;">Planet</th><th>Sign &amp; House</th><th>Degree</th><th style="text-align:left;">Life Domain</th></tr></thead>
                <tbody>{j_rows}</tbody>
            </table>
            <div class="mr-sec-banner" style="margin-top:10px;">Identified Natal Yogas ({len(b['yogas'].get('yogas_list', []))} Active · Raja: {b['yogas'].get('raja_yoga_count', 0)}, Dhana: {b['yogas'].get('dhana_yoga_count', 0)})</div>
            <div class="mr-grid-2col" style="gap:8px 14px;">{y_cards}</div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Atmakaraka {j.get('Atma', {}).get('planet', '-')} guides your deepest spiritual priorities and core character alignment.",
                f"Amatyakaraka {j.get('Amatya', {}).get('planet', '-')} highlights primary vocational competencies and leadership style.",
                f"Your chart holds {b['yogas'].get('raja_yoga_count', 0)} Raja Yoga(s) and {b['yogas'].get('dhana_yoga_count', 0)} Dhana Yoga(s).",
                "Yoga manifestations intensify whenever planets involved rule the active Mahadasha or Antardasha.",
            ], "Jaimini & Yoga Synthesis")}
            {render_footer(ctx, page_num, total_pages, "Jaimini Karakas & Classical Yogas")}
        </div>
    </div>
    """


def _page_dosha_audit(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    mg, ks, pt, ss = b["manglik"], b["kaalsarp"], b["pitra"], b["sadesati"]
    m_pct = int(round(float(mg.get("percentage_present", 0) or 0)))
    m_pres = bool(mg.get("is_dosha_present"))
    k_pres = bool(ks.get("is_dosha_present"))
    p_pres = bool(pt.get("is_dosha_present"))
    ss_pres = bool(ss.get("is_in_sade_sati"))
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Karmic Dosha Audit")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Karmic Dosha Verification</div>
            <h1 class="mr-page-h1">Manglik, Kaal Sarp, Pitra Dosha &amp; Sade Sati Audit</h1>
            <div class="mr-page-sub">Quantitative affliction meters, natural Parashari cancellations, and Saturn transit evaluation</div>

            <div class="mr-grid-2col" style="gap:12px 16px;">
                <div class="mr-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                        <strong style="font-size:12.4px; color:var(--text-main);">1. Manglik (Kuja Dosha)</strong>
                        <span class="mr-badge {'mr-badge-warn' if m_pres else 'mr-badge-good'}">{'Present' if m_pres else 'Absent'} ({m_pct}%)</span>
                    </div>
                    <div style="width:100%; height:7px; background:#E5E7EB; border-radius:4px; overflow:hidden; margin:4px 0 6px 0;">
                        <div style="width:{min(100, m_pct)}%; height:100%; background:{ctx['hdr'] if m_pct > 40 else '#047857'};"></div>
                    </div>
                    <div style="font-size:10.6px; color:var(--text-muted); line-height:1.4;">{esc(mg.get('bot_response', ''))}</div>
                </div>
                <div class="mr-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                        <strong style="font-size:12.4px; color:var(--text-main);">2. Kaal Sarp Yoga</strong>
                        <span class="mr-badge {'mr-badge-warn' if k_pres else 'mr-badge-good'}">{esc(ks.get('dosha_type', 'Absent') if k_pres else 'Zero Kaal Sarp')}</span>
                    </div>
                    <div style="font-size:10.6px; color:var(--text-muted); line-height:1.4; margin-top:6px;">{esc(ks.get('bot_response', 'Planetary placements break any nodal confinement.'))}</div>
                </div>
                <div class="mr-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                        <strong style="font-size:12.4px; color:var(--text-main);">3. Pitra Dosha (Lineage Audit)</strong>
                        <span class="mr-badge {'mr-badge-warn' if p_pres else 'mr-badge-good'}">{'Present' if p_pres else 'Clear / Balanced'}</span>
                    </div>
                    <div style="font-size:10.6px; color:var(--text-muted); line-height:1.4; margin-top:6px;">{esc(pt.get('bot_response', ''))}</div>
                </div>
                <div class="mr-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                        <strong style="font-size:12.4px; color:var(--text-main);">4. Shani Sade Sati Status</strong>
                        <span class="mr-badge {'mr-badge-warn' if ss_pres else 'mr-badge-good'}">{esc(ss.get('sade_sati_phase', 'Inactive'))}</span>
                    </div>
                    <div style="font-size:10.6px; color:var(--text-muted); line-height:1.4; margin-top:6px;">{esc(ss.get('bot_response', ''))}</div>
                </div>
            </div>

            <div class="mr-callout-box" style="margin-top:10px;">
                <div style="font-family:var(--font-head); font-size:12px; font-weight:700; color:var(--hdr-col); margin-bottom:3px;">Parashari Cancellation &amp; Constructive Interpretation</div>
                <div style="font-size:10.8px; color:var(--text-main); line-height:1.44;">
                    Classical texts emphasize checking benefic Jupiter aspects, exaltation/own-sign dignity, and partner compatibility before treating any dosha as restrictive.
                    Even intense Mars or Rahu-Ketu alignments channel productively into technical leadership, research, and decisive resilience.
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Manglik assessment stands at {m_pct}%; verify compatibility and Mars dignity during partner matching.",
                f"Kaal Sarp check: {ks.get('bot_response', 'Not present')}",
                f"Pitra Dosha screening: {'Active — honor ancestral charity & Sun/9th-house mindfulness' if p_pres else 'Balanced — ancestral grace unimpeded'}.",
                f"Saturn transit status: {ss.get('bot_response', 'Neutral Saturn cycle')}",
            ], "Dosha Audit Takeaways")}
            {render_footer(ctx, page_num, total_pages, "Karmic Dosha Verification")}
        </div>
    </div>
    """


def _page_domains(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    asc_idx = (int(b["planets"]["0"].get("rasi_no", 1) or 1) - 1) % 12
    h10 = SIGNS_EN[(asc_idx + 9) % 12]
    h2 = SIGNS_EN[(asc_idx + 1) % 12]
    h7 = SIGNS_EN[(asc_idx + 6) % 12]
    h6 = SIGNS_EN[(asc_idx + 5) % 12]
    l10 = SIGN_LORDS.get(h10, "Saturn")
    l2 = SIGN_LORDS.get(h2, "Venus")
    l7 = SIGN_LORDS.get(h7, "Venus")
    l6 = SIGN_LORDS.get(h6, "Mercury")
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Career, Wealth, Marriage & Health")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Life Domains Synthesis</div>
            <h1 class="mr-page-h1">Career, Wealth, Relationships &amp; Vitality Blueprint</h1>
            <div class="mr-page-sub">Applied interpretation connecting house lords (10th, 2nd/11th, 7th, 6th) to practical life growth</div>
            <div class="mr-grid-2col" style="gap:12px 16px;">
                <div class="mr-card" style="border-left:3.5px solid var(--hdr-col);">
                    <div style="font-family:var(--font-head); font-size:12.4px; font-weight:700; color:var(--hdr-col); margin-bottom:4px;">Career &amp; Executive Authority (10th House: {esc(h10)})</div>
                    <div style="font-size:10.8px; color:var(--text-main); line-height:1.44;">
                        Your 10th house falls in {esc(h10)}, governed by <strong>{esc(l10)}</strong>. Professional elevation thrives in roles matching {esc(l10)}'s archetypes—systematic execution, leadership, and specialized advisory—strengthened during favorable D10 Dashamsha cycles.
                    </div>
                </div>
                <div class="mr-card" style="border-left:3.5px solid #047857;">
                    <div style="font-family:var(--font-head); font-size:12.4px; font-weight:700; color:#047857; margin-bottom:4px;">Wealth &amp; Asset Architecture (2nd House: {esc(h2)})</div>
                    <div style="font-size:10.8px; color:var(--text-main); line-height:1.44;">
                        Treasury foundations stem from {esc(h2)} under lord <strong>{esc(l2)}</strong>. Steady capital compounding is favored over impulsive speculation, particularly when 2nd &amp; 11th house lords align cleanly with benefic Dashas.
                    </div>
                </div>
                <div class="mr-card" style="border-left:3.5px solid var(--acc-col);">
                    <div style="font-family:var(--font-head); font-size:12.4px; font-weight:700; color:var(--acc-col); margin-bottom:4px;">Marriage &amp; Strategic Alliances (7th House: {esc(h7)})</div>
                    <div style="font-size:10.8px; color:var(--text-main); line-height:1.44;">
                        Partnerships carry the quality of {esc(h7)} ruled by <strong>{esc(l7)}</strong>. Long-term harmony matures through clear mutual boundaries, balanced D9 Navamsha synastry, and shared purpose.
                    </div>
                </div>
                <div class="mr-card" style="border-left:3.5px solid #4B5563;">
                    <div style="font-family:var(--font-head); font-size:12.4px; font-weight:700; color:#374151; margin-bottom:4px;">Health, Resilience &amp; Daily Routine (6th House: {esc(h6)})</div>
                    <div style="font-size:10.8px; color:var(--text-main); line-height:1.44;">
                        Your 6th house in {esc(h6)} (lord <strong>{esc(l6)}</strong>) highlights daily habit structure, stress digestion, and competitive stamina. Preventive sleep rhythm and grounded exercise protect longevity.
                    </div>
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Career traction builds steadily around {h10} / {l10} themes and D10 Dashamsha strengths.",
                f"Financial preservation aligns with {h2} ({l2}) discipline and high-bindu transit windows.",
                f"Relationship longevity thrives on emotional transparency matching 7th lord {l7} qualities.",
                f"Consistent wellness routines balance 6th-house ({h6}) pressures during busy planetary cycles.",
            ], "Life Domains Strategic Takeaways")}
            {render_footer(ctx, page_num, total_pages, "Career, Wealth, Marriage & Health")}
        </div>
    </div>
    """


def _page_upayas_remedies(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    g = b["gem"]
    r = b["rud"]
    stones = [
        ("Life Stone (Lagna Support)", g.get("life_stone", {})),
        ("Lucky Stone (5th Trikona)", g.get("lucky_stone", {})),
        ("Fortune Stone (9th Bhagya)", g.get("fortune_stone", {})),
    ]
    gem_rows = "".join(
        f"<tr><td style='font-weight:700; color:var(--hdr-col);'>{esc(lbl)}</td>"
        f"<td style='font-weight:700;'>{esc(str(st.get('gem', '-')).title())}</td>"
        f"<td>{esc(st.get('metal', 'Gold / Silver'))}</td>"
        f"<td>{esc(st.get('finger', 'Ring / Index'))}</td>"
        f"<td>{esc(st.get('day_to_wear', 'Morning'))}</td>"
        f"<td style='font-size:9.6px;'>{esc(st.get('mantra', '-'))}</td></tr>"
        for lbl, st in stones if isinstance(st, dict)
    )
    rud_name = r.get("rudraksh") or r.get("name") or "5 Mukhi / Personalized Rudraksha"
    rud_detail = r.get("detail") or r.get("bot_response") or "Supports mental calmness, meditation focus, and balanced karma."
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Upaya Vigyan & Remedial Prescriptions")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Upaya Vigyan · Prescribed Remedies</div>
            <h1 class="mr-page-h1">Gemstone (Ratna), Rudraksha &amp; Lifestyle Harmonization</h1>
            <div class="mr-page-sub">Classical Trikona gemstone prescriptions, sacred Rudraksha resonance, and non-superstitious ethical practices</div>

            <table class="mr-kundali-table" style="font-size:10.3px;">
                <thead><tr><th style="text-align:left;">Category</th><th style="text-align:left;">Gemstone</th><th>Metal</th><th>Finger</th><th>Day</th><th style="text-align:left;">Consecration Mantra</th></tr></thead>
                <tbody>{gem_rows}</tbody>
            </table>

            <div class="mr-grid-2col" style="margin-top:10px;">
                <div class="mr-card-accent">
                    <div style="font-family:var(--font-head); font-size:12.4px; font-weight:700; color:var(--hdr-col); margin-bottom:4px;">Sacred Rudraksha: {esc(rud_name)}</div>
                    <div style="font-size:10.8px; color:var(--text-main); line-height:1.44;">{esc(rud_detail)}</div>
                </div>
                <div class="mr-card">
                    <div style="font-family:var(--font-head); font-size:12.4px; font-weight:700; color:#047857; margin-bottom:4px;">Daily Dinacharya &amp; Charitable Seva</div>
                    <div style="font-size:10.8px; color:var(--text-muted); line-height:1.44;">
                        Combine 108 mindful mantra repetitions at sunrise with practical charitable service (Daan) such as educational support, food distribution, and respectful stewardship toward elders.
                    </div>
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Always verify natural, untreated gemstone authenticity before wearing any Trikona Ratna recommendation.",
                f"Primary Lagna harmony crystal: {str(g.get('life_stone', {}).get('gem', 'Pearl/Coral')).title()} worn on {g.get('life_stone', {}).get('day_to_wear', 'prescribed day')}.",
                "Rudraksha serves all natives safely without adverse planetary conflict when kept clean and respectful.",
                "True remedial efficacy emerges over 90–180 days of disciplined habits, ethical conduct, and charitable consistency.",
            ], "Upaya Implementation Guidelines")}
            {render_footer(ctx, page_num, total_pages, "Upaya Vigyan & Remedial Solutions")}
        </div>
    </div>
    """


def _page_glossary(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    terms = [
        ("1. Janam Kundali (D1)", "Primary 12-house sidereal chart capturing exact planetary positions at birth."),
        ("2. Lagna (Ascendant)", "Eastern rising sign governing body vitality, persona, and overall trajectory."),
        ("3. Atmakaraka (AK)", "Highest-degree classical planet symbolizing core soul evolution."),
        ("4. Amatyakaraka (AmK)", "Second-highest degree planet signifying career and executive judgment."),
        ("5. Vimshottari Dasha", "120-year lunar-nakshatra progression timing when natal promises ripen."),
        ("6. Shadbala", "Sixfold quantitative measure of planetary strength across 6 astronomical factors."),
        ("7. Ashtakvarga", "337-point energy matrix evaluating house durability under transits."),
        ("8. Navamsha (D9)", "Ninth harmonic chart verifying inner strength, marriage, and dharma."),
        ("9. Dashamsha (D10)", "Tenth harmonic chart assessing profession, public stature, and honors."),
        ("10. Kendra & Trikona", "Angles (1,4,7,10) give structure; Trines (1,5,9) bestow fortune and grace."),
        ("11. Bhava Chalit", "Degree-centered house boundaries showing true cuspal planetary influence."),
        ("12. Gochar (Transit)", "Real-time planetary movements activating fixed natal placements."),
    ]
    cards = "".join(
        f"<div class='mr-card' style='padding:7px 11px; font-size:10.8px;'>"
        f"<strong style='color:var(--hdr-col);'>{esc(k)}:</strong> {esc(v)}</div>"
        for k, v in terms
    )
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Classical Astrology Lexicon")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Astrology Glossary</div>
            <h1 class="mr-page-h1">Astrology Glossary: Key Terms &amp; Meanings</h1>
            <div class="mr-page-sub">Clear definitions of Parashari, Jaimini, and astronomical terms referenced throughout this report</div>
            <div class="mr-grid-2col" style="gap:8px 14px;">{cards}</div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Use D1 alongside D9 and D10 to cross-verify career, marital, and personal promises accurately.",
                "Cross-reference active Dasha rulers with high-Bindu Ashtakvarga houses to identify prime windows.",
                "View astrology as a compass empowering free will (Purushartha), never as rigid fatalism.",
                "Consult qualified advisors alongside licensed domain experts for major medical, legal, or financial steps.",
            ], "Lexicon Application Principles")}
            {render_footer(ctx, page_num, total_pages, "Astrology Glossary & Meanings")}
        </div>
    </div>
    """


def _page_concluding(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    cname = ctx["company_name"] or "Astrological Advisory"
    portal = ctx["website"] or cname
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Concluding Summary & Advisory")}
        <div class="mr-page-body">
            <div style="text-align:center; margin-bottom:10px;">
                <div class="mr-tag-pill">Concluding Benediction &amp; Report Suite</div>
                <h1 class="mr-page-h1" style="font-size:20px;">Best Wishes for {esc(b['name'])}</h1>
                <div class="mr-page-sub">May wisdom, clarity, and steady purpose illuminate every upcoming planetary cycle</div>
            </div>

            <div class="mr-card-accent" style="text-align:center; padding:12px 18px; margin-bottom:12px;">
                <div style="font-size:14.5px; font-weight:700; color:var(--hdr-col); margin-bottom:4px;">
                    ॥ ॐ असतो मा सद्गमय । तमसो मा ज्योतिर्गमय । मृत्योर्माऽमृतं गमय ॥ ॐ शान्तिः शान्तिः शान्तिः ॥
                </div>
                <div style="font-size:11.5px; color:var(--text-muted); font-style:italic;">
                    “Lead me from untruth to truth, from darkness to cosmic light, and toward enduring peace.”
                </div>
            </div>

            <div class="mr-offer-card"><div class="mr-offer-icon">☀️</div><div><strong style="font-size:13px;">Annual Varshaphal (Solar Return) Report</strong><div style="font-size:10.8px; color:var(--text-muted);">Year-ahead birthday-to-birthday Muntha transit and 12-month planning guide.</div></div></div>
            <div class="mr-offer-card"><div class="mr-offer-icon">💍</div><div><strong style="font-size:13px;">Kundali Matching (36-Guna Compatibility)</strong><div style="font-size:10.8px; color:var(--text-muted);">Ashtakoot scorecard, Manglik balancing, Papasamaya equilibrium, and dual Dasha sync.</div></div></div>
            <div class="mr-offer-card"><div class="mr-offer-icon">📆</div><div><strong style="font-size:13px;">Daily Panchang &amp; Auspicious Muhurat</strong><div style="font-size:10.8px; color:var(--text-muted);">Complete 24-Hora &amp; Choghadiya planner for scheduling key launches and ceremonies.</div></div></div>

            <div class="mr-callout-box" style="margin-top:8px;">
                <div style="font-family:var(--font-head); font-size:12.6px; font-weight:700; color:var(--text-main); margin-bottom:3px;">Jyotish as a Compass for Empowered Action</div>
                <div style="font-size:11px; color:var(--text-muted); line-height:1.44;">
                    Astrology illuminates seasonal tides so you can act with foresight, preparation, and equanimity. Consistent effort and sound judgment remain the decisive forces shaping every milestone.
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            <div style="border-top:1px solid var(--border); padding-top:8px; margin-bottom:6px; text-align:center; font-size:11px; color:var(--text-muted);">
                Prepared by <strong style="color:var(--hdr-col);">{esc(portal)}</strong>
            </div>
            {render_footer(ctx, page_num, total_pages, "Concluding Benediction")}
        </div>
    </div>
    """


def _wrap_doc(ctx: Dict[str, Any], title: str, pages: List[str]) -> str:
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'>"
        f"<title>{esc(title)}</title>{build_base_css(ctx)}</head><body>"
        f"{''.join(pages)}</body></html>"
    )


# ---------------------------------------------------------------------------
# PUBLIC REPORT BUILDERS
# ---------------------------------------------------------------------------
def build_basic_horoscope_html(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    name: str = "Native", gender: str = "Unspecified", place: str = "Location",
    style: str = "north", lang: str = "en", branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    b = collect_kundli_bundle(dob, tob, lat, lon, tz, name, gender, place, style, lang, full_vargas=False)
    total = 5
    pages = [
        _page_cover(ctx, b, "VEDIC KUNDALI & HOROSCOPE STARTER DOSSIER", total),
        _page_snapshot_d1(ctx, b, 2, total),
        _page_panchang_ephemeris(ctx, b, 3, total),
        _page_vimshottari(ctx, b, 4, total),
        _page_upayas_remedies(ctx, b, 5, total),
    ]
    return _wrap_doc(ctx, f"Basic Horoscope — {name}", pages)


def build_medium_horoscope_html(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    name: str = "Native", gender: str = "Unspecified", place: str = "Location",
    style: str = "north", lang: str = "en", branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    b = collect_kundli_bundle(dob, tob, lat, lon, tz, name, gender, place, style, lang, full_vargas=False)
    total = 12
    chapters = [
        ("01. Sovereign Cover & Metadata", 1),
        ("02. Table of Contents & Reading Guide", 2),
        ("03. Foundational Snapshot & D1 Kundali", 3),
        ("04. Vedic Panchang & Ephemeris", 4),
        ("05. Harmonic 4-Lens Charts (D9/Moon/Sun/Chalit)", 5),
        ("06. Material & Career Vargas (D2/D3/D4/D10)", 6),
        ("07. Sixfold Shadbala Strength Matrix", 7),
        ("08. Ashtakvarga Energy Grid", 8),
        ("09. 120-Year Vimshottari Timeline", 9),
        ("10. Jaimini Karakas & Raja Yogas", 10),
        ("11. Manglik, Kaalsarp & Pitra Audit", 11),
        ("12. Upaya Remedies & Gemstones", 12),
    ]
    pages = [
        _page_cover(ctx, b, "COMPREHENSIVE VEDIC KUNDALI & DESTINY REPORT", total),
        _page_toc(ctx, b, chapters, 2, total),
        _page_snapshot_d1(ctx, b, 3, total),
        _page_panchang_ephemeris(ctx, b, 4, total),
        _page_harmonics_4lens(ctx, b, 5, total),
        _page_varga_quad(
            ctx, b, "Divisional Charts Matrix",
            "Divisional Charts: Wealth (D2), Courage (D3), Assets (D4) & Career (D10)",
            "Specialized harmonic lenses examining finance, initiative, real estate, and professional achievement",
            [
                ("D2", "D2 Hora (Wealth Flow)", "Measures earning resilience between Solar and Lunar Hora balance."),
                ("D3", "D3 Drekkana (Courage)", "Reveals initiative, siblings harmony, and enterprise drive."),
                ("D4", "D4 Chaturthamsha (Assets)", "Evaluates fixed property, vehicles, and domestic contentment."),
                ("D10", "D10 Dashamsha (Career)", "Primary vocational chart governing public status and executive rise."),
            ],
            6, total,
        ),
        _page_shadbala(ctx, b, 7, total),
        _page_ashtakvarga(ctx, b, 8, total),
        _page_vimshottari(ctx, b, 9, total),
        _page_jaimini_yogas(ctx, b, 10, total),
        _page_dosha_audit(ctx, b, 11, total),
        _page_upayas_remedies(ctx, b, 12, total),
    ]
    return _wrap_doc(ctx, f"Medium Horoscope — {name}", pages)


def _page_active_dasha_sandhi(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    cd = b["curr_dasha"]
    md = cd.get("mahadasha", {})
    ad = cd.get("antardasha", {})
    pd = cd.get("pratyantardasha", {})
    md_name = md.get("name", "Saturn")
    ad_name = ad.get("name", "Mercury")
    pd_name = pd.get("name", "Venus")
    tl = b["dashas"].get("timeline", [])
    nxt_md = "-"
    nxt_end = "-"
    for idx, it in enumerate(tl):
        if str(it.get("planet_name", it.get("planet", ""))).lower() == str(md_name).lower() and idx + 1 < len(tl):
            nxt_md = tl[idx + 1].get("planet", "-")
            nxt_end = tl[idx + 1].get("end", "-")
            break
    pathway = render_dasha_pathway_svg(
        f"{md.get('start', '-')}–{md.get('end', '-')}",
        f"{md_name} Mahadasha",
        f"{ad.get('end', '-')}",
        f"Current: {md_name}/{ad_name}",
        f"Next: {nxt_md}",
        f"{nxt_md} Era",
        ctx["hdr"],
        ctx["acc"],
    )
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Active Mahadasha & Sandhi Deep Dive")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Operating Planetary Chapter</div>
            <h1 class="mr-page-h1">Active {esc(md_name)} Mahadasha &amp; Sandhi Transition Strategy</h1>
            <div class="mr-page-sub">Evaluating current {esc(md_name)} / {esc(ad_name)} / {esc(pd_name)} sub-cycle dynamics and upcoming transition timing</div>
            {pathway}
            <div class="mr-grid-3col" style="margin-top:10px;">
                <div class="mr-card"><div style="font-size:9.5px; color:#8C7B6B; font-weight:700;">MAHADASHA RULER</div><div style="font-weight:800; color:var(--hdr-col); font-size:14px;">{esc(md_name)}</div><div style="font-size:10px;">{esc(md.get('start', '-'))} – {esc(md.get('end', '-'))}</div></div>
                <div class="mr-card"><div style="font-size:9.5px; color:#8C7B6B; font-weight:700;">ANTARDASHA SUB-LORD</div><div style="font-weight:800; color:#047857; font-size:14px;">{esc(ad_name)}</div><div style="font-size:10px;">{esc(ad.get('start', '-'))} – {esc(ad.get('end', '-'))}</div></div>
                <div class="mr-card"><div style="font-size:9.5px; color:#8C7B6B; font-weight:700;">PRATYANTARDASHA</div><div style="font-weight:800; color:var(--acc-col); font-size:14px;">{esc(pd_name)}</div><div style="font-size:10px;">{esc(pd.get('start', '-'))} – {esc(pd.get('end', '-'))}</div></div>
            </div>
            <div class="mr-grid-2col" style="margin-top:10px;">
                <div class="mr-card"><strong style="color:var(--hdr-col); font-size:12.2px;">Macro Agenda of {esc(md_name)} Mahadasha</strong><div style="font-size:10.7px; color:var(--text-main); margin-top:4px; line-height:1.45;">{esc(DASHA_LIFE_THEMES.get(md_name, 'Focused evolution and steady strategic discipline.'))} Decisions aligned with {esc(md_name)}'s natal house position yield lasting institutional gains.</div></div>
                <div class="mr-card"><strong style="color:#047857; font-size:12.2px;">Immediate {esc(ad_name)} Antardasha Protocol</strong><div style="font-size:10.7px; color:var(--text-main); margin-top:4px; line-height:1.45;">Sub-lord {esc(ad_name)} colors daily negotiations, cash flow pacing, and relationship priorities through {esc(ad.get('end', '-'))}. Pair bold initiatives with thorough documentation near Sandhi dates.</div></div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"{md_name} Mahadasha steers macro life goals cleanly until {md.get('end', '-')}.",
                f"During Dasha Sandhi (last 6 months before shifts), consolidate gains rather than making abrupt exits.",
                f"Sub-period lord {ad_name} sets the tactical rhythm for career and domestic priorities.",
                f"Prepare early for upcoming {nxt_md} chapter transitions (through {nxt_end}).",
            ], "Active Dasha Strategy")}
            {render_footer(ctx, page_num, total_pages, f"Active {md_name} Mahadasha Deep Dive")}
        </div>
    </div>
    """


def _page_atmakaraka_arudha(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    ed = b.get("editorial") or {}
    ak_prof = ed.get("atmakaraka_profile") or {}
    j = b["jaimini"] or {}
    ar = b["arudha"] or {}
    j_rows = "".join(
        f"<tr><td style='font-weight:700; color:var(--hdr-col);'>{esc(kd.get('name', k))}</td>"
        f"<td style='font-weight:700;'>{esc(kd.get('planet', '-'))}</td>"
        f"<td style='text-align:center;'>{esc(kd.get('zodiac', '-'))} (H{esc(kd.get('house', 1))})</td>"
        f"<td style='text-align:center;'>{float(kd.get('local_degree', 0)):.2f}°</td></tr>"
        for k, kd in j.items() if isinstance(kd, dict)
    )
    ar_rows = "".join(
        f"<tr><td style='font-weight:700;'>{esc(k)}</td><td style='text-align:center;'>{esc(v.get('zodiac', '-') if isinstance(v, dict) else v)}</td></tr>"
        for k, v in list(ar.items())[:8]
    )
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Atmakaraka, Jaimini Karakas & Arudha")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Jaimini Soul Compass</div>
            <h1 class="mr-page-h1">Atmakaraka Profile, Chara Karakas &amp; Arudha Padas</h1>
            <div class="mr-page-sub">Deep soul purpose (AK), career intellect (AmK), and outward public perception indicators</div>
            <div class="mr-grid-2col" style="margin-bottom:8px;">
                <div class="mr-card-accent"><strong style="color:var(--hdr-col); font-size:12px;">{esc(ak_prof.get('ak_title', 'Atmakaraka Soul Alignment'))}</strong><div style="font-size:10.5px; color:var(--text-main); margin-top:4px; line-height:1.42;">{esc(ak_prof.get('ak_soul_lesson', ''))}</div></div>
                <div class="mr-card"><strong style="color:#047857; font-size:12px;">{esc(ak_prof.get('amk_title', 'Amatyakaraka Career Alignment'))}</strong><div style="font-size:10.5px; color:var(--text-main); margin-top:4px; line-height:1.42;">{esc(ak_prof.get('amk_career_compass', ''))}</div></div>
            </div>
            <div class="mr-grid-2col">
                <table class="mr-kundali-table" style="font-size:10px;">
                    <thead><tr><th style="text-align:left;">Chara Karaka</th><th style="text-align:left;">Planet</th><th>Sign (H)</th><th>Deg</th></tr></thead>
                    <tbody>{j_rows}</tbody>
                </table>
                <table class="mr-kundali-table" style="font-size:10px;">
                    <thead><tr><th style="text-align:left;">Arudha Pada</th><th>Zodiac Sign</th></tr></thead>
                    <tbody>{ar_rows}</tbody>
                </table>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Atmakaraka {j.get('Atma', {}).get('planet', '-')} defines lifelong inner integrity and growth lessons.",
                f"Amatyakaraka {j.get('Amatya', {}).get('planet', '-')} guides enterprise competency and recognition.",
                "Arudha Lagna (AL) captures public reputation; Upapada (UL) reflects marital stewardship.",
                "Strengthening AK & AmK planets harmonizes both personal fulfillment and career altitude.",
            ], "Jaimini Soul Takeaways")}
            {render_footer(ctx, page_num, total_pages, "Atmakaraka & Jaimini Karakas")}
        </div>
    </div>
    """


def _page_manglik_deep(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    mg = b["manglik"]
    ed = b.get("editorial") or {}
    km = ed.get("karmic_matrix") or {}
    m_pct = int(round(float(mg.get("percentage_present", 0) or 0)))
    mars_data = b["planets"].get("3", {})
    mars_sign = mars_data.get("zodiac", "Aries")
    mars_house = mars_data.get("house", 1)
    mars_stat = mars_data.get("lord_status", "Neutral")
    eff_pct = max(5, m_pct // 3) if ("exalt" in str(mars_stat).lower() or "own" in str(mars_stat).lower()) else m_pct
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Manglik Dosh & Cancellation Matrix")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Mars Energy &amp; Manglik Verification</div>
            <h1 class="mr-page-h1">Manglik Dosha Audit &amp; Classical Cancellation Pillars</h1>
            <div class="mr-page-sub">Distinguishing raw Martian placement from effective strength after sign dignity and Jupiter aspects</div>
            <div class="mr-grid-2col" style="margin-bottom:8px;">
                <div class="mr-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                        <strong style="font-size:12.4px;">Mars in {esc(mars_sign)} (House {mars_house})</strong>
                        <span class="mr-badge {'mr-badge-warn' if m_pct > 25 else 'mr-badge-good'}">Raw {m_pct}% · Net {eff_pct}%</span>
                    </div>
                    <div style="width:100%; height:8px; background:#E5E7EB; border-radius:4px; overflow:hidden; margin:6px 0;">
                        <div style="width:{min(100, eff_pct)}%; height:100%; background:{ctx['hdr'] if eff_pct > 45 else '#047857'};"></div>
                    </div>
                    <div style="font-size:10.6px; color:var(--text-muted); line-height:1.42;">{esc(mg.get('bot_response', ''))}</div>
                </div>
                <div class="mr-card-accent">
                    <strong style="color:var(--hdr-col); font-size:12.2px;">Parashari Bhanga &amp; Martian Channeling</strong>
                    <div style="font-size:10.6px; color:var(--text-main); margin-top:4px; line-height:1.42;">{esc(km.get('manglik_cancellation', ''))}</div>
                </div>
            </div>
            <div class="mr-grid-2col" style="gap:8px 14px;">
                <div class="mr-card"><strong style="color:var(--hdr-col); font-size:11.6px;">1. Sign Dignity ({esc(mars_stat)})</strong><div style="font-size:10.3px; color:var(--text-muted); margin-top:2px;">Mars in {esc(mars_sign)} converts restless aggression into structured determination when dignified.</div></div>
                <div class="mr-card"><strong style="color:#047857; font-size:11.6px;">2. Age 28+ Maturation Factor</strong><div style="font-size:10.3px; color:var(--text-muted); margin-top:2px;">Martian reactivity naturally cools into protective loyalty and career courage beyond age 28.</div></div>
                <div class="mr-card"><strong style="color:var(--acc-col); font-size:11.6px;">3. Mutual Chart Compatibility</strong><div style="font-size:10.3px; color:var(--text-muted); margin-top:2px;">Matching partner Saturn/Mars placement effortlessly neutralizes isolated Martian imbalance.</div></div>
                <div class="mr-card"><strong style="color:var(--text-main); font-size:11.6px;">4. Constructive Leadership Channel</strong><div style="font-size:10.3px; color:var(--text-muted); margin-top:2px;">Physical exercise, disciplined debate boundaries, and bold enterprise focus keep Mars radiant.</div></div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Mars occupies House {mars_house} in {mars_sign} ({mars_stat} status).",
                "Evaluate Manglik points alongside D9 Navamsha and partner matching instead of isolated panic.",
                "Benefic Jupiter or Venus influence markedly softens sharp Martian speech in marriage.",
                "Channeled Mars powers decisive career leadership, engineering vigor, and household protection.",
            ], "Manglik Cancellation Takeaways")}
            {render_footer(ctx, page_num, total_pages, "Manglik Dosha & Cancellation Matrix")}
        </div>
    </div>
    """


def _page_kaalsarp_pitra_deep(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    ks, pt, ss = b["kaalsarp"], b["pitra"], b["sadesati"]
    ed = b.get("editorial") or {}
    km = ed.get("karmic_matrix") or {}
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Kaalsarp, Pitra & Sade Sati Deep Dive")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Nodal, Ancestral &amp; Saturn Audits</div>
            <h1 class="mr-page-h1">Kaal Sarp, Pitra Dosha &amp; Shani Sade Sati Synthesis</h1>
            <div class="mr-page-sub">Evolutionary reframe of nodal axes, lineage duties, and Saturn transit pacing</div>
            <div class="mr-card" style="margin-bottom:8px;">
                <div style="display:flex; justify-content:space-between;"><strong style="color:var(--hdr-col); font-size:12.4px;">Kaal Sarp Axis Assessment</strong><span class="mr-badge {'mr-badge-warn' if ks.get('is_dosha_present') else 'mr-badge-good'}">{esc(ks.get('dosha_type', 'Clear / Absent') if ks.get('is_dosha_present') else 'No Full Kaal Sarp')}</span></div>
                <div style="font-size:10.6px; color:var(--text-main); margin-top:4px; line-height:1.42;">{esc(ks.get('bot_response', ''))} {esc(km.get('kaalsarp_evolution', ''))}</div>
            </div>
            <div class="mr-card" style="margin-bottom:8px;">
                <div style="display:flex; justify-content:space-between;"><strong style="color:#047857; font-size:12.4px;">Pitra Dosha &amp; Lineage Grace</strong><span class="mr-badge {'mr-badge-warn' if pt.get('is_dosha_present') else 'mr-badge-good'}">{'Present — Remedial Recommended' if pt.get('is_dosha_present') else 'Peaceful / Balanced'}</span></div>
                <div style="font-size:10.6px; color:var(--text-main); margin-top:4px; line-height:1.42;">{esc(pt.get('bot_response', ''))} {esc(km.get('pitra_blessing', ''))}</div>
            </div>
            <div class="mr-card">
                <div style="display:flex; justify-content:space-between;"><strong style="color:var(--acc-col); font-size:12.4px;">Shani Sade Sati Transit Audit</strong><span class="mr-badge {'mr-badge-warn' if ss.get('is_in_sade_sati') else 'mr-badge-good'}">{esc(ss.get('sade_sati_phase', 'Inactive'))}</span></div>
                <div style="font-size:10.6px; color:var(--text-main); margin-top:4px; line-height:1.42;">{esc(ss.get('bot_response', ''))} Saturn transit rewards honest governance, elder respect, and structured work pacing.</div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Nodal screening: {ks.get('bot_response', 'Not present')}",
                f"Lineage audit: {pt.get('bot_response', 'Clear')}",
                f"Sade Sati tracker: {ss.get('bot_response', 'Inactive')}",
                "Ethical conduct and patience transform karmic friction into resilience.",
            ], "Karmic Alignment Takeaways")}
            {render_footer(ctx, page_num, total_pages, "Kaalsarp, Pitra & Sade Sati")}
        </div>
    </div>
    """


def _page_domain_single(ctx: Dict[str, Any], b: Dict[str, Any], kind: str, page_num: int, total_pages: int) -> str:
    ed = b.get("editorial") or {}
    dom = ed.get("life_domains") or {}
    asc_idx = (int(b["planets"]["0"].get("rasi_no", 1) or 1) - 1) % 12
    sav = b["ashtak"].get("ashtakvarga_total", [28] * 12)
    h10, h2, h11, h7, h6 = [SIGNS_EN[(asc_idx + off) % 12] for off in (9, 1, 10, 6, 5)]

    if kind == "career":
        tag, h1, sub = "Life Domains · Career Altitude", "Career Trajectory, Leadership & Executive Standing", f"10th House in {h10} (Lord {SIGN_LORDS.get(h10)}) · D10 Dashamsha Verification"
        main_txt = dom.get("career_destiny", "")
        cards = [
            ("10th House Strength", f"{sav[(asc_idx + 9) % 12]} SAV bindus support career execution and authority in {h10}."),
            ("Execution Style", f"Governed by {SIGN_LORDS.get(h10)}, roles combining systems mastery and visibility fit best."),
            ("Power Synergy", f"Active {b['curr_dasha'].get('mahadasha', {}).get('name', '-')} Mahadasha sets macro pace for elevation."),
            ("Action Priority", "Document repeatable wins quarterly and build durable institutional alliances."),
        ]
    elif kind == "wealth":
        tag, h1, sub = "Life Domains · Wealth Architecture", "Wealth Compounding, Treasury & Asset Flow", f"2nd House ({h2}) & 11th House ({h11}) · D2 Hora Wealth Symmetry"
        main_txt = dom.get("wealth_architecture", "")
        cards = [
            ("2nd House Reserves", f"{sav[(asc_idx + 1) % 12]} SAV bindus in {h2} protect retained capital and speech credibility."),
            ("11th House Income", f"{sav[(asc_idx + 10) % 12]} SAV bindus in {h11} support scalable network gains under {SIGN_LORDS.get(h11)}."),
            ("Asset Discipline", "Favor diversified equity, cash buffers, and tangible real assets over hasty speculation."),
            ("Leakage Guard", "Audit discretionary outflow during low-bindu transits before signing large loans."),
        ]
    else:
        tag, h1, sub = "Life Domains · Marriage & Vitality", "Marriage, Partnerships & Constitutional Vitality", f"7th House ({h7}) & 6th House ({h6}) · D9 Navamsha Partnership Lens"
        main_txt = f"{dom.get('marital_harmony', '')} {dom.get('vitality_biorhythms', '')}"
        cards = [
            ("7th House Marriage", f"{h7} governed by {SIGN_LORDS.get(h7)} holds {sav[(asc_idx + 6) % 12]} SAV bindus for partnership endurance."),
            ("Domestic Warmth", "Open communication and shared rituals maintain emotional trust across busy schedules."),
            ("Vitality Core (6th)", f"{h6} under {SIGN_LORDS.get(h6)} highlights restorative sleep, movement, and gut balance."),
            ("Daily Longevity", "Unplug screens before bedtime and pair seasonal clean eating with calm breathwork."),
        ]

    grid_html = "".join(
        f"<div class='mr-card'><strong style='color:var(--hdr-col); font-size:12px;'>{esc(t)}</strong>"
        f"<div style='font-size:10.5px; color:var(--text-muted); margin-top:3px; line-height:1.4;'>{esc(d)}</div></div>"
        for t, d in cards
    )
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · {h1}")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">{esc(tag)}</div>
            <h1 class="mr-page-h1">{esc(h1)}</h1>
            <div class="mr-page-sub">{esc(sub)}</div>
            <div class="mr-card-accent" style="margin-bottom:12px;">
                <strong style="color:var(--hdr-col); font-size:12.4px;">Strategic Synthesis for {esc(b['name'])}</strong>
                <div style="font-size:11.2px; color:var(--text-main); margin-top:4px; line-height:1.48;">{esc(main_txt)}</div>
            </div>
            <div class="mr-grid-2col" style="gap:10px 14px;">{grid_html}</div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                cards[0][1], cards[1][1], cards[2][1], cards[3][1],
            ], f"{kind.title()} Key Takeaways")}
            {render_footer(ctx, page_num, total_pages, h1)}
        </div>
    </div>
    """


def _page_mantras_milestone_tracker(ctx: Dict[str, Any], b: Dict[str, Any], page_num: int, total_pages: int) -> str:
    ed = b.get("editorial") or {}
    mt = ed.get("milestone_tracker") or {}
    q_cards = "".join(
        f"<div class='mr-card' style='padding:8px 11px;'>"
        f"<div style='font-size:9.8px; font-weight:800; color:var(--hdr-col); text-transform:uppercase;'>{esc(qd.get('period', qk.upper()))}</div>"
        f"<div style='font-weight:700; font-size:11.8px; margin:2px 0;'>{esc(qd.get('milestone', 'Milestone'))}</div>"
        f"<div style='font-size:10.3px; color:var(--text-muted); line-height:1.38;'>{esc(qd.get('guidance', ''))}</div></div>"
        for qk, qd in mt.items() if isinstance(qd, dict)
    )
    days = [
        ("Sunday", "Sun", "Offer morning Surya Arghya; uphold integrity and paternal gratitude."),
        ("Monday", "Moon", "Meditate gently or donate white rice/milk for emotional composure."),
        ("Tuesday", "Mars", "Channel physical energy into fitness; avoid sharp reactive speech."),
        ("Wednesday", "Mercury", "Audit budgets, read deeply, and assist young learners."),
        ("Thursday", "Jupiter", "Honor mentors and teachers; study timeless philosophical wisdom."),
        ("Friday", "Venus", "Foster household harmony, refined arts, and clean living spaces."),
        ("Saturday", "Saturn", "Serve elders/workers respectfully and review weekly commitments."),
    ]
    d_rows = "".join(
        f"<tr><td style='font-weight:700; color:var(--hdr-col);'>{d}</td><td style='text-align:center; font-weight:700;'>{p}</td><td>{g}</td></tr>"
        for d, p, g in days
    )
    return f"""
    <div class="mr-page">
        {render_header(ctx, f"{b['name']} · Weekly Daan & 12-Month Tracker")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Dinacharya &amp; 12-Month Milestone Tracker</div>
            <h1 class="mr-page-h1">Weekly Planetary Schedule &amp; 12-Month Execution Tracker</h1>
            <div class="mr-page-sub">Daily weekday planetary alignment paired with quarterly milestone reviews</div>
            <table class="mr-kundali-table" style="font-size:10px; margin-bottom:10px;">
                <thead><tr><th style="text-align:left; width:16%;">Weekday</th><th style="width:14%;">Planet</th><th style="text-align:left;">Mindful Practice &amp; Daan</th></tr></thead>
                <tbody>{d_rows}</tbody>
            </table>
            <div class="mr-grid-2col" style="gap:8px 14px;">{q_cards}</div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Weekday planetary discipline compounds resilience quietly over 90–180 days.",
                "Quarterly reviews align natal chart timing with real-world project deliverables.",
                "Simple selfless Seva balances heavy Saturn or Rahu pressures more effectively than fear-driven rituals.",
                "Revisit milestones on your Solar Return anniversary each year.",
            ], "Execution Discipline Takeaways")}
            {render_footer(ctx, page_num, total_pages, "Weekly Daan & Milestone Tracker")}
        </div>
    </div>
    """


def build_large_horoscope_html(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    name: str = "Native", gender: str = "Unspecified", place: str = "Location",
    style: str = "north", lang: str = "en", branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    b = collect_kundli_bundle(dob, tob, lat, lon, tz, name, gender, place, style, lang, full_vargas=True)
    total = 24
    chapters = [
        ("01. Sovereign Cover & Metadata", 1),
        ("02. Table of Contents & Reading Guide", 2),
        ("03. Birth Snapshot & Core D1 Kundali", 3),
        ("04. Vedic Panchang & Ephemeris", 4),
        ("05. Harmonic 4-Lens (D9, Moon, Sun, Chalit)", 5),
        ("06. Material & Lineage Vargas (D2/D3/D4/D7)", 6),
        ("07. Career & Mind Vargas (D10/D12/D16/D24)", 7),
        ("08. Esoteric Harmonics (D20/D27/D30/D60)", 8),
        ("09. 12 Bhavas Audit: Houses 1–6", 9),
        ("10. 12 Bhavas Audit: Houses 7–12", 10),
        ("11. Sixfold Shadbala Planetary Strength", 11),
        ("12. Ashtakvarga Energy Grid", 12),
        ("13. 120-Year Vimshottari Lifeline", 13),
        ("14. Active Mahadasha & Sandhi Deep Dive", 14),
        ("15. Atmakaraka, Chara Karakas & Arudha", 15),
        ("16. Classical Raja & Dhana Yogas Audit", 16),
        ("17. Manglik Cancellation & 4 Pillars", 17),
        ("18. Kaalsarp, Pitra & Sade Sati Audit", 18),
        ("19. Life Domains: Career Altitude", 19),
        ("20. Life Domains: Wealth Architecture", 20),
        ("21. Life Domains: Marriage & Vitality", 21),
        ("22. Upaya Vigyan: Gemstones & Rudraksha", 22),
        ("23. Weekly Schedule & Milestone Tracker", 23),
        ("24. Astrology Glossary & Benediction", 24),
    ]
    pages = [
        _page_cover(ctx, b, "MASTER VEDIC KUNDALI & LIFETIME DESTINY DOSSIER", total),
        _page_toc(ctx, b, chapters, 2, total),
        _page_snapshot_d1(ctx, b, 3, total),
        _page_panchang_ephemeris(ctx, b, 4, total),
        _page_harmonics_4lens(ctx, b, 5, total),
        _page_varga_quad(
            ctx, b, "Material & Lineage Vargas (Part 1)",
            "Divisional Charts: Wealth (D2), Courage (D3), Assets (D4) & Progeny (D7)",
            "Measuring financial continuity, personal drive, fixed property, and creative legacy",
            [
                ("D2", "D2 Hora (Treasury Flow)", "Assesses liquidity cycles and earning consistency."),
                ("D3", "D3 Drekkana (Enterprise)", "Evaluates courage, initiative, and sibling bonds."),
                ("D4", "D4 Chaturthamsha (Assets)", "Governs home stability, land, and fixed estate."),
                ("D7", "D7 Saptamsha (Lineage)", "Measures creative output, heirs, and lasting legacy."),
            ],
            6, total,
        ),
        _page_varga_quad(
            ctx, b, "Vocational & Higher Mind Vargas (Part 2)",
            "Divisional Charts: Career (D10), Parents (D12), Comforts (D16) & Learning (D24)",
            "Inspecting institutional authority, lineage blessings, comforts, and intellectual mastery",
            [
                ("D10", "D10 Dashamsha (Career)", "Measures profession stature and institutional rise."),
                ("D12", "D12 Dwadashamsha (Lineage)", "Evaluates parental blessings and inherited values."),
                ("D16", "D16 Shodashamsha (Comforts)", "Governs conveyances, conveniences, and inner joy."),
                ("D24", "D24 Chaturvimshamsha (Knowledge)", "Reveals academic depth and analytical mastery."),
            ],
            7, total,
        ),
        _page_varga_quad(
            ctx, b, "Esoteric & Subtle Harmonics (Part 3)",
            "Divisional Charts: Devotion (D20), Strength (D27), Resilience (D30) & Root Karma (D60)",
            "Deepest micro-harmonics inspecting spiritual stamina, adversity protection, and subtle karma",
            [
                ("D20", "D20 Vimshamsha (Spirituality)", "Illuminates meditation affinity and faith endurance."),
                ("D27", "D27 Bhamsa (Stamina)", "Assesses constitutional immunity and nerve strength."),
                ("D30", "D30 Trimshamsha (Protection)", "Evaluates resilience through demanding life tests."),
                ("D60", "D60 Shashtiamsha (Root Karma)", "Micro-level harmonic confirming ultimate planetary grace."),
            ],
            8, total,
        ),
        _page_bhavas_half(ctx, b, 1, 6, 9, total),
        _page_bhavas_half(ctx, b, 7, 12, 10, total),
        _page_shadbala(ctx, b, 11, total),
        _page_ashtakvarga(ctx, b, 12, total),
        _page_vimshottari(ctx, b, 13, total),
        _page_active_dasha_sandhi(ctx, b, 14, total),
        _page_atmakaraka_arudha(ctx, b, 15, total),
        _page_jaimini_yogas(ctx, b, 16, total),
        _page_manglik_deep(ctx, b, 17, total),
        _page_kaalsarp_pitra_deep(ctx, b, 18, total),
        _page_domain_single(ctx, b, "career", 19, total),
        _page_domain_single(ctx, b, "wealth", 20, total),
        _page_domain_single(ctx, b, "marriage", 21, total),
        _page_upayas_remedies(ctx, b, 22, total),
        _page_mantras_milestone_tracker(ctx, b, 23, total),
        _page_concluding(ctx, b, 24, total),
    ]
    return _wrap_doc(ctx, f"Large Horoscope — {name}", pages)
