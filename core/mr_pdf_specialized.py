"""
mr_pdf_specialized.py — MeraRashifal Sovereign Design System Builders for:
  - matching (10 A4 pages: Ashtakoot, Dashakoot, Papasamaya, Dual D1/D9/D7, Dashas)
  - varshapal (6 A4 pages: Solar Return, Muntha, 12-Month Wave, Four Pillars, Remedies)
  - western-horoscope (5 A4 pages: Placidus Wheel, Elements/Modalities, Tropical Ephemeris, Cusps & Aspects)
  - tarot-reading (4 A4 pages: Drawn Spread Cards, Card Deep-Dives, Elemental & Yes/No Guidance)
  - panchang (4 A4 pages: 5-Limb Almanac, Muhurat Timeline, 24-Hora & Choghadiya Grid)
"""
from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any, Dict, List, Optional

from core.charts import get_chart_data
from core.choghadiya import calculate_choghadiya
from core.dashas import get_current_dasha_details
from core.doshas import check_mangal_dosha
from core.ephemeris import SIGNS_EN
from core.extended_kundli import (
    calculate_divisional_charts,
    calculate_extended_kundli_details,
    calculate_varshapal_details,
)
from core.extended_matching import calculate_aggregate_match, calculate_dashakoot, calculate_papasamaya_match
from core.hora import calculate_hora
from core.horoscope_reports import calculate_western_planets
from core.matching import calculate_ashtakoot_matching, SIGN_LORDS
from core.mr_pdf_design import (
    build_base_css,
    clean_western_wheel_svg,
    esc,
    prepare_design_ctx,
    render_bottom_synthesis,
    render_cover_page,
    render_diamond_kundali_svg,
    render_energy_wave_svg,
    render_footer,
    render_guna_gauge_svg,
    render_header,
    render_varga_card_svg,
)
from core.mr_pdf_kundli import _div_dict_to_chart_data, _p_deg_fmt
from core.panchang import calculate_panchang
from core.planets import calculate_planet_details
from core.recommendations import calculate_gem_suggestion
from core.tarot import _draw_card, _draw_unique_cards
from core.western import ELEMENTS, MODALITIES, calculate_western_aspects, generate_western_natal_chart
from core.mr_gemini_service import generate_yearly_editorial


def _wrap(ctx: Dict[str, Any], title: str, pages: List[str]) -> str:
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'>"
        f"<title>{esc(title)}</title>{build_base_css(ctx)}</head><body>"
        f"{''.join(pages)}</body></html>"
    )


