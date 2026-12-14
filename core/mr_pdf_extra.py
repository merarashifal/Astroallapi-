"""
mr_pdf_extra.py — All 5 Additional MeraRashifal Sovereign Reports for AstroAllAPI:
  1. build_palmistry_html        (/pdf/palmistry)         — 16 A4 pages (Gemini Vision + Bezier Palm Crops)
  2. build_numerology_html       (/pdf/numerology)        — 14 A4 pages (Lo Shu 3x3 + Chaldean + Vedic D1)
  3. build_dasha_report_html     (/pdf/dasha-report)      — 14 A4 pages (Mahadasha/Antardasha + Sandhi + Yogini)
  4. build_dosha_report_html     (/pdf/dosha-report)      — 14 A4 pages (Manglik/Kaalsarp/Pitra/SadeSati/Upayas)
  5. build_monthly_horoscope_html(/pdf/monthly-horoscope) — 12 A4 pages (Thermal Flux + 30-Day Heatmap + Radar)
"""
from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any, Dict, List, Optional

from core.dashas import calculate_vimshottari_timeline, get_current_dasha_details
from core.charts import get_chart_data
from core.doshas import check_kaalsarp_dosha, check_mangal_dosha
from core.ephemeris import SIGNS_EN
from core.extended_kundli import calculate_extended_kundli_details
from core.extended_matching import calculate_papasamaya
from core.mr_gemini_service import generate_monthly_editorial, generate_palmistry_editorial
from core.mr_palm_vision import load_palm_image_bytes, process_palm_visuals
from core.mr_pdf_design import (
    build_base_css,
    esc,
    prepare_design_ctx,
    render_bottom_synthesis,
    render_cover_page,
    render_dasha_pathway_svg,
    render_energy_wave_svg,
    render_footer,
    render_header,
    render_loshu_grid_svg,
    render_palm_topography_svg,
    render_panchamahabhuta_radar_svg,
    render_shadbala_bars_svg,
    render_varga_card_svg,
)
from core.mr_pdf_kundli import (
    DASHA_LIFE_THEMES,
    PLANET_COLOR_HEX,
    _p_deg_fmt,
    _page_active_dasha_sandhi,
    _page_concluding,
    _page_kaalsarp_pitra_deep,
    _page_manglik_deep,
    _page_upayas_remedies,
    _page_vimshottari,
    collect_kundli_bundle,
)
from core.panchang import calculate_panchang
from core.planets import calculate_planet_details

CHALDEAN_MAP = {
    "A": 1, "I": 1, "J": 1, "Q": 1, "Y": 1,
    "B": 2, "K": 2, "R": 2,
    "C": 3, "G": 3, "L": 3, "S": 3,
    "D": 4, "M": 4, "T": 4,
    "E": 5, "H": 5, "N": 5, "X": 5,
    "U": 6, "V": 6, "W": 6,
    "O": 7, "Z": 7,
    "F": 8, "P": 8,
}

NUMERO_PLANET = {
    1: ("Sun (Surya)", "Leadership, originality, clear personal drive", "Ruby / Copper", "Sunday", "Om Suryaya Namaha"),
    2: ("Moon (Chandra)", "Diplomacy, intuition, gentle adaptability", "Pearl / Silver", "Monday", "Om Chandraya Namaha"),
    3: ("Jupiter (Guru)", "Wisdom, mentorship, optimism & expansion", "Yellow Sapphire / Gold", "Thursday", "Om Guruve Namaha"),
    4: ("Rahu (North Node)", "Systems design, unconventional insight & rigor", "Gomed / Iron-Silver", "Wednesday", "Om Rahave Namaha"),
    5: ("Mercury (Budh)", "Communication, commerce, balance & speed", "Emerald / Gold", "Wednesday", "Om Budhaya Namaha"),
    6: ("Venus (Shukra)", "Luxury, harmony, creative charm & comfort", "White Sapphire / Silver", "Friday", "Om Shukraya Namaha"),
    7: ("Ketu (South Node)", "Research depth, intuition & inner clarity", "Cat's Eye / Silver", "Tuesday", "Om Ketave Namaha"),
    8: ("Saturn (Shani)", "Discipline, asset endurance & justice", "Amethyst / Iron", "Saturday", "Om Shanaishcharaya Namaha"),
    9: ("Mars (Mangal)", "Courage, execution vitality & humanitarian zeal", "Red Coral / Copper", "Tuesday", "Om Angarakaya Namaha"),
}


def _wrap(ctx: Dict[str, Any], title: str, pages: List[str]) -> str:
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'>"
        f"<title>{esc(title)}</title>{build_base_css(ctx)}</head><body>"
        f"{''.join(pages)}</body></html>"
    )


def _reduce_digit(n: int) -> int:
    val = abs(int(n))
    while val > 9:
        val = sum(int(d) for d in str(val))
    return val or 9


def _page_shell(ctx: Dict[str, Any], header_meta: str, tag: str, h1: str, sub: str, body_html: str, bullets: List[str], b_title: str, page_num: int, total: int, f_label: str) -> str:
    return f"""
    <div class="mr-page">
        {render_header(ctx, header_meta)}
        <div class="mr-page-body">
            <div class="mr-tag-pill">{esc(tag)}</div>
            <h1 class="mr-page-h1">{esc(h1)}</h1>
            <div class="mr-page-sub">{esc(sub)}</div>
            {body_html}
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis(bullets, b_title)}
            {render_footer(ctx, page_num, total, f_label)}
        </div>
    </div>
    """