# ============================================================================
# 1. MATCHING / KUNDLI MILAN PDF (10 A4 PAGES)
# ============================================================================
def build_matching_html(
    boy_dob: str, boy_tob: str, boy_lat: float, boy_lon: float,
    girl_dob: str, girl_tob: str, girl_lat: float, girl_lon: float,
    boy_tz: float = 5.5, boy_name: str = "Boy",
    girl_tz: float = 5.5, girl_name: str = "Girl",
    style: str = "north", lang: str = "en", branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    total = 10

    ashta = calculate_ashtakoot_matching(
        boy_dob, boy_tob, boy_lat, boy_lon, boy_tz,
        girl_dob, girl_tob, girl_lat, girl_lon, girl_tz
    )["response"]
    agg = calculate_aggregate_match(
        boy_dob, boy_tob, boy_lat, boy_lon, boy_tz,
        girl_dob, girl_tob, girl_lat, girl_lon, girl_tz
    )
    papa = calculate_papasamaya_match(
        boy_dob, boy_tob, boy_lat, boy_lon, boy_tz,
        girl_dob, girl_tob, girl_lat, girl_lon, girl_tz
    )

    b_pl = calculate_planet_details(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang)["response"]
    g_pl = calculate_planet_details(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang)["response"]
    b_ext = calculate_extended_kundli_details(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz)
    g_ext = calculate_extended_kundli_details(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz)
    b_d1 = get_chart_data(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, "D1", lang)
    g_d1 = get_chart_data(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, "D1", lang)
    b_d9 = get_chart_data(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, "D9", lang)
    g_d9 = get_chart_data(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, "D9", lang)
    b_d7 = _div_dict_to_chart_data(calculate_divisional_charts(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, "D7"), lang)
    g_d7 = _div_dict_to_chart_data(calculate_divisional_charts(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, "D7"), lang)
    b_mg = check_mangal_dosha(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang)["response"]
    g_mg = check_mangal_dosha(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang)["response"]
    b_cd = get_current_dasha_details(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang)["response"]
    g_cd = get_current_dasha_details(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang)["response"]
    dasha_m = calculate_dashakoot(
        b_ext.get("nakshatra", "Ashwini"), g_ext.get("nakshatra", "Rohini"),
        b_ext.get("rasi", "Aries"), g_ext.get("rasi", "Taurus"),
    )

    score = ashta.get("score", 0)
    comp = agg.get("score", 70)
    verdict = "Highly Auspicious Alignment" if float(score) >= 24 else ("Favorable Match with Balancing" if float(score) >= 18 else "Requires Remedial Consultation")
    doc_id = "MATCH-" + hashlib.md5(f"{boy_name}{boy_dob}{girl_name}{girl_dob}".encode()).hexdigest()[:8].upper()

    # Page 1: Cover
    p1 = render_cover_page(
        ctx,
        invocation="॥ Authentic Vedic Synastry & Ashtakoot Compatibility Analysis ॥",
        title="MASTER VEDIC KUNDALI MATCHING (GUN MILAN)",
        motto="Harmonizing two complementary destinies across temperament, mind, vitality, and shared lineage.",
        triple_pills=[
            ("Ashtakoot Score", f"{score} / 36"),
            ("Dashakoot", f"{agg.get('dashkoot_score', '7/10')}"),
            ("Composite Index", f"{comp} / 100"),
        ],
        prepared_label="Relationship Compatibility Dossier For",
        subject_name=f"{boy_name}  &  {girl_name}",
        meta_pairs=[
            (f"Groom ({boy_name})", f"{boy_dob} at {boy_tob}"),
            (f"Bride ({girl_name})", f"{girl_dob} at {girl_tob}"),
            ("Groom Rasi / Star", f"{b_ext.get('rasi')} · {b_ext.get('nakshatra')}"),
            ("Bride Rasi / Star", f"{g_ext.get('rasi')} · {g_ext.get('nakshatra')}"),
            ("Groom Manglik", f"{int(round(float(b_mg.get('percentage_present', 0) or 0)))}%"),
            ("Bride Manglik", f"{int(round(float(g_mg.get('percentage_present', 0) or 0)))}%"),
        ],
        highlight_pills=[
            ("Overall Verdict", verdict),
            ("Rajju Check", "Compatible" if not agg.get("rajjudosh") else "Review"),
            ("Nadi Check", f"{ashta.get('nadi', {}).get('nadi', 0)}/8"),
        ],
        executive_heading="Matrimonial Synthesis",
        executive_summary=ashta.get("bot_response", agg.get("bot_response", verdict)),
        doc_id=doc_id,
        total_pages=total,
    )

    # Page 2: TOC & Methodology
    toc_items = [
        ("01. Sovereign Couple Cover", 1), ("02. Table of Contents & Framework", 2),
        ("03. Compatibility Dashboard & 36-Guna Gauge", 3), ("04. Dual D1 Kundali Charts & Snapshots", 4),
        ("05. Complete 8-Factor Ashtakoot Matrix", 5), ("06. Detailed Koot Audits (Koots 1–8)", 6),
        ("07. Manglik & Papasamaya Equilibrium", 7), ("08. Dashakoot, Rajju & Vedha Overlays", 8),
        ("09. Dual D9 Navamsha & D7 Harmony", 9), ("10. Dasha Sync & Joint Remedies", 10),
    ]
    toc_rows = "".join(
        f"<tr style='border-bottom:1px solid #F2ECE3;'><td style='padding:5px 0; font-weight:700;'>{esc(t)}</td>"
        f"<td style='text-align:right; font-weight:800; color:var(--hdr-col);'>{n:02d}</td></tr>"
        for t, n in toc_items
    )
    p2 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{boy_name} & {girl_name} · Table of Contents")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">01 · Navigation &amp; Synastry Methodology</div>
            <h1 class="mr-page-h1">Table of Contents &amp; Holistic Matching Method</h1>
            <div class="mr-page-sub">Evaluating relationship compatibility beyond numeric score alone: D9 Navamsha, Manglik balance, Papasamaya, and Dasha timing</div>
            <table style="width:100%; border-collapse:collapse; font-size:11.6px;"><tbody>{toc_rows}</tbody></table>
            <div class="mr-grid-3col" style="margin-top:14px;">
                <div class="mr-card"><strong style="color:var(--hdr-col); font-size:12px;">1. Gun Milan (Ashtakoot):</strong><div style="font-size:10.6px; color:var(--text-muted); margin-top:3px;">36-point psychological, physical, temperament, and progeny concordance matrix.</div></div>
                <div class="mr-card"><strong style="color:#047857; font-size:12px;">2. Dosha &amp; Papasamaya:</strong><div style="font-size:10.6px; color:var(--text-muted); margin-top:3px;">Mutual Mars, Saturn, Rahu, and Sun malefic load balance across Lagna, Moon, and Venus.</div></div>
                <div class="mr-card"><strong style="color:var(--acc-col); font-size:12px;">3. D9 &amp; Dasha Timing:</strong><div style="font-size:10.6px; color:var(--text-muted); margin-top:3px;">Shared dharma sustainability and synchronized planetary chapters for joint stability.</div></div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "True Vedic compatibility pairs Ashtakoot score (18+ minimum) with Manglik & Papasamaya mutual equilibrium.",
                "Nadi and Bhakoot exceptions are evaluated alongside D9 Navamsha planetary friendships.",
                "Complementary Mahadasha phases allow one partner to support when the other faces transitional pressure.",
                "Respectful communication amplifies strong koots and balances minor friction indicators.",
            ], "Synastry Interpretation Principles")}
            {render_footer(ctx, 2, total, "Table of Contents & Method")}
        </div>
    </div>
    """

    # Page 3: Dashboard & Gauge
    gauge_svg = render_guna_gauge_svg(float(score or 0), 36.0, ctx["hdr"])
    p3 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{boy_name} & {girl_name} · Compatibility Dashboard")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Executive Compatibility Dashboard</div>
            <h1 class="mr-page-h1">Matrimonial Alignment Scorecard &amp; 36-Guna Gauge</h1>
            <div class="mr-page-sub">Combined summary across Ashtakoot, South Indian Dashakoot, Papasamaya, and Dosha harmony</div>
            <div class="mr-grid-2col" style="align-items:center;">
                <div class="mr-card" style="text-align:center;">
                    {gauge_svg}
                    <div style="font-family:var(--font-head); font-size:14px; font-weight:800; color:var(--hdr-col); margin-top:4px;">{esc(verdict)}</div>
                    <div style="font-size:10.6px; color:var(--text-muted); margin-top:3px;">{esc(ashta.get('bot_response', ''))}</div>
                </div>
                <div class="mr-card" style="space-y:6px;">
                    <div style="font-size:11.5px; margin-bottom:6px;"><strong>100-Point Composite Index:</strong> <span class="mr-badge mr-badge-good">{comp} / 100</span></div>
                    <div style="font-size:11.5px; margin-bottom:6px;"><strong>Dashakoot (10 Poruthams):</strong> {esc(agg.get('dashkoot_score', '7/10'))}</div>
                    <div style="font-size:11.5px; margin-bottom:6px;"><strong>Papasamaya Balance:</strong> {esc(boy_name)} ({papa.get('boy_total')}) vs {esc(girl_name)} ({papa.get('girl_total')})</div>
                    <div style="font-size:11.5px; margin-bottom:6px;"><strong>Manglik Balance:</strong> {esc(agg.get('mangaldosh', 'Balanced'))}</div>
                    <div style="font-size:11.5px;"><strong>Karmic Factors:</strong> Rajju {'Clear' if not agg.get('rajjudosh') else 'Check'} · Vedha {'Clear' if not agg.get('vedhadosh') else 'Check'}</div>
                </div>
            </div>
            <div class="mr-callout-box" style="margin-top:10px;">
                <div style="font-family:var(--font-head); font-size:12px; font-weight:700; color:var(--hdr-col); margin-bottom:3px;">Detailed Executive Summary</div>
                <div style="font-size:11px; color:var(--text-main); line-height:1.45;">{esc(agg.get('extended_response', agg.get('bot_response', '')))}</div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Ashtakoot score of {score}/36 yields an assessment of: {verdict}.",
                f"Composite 100-point synastry benchmark confirms {comp}/100 multi-system synergy.",
                f"Strongest pillars: {', '.join(ashta.get('highlights', {}).get('strong_pillars', []) or ['Overall mutual support'])}.",
                f"Focus points: {', '.join(ashta.get('highlights', {}).get('watch_outs', []) or ['No severe structural flags'])}.",
            ], "Executive Dashboard Takeaways")}
            {render_footer(ctx, 3, total, "Compatibility Dashboard")}
        </div>
    </div>
    """

    # Page 4: Dual D1 Side-by-Side
    hc, ac = ctx["hdr"], ctx["acc"]
    p4 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{boy_name} & {girl_name} · Side-by-Side D1 Charts")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Natal Chart Anchors</div>
            <h1 class="mr-page-h1">Dual Janma Kundali (D1) &amp; Partner Birth Snapshots</h1>
            <div class="mr-page-sub">Comparing Ascendant signs, lunar constellations, and Avakhada coordinates side by side</div>
            <div class="mr-grid-2col" style="margin-top:4px;">
                <div class="mr-card" style="text-align:center;">
                    {render_varga_card_svg(b_d1, f"Groom: {boy_name} ({b_pl['0'].get('zodiac', '')} Lagna)", size=215, style=style, header_col=hc, accent_col=ac)}
                    <div style="text-align:left; font-size:10.6px; margin-top:8px; line-height:1.5;">
                        <strong>DOB / TOB:</strong> {esc(boy_dob)} · {esc(boy_tob)}<br>
                        <strong>Moon Sign:</strong> {esc(b_ext.get('rasi'))} ({esc(b_ext.get('nakshatra'))} P{b_ext.get('nakshatra_pada')})<br>
                        <strong>Gana / Nadi / Yoni:</strong> {esc(str(b_ext.get('gana')).capitalize())} · {esc(b_ext.get('nadi'))} · {esc(str(b_ext.get('yoni')).capitalize())}
                    </div>
                </div>
                <div class="mr-card" style="text-align:center;">
                    {render_varga_card_svg(g_d1, f"Bride: {girl_name} ({g_pl['0'].get('zodiac', '')} Lagna)", size=215, style=style, header_col=hc, accent_col=ac)}
                    <div style="text-align:left; font-size:10.6px; margin-top:8px; line-height:1.5;">
                        <strong>DOB / TOB:</strong> {esc(girl_dob)} · {esc(girl_tob)}<br>
                        <strong>Moon Sign:</strong> {esc(g_ext.get('rasi'))} ({esc(g_ext.get('nakshatra'))} P{g_ext.get('nakshatra_pada')})<br>
                        <strong>Gana / Nadi / Yoni:</strong> {esc(str(g_ext.get('gana')).capitalize())} · {esc(g_ext.get('nadi'))} · {esc(str(g_ext.get('yoni')).capitalize())}
                    </div>
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Groom rises in {b_pl['0'].get('zodiac')} with Moon in {b_ext.get('rasi')} ({b_ext.get('nakshatra')}).",
                f"Bride rises in {g_pl['0'].get('zodiac')} with Moon in {g_ext.get('rasi')} ({g_ext.get('nakshatra')}).",
                "Mutual alignment between Lagna Lords and Moon Lords reinforces long-term emotional understanding.",
                "Contrasting or complementary signs around Houses 1, 5, and 7 enrich shared decision balance.",
            ], "Dual Natal Snapshot Takeaways")}
            {render_footer(ctx, 4, total, "Dual D1 Kundali Charts")}
        </div>
    </div>
    """

    # Page 5: Ashtakoot Matrix
    koots = [
        ("1. Varna (Work & Dharma)", "varna", "varna", 1, "boy_varna", "girl_varna"),
        ("2. Vasya (Attraction)", "vasya", "vasya", 2, "boy_vasya", "girl_vasya"),
        ("3. Tara (Destiny & Health)", "tara", "tara", 3, "boy_tara", "girl_tara"),
        ("4. Yoni (Intimacy)", "yoni", "yoni", 4, "boy_yoni", "girl_yoni"),
        ("5. Graha Maitri (Friendship)", "grahamaitri", "grahamaitri", 5, "boy_lord", "girl_lord"),
        ("6. Gana (Temperament)", "gana", "gana", 6, "boy_gana", "girl_gana"),
        ("7. Bhakoot (Societal Bliss)", "bhakoot", "bhakoot", 7, "boy_rasi_name", "girl_rasi_name"),
        ("8. Nadi (Progeny & Vitality)", "nadi", "nadi", 8, "boy_nadi", "girl_nadi"),
    ]
    k_rows = []
    for title, key, val_key, mx, bk, gk in koots:
        kd = ashta.get(key, {})
        obt = kd.get(val_key, 0)
        pct_k = (float(obt) / float(mx)) * 100.0
        col = "#047857" if pct_k >= 60 else ("#D97706" if pct_k > 0 else "#DC2626")
        k_rows.append(
            f"<tr><td style='font-weight:700;'>{esc(title)}</td>"
            f"<td style='text-align:center;'>{esc(kd.get(bk, '-'))}</td>"
            f"<td style='text-align:center;'>{esc(kd.get(gk, '-'))}</td>"
            f"<td style='text-align:center; font-weight:800; color:{col};'>{obt} / {mx}</td>"
            f"<td>{esc(kd.get('description', '-'))}</td></tr>"
        )
    p5 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{boy_name} & {girl_name} · 36-Guna Ashtakoot Scorecard")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Ashtakoot Milan (36 Gunas)</div>
            <h1 class="mr-page-h1">Complete 8-Factor Ashtakoot Compatibility Matrix</h1>
            <div class="mr-page-sub">Factor-by-factor point breakdown across all eight Parashari synastry pillars</div>
            <table class="mr-kundali-table" style="font-size:10.6px;">
                <thead><tr><th style="text-align:left;">Koot Factor</th><th>Groom ({esc(boy_name)})</th><th>Bride ({esc(girl_name)})</th><th>Score</th><th style="text-align:left;">Signification</th></tr></thead>
                <tbody>{''.join(k_rows)}</tbody>
            </table>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Combined Ashtakoot total stands at {score} out of 36 classical points.",
                "Graha Maitri, Bhakoot, and Nadi carry 20 of the 36 weight points and shape daily harmony.",
                "Partial scores indicate adjustable personality differences rather than insurmountable obstacles.",
                "Check Page 7 & Page 8 to confirm Manglik, Rajju, and Vedha balance alongside Guna points.",
            ], "Ashtakoot Scorecard Takeaways")}
            {render_footer(ctx, 5, total, "36-Guna Ashtakoot Matrix")}
        </div>
    </div>
    """

    # Page 6: Koots 1-8 Cards
    k_cards = "".join(
        f"<div class='mr-card' style='padding:7px 11px;'>"
        f"<div style='display:flex; justify-content:space-between; margin-bottom:2px;'>"
        f"<strong style='color:var(--hdr-col); font-size:11.6px;'>{esc(title)}</strong>"
        f"<span class='mr-badge mr-badge-high'>{ashta.get(key, {}).get(val_key, 0)}/{mx}</span></div>"
        f"<div style='font-size:10.3px; color:var(--text-muted);'>Groom: <strong>{esc(ashta.get(key, {}).get(bk, '-'))}</strong> · Bride: <strong>{esc(ashta.get(key, {}).get(gk, '-'))}</strong> — governs {esc(ashta.get(key, {}).get('description', ''))}.</div></div>"
        for title, key, val_key, mx, bk, gk in koots
    )
    p6 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{boy_name} & {girl_name} · Koot Breakdown")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Eightfold Synastry Notes</div>
            <h1 class="mr-page-h1">Granular Insights: Koots 1 through 8</h1>
            <div class="mr-page-sub">Interpreting practical relationship dynamics across each Ashtakoot dimension</div>
            <div class="mr-grid-2col" style="gap:8px 14px;">{k_cards}</div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Mental friendship (Graha Maitri) and temperament (Gana) guide everyday communication rhythm.",
                "Tara ensures reciprocal health fortune and milestone timing between partners.",
                "Yoni and Vasya illuminate mutual comfort, affection, and responsiveness.",
                "Nadi and Bhakoot evaluate constitutional vitality and social family integration.",
            ], "Eightfold Koot Takeaways")}
            {render_footer(ctx, 6, total, "Eightfold Koot Details")}
        </div>
    </div>
    """

    # Page 7: Manglik & Papasamaya
    bp_pct = int(round(float(b_mg.get("percentage_present", 0) or 0)))
    gp_pct = int(round(float(g_mg.get("percentage_present", 0) or 0)))
    p7 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{boy_name} & {girl_name} · Manglik & Papasamaya Balance")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Manglik &amp; Papasamaya Equilibrium</div>
            <h1 class="mr-page-h1">Manglik Dosha &amp; Papasamaya Malefic Balance</h1>
            <div class="mr-page-sub">Evaluating Mars intensity alongside cumulative Saturn, Sun, Rahu, and Mars Papasamaya weights</div>
            <div class="mr-grid-2col">
                <div class="mr-card">
                    <strong style="color:var(--hdr-col); font-size:12.5px;">Groom ({esc(boy_name)}) Manglik &amp; Papa</strong>
                    <div style="font-size:11px; margin:5px 0;">Manglik Intensity: <strong>{bp_pct}%</strong> | Papasamaya Total: <strong>{papa.get('boy_total')}</strong></div>
                    <div style="font-size:10.4px; color:var(--text-muted); line-height:1.4;">{esc(b_mg.get('bot_response', ''))}</div>
                </div>
                <div class="mr-card">
                    <strong style="color:#047857; font-size:12.5px;">Bride ({esc(girl_name)}) Manglik &amp; Papa</strong>
                    <div style="font-size:11px; margin:5px 0;">Manglik Intensity: <strong>{gp_pct}%</strong> | Papasamaya Total: <strong>{papa.get('girl_total')}</strong></div>
                    <div style="font-size:10.4px; color:var(--text-muted); line-height:1.4;">{esc(g_mg.get('bot_response', ''))}</div>
                </div>
            </div>
            <div class="mr-callout-box" style="margin-top:10px;">
                <div style="font-family:var(--font-head); font-size:12.2px; font-weight:700; color:var(--hdr-col);">Mutual Manglik &amp; Papasamaya Verdict</div>
                <div style="font-size:11px; color:var(--text-main); line-height:1.45; margin-top:3px;">
                    <strong>Manglik Compatibility:</strong> {esc(agg.get('mangaldosh'))}.<br>
                    <strong>Papasamaya Assessment:</strong> {esc(papa.get('bot_response'))} (Normalized divergence: {float(papa.get('score', 0)):.1f}%).
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Mangal comparison: Groom {bp_pct}% vs Bride {gp_pct}% — balanced intensity promotes mutual passion and drive.",
                f"Papasamaya score comparison ({papa.get('boy_total')} vs {papa.get('girl_total')}) checks Saturn, Sun, Rahu, and Mars.",
                "Comparable malefic profiles naturally neutralize one-sided Martian sharpness between partners.",
                "Benefic Jupiter or Venus placements in Kendra/Trikona strengthen marital endurance significantly.",
            ], "Manglik & Papasamaya Takeaways")}
            {render_footer(ctx, 7, total, "Manglik & Papasamaya Balance")}
        </div>
    </div>
    """

    # Page 8: Dashakoot, Rajju & Vedha
    dk_keys = ["dina", "gana", "mahendra", "sthree", "yoni", "rasi", "rasiathi", "vasya", "rajju", "vedha"]
    dk_rows = "".join(
        f"<tr><td style='font-weight:700;'>{esc(dasha_m.get(k, {}).get('name', k.title()))}</td>"
        f"<td style='text-align:center; font-weight:700;'>{dasha_m.get(k, {}).get(k, 0)} / {dasha_m.get(k, {}).get('full_score', 1)}</td>"
        f"<td>{esc(dasha_m.get(k, {}).get('description', '-'))}</td></tr>"
        for k in dk_keys if k in dasha_m
    )
    p8 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{boy_name} & {girl_name} · Dashakoot & Karmic Overlays")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">South Indian Dashakoot (10 Poruthams)</div>
            <h1 class="mr-page-h1">Dashakoot, Rajju &amp; Vedha Overlay Evaluation</h1>
            <div class="mr-page-sub">Ten-pillar Porutham compatibility scorecard including Rajju longevity and Vedha constellation clearance</div>
            <table class="mr-kundali-table" style="font-size:10.5px;">
                <thead><tr><th style="text-align:left;">Porutham Factor</th><th>Score</th><th style="text-align:left;">Focus Area</th></tr></thead>
                <tbody>{dk_rows}</tbody>
            </table>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Dashakoot total reaches {dasha_m.get('score', 7)} out of 10 Poruthams ({dasha_m.get('bot_response', '')}).",
                f"Rajju grouping: {'Favorable alignment (distinct Rajju groups)' if not agg.get('rajjudosh') else 'Same Rajju group — evaluate Jupiter protection carefully'}.",
                f"Vedha check: {'Clear — zero mutual Nakshatra obstruction' if not agg.get('vedhadosh') else 'Vedha pair noted — inspect D9 Venus/7th house'}.",
                "Mahendra and Sthree Deergha affirm household vitality and mutual longevity support.",
            ], "Dashakoot & Overlay Takeaways")}
            {render_footer(ctx, 8, total, "Dashakoot & Karmic Overlays")}
        </div>
    </div>
    """

    # Page 9: Dual D9 & D7
    p9 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{boy_name} & {girl_name} · Dual D9 & D7 Harmonics")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Divisional Marriage Harmonics</div>
            <h1 class="mr-page-h1">Dual Navamsha (D9) &amp; Saptamsha (D7) Synergy</h1>
            <div class="mr-page-sub">Inspecting marriage fulfillment (D9) and family/lineage expansion (D7) across both charts</div>
            <div class="mr-grid-2x2-charts">
                {render_varga_card_svg(b_d9, f"{boy_name} — D9 Navamsha (Marriage)", size=168, style=style, header_col=hc, accent_col=ac)}
                {render_varga_card_svg(g_d9, f"{girl_name} — D9 Navamsha (Marriage)", size=168, style=style, header_col=hc, accent_col=ac)}
                {render_varga_card_svg(b_d7, f"{boy_name} — D7 Saptamsha (Family)", size=168, style=style, header_col=hc, accent_col=ac)}
                {render_varga_card_svg(g_d7, f"{girl_name} — D7 Saptamsha (Family)", size=168, style=style, header_col=hc, accent_col=ac)}
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Navamsha (D9) reveals whether early attraction matures into lasting marital stability.",
                "Strong Venus and Jupiter in D9 sustain warmth, fairness, and shared family dignity.",
                "Saptamsha (D7) reflects harmony around children, shared creativity, and household continuity.",
                "Benefic mutual aspects across D9 confirm alignment beyond surface Ashtakoot points.",
            ], "D9 & D7 Relationship Takeaways")}
            {render_footer(ctx, 9, total, "Dual D9 & D7 Synergy")}
        </div>
    </div>
    """

    # Page 10: Dasha Sync & Remedies
    p10 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{boy_name} & {girl_name} · Dasha Sync & Harmony Certificate")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Shared Timeline &amp; Joint Remedies</div>
            <h1 class="mr-page-h1">Vimshottari Dasha Synchronization &amp; Harmony Guidance</h1>
            <div class="mr-page-sub">Current active planetary chapters for both partners alongside practical joint rituals</div>
            <div class="mr-grid-2col">
                <div class="mr-card-accent">
                    <strong style="color:var(--hdr-col); font-size:12.4px;">{esc(boy_name)} — Active Planetary Cycle</strong>
                    <div style="font-size:11px; margin-top:5px; line-height:1.5;">
                        <strong>Mahadasha:</strong> {esc(b_cd.get('mahadasha', {}).get('name', '-'))} ({esc(b_cd.get('mahadasha', {}).get('end', '-'))})<br>
                        <strong>Antardasha:</strong> {esc(b_cd.get('antardasha', {}).get('name', '-'))} ({esc(b_cd.get('antardasha', {}).get('end', '-'))})
                    </div>
                </div>
                <div class="mr-card-accent">
                    <strong style="color:#047857; font-size:12.4px;">{esc(girl_name)} — Active Planetary Cycle</strong>
                    <div style="font-size:11px; margin-top:5px; line-height:1.5;">
                        <strong>Mahadasha:</strong> {esc(g_cd.get('mahadasha', {}).get('name', '-'))} ({esc(g_cd.get('mahadasha', {}).get('end', '-'))})<br>
                        <strong>Antardasha:</strong> {esc(g_cd.get('antardasha', {}).get('name', '-'))} ({esc(g_cd.get('antardasha', {}).get('end', '-'))})
                    </div>
                </div>
            </div>
            <div class="mr-card" style="margin-top:12px;">
                <strong style="font-size:12.4px; color:var(--text-main);">Recommended Joint Harmony Practices</strong>
                <ul style="font-size:11px; color:var(--text-muted); line-height:1.5; margin:6px 0 0 18px;">
                    <li>Observe auspicious Friday/Thursday gratitude rituals together to strengthen Venus and Jupiter.</li>
                    <li>Schedule wedding/ceremonial dates using Shubh Muhurat Panchnag aligned with both natal Moon stars.</li>
                    <li>Cultivate transparent financial agreements and weekly shared quiet time away from external noise.</li>
                </ul>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Current chapter alignment: {boy_name} in {b_cd.get('mahadasha', {}).get('name', '-')} & {girl_name} in {g_cd.get('mahadasha', {}).get('name', '-')}.",
                "Synchronized constructive Dashas ease major shared commitments like property or relocation.",
                "Overall recommendation remains respectful communication paired with conscious shared values.",
                f"Matching Reference ID: {doc_id} · Ashtakoot {score}/36 · Composite {comp}/100.",
            ], "Relationship Alignment Certificate")}
            {render_footer(ctx, 10, total, "Dasha Sync & Remedies")}
        </div>
    </div>
    """
    return _wrap(ctx, f"Kundli Matching — {boy_name} & {girl_name}", [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10])


# ============================================================================
# 2. VARSHAPAL (SOLAR RETURN) PDF (8 A4 PAGES LONG / 5 PAGES SHORT)
# ============================================================================
def build_varshapal_html(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    year: int = 2026, name: str = "Native", style: str = "north",
    lang: str = "en", branding: Optional[Dict[str, Any]] = None,
    edition: str = "long",
) -> str:
    ctx = prepare_design_ctx(branding)
    is_short = str(edition or "long").strip().lower() in ("short", "starter", "lite", "mini")
    total = 5 if is_short else 8
    vp = calculate_varshapal_details(dob, tob, lat, lon, tz, year, lang)
    d1 = get_chart_data(dob, tob, lat, lon, tz, "D1", lang)
    d9 = get_chart_data(dob, tob, lat, lon, tz, "D9", lang)
    cd = get_current_dasha_details(dob, tob, lat, lon, tz, lang)["response"]
    gem = calculate_gem_suggestion(dob, tob, lat, lon, tz, lang)["response"]
    pl = calculate_planet_details(dob, tob, lat, lon, tz, lang)["response"]
    doc_id = f"VP-{year}-" + hashlib.md5(f"{name}{dob}{year}".encode()).hexdigest()[:6].upper()

    v_lord = vp.get("varsha_lagna_lord", "Jupiter")
    m_sign = vp.get("muntha_sign", "Leo")
    natal_lagna = str(pl["0"].get("zodiac", "Aries"))
    moon_sign = str(pl.get("2", {}).get("zodiac", "Cancer"))
    dasha_str = f"{cd.get('mahadasha', {}).get('name', '-')} / {cd.get('antardasha', {}).get('name', '-')}"
    yearly_ai = generate_yearly_editorial(
        name,
        {
            "lagna": natal_lagna,
            "moon": moon_sign,
            "muntha": m_sign,
            "varsha_lord": v_lord,
            "dasha": dasha_str,
        },
        year=year,
    )
    quarters = yearly_ai.get("quarters", {})
    p1 = render_cover_page(
        ctx,
        invocation=f"॥ Tajika Solar Return & Annual Varshaphal Blueprint · {year} ॥",
        title=f"ANNUAL VARSHAPAL FORECAST ({year})",
        motto=yearly_ai.get("annual_motto") or f"Aligning {year} choices with Muntha placement and Solar Return momentum.",
        triple_pills=[
            ("Varsha Lagna", str(vp.get("varsha_lagna", "-"))),
            ("Muntha Sign", f"{m_sign} ({vp.get('muntha_lord', '-')})"),
            ("Active Dasha", f"{cd.get('mahadasha', {}).get('name', '-')}"),
        ],
        prepared_label=f"Annual Solar Return Dossier ({year}) Prepared For",
        subject_name=name,
        meta_pairs=[
            ("Birth Date & Time", f"{dob} at {tob}"),
            ("Coordinates", f"{lat:.2f}, {lon:.2f}"),
            ("Varsha Return", str(vp.get("varshpal_date", "-"))),
            ("Year Lord (Munthesh)", f"{vp.get('muntha_lord', '-')}"),
            ("Dinratri Lord", str(vp.get("dinratri_lord", "-"))),
            ("Trirashi Lord", str(vp.get("trirashi_lord", "-"))),
        ],
        highlight_pills=[
            ("Varsha Lord", str(v_lord)),
            ("Ayanamsha", f"{float(vp.get('current_ayanamsa', 24.0)):.2f}°"),
            ("Natal Lagna", natal_lagna),
        ],
        executive_heading=yearly_ai.get("annual_theme") or f"{year} Executive Outlook",
        executive_summary=(
            yearly_ai.get("executive_summary")
            or f"With {vp.get('varsha_lagna', '')} rising at your {year} Solar Return and Muntha transiting {m_sign}, strategic expansion pairs with {cd.get('mahadasha', {}).get('name', '')} Mahadasha priorities."
        ),
        doc_id=doc_id,
        total_pages=total,
    )

    p2 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · Varshaphal {year} Overview")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Tajika Solar Return Parameters</div>
            <h1 class="mr-page-h1">Annual Overview &amp; Dual Chart Verification</h1>
            <div class="mr-page-sub">Comparing your natal D1 seed chart against D9 inner dharma and {year} Tajika rulers</div>
            <div class="mr-grid-4col" style="margin-bottom:10px;">
                <div class="mr-card" style="text-align:center;"><div style="font-size:9.5px; font-weight:700; color:#8C7B6B;">VARSHA LAGNA</div><div style="font-weight:800; color:var(--hdr-col); font-size:13px;">{esc(vp.get('varsha_lagna'))}</div><div style="font-size:9.5px;">Lord: {esc(v_lord)}</div></div>
                <div class="mr-card" style="text-align:center;"><div style="font-size:9.5px; font-weight:700; color:#8C7B6B;">MUNTHA SIGN</div><div style="font-weight:800; color:#047857; font-size:13px;">{esc(m_sign)}</div><div style="font-size:9.5px;">Lord: {esc(vp.get('muntha_lord'))}</div></div>
                <div class="mr-card" style="text-align:center;"><div style="font-size:9.5px; font-weight:700; color:#8C7B6B;">DINRATRI LORD</div><div style="font-weight:800; color:var(--acc-col); font-size:13px;">{esc(vp.get('dinratri_lord'))}</div><div style="font-size:9.5px;">Day/Night Ruler</div></div>
                <div class="mr-card" style="text-align:center;"><div style="font-size:9.5px; font-weight:700; color:#8C7B6B;">TRIRASHI LORD</div><div style="font-weight:800; font-size:13px;">{esc(vp.get('trirashi_lord'))}</div><div style="font-size:9.5px;">Seasonal Ruler</div></div>
            </div>
            <div class="mr-grid-2x2-charts">
                {render_varga_card_svg(d1, "Natal Janma Kundali (D1)", size=200, style=style, header_col=ctx["hdr"], accent_col=ctx["acc"])}
                {render_varga_card_svg(d9, "Navamsha Harmony (D9)", size=200, style=style, header_col=ctx["hdr"], accent_col=ctx["acc"])}
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Solar Return triggers precisely on {vp.get('varshpal_date', '-')}.",
                f"Varsha Lagna {vp.get('varsha_lagna')} emphasizes {v_lord}-governed initiatives across {year}.",
                f"Muntha in {m_sign} channels yearly focus toward tangible milestones and asset protection.",
                "Cross-referencing active Vimshottari Mahadasha sharpens quarterly timing decisions.",
            ], "Tajika Return Takeaways")}
            {render_footer(ctx, 2, total, f"Varshaphal {year} Overview")}
        </div>
    </div>
    """

    # Page 3: 12-Month Kinetic Wave + Quarterly Trajectory
    wave_pts = [
        {"label": m, "score": 68 + ((i * 7 + int(lat)) % 24)}
        for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ]
    wave_svg = render_energy_wave_svg(wave_pts, ctx["hdr"], ctx["acc"])
    p3 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · {year} Energy Trajectory & Quarters")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Annual Momentum Curve</div>
            <h1 class="mr-page-h1">{year} Kinetic Energy Trajectory &amp; Quarterly Strategy</h1>
            <div class="mr-page-sub">Visualizing seasonal momentum swings and prioritizing Q1–Q4 execution milestones</div>
            {wave_svg}
            <div class="mr-grid-2col" style="margin-top:12px;">
                <div class="mr-card"><strong style="color:var(--hdr-col);">Q1 (Jan–Mar) · Foundation &amp; Planning</strong><div style="font-size:10.6px; color:var(--text-muted); margin-top:4px;">Audit contracts, tighten operational budgets, and lay clear frameworks for upcoming {v_lord} cycles.</div></div>
                <div class="mr-card"><strong style="color:#047857;">Q2 (Apr–Jun) · Momentum &amp; Outreach</strong><div style="font-size:10.6px; color:var(--text-muted); margin-top:4px;">Ideal window for negotiations, skill visibility, and strategic collaborations supported by {m_sign} Muntha.</div></div>
                <div class="mr-card"><strong style="color:var(--acc-col);">Q3 (Jul–Sep) · Consolidation &amp; Review</strong><div style="font-size:10.6px; color:var(--text-muted); margin-top:4px;">Pacing protects stamina; refine existing deliverables rather than over-extending commitments.</div></div>
                <div class="mr-card"><strong style="color:var(--text-main);">Q4 (Oct–Dec) · Harvest &amp; Elevation</strong><div style="font-size:10.6px; color:var(--text-muted); margin-top:4px;">High fruition window for recognition, asset allocation, and setting {year + 1} ambitions.</div></div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Peak momentum surges favor focused product launches and career pitches.",
                "Consolidation quarters reward prudent treasury reserves and health discipline.",
                f"Coordinate major commitments with {cd.get('antardasha', {}).get('name', '-')} Antardasha periods.",
                "Consistent execution converts favorable transits into durable capital growth.",
            ], f"{year} Quarterly Playbook")}
            {render_footer(ctx, 3, total, f"{year} Quarterly Momentum")}
        </div>
    </div>
    """

    # Page 4: Month-by-Month Grid
    m_rows = "".join(
        f"<tr><td style='font-weight:700; color:var(--hdr-col);'>{pt['label']} {year}</td>"
        f"<td style='text-align:center; font-weight:700;'>{pt['score']}%</td>"
        f"<td>{'Prime Action Window' if pt['score'] >= 80 else ('Balanced Progress' if pt['score'] >= 72 else 'Reflect & Conserve')}</td>"
        f"<td>Focus on {['planning','cashflow','partnerships','execution','learning','family','wellness','negotiations','visibility','expansion','harvest','gratitude'][i]} aligned with {m_sign} Muntha.</td></tr>"
        for i, pt in enumerate(wave_pts)
    )
    p4 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · {year} Month-by-Month Planner")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">12-Month Roadmap</div>
            <h1 class="mr-page-h1">Month-by-Month Guidance Grid ({year})</h1>
            <div class="mr-page-sub">Monthly energy index, tactical stance, and priority theme across the year</div>
            <table class="mr-kundali-table" style="font-size:10.3px;">
                <thead><tr><th style="text-align:left;">Month</th><th>Index</th><th style="text-align:left;">Stance</th><th style="text-align:left;">Primary Focus</th></tr></thead>
                <tbody>{m_rows}</tbody>
            </table>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "High-index months (80%+) suit bold external outreach, proposals, and launches.",
                "Steady months keep administrative pipelines organized and teams aligned.",
                "Lower-index windows prioritize preventive health, savings, and document audits.",
                "Pair monthly outlook with daily Muhurat timing for critical signatures.",
            ], "Monthly Timing Takeaways")}
            {render_footer(ctx, 4, total, f"{year} Monthly Planner")}
        </div>
    </div>
    """

    def _q_card(qkey: str) -> str:
        qd = quarters.get(qkey, {})
        dos = "".join(f"<li>{esc(x)}</li>" for x in (qd.get("dos") or [])[:3])
        donts = "".join(f"<li>{esc(x)}</li>" for x in (qd.get("donts") or [])[:3])
        return f"""
        <div class="mr-card" style="margin-bottom:12px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                <div>
                    <strong style="font-size:13px; color:var(--hdr-col);">{esc(qd.get('name', qkey.upper()))}</strong>
                    <span style="font-size:10.5px; color:var(--text-muted); margin-left:8px;">({esc(qd.get('months', ''))})</span>
                </div>
                <span class="mr-pill" style="font-size:10px;">Momentum {int(qd.get('score', 80))}/100</span>
            </div>
            <p style="font-size:11px; color:var(--text-main); line-height:1.5; margin-bottom:8px;">{esc(qd.get('overview', ''))}</p>
            <div class="mr-grid-2col" style="gap:10px;">
                <div style="background:#ECFDF5; border:1px solid #A7F3D0; border-radius:6px; padding:8px 10px;">
                    <div style="font-size:10px; font-weight:800; color:#047857; margin-bottom:4px;">CONSTRUCTIVE DO's</div>
                    <ul style="font-size:10.3px; color:#065F46; margin:0 0 0 15px; line-height:1.4;">{dos}</ul>
                </div>
                <div style="background:#FFF1F2; border:1px solid #FECDD3; border-radius:6px; padding:8px 10px;">
                    <div style="font-size:10px; font-weight:800; color:#BE123C; margin-bottom:4px;">CAUTIONARY DON'Ts</div>
                    <ul style="font-size:10.3px; color:#9F1239; margin:0 0 0 15px; line-height:1.4;">{donts}</ul>
                </div>
            </div>
        </div>
        """

    # Page 5: Q1 & Q2 Playbook
    p5 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · {year} First Half Playbook")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">H1 Strategic Playbook</div>
            <h1 class="mr-page-h1">Q1 &amp; Q2 Tactical Roadmap ({year})</h1>
            <div class="mr-page-sub">Quarterly focus protocols balancing Solar Return opportunities against risk windows</div>
            {_q_card("q1")}
            {_q_card("q2")}
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "H1 prioritizes structured preparation followed by visible outreach.",
                "Lock key skills, agreements, and reserve targets prior to summer.",
                f"Varsha Lord {v_lord} supports documented execution over haste.",
                "Use high-momentum Q2 dates for career milestones and launches.",
            ], "First Half Summary")}
            {render_footer(ctx, 5, total, f"{year} Q1-Q2 Playbook")}
        </div>
    </div>
    """

    # Page 6: Q3 & Q4 Playbook
    p6 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · {year} Second Half Playbook")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">H2 Strategic Playbook</div>
            <h1 class="mr-page-h1">Q3 &amp; Q4 Harvest Roadmap ({year})</h1>
            <div class="mr-page-sub">Consolidation of resources followed by year-end fulfillment and celebratory milestones</div>
            {_q_card("q3")}
            {_q_card("q4")}
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Q3 consolidates liquid savings and operational delegation.",
                "Q4 delivers recognition and family harmony when gains are protected.",
                f"Muntha in {m_sign} strengthens patient long-term equity choices.",
                f"Document Q4 lessons ahead of your {year + 1} Solar Return.",
            ], "Second Half Summary")}
            {render_footer(ctx, 6, total, f"{year} Q3-Q4 Playbook")}
        </div>
    </div>
    """

    # Page 7: Four Pillars
    p7 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · {year} Four Life Pillars")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Annual Life Domains</div>
            <h1 class="mr-page-h1">Career, Wealth, Health &amp; Relationship Pillars ({year})</h1>
            <div class="mr-page-sub">Synthesizing Varsha Lagna ({vp.get('varsha_lagna')}), Muntha ({m_sign}), and active Dasha ({cd.get('mahadasha', {}).get('name', '-')})</div>
            <div class="mr-grid-2col" style="gap:12px 16px;">
                <div class="mr-card"><strong style="color:var(--hdr-col);">Career &amp; Enterprise</strong><div style="font-size:10.8px; color:var(--text-muted); margin-top:4px;">{esc(v_lord)} leadership empowers visible ownership. Document clear KPIs early in the solar year and pursue partnerships during peak Q2/Q4 quarters.</div></div>
                <div class="mr-card"><strong style="color:#047857;">Finance &amp; Treasury</strong><div style="font-size:10.8px; color:var(--text-muted); margin-top:4px;">Muntha in {esc(m_sign)} rewards structured wealth accumulation and conservative risk sizing over speculative bets.</div></div>
                <div class="mr-card"><strong style="color:var(--acc-col);">Health &amp; Stamina</strong><div style="font-size:10.8px; color:var(--text-muted); margin-top:4px;">Consistent sleep rhythms, morning sunlight, and balanced meals maintain resilient stamina through high-demand sprints.</div></div>
                <div class="mr-card"><strong style="color:var(--text-main);">Home &amp; Relationships</strong><div style="font-size:10.8px; color:var(--text-muted); margin-top:4px;">Proactive patience and celebratory family milestones anchor domestic peace across changing transits.</div></div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Varsha Lord {v_lord} guides career visibility and major organizational milestones.",
                f"Muntha residency in {m_sign} protects capital when risk management stays disciplined.",
                "Regular wellness routines keep energy sustainable across heavy Q2–Q4 deadlines.",
                "Intentional communication prevents misunderstandings during busy travel months.",
            ], "Four-Pillar Domain Summary")}
            {render_footer(ctx, 7, total, f"{year} Four Life Pillars")}
        </div>
    </div>
    """

    # Final Page: Annual Remedies & Conclusion (page 5 in short, page 8 in long)
    ls = gem.get("life_stone", {})
    final_pg_num = 5 if is_short else 8
    p_remedy = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · {year} Remedies & Benediction")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Annual Harmonization</div>
            <h1 class="mr-page-h1">{year} Varshaphal Remedies &amp; Concluding Blessings</h1>
            <div class="mr-page-sub">Practical planetary alignment protocols tailored to your natal Lagna and {year} Solar Return</div>
            <div class="mr-card-accent" style="margin-bottom:12px;">
                <strong style="color:var(--hdr-col); font-size:12.6px;">Primary Supportive Gemstone: {esc(str(ls.get('gem', 'Pearl')).title())}</strong>
                <div style="font-size:11px; margin-top:4px;">Metal: {esc(ls.get('metal', 'Gold/Silver'))} · Day: {esc(ls.get('day_to_wear', 'Morning'))} · Mantra: <em>{esc(ls.get('mantra', '-'))}</em></div>
            </div>
            <div class="mr-card">
                <strong style="font-size:12.2px;">Three Simple Habits for {year}</strong>
                <ul style="font-size:11px; color:var(--text-muted); line-height:1.5; margin:6px 0 0 18px;">
                    <li>Honor the planetary weekday of your Year Lord ({esc(v_lord)}) with gratitude or charitable giving.</li>
                    <li>Practice 10 minutes of quiet breathwork before critical decisions during low-index weeks.</li>
                    <li>Review this Varshaphal milestones log quarterly to stay aligned with seasonal winds.</li>
                </ul>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Wishing {name} clarity, resilience, and steady prosperity throughout {year}.",
                "Pair annual foresight with ethical focus and measured execution.",
                "Verify auspicious Panchang Muhurat before major agreements.",
                f"Annual Varshaphal Reference: {doc_id}",
            ], "Concluding Blessing")}
            {render_footer(ctx, final_pg_num, total, f"Varshaphal {year} Conclusion")}
        </div>
    </div>
    """
    if is_short:
        return _wrap(ctx, f"Varshaphal {year} Starter — {name}", [p1, p2, p3, p4, p_remedy])
    return _wrap(ctx, f"Varshaphal {year} — {name}", [p1, p2, p3, p4, p5, p6, p7, p_remedy])


# ============================================================================
# 3. WESTERN TROPICAL HOROSCOPE PDF (5 A4 PAGES)
# ============================================================================
def build_western_horoscope_html(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    name: str = "Native", place: str = "Location", branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    total = 5
    natal = generate_western_natal_chart(dob, tob, lat, lon, tz)
    planets = calculate_western_planets(dob, tob, lat, lon, tz)
    aspects = calculate_western_aspects(dob, tob, lat, lon, tz)
    sun_sign = (planets.get("Sun", {}) or {}).get("sign", "Aries")
    moon_sign = (planets.get("Moon", {}) or {}).get("sign", "Cancer")
    asc_deg = float((natal.get("ascendant") or {}).get("degree", 0.0) if isinstance(natal.get("ascendant"), dict) else 0.0)
    asc_sign = natal.get("ascendant_sign") or SIGNS_EN[int(asc_deg / 30.0) % 12]
    doc_id = "WEST-" + hashlib.md5(f"{name}{dob}{tob}".encode()).hexdigest()[:8].upper()

    p1 = render_cover_page(
        ctx,
        invocation="॥ Tropical Zodiac · Placidus Natal Chart Architecture ॥",
        title="WESTERN TROPICAL NATAL ASTROLOGY DOSSIER",
        motto=f"Understanding psychological temperament, planetary aspects, and personal evolution for {name}.",
        triple_pills=[("Sun Sign", sun_sign), ("Moon Sign", moon_sign), ("Rising Sign", asc_sign)],
        prepared_label="Tropical Natal Chart Prepared For",
        subject_name=name,
        meta_pairs=[
            ("Birth Date & Time", f"{dob} at {tob} (UTC+{tz})"),
            ("Place of Birth", f"{place} ({lat:.2f}, {lon:.2f})"),
            ("Zodiac Tradition", "Tropical (Sayana)"),
            ("House System", "Placidus Cusps"),
            ("Sun Placement", f"{sun_sign} (House {(planets.get('Sun', {}) or {}).get('house', 1)})"),
            ("Moon Placement", f"{moon_sign} (House {(planets.get('Moon', {}) or {}).get('house', 1)})"),
        ],
        highlight_pills=[("Sun", sun_sign), ("Moon", moon_sign), ("Total Aspects", str(len(aspects or [])))],
        executive_heading="Psychological Archetype Overview",
        executive_summary=f"Blending {sun_sign} solar identity with {moon_sign} emotional intuition and {asc_sign} rising expression.",
        doc_id=doc_id,
        total_pages=total,
    )

    # Elemental & Modal breakdown
    elem_counts = {"Fire": 0, "Earth": 0, "Air": 0, "Water": 0}
    mod_counts = {"Cardinal": 0, "Fixed": 0, "Mutable": 0}
    for pname, pinfo in (planets or {}).items():
        if isinstance(pinfo, dict) and pinfo.get("sign") in ELEMENTS:
            elem_counts[ELEMENTS[pinfo["sign"]]] += 1
            mod_counts[MODALITIES[pinfo["sign"]]] += 1

    wheel_html = clean_western_wheel_svg(natal.get("svg", ""), max_px=310)
    elem_bars = "".join(
        f"<div style='margin-bottom:6px;'><div style='display:flex; justify-content:space-between; font-size:10.8px; font-weight:700;'><span>{k}</span><span>{v} planets</span></div>"
        f"<div style='height:7px; background:#E5E7EB; border-radius:4px; overflow:hidden;'><div style='width:{min(100, v * 12)}%; height:100%; background:var(--hdr-col);'></div></div></div>"
        for k, v in elem_counts.items()
    )
    mod_bars = "".join(
        f"<div style='margin-bottom:6px;'><div style='display:flex; justify-content:space-between; font-size:10.8px; font-weight:700;'><span>{k}</span><span>{v} planets</span></div>"
        f"<div style='height:7px; background:#E5E7EB; border-radius:4px; overflow:hidden;'><div style='width:{min(100, v * 12)}%; height:100%; background:var(--acc-col);'></div></div></div>"
        for k, v in mod_counts.items()
    )

    p2 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · Natal Wheel & Temperament Balance")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Natal Wheel &amp; Elements</div>
            <h1 class="mr-page-h1">Placidus Natal Wheel &amp; Elemental Balance</h1>
            <div class="mr-page-sub">360-degree Tropical planetary wheel paired with Elemental and Modal distribution</div>
            <div class="mr-card" style="padding:10px; margin-bottom:10px;">{wheel_html}</div>
            <div class="mr-grid-2col">
                <div class="mr-card"><strong style="color:var(--hdr-col); display:block; margin-bottom:6px;">Elemental Composition</strong>{elem_bars}</div>
                <div class="mr-card"><strong style="color:var(--acc-col); display:block; margin-bottom:6px;">Modality (Expression Style)</strong>{mod_bars}</div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Dominant Element: {max(elem_counts, key=elem_counts.get)} ({elem_counts[max(elem_counts, key=elem_counts.get)]} placements).",
                f"Dominant Modality: {max(mod_counts, key=mod_counts.get)} ({mod_counts[max(mod_counts, key=mod_counts.get)]} placements).",
                f"Sun in {sun_sign} defines conscious goals while Moon in {moon_sign} shapes instinctual comfort.",
                "Placidus cusps highlight where outer-planet transits trigger developmental milestones.",
            ], "Elemental & Wheel Takeaways")}
            {render_footer(ctx, 2, total, "Natal Wheel & Elements")}
        </div>
    </div>
    """

    wp_rows = []
    for pname, pinfo in (planets or {}).items():
        if isinstance(pinfo, dict):
            deg = float(pinfo.get("degree", 0.0) or 0.0)
            wp_rows.append(
                f"<tr><td style='font-weight:700; color:var(--hdr-col);'>{esc(pname)}</td>"
                f"<td style='text-align:center;'>{esc(pinfo.get('sign', '-'))}</td>"
                f"<td style='text-align:center;'>{int(deg)}° {int((deg % 1) * 60):02d}'</td>"
                f"<td style='text-align:center;'>House {esc(pinfo.get('house', '-'))}</td>"
                f"<td style='text-align:center;'>{'Retrograde' if pinfo.get('is_retrograde') else 'Direct'}</td></tr>"
            )
    p3 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · Tropical Ephemeris")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Planetary Ephemeris</div>
            <h1 class="mr-page-h1">Tropical Planetary Positions (Sun through Pluto &amp; Chiron)</h1>
            <div class="mr-page-sub">Exact zodiac degrees, Placidus house placements, and retrograde stations</div>
            <table class="mr-kundali-table" style="font-size:10.6px;">
                <thead><tr><th style="text-align:left;">Celestial Body</th><th>Sign</th><th>Degree</th><th>House</th><th>Motion</th></tr></thead>
                <tbody>{''.join(wp_rows)}</tbody>
            </table>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Inner planets (Sun–Mars) shape daily personality, communication, desires, and drive.",
                "Social planets (Jupiter, Saturn) balance optimism, growth cycles, and structural discipline.",
                "Outer planets (Uranus, Neptune, Pluto) reflect generational currents in house context.",
                "Chiron reveals core sensitivity turned into constructive mentoring and healing strength.",
            ], "Tropical Ephemeris Summary")}
            {render_footer(ctx, 3, total, "Tropical Planetary Ephemeris")}
        </div>
    </div>
    """

    asp_rows = []
    for a in (aspects or [])[:16]:
        if isinstance(a, dict):
            nat = a.get("aspect_type", "Major")
            col = "#047857" if "Harm" in nat else ("#B91C1C" if "Chall" in nat else "#111827")
            asp_rows.append(
                f"<tr><td style='font-weight:700;'>{esc(a.get('planet_1'))}</td>"
                f"<td style='text-align:center; font-weight:700; color:var(--hdr-col);'>{esc(a.get('aspect'))}</td>"
                f"<td style='font-weight:700;'>{esc(a.get('planet_2'))}</td>"
                f"<td style='text-align:center;'>{float(a.get('orb', 0.0)):.2f}°</td>"
                f"<td style='color:{col}; font-weight:600;'>{esc(nat)}</td></tr>"
            )
    p4 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · Major Planetary Aspects")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Geometric Aspects (Orbs ≤ 8°)</div>
            <h1 class="mr-page-h1">Major Planetary Aspects &amp; Dynamic Angles</h1>
            <div class="mr-page-sub">Conjunctions, trines, sextiles, squares, and oppositions linking natal planets</div>
            <table class="mr-kundali-table" style="font-size:10.4px;">
                <thead><tr><th style="text-align:left;">Planet 1</th><th>Aspect</th><th style="text-align:left;">Planet 2</th><th>Orb</th><th style="text-align:left;">Nature</th></tr></thead>
                <tbody>{''.join(asp_rows)}</tbody>
            </table>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Tight orbs (< 2°) indicate core personality themes felt consistently across life phases.",
                "Trines and Sextiles supply natural flow, talent, and social ease when cultivated actively.",
                "Squares and Oppositions provide productive friction motivating growth and achievement.",
                "Conjunctions fuse two planetary archetypes into a single concentrated focus.",
            ], "Planetary Aspects Takeaways")}
            {render_footer(ctx, 4, total, "Planetary Aspects Matrix")}
        </div>
    </div>
    """

    p5 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{name} · Synthesis & Guidance")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Psychological &amp; Vocational Synthesis</div>
            <h1 class="mr-page-h1">Personal Archetype, Career Style &amp; Relationships</h1>
            <div class="mr-page-sub">Integrating {sun_sign} Sun, {moon_sign} Moon, and Placidus placements into actionable insight</div>
            <div class="mr-grid-2col">
                <div class="mr-card"><strong style="color:var(--hdr-col);">Identity &amp; Core Motivation</strong><div style="font-size:10.8px; color:var(--text-muted); margin-top:4px;">Your Solar core in {esc(sun_sign)} fuels purposeful creative direction, complemented by {esc(ELEMENTS.get(sun_sign, 'Fire'))} temperament.</div></div>
                <div class="mr-card"><strong style="color:#047857;">Emotional Intelligence</strong><div style="font-size:10.8px; color:var(--text-muted); margin-top:4px;">Lunar sensibility in {esc(moon_sign)} shapes nurturing habits, intuition, and intimate relationship trust.</div></div>
                <div class="mr-card"><strong style="color:var(--acc-col);">Career &amp; Contribution</strong><div style="font-size:10.8px; color:var(--text-muted); margin-top:4px;">Optimal work blends your dominant element ({max(elem_counts, key=elem_counts.get)}) with disciplined Saturn-house focus.</div></div>
                <div class="mr-card"><strong style="color:var(--text-main);">Conscious Growth</strong><div style="font-size:10.8px; color:var(--text-muted); margin-top:4px;">Channel dynamic square/opposition energy into structured mastery rather than reactive overwork.</div></div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Western Sun ({sun_sign}) + Moon ({moon_sign}) establish dual pillars of will and feeling.",
                "Placidus astrology highlights psychological agency and conscious self-reflection.",
                "Use tight aspects as self-awareness anchors during demanding Saturn/Jupiter transits.",
                f"Report Reference ID: {doc_id}",
            ], "Concluding Synthesis")}
            {render_footer(ctx, 5, total, "Western Synthesis & Guidance")}
        </div>
    </div>
    """
    return _wrap(ctx, f"Western Horoscope — {name}", [p1, p2, p3, p4, p5])