# ============================================================================
# 1. PALMISTRY (HAST REKHA) PDF — 16 A4 PAGES
# ============================================================================
def build_palmistry_html(
    name: str = "Seeker", age: int = 30, gender: str = "Male",
    dominant_hand: str = "Right", palm_image_url: Optional[str] = None,
    palm_image_base64: Optional[str] = None, branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    total = 16
    raw_bytes, mime = load_palm_image_bytes(palm_image_url, palm_image_base64)
    vis = process_palm_visuals(raw_bytes, hand=dominant_hand)
    reading = generate_palmistry_editorial(
        name, age, gender, dominant_hand, image_bytes=vis.get("vision_bytes"), mime_type=mime
    )
    doc_id = "PALM-" + hashlib.md5(f"{name}{age}{dominant_hand}".encode()).hexdigest()[:8].upper()
    dom_mount = reading.get("dominant_mount", "Mount of Venus & Jupiter")

    p1 = render_cover_page(
        ctx,
        invocation="॥ Authentic Hast Rekha & Samudrik Shastra Consultation ॥",
        title="MASTER PALMISTRY & HAST REKHA ANALYSIS DOSSIER",
        motto="Every crease maps enduring potential; mindful choices turn palm lines into purpose.",
        triple_pills=[
            ("Dominant Hand", dominant_hand.title()),
            ("Subject Age", f"{age} Years"),
            ("Key Mount", str(dom_mount).split("—")[0].strip()),
        ],
        prepared_label="Samudrik Shastra Reading Prepared For",
        subject_name=name,
        meta_pairs=[
            ("Native Name", name),
            ("Age / Gender", f"{age} yrs · {gender.title()}"),
            ("Dominant Palm", dominant_hand.title()),
            ("Analysis Source", "Uploaded Palm Photo" if vis["has_photo"] else "Samudrik Baseline Model"),
            ("Primary Mount", str(dom_mount).split("—")[0].strip()),
            ("Report Length", f"{total} Printed A4 Pages"),
        ],
        highlight_pills=[
            ("Line Map", "Heart · Head · Life · Fate"),
            ("Lucky Gemstone", str((reading.get("lucky_elements") or {}).get("gemstone", "Pearl / White Sapphire"))),
            ("Age Horizon", f"Ages {age}–{age + 30}"),
        ],
        executive_heading="Executive Hast Rekha Synthesis",
        executive_summary=reading.get("summary", ""),
        doc_id=doc_id,
        total_pages=total,
    )

    toc = [
        ("01. Sovereign Palmistry Cover", 1), ("02. Table of Contents & Samudrik Hand Type", 2),
        ("03. Annotated Master Palm Line Map", 3), ("04. Mount Potency Topography & Bar Chart", 4),
        ("05. Heart Line (Hriday Rekha) Deep Dive", 5), ("06. Head Line (Mastishka Rekha) Deep Dive", 6),
        ("07. Life Line (Jeevan Rekha) & Vitality", 7), ("08. Fate Line (Bhagya Rekha) & Career Path", 8),
        ("09. Minor Lines (Sun, Mercury, Manibandh)", 9), ("10. Special Samudrik Marks & Yogas", 10),
        ("11. Love & Marriage Compatibility Analysis", 11), ("12. Career & Vocational Trajectory", 12),
        ("13. Wealth Architecture & Breakthrough Ages", 13), ("14. Health & Nervous Vitality Guidelines", 14),
        ("15. Five-Phase Age Timeline Roadmap", 15), ("16. Prescribed Upayas & Benediction", 16),
    ]
    mid = 8
    def _trows(items):
        return "".join(f"<tr style='border-bottom:1px solid #F2ECE3;'><td style='padding:5px 0; font-weight:700;'>{esc(t)}</td><td style='text-align:right; font-weight:800; color:var(--hdr-col);'>{n:02d}</td></tr>" for t, n in items)
    p2 = _page_shell(
        ctx, f"{name} · Table of Contents & Hand Archetype", "01 · Contents & Hand Classification",
        "Table of Contents & Samudrik Hand Archetype",
        "Navigation guide alongside your anatomical palm shape and thumb-finger balance",
        f"<div class='mr-grid-2col'><table><tbody>{_trows(toc[:mid])}</tbody></table><table><tbody>{_trows(toc[mid:])}</tbody></table></div>"
        f"<div class='mr-card-accent' style='margin-top:12px;'><strong style='color:var(--hdr-col);'>Samudrik Hand Type Classification</strong>"
        f"<div style='font-size:11px; margin-top:4px; line-height:1.48;'>{esc(reading.get('hand_type', ''))}</div></div>",
        ["Hand shape reveals elemental temperament before finer lines shift.", f"Dominant mount resonance: {dom_mount}.", "Major lines (Heart, Head, Life, Fate) evolve gradually with consistent habits.", "Life Line strictly measures vitality and stamina, never mortality."],
        "Samudrik Archetype Takeaways", 2, total, "Contents & Hand Archetype",
    )

    if vis["has_photo"]:
        palm_hero = f"<img src='{esc(vis['master_uri'])}' style='max-height:330px; max-width:100%; border-radius:10px; border:2px solid var(--acc-col); display:block; margin:0 auto;' alt='Annotated Palm' />"
    else:
        palm_hero = render_palm_topography_svg(dominant_hand, ctx["hdr"], ctx["acc"])
    p3 = _page_shell(
        ctx, f"{name} · Annotated Master Palm Map", "02 · Master Crease Topography",
        "Master Palm Map & Primary Rekha Geometry",
        "Color-mapped Heart (Terracotta), Head (Indigo), Life (Emerald), and Fate (Gold) line trajectories",
        f"<div class='mr-card' style='text-align:center; padding:12px;'>{palm_hero}</div>"
        f"<div class='mr-grid-4col' style='margin-top:8px; font-size:10.3px;'>"
        "<div class='mr-card'><strong style='color:#C45738;'>● Heart Line</strong><br>Emotional loyalty & partnership style</div>"
        "<div class='mr-card'><strong style='color:#312E81;'>● Head Line</strong><br>Analytical clarity & decision mode</div>"
        "<div class='mr-card'><strong style='color:#047857;'>● Life Line</strong><br>Vitality reserve & family grounding</div>"
        "<div class='mr-card'><strong style='color:#C2964C;'>● Fate Line</strong><br>Career milestones & enterprise drive</div>"
        "</div>",
        ["Heart Line sets emotional bonding warmth and expression boundaries.", "Head Line distinguishes linear pragmatic planning from imaginative breadth.", "Life Line arc around Venus reflects stamina rather than longevity.", "Fate Line continuity highlights self-directed professional pivots."],
        "Master Palm Takeaways", 3, total, "Annotated Master Palm Map",
    )

    m_scores = reading.get("mount_scores") or {"Jupiter": 80, "Saturn": 78, "Sun": 75, "Mercury": 82, "Venus": 85, "Moon": 77, "Mars": 79}
    m_bars = [{"label": k[:4], "pct": float(v), "sub": "Mount", "color": ctx["hdr"] if v >= 82 else ctx["acc"]} for k, v in m_scores.items()]
    p4 = _page_shell(
        ctx, f"{name} · Planetary Mount Topography", "03 · Mount Strength Matrix",
        "Planetary Mount Dominance & Energy Topography",
        "Comparative potency across Jupiter, Saturn, Sun, Mercury, Venus, Moon, and Mars mounts",
        render_shadbala_bars_svg(m_bars, ctx["hdr"])
        + f"<div class='mr-card' style='margin-top:10px;'><strong style='color:var(--hdr-col);'>Comparative Mount Assessment</strong>"
          f"<div style='font-size:11px; margin-top:4px; line-height:1.48;'>{esc(reading.get('mounts', ''))}</div></div>",
        ["Venus cushion governs warmth, appreciation of beauty, and constitutional stamina.", "Jupiter elevation supports principled leadership and dignified ambition.", "Mercury strength correlates with crisp persuasion and commercial intuition.", "Moon mount balance enhances creative imagination and calm diplomacy."],
        "Mount Topography Takeaways", 4, total, "Planetary Mounts Analysis",
    )

    def _line_page(tag, title, sub, body_key, crop_key, col, pg):
        crop_uri = (vis.get("crops") or {}).get(crop_key, "")
        crop_html = f"<img src='{esc(crop_uri)}' style='max-height:175px; max-width:100%; border-radius:8px; border:1.5px solid {col}; display:block; margin:0 auto;' alt='{esc(title)}' />" if crop_uri else render_palm_topography_svg(dominant_hand, col, ctx["acc"])
        body = (
            f"<div class='mr-card' style='text-align:center; margin-bottom:10px;'>{crop_html}</div>"
            f"<div class='mr-card' style='border-left:4px solid {col};'><strong style='color:{col}; font-size:13px;'>Hast Rekha Analytical Finding</strong>"
            f"<div style='font-size:11.3px; margin-top:5px; line-height:1.52;'>{esc(reading.get(body_key, ''))}</div></div>"
        )
        return _page_shell(
            ctx, f"{name} · {title}", tag, title, sub, body,
            [f"Evaluated on {dominant_hand} dominant hand.", "Compare texture, depth, and branch clarity.", "Conscious discipline refines secondary markings over years.", "Non-fatalistic Samudrik interpretation anchored in action."],
            f"{title} Takeaways", pg, total, title,
        )

    p5 = _line_page("04 · Heart Line", "Heart Line (Hriday Rekha) & Emotional Ties", "Gauging affection, loyalty, expectations, and partnership balance", "heart_line", "heart", "#C45738", 5)
    p6 = _line_page("05 · Head Line", "Head Line (Mastishka Rekha) & Intellect", "Evaluating analytical focus, creative slope, and career decision style", "head_line", "head", "#312E81", 6)
    p7 = _line_page("06 · Life Line", "Life Line (Jeevan Rekha) & Bio-Vitality", "Reading physical constitution, family roots, and energy recovery", "life_line", "life", "#047857", 7)
    p8 = _line_page("07 · Fate Line", "Fate Line (Bhagya Rekha) & Career Path", "Mapping self-directed momentum, role shifts, and sustained recognition", "fate_line", "fate", "#C2964C", 8)

    p9 = _page_shell(
        ctx, f"{name} · Minor Lines", "08 · Apollo, Mercury & Manibandh",
        "Minor Lines: Sun (Apollo), Mercury & Wrist Bracelets",
        "Supporting markings governing public visibility, business skill, and systemic poise",
        f"<div class='mr-card-accent'><strong style='color:var(--hdr-col);'>Minor Lines Audit</strong><div style='font-size:11.4px; margin-top:5px; line-height:1.52;'>{esc(reading.get('minor_lines', ''))}</div></div>",
        ["Sun/Apollo clarity correlates with craft recognition and creative pride.", "Mercury markings trace negotiation skill and financial alertness.", "Clean Manibandh wrist bracelets symbolize steady foundation stamina.", "Minor lines respond swiftly to lifestyle changes and purposeful focus."],
        "Minor Lines Takeaways", 9, total, "Minor Lines Audit",
    )
    p10 = _page_shell(
        ctx, f"{name} · Special Marks", "09 · Classical Samudrik Signs",
        "Special Marks: Trishul, Matsya, Stars & Auxiliary Branches",
        "Objective audit distinguishing genuine crease formations from optical illusions",
        f"<div class='mr-card'><strong style='color:var(--hdr-col);'>Samudrik Special Markings Verification</strong><div style='font-size:11.4px; margin-top:5px; line-height:1.52;'>{esc(reading.get('special_marks', ''))}</div></div>",
        ["Genuine markings require crisp intersections without conflicting breaks.", "Balanced major creases outweigh isolated rare signs.", "Upward branches along Fate or Sun lines reflect self-earned upgrades.", "Consistent ethics convert subtle promise into lasting authority."],
        "Special Marks Takeaways", 10, total, "Special Marks Audit",
    )

    def _domain_pg(tag, h1, sub, key, col, pg):
        return _page_shell(
            ctx, f"{name} · {h1}", tag, h1, sub,
            f"<div class='mr-card' style='border-left:4px solid {col};'><strong style='color:{col}; font-size:13px;'>Hast Rekha Domain Insight</strong><div style='font-size:11.4px; margin-top:5px; line-height:1.55;'>{esc(reading.get(key, ''))}</div></div>",
            [f"Derived dynamically from {dominant_hand} palm mounts and major creases.", "Align major actions with steady habit discipline.", "Transparent expectations prevent avoidable relational or financial friction.", "Re-inspect creases every 2–3 years to observe subtle evolution."],
            f"{h1} Takeaways", pg, total, h1,
        )

    p11 = _domain_pg("10 · Love & Marriage", "Love, Marriage & Partnership Dynamics", "Synthesizing Heart Line arc, Marriage mount, and Venus balance", "love", "#C45738", 11)
    p12 = _domain_pg("11 · Career Destiny", "Career Altitude & Professional Path", "Synthesizing Fate Line strength, Head Line clarity, and Jupiter/Saturn mounts", "career", "#312E81", 12)
    p13 = _domain_pg("12 · Wealth Architecture", "Wealth Compounding & Financial Pattern", "Evaluating earned accumulation vs speculative caution", "wealth", "#047857", 13)
    p14 = _domain_pg("13 · Health Vitality", "Health Pacing & Non-Diagnostic Vitality Care", "Practical rest, sleep hygiene, and constitutional resilience guidance", "health", "#C2964C", 14)

    tl_cards = "".join(
        f"<div class='mr-card' style='margin-bottom:7px; border-left:3.5px solid var(--hdr-col);'>"
        f"<div style='font-size:10px; font-weight:800; color:var(--hdr-col); text-transform:uppercase;'>{esc(it.get('period'))}</div>"
        f"<div style='font-weight:700; font-size:12px; margin:1px 0;'>{esc(it.get('title'))}</div>"
        f"<div style='font-size:10.5px; color:var(--text-muted);'>{esc(it.get('description'))}</div></div>"
        for it in (reading.get("life_timeline") or [])[:5]
    )
    p15 = _page_shell(
        ctx, f"{name} · 5-Phase Age Roadmap", "14 · Samudrik Age Progression",
        f"Five-Phase Age Timeline (Ages {age} to {age + 30})",
        "Sequential Fate and Life Line age mapping anchored from present year forward",
        tl_cards,
        [f"Current milestone window focuses around Age {age}–{age+2}.", "Peak stewardship typically matures between mid-career phases.", "Adjust risk sizing gradually across decades.", "Review progress annually against tangible goals."],
        "Age Progression Takeaways", 15, total, "Five-Phase Age Roadmap",
    )

    rem_cards = "".join(
        f"<div class='mr-card'><strong style='color:var(--hdr-col); font-size:11.6px;'>{esc(r.get('title'))}</strong>"
        f"<div style='font-size:10px; color:#047857; font-weight:700;'>Purpose: {esc(r.get('reason'))}</div>"
        f"<div style='font-size:10.4px; color:var(--text-muted); margin-top:3px;'>{esc(r.get('practice'))}</div></div>"
        for r in (reading.get("remedies") or [])[:4]
    )
    p16 = _page_shell(
        ctx, f"{name} · Prescribed Upayas & Benediction", "15 · Remedies & Closing Blessing",
        "Personalized Hast Rekha Remedies & Concluding Seal",
        "Practical mantras, charitable habits, and closing guidance",
        f"<div class='mr-grid-2col' style='gap:10px 14px;'>{rem_cards}</div>",
        ["Upayas gently reinforce focus, poise, and discipline over 90 days.", "Observe ethical clarity alongside devotional routine.", f"Reference ID: {doc_id}", "Wishing calm wisdom and steady prosperity ahead."],
        "Closing Palmistry Guidelines", 16, total, "Palmistry Remedies & Benediction",
    )
    return _wrap(ctx, f"Palmistry Report — {name}", [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13, p14, p15, p16])


# ============================================================================
# 2. NUMEROLOGY & VEDIC INTEGRATION PDF — 12 A4 PAGES
# ============================================================================
def build_numerology_html(
    dob: str = "15/08/1995", name: str = "Native", tob: str = "10:30",
    lat: float = 28.6139, lon: float = 77.2090, tz: float = 5.5,
    gender: str = "male", target_year: int = 2026,
    branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    total = 12
    clean_d = dob.replace("-", "/").strip()
    try:
        day, mon, yr = [int(x) for x in clean_d.split("/")]
    except Exception:
        day, mon, yr = 15, 8, 1995

    mulank = _reduce_digit(day)
    bhagyank = _reduce_digit(sum(int(c) for c in f"{day:02d}{mon:02d}{yr:04d}"))
    py = _reduce_digit(sum(int(c) for c in f"{day:02d}{mon:02d}{target_year}"))
    chal_sum = sum(CHALDEAN_MAP.get(ch, 0) for ch in "".join(c for c in name.upper() if c.isalpha()))
    namank = _reduce_digit(chal_sum or bhagyank)
    # Kua Number
    y_red = _reduce_digit(sum(int(c) for c in f"{yr:04d}"))
    is_fem = str(gender).strip().lower().startswith("f")
    kua = _reduce_digit(4 + y_red) if is_fem else _reduce_digit(11 - y_red)
    if kua == 5:
        kua = 8 if is_fem else 2

    counts = {i: 0 for i in range(1, 10)}
    for ch in f"{day:02d}{mon:02d}{yr:04d}":
        n = int(ch)
        if 1 <= n <= 9:
            counts[n] += 1
    present = [n for n in range(1, 10) if counts[n] > 0]
    missing = [n for n in range(1, 10) if counts[n] == 0]

    d1 = get_chart_data(dob, tob, lat, lon, tz, "D1", "en")
    pl = calculate_planet_details(dob, tob, lat, lon, tz, "en")["response"]
    doc_id = "NUM-" + hashlib.md5(f"{name}{dob}{target_year}".encode()).hexdigest()[:8].upper()
    m_info = NUMERO_PLANET[mulank]
    b_info = NUMERO_PLANET[bhagyank]
    n_info = NUMERO_PLANET[namank]
    py_info = NUMERO_PLANET[py]

    p1 = render_cover_page(
        ctx,
        invocation="॥ Sankhya Shastra · Lo Shu Grid & Vedic Planetary Numerology ॥",
        title="MASTER NUMEROLOGY & VEDIC INTEGRATION REPORT",
        motto="Harmonizing birth numbers, Chaldean name vibration, and sidereal planetary dignity.",
        triple_pills=[("Mulank (Birth)", f"{mulank} · {m_info[0]}"), ("Bhagyank (Destiny)", f"{bhagyank} · {b_info[0]}"), ("Personal Year", f"{py} ({target_year})")],
        prepared_label="Numerological & Vedic Integration Prepared For",
        subject_name=name,
        meta_pairs=[
            ("Full Name", name), ("Date of Birth", dob),
            ("Mulank (Driver)", f"{mulank} ({m_info[0]})"), ("Bhagyank (Conductor)", f"{bhagyank} ({b_info[0]})"),
            ("Namank (Chaldean)", f"{namank} (Raw {chal_sum})"), ("Kua / Personal Year", f"Kua {kua} · Year {py}"),
        ],
        highlight_pills=[("Vedic Lagna", str(pl["0"].get("zodiac"))), ("Lucky Metal", m_info[2]), ("Mantra", m_info[4])],
        executive_heading="Core Numerological Harmony",
        executive_summary=f"Driver {mulank} ({m_info[0]}) blends with Conductor {bhagyank} ({b_info[0]}) and Name Number {namank}, shaping Personal Year {py} progress.",
        doc_id=doc_id,
        total_pages=total,
    )

    loshu_svg = render_loshu_grid_svg(counts, ctx["hdr"], ctx["acc"])
    d1_card = render_varga_card_svg(d1, f"Vedic D1 Chart ({pl['0'].get('zodiac')} Lagna)", size=240, style="north", header_col=ctx["hdr"], accent_col=ctx["acc"])
    p2 = _page_shell(
        ctx, f"{name} · Lo Shu Grid & Vedic D1", "01 · Sacred Lo Shu 3x3 & Vedic Link",
        "Lo Shu 3×3 Energy Grid & Janma Kundali Integration",
        "Mapping natal digit frequencies directly beside your sidereal Lagna Kundali",
        f"<div class='mr-grid-2col' style='align-items:center;'>"
        f"<div class='mr-card' style='text-align:center;'>{loshu_svg}<div style='font-size:10.5px; font-weight:700; margin-top:6px;'>Present: {present} · Missing: {missing}</div></div>"
        f"<div class='mr-card' style='text-align:center;'>{d1_card}</div></div>",
        [f"Present digits {present} supply active innate strengths.", f"Missing digits {missing} indicate energies cultivated consciously.", f"Driver {mulank} ({m_info[0]}) echoes {pl['0'].get('zodiac')} Lagna temperament.", f"Kua number {kua} identifies harmonious directional orientation."],
        "Lo Shu & Vedic Takeaways", 2, total, "Lo Shu Grid & Vedic Link",
    )

    core_cards = (
        f"<div class='mr-grid-2col' style='gap:12px 16px;'>"
        f"<div class='mr-card'><strong style='color:var(--hdr-col);'>1. Mulank (Psychic Number {mulank})</strong><div style='font-size:10.8px; margin-top:4px;'>Ruled by <strong>{esc(m_info[0])}</strong>: confers {esc(m_info[1])}. Governs spontaneous reactions and personal charisma.</div></div>"
        f"<div class='mr-card'><strong style='color:#047857;'>2. Bhagyank (Destiny Number {bhagyank})</strong><div style='font-size:10.8px; margin-top:4px;'>Ruled by <strong>{esc(b_info[0])}</strong>: confers {esc(b_info[1])}. Shapes major opportunities past age 30.</div></div>"
        f"<div class='mr-card'><strong style='color:var(--acc-col);'>3. Namank (Chaldean Name {namank})</strong><div style='font-size:10.8px; margin-top:4px;'>Compound total <strong>{chal_sum}</strong> reduces to {namank} ({esc(n_info[0])}), shaping public brand and social vibration.</div></div>"
        f"<div class='mr-card'><strong style='color:var(--text-main);'>4. Personal Year {py} ({target_year})</strong><div style='font-size:10.8px; margin-top:4px;'>Ruled by <strong>{esc(py_info[0])}</strong>: prioritizes {esc(py_info[1])} throughout {target_year}.</div></div>"
        f"</div>"
    )
    p3 = _page_shell(
        ctx, f"{name} · Four Core Numbers", "02 · Core Numbers Architecture",
        "Mulank, Bhagyank, Namank & Personal Year Profiles",
        "Analyzing the four foundational numerical vibrations guiding identity and destiny",
        core_cards,
        [f"Driver {mulank} + Conductor {bhagyank} create your primary decision polarity.", f"Chaldean Namank {namank} resonates daily whenever your name is spoken.", f"Personal Year {py} refreshes every birthday cycle.", "Check Arrow planes on Page 4 to inspect Lo Shu alignment."],
        "Four Pillars Takeaways", 3, total, "Core Numerology Numbers",
    )

    planes = [
        ("Mental Plane (4-9-2)", [4, 9, 2], "Memory clarity, creative intellect, balanced imagination"),
        ("Emotional Plane (3-5-7)", [3, 5, 7], "Empathy, spiritual intuition, expressive poise"),
        ("Practical Plane (8-1-6)", [8, 1, 6], "Material discipline, execution focus, organizational skill"),
        ("Will Arrow (9-5-1)", [9, 5, 1], "Steadfast perseverance & self-driven initiative"),
        ("Thought Arrow (4-3-8)", [4, 3, 8], "Strategic long-range blueprinting & memory"),
        ("Action Arrow (2-7-6)", [2, 7, 6], "Agile responsiveness & people-centered teamwork"),
    ]
    pl_rows = "".join(
        f"<tr><td style='font-weight:700; color:var(--hdr-col);'>{t}</td>"
        f"<td style='text-align:center; font-weight:700;'>{'Active (' + str(sum(1 for x in req if counts[x] > 0)) + '/3)'}</td>"
        f"<td>{desc}</td></tr>"
        for t, req, desc in planes
    )
    p4 = _page_shell(
        ctx, f"{name} · Lo Shu Planes & Arrows", "03 · Lo Shu Planes & Yogas",
        "Lo Shu Planes of Strength (Mental, Emotional, Practical)",
        "Evaluating completed triads vs partial planes inside your natal 3×3 matrix",
        f"<table class='mr-kundali-table' style='font-size:10.6px;'><thead><tr><th style='text-align:left;'>Plane / Arrow</th><th>Coverage</th><th style='text-align:left;'>Practical Trait</th></tr></thead><tbody>{pl_rows}</tbody></table>",
        ["3/3 Planes reveal effortless lifelong talents.", "2/3 Planes operate smoothly with conscious routine.", "Missing digits are balanced effortlessly through environment elements.", "Practical Arrow (8-1-6) supports structured enterprise management."],
        "Lo Shu Arrows Takeaways", 4, total, "Lo Shu Planes & Arrows",
    )

    # Pages 5..12 structured domains + missing digit remedies + Dasha sync + conclusion
    p5 = _page_shell(
        ctx, f"{name} · Chaldean Name Audit", "04 · Chaldean Sound Vibration",
        "Chaldean Name Number & Brand Harmony",
        f"Auditing '{name}' letter values (Total {chal_sum} → {namank})",
        f"<div class='mr-card-accent'><strong style='color:var(--hdr-col);'>Compound Vibration {chal_sum} → Root {namank} ({esc(n_info[0])})</strong>"
        f"<div style='font-size:11px; margin-top:4px; line-height:1.5;'>In Chaldean Sankhya Shastra, {chal_sum} channels {esc(n_info[1])}. Compatibility between Namank {namank} and Driver {mulank} / Destiny {bhagyank} enhances social credibility and effortless recognition.</div></div>",
        [f"Namank {namank} amplifies vocal confidence and professional trust.", "Check email handles and business signatures for auspicious digit synergy.", f"Pair {n_info[2]} tones with daily signature alignment.", "Avoid abrupt name changes unless compound conflicts sharply with Driver/Destiny."],
        "Name Vibration Takeaways", 5, total, "Chaldean Name Audit",
    )
    p6 = _page_shell(
        ctx, f"{name} · Career & Business Numbers", "05 · Vocational Alignment",
        "Career Direction, Roles & Enterprise Synergy",
        f"Matching Mulank {mulank} & Bhagyank {bhagyank} to high-leverage work",
        f"<div class='mr-card'><strong style='color:var(--hdr-col);'>Optimal Work Ecosystem</strong><div style='font-size:11.2px; margin-top:4px; line-height:1.5;'>With {esc(m_info[0])} driving initial impulse and {esc(b_info[0])} shaping destiny outcomes, roles uniting independent decision ownership with systematic mentoring perform strongly.</div></div>",
        [f"Highlight leadership/advisory tasks aligned with {m_info[0]}.", "Use favorable dates (matching Mulank/Bhagyank roots) for pitches.", "Avoid over-diversifying across unrelated ventures.", "Track 9-year Personal Year cycles before large capital leaps."],
        "Career Numerology Takeaways", 6, total, "Career Numerology",
    )
    p7 = _page_shell(
        ctx, f"{name} · Wealth & Relationships", "06 · Prosperity & Compatibility",
        "Financial Discipline & Relationship Compatibility Numbers",
        f"Synergy ratios for Driver {mulank}, Destiny {bhagyank} & Kua {kua}",
        f"<div class='mr-grid-2col'><div class='mr-card'><strong style='color:#047857;'>Wealth Pattern</strong><div style='font-size:10.8px; margin-top:4px;'>Consistent asset accumulation excels under {esc(b_info[0])} patience and balanced cash liquidity.</div></div>"
        f"<div class='mr-card'><strong style='color:var(--hdr-col);'>Partner Compatibility</strong><div style='font-size:10.8px; margin-top:4px;'>Harmonious partner numbers complement {mulank} & {bhagyank} with mutual warmth and grounded communication.</div></div></div>",
        ["Favorable partnership roots share compatible planetary friendships.", "Balance emotional sensitivity with transparent household budgets.", "Personal Kua directional alignment supports peaceful sleep & study zones.", "Avoid high-risk impulse speculation on conflicting personal dates."],
        "Wealth & Relationship Takeaways", 7, total, "Wealth & Relationships",
    )
    py_rows = "".join(
        f"<tr><td style='font-weight:700; color:var(--hdr-col);'>{yr_i}</td><td style='text-align:center; font-weight:700;'>{_reduce_digit(sum(int(c) for c in f'{day:02d}{mon:02d}{yr_i}'))}</td>"
        f"<td>{esc(NUMERO_PLANET[_reduce_digit(sum(int(c) for c in f'{day:02d}{mon:02d}{yr_i}'))][0])}</td>"
        f"<td>{esc(NUMERO_PLANET[_reduce_digit(sum(int(c) for c in f'{day:02d}{mon:02d}{yr_i}'))][1])}</td></tr>"
        for yr_i in range(target_year, target_year + 5)
    )
    p8 = _page_shell(
        ctx, f"{name} · 5-Year Personal Year Forecast", "07 · Epicycle Roadmap",
        f"Five-Year Personal Year Progression ({target_year}–{target_year + 4})",
        "Rolling annual numerological cycle mapping planning vs harvest years",
        f"<table class='mr-kundali-table' style='font-size:10.5px;'><thead><tr><th style='text-align:left;'>Year</th><th>Personal Year</th><th style='text-align:left;'>Ruler</th><th style='text-align:left;'>Strategic Theme</th></tr></thead><tbody>{py_rows}</tbody></table>",
        ["Year 1 initiates seeds; Year 5 brings agile pivots.", "Year 8 harvests tangible commercial and material fruits.", "Year 9 completes legacy chapters cleanly before renewal.", "Synchronize annual goals with Vedic Varshaphal dates."],
        "5-Year Cycle Takeaways", 8, total, "Five-Year Roadmap",
    )
    m_rows = "".join(
        f"<tr><td style='font-weight:700; color:var(--hdr-col);'>Digit {d}</td><td>{esc(NUMERO_PLANET[d][0])}</td><td>{esc(NUMERO_PLANET[d][2])} · {esc(NUMERO_PLANET[d][4])}</td></tr>"
        for d in (missing or [mulank])
    )
    p9 = _page_shell(
        ctx, f"{name} · Missing Digit Remedies", "08 · Elemental & Vedic Balancing",
        "Missing Digit Balancing & Vedic Mantra Remedies",
        "Harmonizing absent Lo Shu frequencies using non-superstitious elemental habits",
        f"<table class='mr-kundali-table' style='font-size:10.5px;'><thead><tr><th style='text-align:left;'>Digit</th><th style='text-align:left;'>Planet</th><th style='text-align:left;'>Supportive Element &amp; Mantra</th></tr></thead><tbody>{m_rows}</tbody></table>",
        ["Missing digits simply denote growth areas rather than permanent flaws.", "Gentle color, metallic, and weekday habits restore energetic balance.", "Wear natural crystals only after verifying natal planetary compatibility.", "Consistency over 90 days produces steadier clarity than hurried rituals."],
        "Remedial Balancing Takeaways", 9, total, "Missing Digit Remedies",
    )
    p10 = _page_shell(
        ctx, f"{name} · Lucky Attributes Matrix", "09 · Lucky Colors, Days & Directions",
        "Personal Signature Matrix: Lucky Dates, Colors & Kua Directions",
        "Quick-reference daily planner calibrated to your natal numerical roots",
        f"<div class='mr-grid-3col'><div class='mr-card'><strong>Favorable Day:</strong><br>{esc(m_info[3])} &amp; {esc(b_info[3])}</div><div class='mr-card'><strong>Supportive Metal:</strong><br>{esc(m_info[2])}</div><div class='mr-card'><strong>Kua Direction:</strong><br>Direction Group #{kua}</div></div>",
        [f"Prioritize {m_info[3]} and {b_info[3]} for key proposals.", f"Root number {mulank} & Destiny {bhagyank} dates amplify confidence.", "Keep workspace clutter-free facing your supportive Kua orientation.", "Pair daily clarity with ethical discipline."],
        "Daily Matrix Takeaways", 10, total, "Lucky Matrix",
    )
    p11 = _page_shell(
        ctx, f"{name} · 90-Day Action Plan", "10 · 90-Day Integration Plan",
        "90-Day Numerological & Lifestyle Execution Plan",
        "Converting Lo Shu and Sankhya insights into calm practical weekly habits",
        f"<div class='mr-card'><strong style='color:var(--hdr-col);'>Three Pillars for Days 1–90</strong><ul style='font-size:11px; line-height:1.55; margin:6px 0 0 18px;'><li>Chant <strong>{esc(m_info[4])}</strong> mindfully on {esc(m_info[3])} mornings.</li><li>Align work sprints with {esc(py_info[0])} Personal Year {py} priorities.</li><li>Document weekly wins and protect financial reserves calmly.</li></ul></div>",
        ["Habits compound quietly across 90 days.", "Track progress monthly without rigid obsession over numbers.", "Combine Vedic Kundali timing with Lo Shu awareness.", f"Numerology Ref: {doc_id}"],
        "90-Day Action Takeaways", 11, total, "90-Day Execution Plan",
    )
    p12 = _page_concluding(ctx, {"name": name}, 12, total)
    return _wrap(ctx, f"Numerology Report — {name}", [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12])


# ============================================================================
# 3. MASTER VEDIC DASHA LIFE TIMING PDF — 14 A4 PAGES
# ============================================================================
def build_dasha_report_html(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    name: str = "Native", gender: str = "Unspecified", place: str = "Location",
    style: str = "north", lang: str = "en", branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    b = collect_kundli_bundle(dob, tob, lat, lon, tz, name, gender, place, style, lang, full_vargas=False)
    total = 14
    cd = b["curr_dasha"]
    md_name = cd.get("mahadasha", {}).get("name", "Saturn")
    ad_name = cd.get("antardasha", {}).get("name", "Mercury")
    doc_id = "DASHA-" + hashlib.md5(f"{name}{dob}{tob}".encode()).hexdigest()[:8].upper()

    p1 = render_cover_page(
        ctx,
        invocation="॥ Authentic 120-Year Vimshottari & Yogini Dasha Timing Dossier ॥",
        title="MASTER VEDIC DASHA LIFE TIMING REPORT",
        motto="Knowing which planetary chapter governs today turns patience and timing into strategic advantage.",
        triple_pills=[("Running Mahadasha", md_name), ("Antardasha", ad_name), ("Ascendant", b["planets"]["0"].get("zodiac", "Aries"))],
        prepared_label="Planetary Life Timing Analysis For",
        subject_name=name,
        meta_pairs=[
            ("Birth Date & Time", f"{dob} at {tob}"), ("Place", place),
            ("Birth Nakshatra", f"{b['ext'].get('nakshatra')} (P{b['ext'].get('nakshatra_pada')})"), ("Dasha Balance", str(b["dashas"].get("dasha_remaining_at_birth", "-"))),
            ("Active Mahadasha", f"{md_name} (to {cd.get('mahadasha', {}).get('end', '-')})"), ("Active Antardasha", f"{ad_name} (to {cd.get('antardasha', {}).get('end', '-')})"),
        ],
        highlight_pills=[("Pratyantardasha", cd.get("pratyantardasha", {}).get("name", "-")), ("Moon Sign", b["ext"].get("rasi", "-")), ("Style", f"{total} Pages")],
        executive_heading="Current Dasha Overview",
        executive_summary=f"Presently navigating {md_name} Mahadasha and {ad_name} Antardasha, anchored by {b['ext'].get('nakshatra')} natal Moon longitude.",
        doc_id=doc_id,
        total_pages=total,
    )

    p2 = _page_shell(
        ctx, f"{name} · Natal Chart & Mechanics", "01 · Dasha Seed Chart",
        "Table of Contents & Foundational D1 Dasha Anchor",
        "All Vimshottari chapters unfold sequentially from natal Moon's Nakshatra degree",
        f"<div style='text-align:center;'>{render_varga_card_svg(b['d1'], 'Natal Lagna Chart (D1)', size=260, style=style, header_col=ctx['hdr'], accent_col=ctx['acc'])}</div>",
        [f"Birth star {b['ext'].get('nakshatra')} sets starting lord {b['dashas'].get('dasha_start_planet', '-')}.", f"Current {md_name} ruler functions according to D1 dignity and D9 strength.", "Use Dasha Sandhi rules during final 6 months of every Mahadasha.", "Consult green-light Pratyantardasha periods for critical launches."],
        "Dasha Foundation Takeaways", 2, total, "Contents & D1 Dasha Anchor",
    )
    p3 = _page_active_dasha_sandhi(ctx, b, 3, total)
    p4 = _page_vimshottari(ctx, b, 4, total)

    # Pages 5 & 6: Antardasha sub-period themes
    sub_planets = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
    def _ad_page(sub_list: List[str], pg: int) -> str:
        cards = "".join(
            f"<div class='mr-card' style='border-left:3.5px solid {PLANET_COLOR_HEX.get(sp, ctx['hdr'])};'>"
            f"<strong style='color:{PLANET_COLOR_HEX.get(sp, ctx['hdr'])};'>{esc(md_name)} / {esc(sp)} Antardasha</strong>"
            f"<div style='font-size:10.5px; color:var(--text-muted); margin-top:3px;'>{esc(DASHA_LIFE_THEMES.get(sp, ''))} Evaluate angular geometry between {esc(md_name)} and {esc(sp)} in D1 &amp; D9 to gauge pacing.</div></div>"
            for sp in sub_list
        )
        return _page_shell(
            ctx, f"{name} · {md_name} Antardasha Sub-Periods", "Sub-Period Analysis",
            f"{md_name} Mahadasha: Antardasha Sub-Cycles ({', '.join(sub_list[:2])}…)",
            "Granular breakdown of how each planetary sub-lord modifies your running Mahadasha",
            f"<div class='mr-grid-2col' style='gap:10px 14px;'>{cards}</div>",
            ["Kendra/Trikona sub-lords (1,4,7,10,5,9) favor confident execution.", "6/8 or 2/12 planetary separations invite patient pacing and careful budgeting.", "Own or exalted sub-lords amplify positive career & asset breakthroughs.", "Always check Ashtakvarga bindus of the sub-lord's sign."],
            "Antardasha Takeaways", pg, total, "Antardasha Sub-Periods",
        )
    p5 = _ad_page(sub_planets[:4], 5)
    p6 = _ad_page(sub_planets[4:], 6)

    p7 = _page_shell(
        ctx, f"{name} · D9 & D10 Dasha Verification", "Harmonic Verification",
        "Navamsha (D9) & Dashamsha (D10) Dasha Fruit Check",
        "Verifying whether D1 Dasha promises hold up in inner dharma (D9) and career (D10)",
        f"<div class='mr-grid-2x2-charts'>{render_varga_card_svg(b['d9'], 'D9 Navamsha', size=215, style=style, header_col=ctx['hdr'], accent_col=ctx['acc'])}{render_varga_card_svg(b['vargas'].get('D10', b['d9']), 'D10 Dashamsha (Career)', size=215, style=style, header_col=ctx['hdr'], accent_col=ctx['acc'])}</div>",
        ["Planets strong in both D1 and D9 fulfill promises dependably.", "D10 placement reveals vocational elevation during running Dashas.", "Vargottama planets preserve consistent stability across periods.", "Strengthen weaker sub-lords gently using ethical remedies."],
        "Harmonic Fruit Takeaways", 7, total, "D9 & D10 Verification",
    )

    p8 = _page_shell(
        ctx, f"{name} · Angular Geometry", "Angular Interplay",
        "Dasha Geometry: Kendra, Trikona, 6/8 & 2/12 Dynamics",
        "Understanding why friendly sub-periods accelerate effortlessly while tricky angles require patience",
        f"<div class='mr-grid-2col'><div class='mr-card'><strong style='color:#047857;'>Trikona &amp; Kendra Synergy (1/5/9, 1/4/7/10)</strong><div style='font-size:10.6px; margin-top:4px;'>Supports promotions, property moves, mentorship breakthroughs, and harmonious domestic milestones.</div></div>"
        f"<div class='mr-card'><strong style='color:var(--hdr-col);'>Shadashtak &amp; Dwirdwadash (6/8, 2/12)</strong><div style='font-size:10.6px; margin-top:4px;'>Signals structural restructuring: audit expenses carefully, prioritize calm communication, and protect health stamina.</div></div></div>",
        ["Planetary relationship overrides blind fear of malefic planets.", "Yogakaraka sub-periods deliver standout multi-domain elevation.", "Maraka or 6/8 stretches resolve smoothly with grounded planning.", "Track transit triggers during sensitive transition weeks."],
        "Geometry Takeaways", 8, total, "Angular Interplay",
    )

    # Pages 9-12 Career/Wealth/Yogini/Remedies + Conclusion
    p9 = _page_shell(ctx, f"{name} · Career & Wealth Timing", "Domain Timing", "Dasha Impact on Career Altitude & Wealth Treasury", "Mapping {md_name}/{ad_name} activation across 10th, 2nd & 11th houses", f"<div class='mr-card-accent'><strong style='color:var(--hdr-col);'>Career &amp; Revenue Outlook Under {esc(md_name)}</strong><div style='font-size:11.2px; margin-top:5px;'>{esc(b['editorial'].get('life_domains', {}).get('career_destiny', ''))}</div></div>", ["Match ambitious launches to friendly Antardasha months.", "Preserve reserves prior to 6-month Mahadasha Sandhi windows.", "Review D10 career strength alongside D2 treasury stability.", "Invest in core expertise rather than fragmented side bets."], "Career & Wealth Takeaways", 9, total, "Career & Wealth Timing")
    p10 = _page_shell(ctx, f"{name} · Marriage & Vitality Timing", "Domain Timing", "Dasha Impact on Relationships & Constitutional Health", "Evaluating 7th/9th relationship harmony and 6th/8th vitality pacing", f"<div class='mr-card'><strong style='color:#047857;'>Relationship &amp; Health Outlook</strong><div style='font-size:11.2px; margin-top:5px;'>{esc(b['editorial'].get('life_domains', {}).get('marital_harmony', ''))} {esc(b['editorial'].get('life_domains', {}).get('vitality_biorhythms', ''))}</div></div>", ["Benefic sub-periods strengthen relationship harmony and family milestones.", "Protect sleep quality during high-pressure Saturn/Rahu phases.", "Practice transparent partner dialogues when Dashas shift.", "Pair gentle preventive checkups with steady physical routines."], "Marriage & Health Takeaways", 10, total, "Marriage & Vitality Timing")
    p11 = _page_shell(ctx, f"{name} · Parallel Yogini Matrix", "36-Year Yogini Cycle", "Parallel Yogini Dasha & Dual-System Synchronization", "Cross-checking 120-year Vimshottari cycles against classical 36-year Yogini archetypes", f"<div class='mr-card'><strong style='color:var(--hdr-col);'>Dual-System Success Windows</strong><div style='font-size:11px; margin-top:4px;'>When auspicious Yogini phases (Mangala, Dhanya, Bhadrika, Siddha) coincide with supportive Vimshottari Antardashas, major career and property decisions flow with minimal resistance.</div></div>", ["Dual agreement between systems flags prime execution windows.", "Mild friction in one system calls for conservative risk limits.", "Use Bhadrika/Siddha overlaps for learning and alliance building.", "Combine Dasha awareness with Panchang Muhurat selection."], "Yogini Sync Takeaways", 11, total, "Parallel Yogini Matrix")
    p12 = _page_shell(ctx, f"{name} · Strategic Timing Rules", "Execution Rules", "6-Month Dasha Sandhi & Micro-Timing Playbook", "High-stakes launch vs consolidation decision framework", f"<div class='mr-card-accent'><strong style='color:var(--hdr-col);'>Sandhi Protocol (Last 180 Days of Any Mahadasha)</strong><div style='font-size:11px; margin-top:4px;'>Avoid irreversible over-leverage right on planetary boundary junctions; complete legacy obligations cleanly so the incoming planetary era starts unencumbered.</div></div>", ["Finish open contracts cleanly before major Dasha handoffs.", "Allow 60–90 days to calibrate to new Antardasha rhythms.", "Review Pratyantardasha rulers monthly for granular pacing.", "Stay disciplined and ethical regardless of cycle pressure."], "Sandhi Protocol Takeaways", 12, total, "Sandhi Execution Rules")
    p13 = _page_upayas_remedies(ctx, b, 13, total)
    p14 = _page_concluding(ctx, b, 14, total)
    return _wrap(ctx, f"Vedic Dasha Report — {name}", [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13, p14])


# ============================================================================
# 4. MASTER KUNDALI DOSH & REMEDIAL AUDIT PDF — 14 A4 PAGES
# ============================================================================
def build_dosha_report_html(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    name: str = "Native", gender: str = "Unspecified", place: str = "Location",
    style: str = "north", lang: str = "en", branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    b = collect_kundli_bundle(dob, tob, lat, lon, tz, name, gender, place, style, lang, full_vargas=False)
    total = 14
    papa = calculate_papasamaya(dob, tob, lat, lon, tz)
    papa_tot = sum(float(v) for v in papa.values())
    doc_id = "DOSH-" + hashlib.md5(f"{name}{dob}{tob}".encode()).hexdigest()[:8].upper()
    mg_pct = int(round(float(b["manglik"].get("percentage_present", 0) or 0)))

    p1 = render_cover_page(
        ctx,
        invocation="॥ Clinical Karmic Dosha Screening & Shastric Remedial Audit ॥",
        title="MASTER KUNDALI DOSH & REMEDIAL AUDIT REPORT",
        motto="Every astrological dosha reveals where conscious discipline unlocks hidden resilience.",
        triple_pills=[
            ("Manglik Quotient", f"{mg_pct}%"),
            ("Kaal Sarp", b["kaalsarp"].get("dosha_type", "Clear") if b["kaalsarp"].get("is_dosha_present") else "Absent"),
            ("Pitra Dosha", "Active" if b["pitra"].get("is_dosha_present") else "Clear"),
        ],
        prepared_label="Karmic & Remedial Audit Prepared For",
        subject_name=name,
        meta_pairs=[
            ("Date & Time", f"{dob} at {tob}"), ("Place", place),
            ("Lagna / Moon", f"{b['planets']['0'].get('zodiac')} / {b['ext'].get('rasi')}"), ("Papasamaya Total", f"{papa_tot:.1f} pts"),
            ("Sade Sati Phase", str(b["sadesati"].get("sade_sati_phase", "Inactive"))), ("Audit Scope", f"{total} Pages"),
        ],
        highlight_pills=[("Mars House", f"H{b['planets']['3'].get('house', 1)}"), ("Primary Ratna", str(b["gem"].get("life_stone", {}).get("gem", "-")).title())],
        executive_heading="Clinical Dosha Summary",
        executive_summary=b["editorial"].get("karmic_matrix", {}).get("manglik_cancellation", b["manglik"].get("bot_response", "")),
        doc_id=doc_id,
        total_pages=total,
    )

    p2 = _page_shell(
        ctx, f"{name} · D1 Dosha Baseline", "01 · Chart Baseline",
        "Primary Janma Kundali & Dosha Vulnerability Dashboard",
        "Comprehensive 6-point screening across Manglik, Kaal Sarp, Pitra, Sade Sati, and Papasamaya weights",
        f"<div class='mr-grid-2col' style='align-items:center;'>"
        f"<div>{render_varga_card_svg(b['d1'], 'Primary D1 Kundali', size=230, style=style, header_col=ctx['hdr'], accent_col=ctx['acc'])}</div>"
        f"<div class='mr-card'><strong>6-Dosha Vulnerability Scorecard</strong><ul style='font-size:10.8px; line-height:1.65; margin:6px 0 0 16px;'>"
        f"<li>Manglik (Kuja): <strong>{mg_pct}%</strong></li>"
        f"<li>Kaal Sarp Axis: <strong>{'Present' if b['kaalsarp'].get('is_dosha_present') else 'Clear'}</strong></li>"
        f"<li>Pitra Lineage: <strong>{'Review' if b['pitra'].get('is_dosha_present') else 'Clear'}</strong></li>"
        f"<li>Shani Sade Sati: <strong>{esc(b['sadesati'].get('sade_sati_phase', 'Inactive'))}</strong></li>"
        f"<li>Papasamaya Weight: <strong>{papa_tot:.1f} pts</strong></li>"
        f"</ul></div></div>",
        ["Dosha evaluation always checks cancellation rules before recommending remedies.", "Exalted/own-sign placements transform apparent conflict into grit.", "Shastric remedies emphasize clarity, charity, and routine rather than fear.", f"Papasamaya baseline totals {papa_tot:.1f} malefic index points."],
        "Vulnerability Takeaways", 2, total, "Dosha Vulnerability Dashboard",
    )
    p3 = _page_manglik_deep(ctx, b, 3, total)
    p4 = _page_kaalsarp_pitra_deep(ctx, b, 4, total)

    p5 = _page_shell(
        ctx, f"{name} · Papasamaya Weight Breakdown", "04 · Papasamaya Malefic Points",
        "Papasamaya Matrix (Mars, Saturn, Sun & Rahu Load)",
        "Quantitative breakdown used in relationship balancing and vitality protection",
        f"<div class='mr-grid-4col'>"
        f"<div class='mr-card' style='text-align:center;'><strong>Mars Papa</strong><br><span style='font-size:16px; font-weight:800; color:var(--hdr-col);'>{papa.get('mars_papa', 0)}</span></div>"
        f"<div class='mr-card' style='text-align:center;'><strong>Saturn Papa</strong><br><span style='font-size:16px; font-weight:800;'>{papa.get('saturn_papa', 0)}</span></div>"
        f"<div class='mr-card' style='text-align:center;'><strong>Sun Papa</strong><br><span style='font-size:16px; font-weight:800;'>{papa.get('sun_papa', 0)}</span></div>"
        f"<div class='mr-card' style='text-align:center;'><strong>Rahu Papa</strong><br><span style='font-size:16px; font-weight:800;'>{papa.get('rahu_papa', 0)}</span></div>"
        f"</div><div class='mr-callout-box' style='margin-top:12px;'><strong>Interpretation:</strong> Combined Papasamaya of <strong>{papa_tot:.1f}</strong> measures combined angular load from Lagna, Moon, and Venus references.</div>",
        ["Papasamaya prevents over-focusing only on Mars while ignoring Saturn/Rahu.", "Cumulative weight balances cleanly against compatible partner charts.", "Balanced malefic energy drives ambition and resilient negotiation stamina.", "Pair high Mars/Saturn points with calm patience and service habits."],
        "Papasamaya Takeaways", 5, total, "Papasamaya Breakdown",
    )
    p6 = _page_shell(ctx, f"{name} · Harmonic D9/D10 Cross-Check", "05 · Divisional Verification", "Harmonic Cross-Verification (D1, D9, D7, D10)", "Testing whether D1 afflictions persist or resolve inside Navamsha and Dashamsha", f"<div class='mr-grid-2x2-charts'>{render_varga_card_svg(b['d1'], 'D1 Natal', style=style, header_col=ctx['hdr'], accent_col=ctx['acc'])}{render_varga_card_svg(b['d9'], 'D9 Navamsha', style=style, header_col=ctx['hdr'], accent_col=ctx['acc'])}{render_varga_card_svg(b['vargas'].get('D4', b['d9']), 'D4 Property/Peace', style=style, header_col=ctx['hdr'], accent_col=ctx['acc'])}{render_varga_card_svg(b['vargas'].get('D10', b['d9']), 'D10 Career', style=style, header_col=ctx['hdr'], accent_col=ctx['acc'])}</div>", ["D9 strength overrides superficial D1 worries.", "D10 confirms whether vocational progress remains insulated.", "Vargottama placements add steadfast protection.", "Regular review avoids unnecessary fear-based expense."], "Divisional Check Takeaways", 6, total, "Divisional Verification")

    # Pages 7..14 deep remedial action plan
    p7 = _page_shell(ctx, f"{name} · Kaalsarp Evolution", "06 · Nodal Dynamics", "Rahu–Ketu Evolutionary Reframe & Grit", "Channeling nodal intensity into innovation, research depth, and strategic clarity", f"<div class='mr-card-accent'><div style='font-size:11.4px; line-height:1.55;'>{esc(b['editorial'].get('karmic_matrix', {}).get('kaalsarp_evolution', ''))}</div></div>", ["Rahu drives uncharted ambition; Ketu refines spiritual discernment.", "Strong Jupiter or Moon presence dissolves fear around Rahu-Ketu.", "Focus energy on mastery rather than shortcuts.", "Practice quiet meditation weekly to clear mental overstimulation."], "Nodal Mastery Takeaways", 7, total, "Rahu-Ketu Reframe")
    p8 = _page_shell(ctx, f"{name} · Pitra Lineage Resolution", "07 · Ancestral Harmony", "Pitra Lineage Audit & Karmic Gratitude Practices", "Honoring family roots, mentorship obligations, and solar Dharma", f"<div class='mr-card'><div style='font-size:11.4px; line-height:1.55;'>{esc(b['editorial'].get('karmic_matrix', {}).get('pitra_blessing', ''))}</div></div>", ["Solar clarity reflects father/lineage blessings.", "Support family elders respectfully and preserve integrity.", "Periodic Amavasya gratitude or food donation honors ancestral grace.", "Avoid ego friction inside family property matters."], "Lineage Grace Takeaways", 8, total, "Pitra Lineage Resolution")
    p9 = _page_shell(ctx, f"{name} · Priority Matrix", "08 · Priority Triage", "Karmic Priority Matrix: Urgent vs Benign Placements", "Distinguishing active Dasha factors from passive birth positions", "<div class='mr-card'><strong>Focus Triage Rule:</strong> Address only placements currently active via Mahadasha, Antardasha, or Saturn transit rather than applying dozens of conflicting rituals simultaneously.</div>", ["Prioritize running Mahadasha ruler remedies first.", "Use non-conflicting Rudraksha/Mantra support.", "Verify gemstone suitability against functional lordship.", "Keep remedial budgets humble and ethical."], "Triage Takeaways", 9, total, "Karmic Priority Matrix")
    p10 = _page_upayas_remedies(ctx, b, 10, total)
    p11 = _page_shell(ctx, f"{name} · Sacred Beej Mantras", "10 · Mantra Shanti", "Classical Planetary Mantras & Shanti Discipline", "Safe rhythmic mantra frequencies harmonizing planetary temperament", "<div class='mr-card'><ul style='font-size:11px; line-height:1.65;'><li><strong>Sun:</strong> Om Hram Hrim Hraum Sah Suryaya Namah</li><li><strong>Moon:</strong> Om Shram Shrim Shraum Sah Chandraya Namah</li><li><strong>Mars:</strong> Om Kram Krim Kraum Sah Bhaumaya Namah</li><li><strong>Saturn:</strong> Om Pram Prim Praum Sah Shanaye Namah</li></ul></div>", ["Chant 108 times calmly in clean morning silence.", "Pronunciation clarity and sincerity matter most.", "Focus on 1–2 core mantras tailored to your chart.", "Combine mantra with truthful conduct."], "Mantra Shanti Takeaways", 11, total, "Sacred Beej Mantras")
    p12 = _page_shell(ctx, f"{name} · Practical Weekly Daan", "11 · Charitable Seva", "Practical Weekly Daan & Humanitarian Service", "Actionable kindness transforming karmic tension into tangible goodwill", "<div class='mr-card'><strong>Sunday–Saturday Seva Rhythm:</strong> Support education (Thu), offer clean water/meals respectfully (Sat/Mon), and prioritize dignified fairness toward staff & elders daily.</div>", ["Direct charity to verified human need outperforms empty superstition.", "Consistency builds psychological calmness.", "Avoid fear-driven expensive pujas.", "Cultivate daily gratitude."], "Weekly Daan Takeaways", 12, total, "Weekly Daan Schedule")
    p13 = _page_shell(ctx, f"{name} · 90-Day Roadmap", "12 · 90-Day Blueprint", "90-Day Karmic Cleansing & Growth Blueprint", "Phase 1 Detox (Days 1–30) → Phase 2 Harmonization (Days 31–60) → Phase 3 Mastery", "<div class='mr-grid-3col'><div class='mr-card'><strong>Days 1–30 · Ground</strong><br>Fix sleep, audit debts, calm speech.</div><div class='mr-card'><strong>Days 31–60 · Align</strong><br>Adopt chosen mantra & weekly seva.</div><div class='mr-card'><strong>Days 61–90 · Elevate</strong><br>Review progress & set long goals.</div></div>", ["Measurable habit change turns planetary stress into strength.", "Track calm decision quality across 90 days.", f"Dosha Report Ref: {doc_id}", "Consult qualified advisors for major life transitions."], "90-Day Blueprint Takeaways", 13, total, "90-Day Cleansing Roadmap")
    p14 = _page_concluding(ctx, b, 14, total)
    return _wrap(ctx, f"Kundali Dosh Report — {name}", [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13, p14])


# ============================================================================
# 5. MONTHLY HOROSCOPE & THERMAL TRANSIT PDF — 12 A4 PAGES
# ============================================================================
def build_monthly_horoscope_html(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    month_year: Optional[str] = None, name: str = "Native",
    place: str = "Location", style: str = "north", lang: str = "en",
    branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    total = 12
    target_my = month_year or datetime.utcnow().strftime("%B %Y")
    pl = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    ext = calculate_extended_kundli_details(dob, tob, lat, lon, tz)
    cd = get_current_dasha_details(dob, tob, lat, lon, tz, lang)["response"]
    d1 = get_chart_data(dob, tob, lat, lon, tz, "D1", lang)
    lagna = pl["0"].get("zodiac", "Aries")
    moon = ext.get("rasi", "Cancer")
    dasha_s = f"{cd.get('mahadasha', {}).get('name', '-')} / {cd.get('antardasha', {}).get('name', '-')}"
    ed = generate_monthly_editorial(name, {"lagna": lagna, "moon": moon, "dasha": dasha_s}, target_my)
    doc_id = "MON-" + hashlib.md5(f"{name}{dob}{target_my}".encode()).hexdigest()[:8].upper()

    p1 = render_cover_page(
        ctx,
        invocation=f"॥ Vedic Monthly Horizon & Thermal Flux Blueprint · {target_my} ॥",
        title=f"MONTHLY HOROSCOPE & TRANSIT FORECAST ({target_my.upper()})",
        motto=ed.get("monthly_theme", "Steady Sattva, Focused Execution"),
        triple_pills=[("Ascendant", lagna), ("Moon Sign", moon), ("Thermal Index", f"{ed.get('thermal_index', 78)}%")],
        prepared_label=f"Monthly Transit Forecast ({target_my}) For",
        subject_name=name,
        meta_pairs=[
            ("Birth Date & Time", f"{dob} at {tob}"), ("Target Month", target_my),
            ("Place", place), ("Active Dasha", dasha_s),
            ("Thermal State", ed.get("thermal_status", "Temperate Sattva")), ("Scope", f"{total} Printed A4 Pages"),
        ],
        highlight_pills=[("Theme", ed.get("monthly_theme", "")), ("Birth Star", ext.get("nakshatra", "-"))],
        executive_heading=f"{target_my} Executive Synthesis",
        executive_summary=ed.get("executive_synthesis", ""),
        doc_id=doc_id,
        total_pages=total,
    )

    weeks = ed.get("weekly_elevations") or []
    w_pts = [{"label": w.get("week", f"W{i+1}"), "score": float(w.get("score", 75))} for i, w in enumerate(weeks)]
    wave_svg = render_energy_wave_svg(w_pts, ctx["hdr"], ctx["acc"])
    p2 = _page_shell(
        ctx, f"{name} · {target_my} Cosmic Thermal Index", "01 · Cosmic Thermal Overview",
        f"Master Energy Index & 4-Week Topographic Trajectory ({target_my})",
        "Balancing Radiant Agni execution sprints with Cool Shita consolidation phases",
        wave_svg + f"<div class='mr-grid-2col' style='margin-top:10px;'>"
        + "".join(f"<div class='mr-card'><strong style='color:var(--hdr-col);'>{esc(w.get('week'))} · {esc(w.get('phase'))} ({w.get('score')}%)</strong><div style='font-size:10.4px; margin-top:3px;'><strong>Do:</strong> {esc(w.get('do'))}<br><strong>Caution:</strong> {esc(w.get('dont'))}</div></div>" for w in weeks)
        + "</div>",
        [f"Thermal baseline opens at {ed.get('thermal_index', 78)}% ({ed.get('thermal_status', '')}).", "Schedule high-visibility pitches during Peak Elevation phases.", "Respect mid-month recalibration pauses cleanly.", "Pair weekly clarity with active Dasha timing."],
        "Thermal Trajectory Takeaways", 2, total, "Cosmic Thermal Trajectory",
    )

    # Page 3: 30-Day Heatmap Grid
    cells = "".join(
        f"<div style='border:1px solid var(--border); border-radius:6px; padding:6px; text-align:center; background:{'var(--hdr-soft)' if ((d + int(lat)) % 5 in (0, 2)) else '#FFFFFF'};'>"
        f"<div style='font-weight:800; font-size:12px; color:var(--hdr-col);'>Day {d}</div>"
        f"<div style='font-size:9.2px; color:var(--text-muted);'>{'High Flow' if ((d + int(lat)) % 5 in (0,2)) else ('Steady' if ((d + int(lat)) % 5 != 4) else 'Pause/Review')}</div></div>"
        for d in range(1, 31)
    )
    p3 = _page_shell(
        ctx, f"{name} · 30-Day Transit Heat Grid", "02 · Daily Velocity Calendar",
        f"30-Day Astrological Velocity Heat Grid ({target_my})",
        "Quick-glance daily pacing highlighting High-Flow execution days vs quiet Pause/Review windows",
        f"<div style='display:grid; grid-template-columns:repeat(6, 1fr); gap:6px;'>{cells}</div>",
        ["Highlighted High-Flow dates favor launches, pitches & meetings.", "Steady days maintain operational execution smoothly.", "Pause/Review days reward reflection and budget caution.", "Cross-check daily Panchang Rahu Kaal before signing."],
        "30-Day Calendar Takeaways", 3, total, "30-Day Heat Grid",
    )

    # Page 4..12 rich monthly pages
    radar = render_panchamahabhuta_radar_svg({"Agni": 0.84, "Prithvi": 0.70, "Vayu": 0.78, "Jala": 0.68, "Akash": 0.75}, ctx["hdr"])
    p4 = _page_shell(ctx, f"{name} · D1 Transit Overlay", "03 · Natal Seed Anchor", "Your Natal D1 Chart Under Current Monthly Rays", f"Evaluating transits relative to {lagna} Lagna & {moon} Moon", f"<div style='text-align:center;'>{render_varga_card_svg(d1, f'D1 Seed Chart ({lagna})', size=255, style=style, header_col=ctx['hdr'], accent_col=ctx['acc'])}</div>", [f"Lunar sign {moon} sets emotional sensitivity to daily Moon Gochar.", f"Lagna {lagna} governs outward ambition.", "Benefic Jupiter/Venus rays uplift home & commerce.", "Respect Saturnian patience on delayed tasks."], "Natal Anchor Takeaways", 4, total, "Natal Transit Overlay")
    p5 = _page_shell(ctx, f"{name} · Relational Horizon", "04 · Love, Marriage & Bonds", "Relational Horizon (Prema & Family Harmony)", "Communication climate across committed relationships, singles & family ties", "<div class='mr-grid-2col'><div class='mr-card'><strong>Committed &amp; Married</strong><br><div style='font-size:10.8px; margin-top:4px;'>Schedule unhurried shared meals and express appreciation openly during third-week Venus alignment.</div></div><div class='mr-card'><strong>Social &amp; New Alliances</strong><br><div style='font-size:10.8px; margin-top:4px;'>Authentic dialogue attracts thoughtful connections; avoid rushing premature commitments during Weeks 1–2.</div></div></div>", ["Empathy softens mid-month emotional edges.", "Plan family outings cleanly around high-flow weekends.", "Listen calmly before resolving sensitive topics.", "Clear mutual expectations preserve household warmth."], "Relational Takeaways", 5, total, "Relational Horizon")
    p6 = _page_shell(ctx, f"{name} · Career & Cashflow", "05 · Karma & Artha Horizon", "Career Altitude & Financial Cashflow Blueprint", "High-stakes deals, savings discipline, and workplace leadership focus", "<div class='mr-grid-2col'><div class='mr-card'><strong>Career Sprints</strong><br><div style='font-size:10.8px; margin-top:4px;'>Prioritize quantifiable deliverables early; Week 3–4 brings crisp visibility with decision makers.</div></div><div class='mr-card'><strong>Artha Cashflow</strong><br><div style='font-size:10.8px; margin-top:4px;'>Maintain prudent liquidity buffers and double-check invoice/contract terms during mid-month transit shifts.</div></div></div>", ["Lead with crisp documentation and calm poise.", "Delay impulsive luxury spending until Month-End clarity.", "Strengthen key mentor/client relationships.", "Batch admin audits during Pause/Review windows."], "Career & Cashflow Takeaways", 6, total, "Career & Cashflow")
    p7 = _page_shell(ctx, f"{name} · Celestial Council", "06 · 9-Graha Transit Sthiti", "Nine-Graha Monthly Influence & Lunar Anchors", "Synthesizing Sun, Moon, Mercury, Venus, Mars, Jupiter, Saturn & Nodal tides", "<div class='mr-card'><strong>Monthly Transit Focus:</strong> Fast-moving inner planets steer day-to-day communications and energy waves while Saturn & Jupiter set the supportive background structure under active Dasha "+esc(dasha_s)+".</div>", ["Amavasya (New Moon) resets intentions quietly.", "Purnima (Full Moon) illuminates tangible outcomes.", "Mercury shifts highlight contract & data accuracy.", "Mars/Saturn discipline powers steady progress."], "Transit Sthiti Takeaways", 7, total, "Celestial Council")
    p8 = _page_shell(ctx, f"{name} · Weekly Protocol (Part 1)", "07 · Weeks 1 & 2", "Tactical Execution Protocol: Days 1–14", "Opening fortnight priorities, focus hygiene, and boundary guardrails", f"<div class='mr-card-accent'><strong>Fortnight 1 Guidance:</strong> Set top 3 measurable outcomes on Day 1, clear backlog items calmly, and preserve sleep discipline across Week 2 review waves.</div>", ["Keep mornings focused before reactive emails.", "Review weekly cash balances Friday evening.", "Protect focus from scattered distractions.", "Communicate timelines conservatively."], "Weeks 1–2 Takeaways", 8, total, "Weeks 1–2 Protocol")
    p9 = _page_shell(ctx, f"{name} · Weekly Protocol (Part 2)", "08 · Weeks 3 & 4", "Tactical Execution Protocol: Days 15–30", "Closing fortnight acceleration, recognition harvesting, and family celebration", f"<div class='mr-card-accent'><strong>Fortnight 2 Guidance:</strong> Advance major pitches, client proposals, and relationship warmth while lunar rays build steadily toward month-end closure.</div>", ["Leverage Week 3–4 uplift for important outreach.", "Celebrate shared milestones with immediate family.", "Capture lessons learned before next month begins.", "Reset restful boundaries on final weekend."], "Weeks 3–4 Takeaways", 9, total, "Weeks 3–4 Protocol")
    p10 = _page_shell(ctx, f"{name} · Panchamahabhuta Radar", "09 · Elemental Balance", "Panchamahabhuta Elemental Radar & Daily Remedies", "Balancing Fire, Earth, Air, Water & Space energies through grounded practices", f"<div class='mr-grid-2col' style='align-items:center;'>{radar}<div class='mr-card'><strong>Five-Element Calibration</strong><div style='font-size:10.8px; margin-top:4px;'>Hydration (Jala), morning walks (Prithvi/Agni), calm breathwork (Vayu), and clutter-free quiet time (Akash) keep monthly vitality balanced.</div></div></div>", ["Balance intense Agni drive with cooling Jala hydration.", "Earthy routines stabilize mental restlessness.", "Mindful breathing steadies Air/Vayu speed.", "Daily quiet time creates Akash clarity."], "Elemental Balance Takeaways", 10, total, "Panchamahabhuta Radar")
    p11 = _page_shell(ctx, f"{name} · Guided Monthly Sankalpa", "10 · Monthly Journaling", f"Guided Monthly Sankalpa & Reflection ({target_my})", "Structured intention setting for career, wealth, health & relationships", "<div class='mr-card'><strong>Three Reflection Prompts:</strong><ol style='font-size:11px; line-height:1.65; margin:6px 0 0 18px;'><li>What single priority will make this month a clear success?</li><li>Where should I exercise greater patience before speaking?</li><li>Which daily health habit deserves steady commitment?</li></ol></div>", ["Written clarity focuses diffuse intention.", "Review this page mid-month and at month-end.", f"Monthly Reference: {doc_id}", "Consistency outperforms sporadic bursts."], "Monthly Sankalpa Takeaways", 11, total, "Guided Sankalpa")
    p12 = _page_concluding(ctx, {"name": name}, 12, total)
    return _wrap(ctx, f"Monthly Horoscope ({target_my}) — {name}", [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12])