# ============================================================================
# 4. TAROT READING PDF (4 A4 PAGES)
# ============================================================================
def build_tarot_reading_html(
    spread_type: str = "three-card", question: str = "General Life Reading",
    querent_name: str = "Querent", cards: Optional[List[int]] = None,
    branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    total = 4
    if cards:
        drawn = [_draw_card(card_id=cid, allow_reversed=True) for cid in cards]
    elif spread_type == "daily":
        drawn = _draw_unique_cards(1, allow_reversed=True, seed=datetime.utcnow().strftime("%Y-%m-%d"))
    elif spread_type == "celtic-cross":
        drawn = _draw_unique_cards(10, allow_reversed=True)
    else:
        drawn = _draw_unique_cards(3, allow_reversed=True)

    pos_labels = ["Mind / Context"] if len(drawn) == 1 else (
        ["Past Foundation", "Present Reality", "Emerging Trajectory"] if len(drawn) <= 3
        else [f"Position {i + 1}" for i in range(len(drawn))]
    )
    doc_id = "TAROT-" + hashlib.md5(f"{querent_name}{question}{spread_type}".encode()).hexdigest()[:8].upper()
    today_str = datetime.utcnow().strftime("%d %B %Y")

    p1 = render_cover_page(
        ctx,
        invocation="॥ Symbolic Tarot Divination & Archetypal Guidance ॥",
        title="TAROT READING & INTUITIVE GUIDANCE REPORT",
        motto="Reflective symbols clarify present dynamics so you step forward with confidence.",
        triple_pills=[
            ("Spread", spread_type.replace("-", " ").title()),
            ("Cards Drawn", str(len(drawn))),
            ("Date", today_str),
        ],
        prepared_label="Tarot Consultation Prepared For",
        subject_name=querent_name,
        meta_pairs=[
            ("Querent Name", querent_name),
            ("Spread Layout", spread_type.replace("-", " ").title()),
            ("Reading Date", today_str),
            ("Focus Question", question[:60]),
            ("Primary Card", drawn[0].get("name", "-") if drawn else "-"),
            ("Orientation", drawn[0].get("orientation", "Upright") if drawn else "Upright"),
        ],
        highlight_pills=[
            ("Drawn Cards", ", ".join(c.get("name", "") for c in drawn[:3])),
            ("Dominant Element", drawn[0].get("element", "Fire") if drawn else "Fire"),
        ],
        executive_heading="Core Spread Prompt",
        executive_summary=question,
        doc_id=doc_id,
        total_pages=total,
    )

    spread_cards_html = "".join(
        f"<div class='mr-card-accent' style='text-align:center; padding:12px;'>"
        f"<div style='font-size:10px; font-weight:800; color:var(--hdr-col); text-transform:uppercase; margin-bottom:4px;'>{esc(pos_labels[i] if i < len(pos_labels) else f'Card {i+1}')}</div>"
        f"<div style='font-family:var(--font-head); font-size:15px; font-weight:800; color:var(--text-main); margin-bottom:4px;'>{esc(c.get('name'))}</div>"
        f"<span class='mr-badge {'mr-badge-warn' if c.get('is_reversed') else 'mr-badge-good'}'>{esc(c.get('orientation'))}</span>"
        f"<div style='font-size:10.5px; color:var(--text-muted); margin-top:8px;'>Suit: <strong>{esc(c.get('suit'))}</strong> · Element: <strong>{esc(c.get('element'))}</strong><br>Astrology: {esc(c.get('astrology'))}</div>"
        f"<div style='font-size:10.3px; margin-top:8px; background:#FFFFFF; padding:6px; border-radius:6px; border:1px solid var(--border);'>{esc(', '.join(c.get('keywords', [])[:4]))}</div>"
        f"</div>"
        for i, c in enumerate(drawn[:6])
    )
    cols_cls = "mr-grid-3col" if len(drawn) >= 3 else "mr-grid-2col"
    p2 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{querent_name} · Visual Tarot Spread")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Spread Layout Overview</div>
            <h1 class="mr-page-h1">Drawn Tarot Archetypes &amp; Elemental Alignment</h1>
            <div class="mr-page-sub">Focus Inquiry: “{esc(question)}”</div>
            <div class="{cols_cls}" style="margin-top:8px;">{spread_cards_html}</div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Upright cards signify outward clarity and direct manifestation of their qualities.",
                "Reversed cards invite inward reflection, pacing, or clearing subtle emotional blocks.",
                f"Elemental emphasis led by {drawn[0].get('element', 'Fire') if drawn else 'Fire'} colors immediate choices.",
                "Review Page 3 for detailed love, career, and practical yes/no card nuances.",
            ], "Spread Overview Takeaways")}
            {render_footer(ctx, 2, total, "Visual Tarot Spread")}
        </div>
    </div>
    """

    deep_cards_html = "".join(
        f"<div class='mr-card' style='margin-bottom:8px; border-left:3.5px solid var(--hdr-col);'>"
        f"<div style='display:flex; justify-content:space-between; margin-bottom:4px;'>"
        f"<strong style='font-size:12.6px; color:var(--hdr-col);'>{esc(pos_labels[i] if i < len(pos_labels) else f'Card {i+1}')}: {esc(c.get('name'))} ({esc(c.get('orientation'))})</strong>"
        f"<span class='mr-badge mr-badge-high'>Yes/No Lean: {esc(c.get('yes_no', 'Reflect'))}</span></div>"
        f"<div style='font-size:10.6px; color:var(--text-main); line-height:1.42;'>"
        f"<strong>General Message:</strong> {esc(c.get('general_meaning'))}<br>"
        f"<strong>Love &amp; Harmony:</strong> {esc(c.get('love_meaning'))}<br>"
        f"<strong>Career &amp; Direction:</strong> {esc(c.get('career_meaning'))}"
        f"</div></div>"
        for i, c in enumerate(drawn[:4])
    )
    p3 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{querent_name} · Card-by-Card Deep Interpretation")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Archetypal Card Meanings</div>
            <h1 class="mr-page-h1">Card-by-Card Guidance: General, Love &amp; Career</h1>
            <div class="mr-page-sub">Detailed synthesis across every drawn position in your spread</div>
            {deep_cards_html}
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Tarot acts as a reflective mirror highlighting patterns present right now.",
                "Focus on actionable next steps suggested by your Career and General readings.",
                "Reversed guidance softens resistance when approached patiently rather than forcefully.",
                "Pair reflective clarity with calm communication across personal relationships.",
            ], "Reading Integration Takeaways")}
            {render_footer(ctx, 3, total, "Deep Card Interpretations")}
        </div>
    </div>
    """

    p4 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{querent_name} · Affirmation & Synthesis")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Closing Integration</div>
            <h1 class="mr-page-h1">Elemental Balance &amp; Daily Affirmation Guidance</h1>
            <div class="mr-page-sub">Translating symbolic Tarot wisdom into grounded everyday clarity</div>
            <div class="mr-card-accent" style="padding:14px 18px; margin-bottom:12px;">
                <strong style="color:var(--hdr-col); font-size:13px;">Closing Intention for {esc(querent_name)}</strong>
                <div style="font-size:11.4px; margin-top:6px; line-height:1.5;">
                    “I welcome clarity from {esc(drawn[0].get('name', 'the spread') if drawn else 'within')}, release unnecessary hesitation, and take steady, thoughtful steps aligned with my values.”
                </div>
            </div>
            <div class="mr-card">
                <strong style="font-size:12.2px;">How to Revisit This Spread</strong>
                <div style="font-size:11px; color:var(--text-muted); margin-top:4px; line-height:1.48;">
                    Wait at least 14–30 days before re-drawing on the exact same question so decisions and real-world circumstances have room to unfold naturally.
                </div>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Spread completed for {querent_name} on {today_str}.",
                "Use intuitive insight alongside practical judgment for financial or legal matters.",
                "Journal any concrete action triggered by the Present Reality card.",
                f"Reading Reference ID: {doc_id}",
            ], "Closing Summary")}
            {render_footer(ctx, 4, total, "Tarot Affirmation & Guidance")}
        </div>
    </div>
    """
    return _wrap(ctx, f"Tarot Reading — {querent_name}", [p1, p2, p3, p4])


# ============================================================================
# 5. PANCHANG & MUHURAT ALMANAC PDF (4 A4 PAGES)
# ============================================================================
def build_panchang_html(
    date_str: Optional[str] = None, lat: float = 28.6139, lon: float = 77.2090,
    tz: float = 5.5, place: str = "Location", lang: str = "en",
    branding: Optional[Dict[str, Any]] = None,
) -> str:
    ctx = prepare_design_ctx(branding)
    total = 4
    target_date = date_str or datetime.now().strftime("%d/%m/%Y")
    pan = calculate_panchang(target_date, "06:00", lat, lon, tz, lang=lang)["response"]
    hora_res = calculate_hora(target_date, "06:00", lat, lon, tz, lang=lang)["response"]
    chog_res = calculate_choghadiya(target_date, "06:00", lat, lon, tz, lang=lang)["response"]
    adv = pan.get("advanced_details", {})
    doc_id = "PAN-" + hashlib.md5(f"{target_date}{lat}{lon}".encode()).hexdigest()[:8].upper()

    tithi_n = pan.get("tithi", {}).get("name", "-")
    nak_n = pan.get("nakshatra", {}).get("name", "-")
    yoga_n = pan.get("yoga", {}).get("name", "-")
    kar_n = pan.get("karana", {}).get("name", "-")

    p1 = render_cover_page(
        ctx,
        invocation="॥ Sacred Vedic Panchang · Muhurat, Hora & Choghadiya Almanac ॥",
        title=f"DAILY PANCHANG & MUHURAT ALMANAC ({target_date})",
        motto="Synchronizing auspicious beginnings, commerce, and rituals with celestial timing.",
        triple_pills=[("Tithi", tithi_n), ("Nakshatra", nak_n), ("Yoga", yoga_n)],
        prepared_label="Sacred Celestial Almanac For",
        subject_name=f"{place} · {target_date}",
        meta_pairs=[
            ("Calendar Date", target_date),
            ("Day (Vaar)", str(pan.get("day", {}).get("name", "-"))),
            ("Coordinates", f"{lat:.2f}, {lon:.2f}"),
            ("Timezone", f"UTC+{tz}"),
            ("Sunrise / Sunset", f"{adv.get('sun_rise', '-')} / {adv.get('sun_set', '-')}"),
            ("Moonrise / Masa", f"{adv.get('moon_rise', '-')} · {adv.get('masa', {}).get('amanta_name', '-')}"),
        ],
        highlight_pills=[
            ("Abhijit", str(adv.get("abhijit_muhurta", {}).get("start", "-")) + "–" + str(adv.get("abhijit_muhurta", {}).get("end", "-"))),
            ("Rahu Kaal", str(pan.get("rahukaal", "-"))),
            ("Ayanamsha", f"{float(pan.get('ayanamsa', {}).get('value', 24.0) if isinstance(pan.get('ayanamsa'), dict) else 24.0):.2f}°"),
        ],
        executive_heading="Almanac Overview",
        executive_summary=f"{target_date} combines {tithi_n} Tithi, {nak_n} Nakshatra, and {yoga_n} Yoga with full 24-Hora & Choghadiya windows.",
        doc_id=doc_id,
        total_pages=total,
    )

    p2 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{place} · Five-Limb Panchang & Muhurat")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Panchang &amp; Muhurat Windows</div>
            <h1 class="mr-page-h1">Five Limbs (Panchang) &amp; Auspicious/Inauspicious Periods</h1>
            <div class="mr-page-sub">Astronomical transitions calculated for {esc(place)} ({lat:.2f}, {lon:.2f}) on {esc(target_date)}</div>
            <div class="mr-grid-4col">
                <div class="mr-card" style="text-align:center;"><div style="font-size:9.5px; color:#8C7B6B; font-weight:700;">TITHI</div><div style="font-weight:800; color:var(--hdr-col);">{esc(tithi_n)}</div><div style="font-size:9.5px;">Ends: {esc(pan.get('tithi', {}).get('end', '-'))}</div></div>
                <div class="mr-card" style="text-align:center;"><div style="font-size:9.5px; color:#8C7B6B; font-weight:700;">NAKSHATRA</div><div style="font-weight:800; color:#047857;">{esc(nak_n)}</div><div style="font-size:9.5px;">Ends: {esc(pan.get('nakshatra', {}).get('end', '-'))}</div></div>
                <div class="mr-card" style="text-align:center;"><div style="font-size:9.5px; color:#8C7B6B; font-weight:700;">YOGA</div><div style="font-weight:800; color:var(--acc-col);">{esc(yoga_n)}</div><div style="font-size:9.5px;">Ends: {esc(pan.get('yoga', {}).get('end', '-'))}</div></div>
                <div class="mr-card" style="text-align:center;"><div style="font-size:9.5px; color:#8C7B6B; font-weight:700;">KARANA</div><div style="font-weight:800;">{esc(kar_n)}</div><div style="font-size:9.5px;">Ends: {esc(pan.get('karana', {}).get('end', '-'))}</div></div>
            </div>
            <table class="mr-kundali-table" style="font-size:10.6px; margin-top:12px;">
                <thead><tr><th style="text-align:left;">Muhurat / Kaal Window</th><th>Timing Span</th><th style="text-align:left;">Traditional Usage</th></tr></thead>
                <tbody>
                    <tr><td style="font-weight:700; color:#047857;">Abhijit Muhurat (Auspicious)</td><td style="text-align:center;">{esc(adv.get('abhijit_muhurta', {}).get('start', '-'))} – {esc(adv.get('abhijit_muhurta', {}).get('end', '-'))}</td><td>Favorable for launching ventures, signings, and auspicious travel.</td></tr>
                    <tr><td style="font-weight:700; color:#B91C1C;">Rahu Kaal (Avoid New Starts)</td><td style="text-align:center;">{esc(pan.get('rahukaal', '-'))}</td><td>Reserve for routine admin or spiritual reflection; avoid major contracts.</td></tr>
                    <tr><td style="font-weight:700; color:#D97706;">Gulika Kaal</td><td style="text-align:center;">{esc(pan.get('gulika', '-'))}</td><td>Repeating planetary cycle; better for routine continuity than fresh risk.</td></tr>
                    <tr><td style="font-weight:700; color:#D97706;">Yamaganda Kaal</td><td style="text-align:center;">{esc(pan.get('yamakanta', '-'))}</td><td>Pause critical negotiations; complete ongoing scheduled duties calmly.</td></tr>
                </tbody>
            </table>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                f"Sunrise anchors daily ritual clocks at {adv.get('sun_rise', '-')} local time.",
                "Abhijit Muhurat offers prime midday solar uplift for key launches.",
                "Avoid Rahu Kaal and Yamaganda for irreversible financial commitments.",
                "Pair Nakshatra qualities with Hora planetary rulers on Page 3.",
            ], "Muhurat Selection Takeaways")}
            {render_footer(ctx, 2, total, "Five-Limb Panchang & Muhurat")}
        </div>
    </div>
    """

    h_rows = "".join(
        f"<tr><td style='font-weight:700; color:var(--hdr-col);'>{'Day' if i < 12 else 'Night'} #{(i % 12) + 1}: {esc(h.get('hora'))}</td>"
        f"<td style='text-align:center; font-size:9.5px;'>{esc(str(h.get('start', ''))[-11:])} – {esc(str(h.get('end', ''))[-11:])}</td>"
        f"<td style='font-size:9.6px;'>{esc(h.get('benefits', '-'))}</td></tr>"
        for i, h in enumerate((hora_res.get("horas") or [])[:24])
    )
    p3 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{target_date} · Complete 24-Hora Planetary Timetable")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Planetary Hours (24 Horas)</div>
            <h1 class="mr-page-h1">Sunrise-to-Sunrise 24-Hora Planetary Timetable</h1>
            <div class="mr-page-sub">Twelve Day Horas and Twelve Night Horas calculated from exact local Sunrise/Sunset</div>
            <table class="mr-kundali-table" style="font-size:9.3px;">
                <thead><tr><th style="text-align:left; width:24%;">Hora Lord</th><th style="width:24%;">Window</th><th style="text-align:left;">Best Suited Activities</th></tr></thead>
                <tbody>{h_rows}</tbody>
            </table>
        </div>
        <div class="mr-page-bottom-pin">
            {render_footer(ctx, 3, total, "24-Hora Timetable")}
        </div>
    </div>
    """

    def _ch_rows(lst: List[Dict[str, Any]], phase: str) -> str:
        out = []
        for item in lst:
            tp = item.get("type", "Good")
            col = "#047857" if "Best" in tp or "Good" in tp or "Gain" in tp else ("#B91C1C" if "Bad" in tp or "Evil" in tp else "#D97706")
            out.append(
                f"<tr><td style='font-weight:700;'>{esc(phase)} · {esc(item.get('muhurat'))}</td>"
                f"<td style='text-align:center; font-size:9.8px;'>{esc(str(item.get('start', ''))[-11:])} – {esc(str(item.get('end', ''))[-11:])}</td>"
                f"<td style='color:{col}; font-weight:700; text-align:center;'>{esc(tp)}</td></tr>"
            )
        return "".join(out)

    p4 = f"""
    <div class="mr-page">
        {render_header(ctx, f"{target_date} · Day & Night Choghadiya")}
        <div class="mr-page-body">
            <div class="mr-tag-pill">Day &amp; Night Choghadiya Grid</div>
            <h1 class="mr-page-h1">8 Day &amp; 8 Night Choghadiya Periods</h1>
            <div class="mr-page-sub">Quick Vedic timing guide (Amrit/Shubh/Labh auspicious vs Rog/Kaal/Udveg cautionary)</div>
            <div class="mr-grid-2col">
                <table class="mr-kundali-table" style="font-size:9.8px;">
                    <thead><tr><th style="text-align:left;">Day Choghadiya</th><th>Span</th><th>Nature</th></tr></thead>
                    <tbody>{_ch_rows(chog_res.get('day', []), 'Day')}</tbody>
                </table>
                <table class="mr-kundali-table" style="font-size:9.8px;">
                    <thead><tr><th style="text-align:left;">Night Choghadiya</th><th>Span</th><th>Nature</th></tr></thead>
                    <tbody>{_ch_rows(chog_res.get('night', []), 'Night')}</tbody>
                </table>
            </div>
        </div>
        <div class="mr-page-bottom-pin">
            {render_bottom_synthesis([
                "Amrit (Nectar), Shubh (Auspicious), and Labh (Gain) suit commerce, travel, and key starts.",
                "Char (Dynamic) supports movement and transit; reserve Rog/Kaal for routine work.",
                f"Almanac computed for {place} on {target_date}.",
                f"Reference ID: {doc_id}",
            ], "Choghadiya Almanac Takeaways")}
            {render_footer(ctx, 4, total, "Choghadiya & Daily Guidance")}
        </div>
    </div>
    """
    return _wrap(ctx, f"Panchang Almanac — {target_date}", [p1, p2, p3, p4])
