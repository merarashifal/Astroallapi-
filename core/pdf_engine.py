"""
MeraRashifal Universal PDF Report Generation Engine
===================================================
Produces publication-grade, beautifully formatted PDF astrology reports:
- Basic Horoscope / Kundli PDF
- Medium Horoscope PDF
- Large / Comprehensive Horoscope PDF
- Matchmaking / Kundli Milan PDF
- Varshapal / Annual Horoscope PDF
- Western Natal Horoscope PDF
- Tarot Reading PDF
- Daily & Monthly Panchang PDF

Built using ReportLab and vector SVG rendering via svglib.
"""

import html as html_lib
import io
import os
import uuid
import datetime
from typing import Dict, Any, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable,
    Image as RLImage,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from svglib.svglib import svg2rlg

from core.pdf_branding import resolve_brand_logo_image, sanitize_pdf_branding
from core.mr_pdf_renderer import render_html_to_pdf_bytes
from core.mr_pdf_kundli import (
    build_basic_horoscope_html,
    build_medium_horoscope_html,
    build_large_horoscope_html,
)
from core.mr_pdf_specialized import (
    build_matching_html,
    build_varshapal_html,
    build_western_horoscope_html,
    build_tarot_reading_html,
    build_panchang_html,
)
from core.mr_pdf_extra import (
    build_palmistry_html,
    build_numerology_html,
    build_dasha_report_html,
    build_dosha_report_html,
    build_monthly_horoscope_html,
)

import logging as _logging
_pdf_logger = _logging.getLogger("pdf_engine")


def _try_render_sovereign(builder_fn, *args, **kwargs) -> Optional[bytes]:
    try:
        html_doc = builder_fn(*args, **kwargs)
        return render_html_to_pdf_bytes(html_doc)
    except Exception as exc:
        _pdf_logger.warning("Sovereign Chromium PDF render fallback to ReportLab: %s", exc)
        return None

# Core astrological calculators
from core.planets import calculate_planet_details
from core.panchang import calculate_panchang
from core.charts import generate_chart_svg
from core.dashas import calculate_vimshottari_timeline, get_current_dasha_details
from core.doshas import check_manglik_dosha, check_kaalsarp_dosha
from core.pitra import check_pitra_dosha
from core.sadesati import calculate_sade_sati
from core.ashtakvarga import calculate_ashtakvarga
from core.shadbala import calculate_shadbala
from core.friendship import calculate_planetary_friendship
from core.kp import calculate_kp_houses, calculate_kp_planets
from core.yogas import calculate_yoga_list
from core.recommendations import calculate_gem_suggestion, calculate_rudraksh_suggestion
from core.matching import calculate_ashtakoot_matching
from core.extended_kundli import calculate_varshapal_details
from core.choghadiya import calculate_choghadiya
from core.western import (
    calculate_western_planets, calculate_western_cusps, calculate_western_aspects,
    generate_western_natal_chart
)
from core.tarot import tarot_daily, tarot_three_card
from core.tarot_data import TAROT_DECK

# Color Palette Constants
NAVY = colors.HexColor('#1B365D')
GOLD = colors.HexColor('#B8860B')
CRIMSON = colors.HexColor('#8B1E3F')
SLATE_DARK = colors.HexColor('#2C3E50')
SLATE_LIGHT = colors.HexColor('#F8F9FA')
BORDER_COLOR = colors.HexColor('#E2E8F0')
TEXT_MUTED = colors.HexColor('#64748B')
WHITE = colors.HexColor('#FFFFFF')
GREEN_PASS = colors.HexColor('#16A34A')
RED_ALERT = colors.HexColor('#DC2626')


def _build_pdf_theme(branding: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    cfg = sanitize_pdf_branding(branding)
    return {
        **cfg,
        "bg_col": colors.HexColor(cfg["bg_color"]),
        "card_bg_col": colors.HexColor(cfg["card_bg_color"]),
        "header_col": colors.HexColor(cfg["header_color"]),
        "header_text_col": colors.HexColor(cfg["header_text_color"]),
        "accent_col": colors.HexColor(cfg["accent_color"]),
        "text_col": colors.HexColor(cfg["text_color"]),
        "border_col": BORDER_COLOR,
        "muted_col": TEXT_MUTED,
    }


def make_branded_canvas_class(theme: Dict[str, Any], report_title: str = "Astrological Report"):
    class BrandedNumberedCanvas(canvas.Canvas):
        """Two-pass ReportLab canvas supporting page background fill and branded header/footer."""

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._saved_page_states = []
            self._draw_page_bg()

        def _startPage(self):
            super()._startPage()
            self._draw_page_bg()

        def _draw_page_bg(self):
            if theme["bg_color"] != "#FFFFFF":
                self.saveState()
                self.setFillColor(theme["bg_col"])
                self.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
                self.restoreState()

        def showPage(self):
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            num_pages = len(self._saved_page_states)
            for state in self._saved_page_states:
                self.__dict__.update(state)
                self.draw_decorations(num_pages)
                super().showPage()
            super().save()

        def draw_decorations(self, total_pages: int):
            self.saveState()
            hf = theme["header_font_spec"]
            tf = theme["text_font_spec"]

            self.setFont(hf["bold"], 8)
            self.setFillColor(theme["header_col"])
            self.drawString(36, 808, report_title[:68])

            top_right = (theme.get("company_name") or "Astrological Report").strip()
            self.setFont(tf["italic"], 7.5)
            self.setFillColor(TEXT_MUTED)
            self.drawRightString(559, 808, top_right[:54])

            self.setStrokeColor(theme["accent_col"])
            self.setLineWidth(1.0)
            self.line(36, 802, 559, 802)

            self.setStrokeColor(BORDER_COLOR)
            self.setLineWidth(0.6)
            self.line(36, 38, 559, 38)

            self.setFont(tf["regular"], 7.5)
            self.setFillColor(TEXT_MUTED)
            footer_left = (theme.get("footer_text") or "").strip()
            if not footer_left:
                cname = (theme.get("company_name") or "").strip()
                footer_left = f"Strictly Confidential | {cname}" if cname else "Strictly Confidential & Personalised Astrological Guidance"
            self.drawString(36, 26, footer_left[:85])
            self.drawRightString(559, 26, f"Page {self._pageNumber} of {total_pages}")
            self.restoreState()

    return BrandedNumberedCanvas


def get_pdf_styles(theme: Optional[Dict[str, Any]] = None):
    """Builds a typography and color stylesheet parameterized by the white-label brand theme."""
    t = theme or _build_pdf_theme(None)
    hf = t["header_font_spec"]
    tf = t["text_font_spec"]
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        'BrandTitle',
        parent=styles['Normal'],
        fontName=hf['bold'],
        fontSize=12.5,
        leading=15,
        textColor=t['header_col'],
    ))

    styles.add(ParagraphStyle(
        'BrandMeta',
        parent=styles['Normal'],
        fontName=tf['regular'],
        fontSize=7.5,
        leading=10.5,
        textColor=TEXT_MUTED,
        alignment=2,
    ))

    styles.add(ParagraphStyle(
        'ReportMainTitle',
        parent=styles['Normal'],
        fontName=hf['bold'],
        fontSize=18,
        leading=22,
        textColor=t['header_col'],
        alignment=1,
        spaceAfter=4
    ))

    styles.add(ParagraphStyle(
        'ReportSubtitle',
        parent=styles['Normal'],
        fontName=tf['italic'],
        fontSize=10,
        leading=13,
        textColor=t['accent_col'],
        alignment=1,
        spaceAfter=12
    ))

    styles.add(ParagraphStyle(
        'SectionHeader',
        parent=styles['Normal'],
        fontName=hf['bold'],
        fontSize=11,
        leading=15,
        textColor=t['header_col'],
        spaceBefore=10,
        spaceAfter=6
    ))

    styles.add(ParagraphStyle(
        'TableHeader',
        parent=styles['Normal'],
        fontName=hf['bold'],
        fontSize=8,
        leading=10,
        textColor=t['header_text_col'],
        alignment=1
    ))

    styles.add(ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName=tf['regular'],
        fontSize=7.5,
        leading=9.5,
        textColor=t['text_col'],
        alignment=1
    ))

    styles.add(ParagraphStyle(
        'TableCellLeft',
        parent=styles['Normal'],
        fontName=tf['regular'],
        fontSize=7.5,
        leading=9.5,
        textColor=t['text_col'],
        alignment=0
    ))

    styles.add(ParagraphStyle(
        'TableCellBold',
        parent=styles['Normal'],
        fontName=hf['bold'],
        fontSize=7.5,
        leading=9.5,
        textColor=t['header_col'],
        alignment=1
    ))

    styles.add(ParagraphStyle(
        'InfoKey',
        parent=styles['Normal'],
        fontName=hf['bold'],
        fontSize=8,
        leading=10,
        textColor=t['header_col']
    ))

    styles.add(ParagraphStyle(
        'InfoVal',
        parent=styles['Normal'],
        fontName=tf['regular'],
        fontSize=8,
        leading=10,
        textColor=t['text_col']
    ))

    styles.add(ParagraphStyle(
        'BadgeSuccess',
        parent=styles['Normal'],
        fontName=hf['bold'],
        fontSize=8,
        leading=10,
        textColor=GREEN_PASS,
        alignment=1
    ))

    styles.add(ParagraphStyle(
        'BadgeAlert',
        parent=styles['Normal'],
        fontName=hf['bold'],
        fontSize=8,
        leading=10,
        textColor=RED_ALERT,
        alignment=1
    ))

    styles._brand_theme = t  # type: ignore[attr-defined]
    return styles


def _new_report_doc(buf: io.BytesIO, report_title: str, branding: Optional[Dict[str, Any]] = None):
    theme = _build_pdf_theme(branding)
    styles = get_pdf_styles(theme)
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=36, rightMargin=36, topMargin=46, bottomMargin=44)
    story: List[Any] = []

    logo_info = resolve_brand_logo_image(theme)
    cname = html_lib.escape(theme.get("company_name") or "")
    tagline = html_lib.escape(theme.get("tagline") or "")
    contact_bits = [html_lib.escape(v) for v in (theme.get("website"), theme.get("email"), theme.get("phone"), theme.get("address")) if v]

    if logo_info or cname or tagline or contact_bits:
        left_cells = []
        if logo_info:
            l_path, l_w, l_h = logo_info
            left_cells.append(RLImage(l_path, width=l_w, height=l_h))
        brand_lines = []
        if cname:
            brand_lines.append(f"<b>{cname}</b>")
        if tagline:
            brand_lines.append(f"<font size='8' color='{theme['accent_color']}'>{tagline}</font>")
        if brand_lines:
            left_cells.append(Paragraph("<br/>".join(brand_lines), styles['BrandTitle']))

        if len(left_cells) == 2:
            left_block = Table([[left_cells[0], left_cells[1]]], colWidths=[logo_info[1] + 8, max(120, 290 - logo_info[1])])
            left_block.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('LEFTPADDING', (0, 0), (-1, -1), 0),
                ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                ('TOPPADDING', (0, 0), (-1, -1), 0),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
            ]))
        elif len(left_cells) == 1:
            left_block = left_cells[0]
        else:
            left_block = Paragraph("", styles['BrandTitle'])

        right_html = "<br/>".join(contact_bits)
        right_block = Paragraph(right_html, styles['BrandMeta']) if right_html else Paragraph("", styles['BrandMeta'])
        hdr_tbl = Table([[left_block, right_block]], colWidths=[315, 208])
        hdr_tbl.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(hdr_tbl)
        story.append(HRFlowable(width="100%", thickness=1.0, color=theme["accent_col"]))
        story.append(Spacer(1, 8))

    canvas_cls = make_branded_canvas_class(theme, report_title=report_title)
    return doc, styles, theme, story, canvas_cls


def svg_to_drawing(svg_text: str, target_width: float, target_height: float):
    """Converts pure SVG markup into a scaled ReportLab Drawing flowable."""
    try:
        drawing = svg2rlg(io.BytesIO(svg_text.encode('utf-8')))
        if drawing is None:
            return Spacer(1, 10)
        sx = target_width / drawing.width
        sy = target_height / drawing.height
        drawing.width = target_width
        drawing.height = target_height
        drawing.scale(sx, sy)
        return drawing
    except Exception as e:
        print(f"Error converting SVG to Drawing: {e}")
        return Spacer(1, 10)


def create_section_banner(title: str, styles):
    """Creates a distinct colored ribbon banner for major report sections."""
    theme = getattr(styles, "_brand_theme", None)
    bg_col = theme["header_col"] if theme else NAVY
    t = Table([[Paragraph(f"<b>{title.upper()}</b>", styles['TableHeader'])]], colWidths=[523])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), bg_col),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    return t


def create_key_value_table(pairs: List[tuple], styles, cols=4):
    """Creates a neat 2 or 4 column metadata grid (Key: Value)."""
    theme = getattr(styles, "_brand_theme", None)
    card_bg = theme["card_bg_col"] if theme else SLATE_LIGHT
    table_data = []
    if cols == 4:
        for i in range(0, len(pairs), 2):
            k1, v1 = pairs[i]
            k2, v2 = pairs[i+1] if i+1 < len(pairs) else ("", "")
            table_data.append([
                Paragraph(f"<b>{k1}</b>", styles['InfoKey']),
                Paragraph(str(v1), styles['InfoVal']),
                Paragraph(f"<b>{k2}</b>", styles['InfoKey']),
                Paragraph(str(v2), styles['InfoVal'])
            ])
        t = Table(table_data, colWidths=[100, 161, 100, 162])
    else:
        for k, v in pairs:
            table_data.append([
                Paragraph(f"<b>{k}</b>", styles['InfoKey']),
                Paragraph(str(v), styles['InfoVal'])
            ])
        t = Table(table_data, colWidths=[160, 363])

    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), card_bg),
        ('BOX', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.3, BORDER_COLOR),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
    ]))
    return t


def create_styled_table(headers: List[str], rows: List[List[Any]], col_widths: List[float], styles):
    """Builds an alternating-row styled data table."""
    theme = getattr(styles, "_brand_theme", None)
    hdr_bg = theme["header_col"] if theme else NAVY
    even_bg = theme["bg_col"] if theme else WHITE
    odd_bg = theme["card_bg_col"] if theme else SLATE_LIGHT
    table_data = [[Paragraph(f"<b>{h}</b>", styles['TableHeader']) for h in headers]]
    for r in rows:
        row_cells = []
        for c in r:
            if isinstance(c, Paragraph):
                row_cells.append(c)
            elif isinstance(c, str):
                row_cells.append(Paragraph(c, styles['TableCell']))
            else:
                row_cells.append(Paragraph(str(c), styles['TableCell']))
        table_data.append(row_cells)

    t = Table(table_data, colWidths=col_widths)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), hdr_bg),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [even_bg, odd_bg]),
        ('GRID', (0,0), (-1,-1), 0.4, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 3),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
    ]))
    return t
def extract_planet_table_rows(planets_resp: dict) -> list:
    """Extracts cleanly formatted table rows for planetary positions."""
    rows = []
    for k in ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]:
        if k in planets_resp:
            p = planets_resp[k]
            deg_val = p.get("local_degree", 0.0)
            deg_fmt = f"{int(deg_val)}° {int((deg_val % 1) * 60)}'"
            
            nak = p.get("nakshatra")
            if isinstance(nak, dict):
                nak_name = nak.get("name", "-")
                nak_pada = nak.get("pada", "-")
                nak_lord = nak.get("lord", "-")
            else:
                nak_name = str(nak) if nak else "-"
                nak_pada = str(p.get("nakshatra_pada", "-"))
                nak_lord = str(p.get("nakshatra_lord", "-"))

            zod_name = p.get("zodiac") or p.get("sign") or (p.get("rasi", {}).get("name") if isinstance(p.get("rasi"), dict) else "-")
            is_comb = p.get("is_combust", p.get("combust", False))
            rows.append([
                p.get("full_name", ""),
                zod_name,
                p.get("house", "-"),
                deg_fmt,
                "Yes" if p.get("retro", False) else "Direct",
                "Yes" if is_comb else "No",
                str(nak_name),
                str(nak_pada),
                str(nak_lord)
            ])
    return rows


# ============================================================================
# 1. BASIC HOROSCOPE PDF GENERATOR
# ============================================================================
def generate_basic_horoscope_pdf(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    name: str = "Native", gender: str = "Unspecified", place: str = "Location",
    style: str = "north", lang: str = "en", branding: Optional[Dict[str, Any]] = None
) -> bytes:
    """Generates 5-page Sovereign Basic Kundli PDF matching MeraRashifal design & white-label branding."""
    rendered = _try_render_sovereign(build_basic_horoscope_html, dob, tob, lat, lon, tz, name, gender, place, style, lang, branding)
    if rendered:
        return rendered
    buf = io.BytesIO()
    doc, styles, theme, story, canvas_cls = _new_report_doc(buf, f"Vedic Horoscope Report — {name}", branding)

    story.append(Paragraph(f"Vedic Horoscope (Kundali) Report", styles['ReportMainTitle']))
    story.append(Paragraph(f"Prepared for: <b>{name}</b> | Born on: {dob} at {tob} | {place}", styles['ReportSubtitle']))
    story.append(Spacer(1, 4))

    panchang_data = calculate_panchang(dob, tob, lat, lon, tz, lang).get("response", {})
    tithi_name = panchang_data.get("tithi", {}).get("name", "N/A")
    nak_name = panchang_data.get("nakshatra", {}).get("name", "N/A")
    yoga_name = panchang_data.get("yoga", {}).get("name", "N/A")
    karana_name = panchang_data.get("karana", {}).get("name", "N/A")
    vara_name = panchang_data.get("day", {}).get("name", "N/A")

    story.append(create_section_banner("Avakhada Chakra & Birth Details", styles))
    birth_pairs = [
        ("Full Name", name), ("Gender", gender.capitalize()),
        ("Date of Birth", dob), ("Time of Birth", tob),
        ("Latitude", f"{lat:.4f}°"), ("Longitude", f"{lon:.4f}°"),
        ("Timezone", f"UTC +{tz}"), ("Ayanamsha", "Lahiri (Chitra Paksha)"),
        ("Vedic Weekday", vara_name), ("Birth Tithi", tithi_name),
        ("Birth Nakshatra", nak_name), ("Yoga / Karana", f"{yoga_name} / {karana_name}")
    ]
    story.append(create_key_value_table(birth_pairs, styles, cols=4))
    story.append(Spacer(1, 8))

    story.append(create_section_banner(f"Planetary Charts ({style.capitalize()} Indian Layout)", styles))
    story.append(Spacer(1, 4))
    
    d1_svg = generate_chart_svg(dob, tob, lat, lon, tz, "D1", style, theme["chart_hex"], lang)
    d9_svg = generate_chart_svg(dob, tob, lat, lon, tz, "D9", style, theme["chart_hex"], lang)

    draw_d1 = svg_to_drawing(d1_svg, 220, 220)
    draw_d9 = svg_to_drawing(d9_svg, 220, 220)

    chart_table = Table([
        [Paragraph("<b>Lagna Kundali (D1 Rasi)</b>", styles['TableCellBold']),
         Paragraph("<b>Navamsha Kundali (D9)</b>", styles['TableCellBold'])],
        [draw_d1, draw_d9]
    ], colWidths=[261, 262])
    chart_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))
    story.append(chart_table)
    story.append(Spacer(1, 10))

    # Page 2: Planetary Positions & Vimshottari Mahadasha
    story.append(PageBreak())

    story.append(create_section_banner("Planetary Positions & Astronomical Details", styles))
    story.append(Spacer(1, 4))

    planets_resp = calculate_planet_details(dob, tob, lat, lon, tz, lang).get("response", {})
    p_headers = ["Planet", "Sign", "House", "Degree", "Retrograde", "Combust", "Nakshatra", "Pada", "Lord"]
    p_widths = [65, 60, 40, 60, 55, 50, 75, 45, 73]
    p_rows = extract_planet_table_rows(planets_resp)
    story.append(create_styled_table(p_headers, p_rows, p_widths, styles))
    story.append(Spacer(1, 10))

    story.append(create_section_banner("Vimshottari Mahadasha Periods (120-Year Lifecycle)", styles))
    story.append(Spacer(1, 4))

    dashas_resp = calculate_vimshottari_timeline(dob, tob, lat, lon, tz).get("response", {})
    cur_dasha = get_current_dasha_details(dob, tob, lat, lon, tz).get("response", {})
    cur_lord = cur_dasha.get("order_of_dashas", {}).get("major", {}).get("key", "N/A")
    cur_end = cur_dasha.get("order_of_dashas", {}).get("major", {}).get("end", "N/A")
    if "GMT" in str(cur_end):
        cur_end = str(cur_end).split("GMT")[0].strip()

    d_headers = ["Maha Dasha Lord", "Start Date", "End Date", "Total Duration", "Current Status"]
    d_widths = [110, 105, 105, 100, 103]
    d_rows = []
    
    for item in dashas_resp.get("timeline", []):
        lord = item.get("planet", "")
        is_cur = (lord == cur_lord)
        status_txt = Paragraph(f"<b>ACTIVE</b>", styles['BadgeSuccess']) if is_cur else Paragraph("Past/Future", styles['TableCell'])
        d_rows.append([
            lord,
            item.get("start", ""),
            item.get("end", ""),
            f"{item.get('duration_years', '')} Years",
            status_txt
        ])
    story.append(create_styled_table(d_headers, d_rows, d_widths, styles))
    story.append(Spacer(1, 10))

    story.append(Table([[
        Paragraph(f"<b>CURRENT OPERATING CYCLE:</b> Currently undergoing <b>{cur_lord} Mahadasha</b> ending on <b>{cur_end}</b>. Plan major life milestones according to {cur_lord}'s planetary aspects and placement.", styles['TableCellLeft'])
    ]], colWidths=[523], style=[
        ('BACKGROUND', (0,0), (-1,-1), theme["card_bg_col"]),
        ('BOX', (0,0), (-1,-1), 1, theme["accent_col"]),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
    ]))

    doc.build(story, canvasmaker=canvas_cls)
    return buf.getvalue()


# ============================================================================
# 2. MEDIUM HOROSCOPE PDF GENERATOR
# ============================================================================
def generate_medium_horoscope_pdf(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    name: str = "Native", gender: str = "Unspecified", place: str = "Location",
    style: str = "north", lang: str = "en", branding: Optional[Dict[str, Any]] = None
) -> bytes:
    """Generates 12-page Sovereign Medium Kundli PDF matching MeraRashifal design & white-label branding."""
    rendered = _try_render_sovereign(build_medium_horoscope_html, dob, tob, lat, lon, tz, name, gender, place, style, lang, branding)
    if rendered:
        return rendered
    buf = io.BytesIO()
    doc, styles, theme, story, canvas_cls = _new_report_doc(buf, f"In-Depth Vedic Horoscope — {name}", branding)

    story.append(Paragraph(f"In-Depth Vedic Horoscope & Dosha Report", styles['ReportMainTitle']))
    story.append(Paragraph(f"Prepared for: <b>{name}</b> | Born on: {dob} at {tob} | {place}", styles['ReportSubtitle']))
    story.append(Spacer(1, 4))

    panchang_data = calculate_panchang(dob, tob, lat, lon, tz, lang).get("response", {})
    tithi_name = panchang_data.get("tithi", {}).get("name", "N/A")
    nak_name = panchang_data.get("nakshatra", {}).get("name", "N/A")
    yoga_name = panchang_data.get("yoga", {}).get("name", "N/A")
    karana_name = panchang_data.get("karana", {}).get("name", "N/A")
    vara_name = panchang_data.get("day", {}).get("name", "N/A")

    story.append(create_section_banner("Avakhada Chakra & Birth Details", styles))
    birth_pairs = [
        ("Full Name", name), ("Gender", gender.capitalize()),
        ("Date of Birth", dob), ("Time of Birth", tob),
        ("Latitude", f"{lat:.4f}°"), ("Longitude", f"{lon:.4f}°"),
        ("Timezone", f"UTC +{tz}"), ("Ayanamsha", "Lahiri (Chitra Paksha)"),
        ("Vedic Weekday", vara_name), ("Birth Tithi", tithi_name),
        ("Birth Nakshatra", nak_name), ("Yoga / Karana", f"{yoga_name} / {karana_name}")
    ]
    story.append(create_key_value_table(birth_pairs, styles, cols=4))
    story.append(Spacer(1, 8))

    story.append(create_section_banner(f"Planetary Charts ({style.capitalize()} Indian Layout)", styles))
    story.append(Spacer(1, 4))
    d1_svg = generate_chart_svg(dob, tob, lat, lon, tz, "D1", style, theme["chart_hex"], lang)
    d9_svg = generate_chart_svg(dob, tob, lat, lon, tz, "D9", style, theme["chart_hex"], lang)
    draw_d1 = svg_to_drawing(d1_svg, 220, 220)
    draw_d9 = svg_to_drawing(d9_svg, 220, 220)
    story.append(Table([[Paragraph("<b>Lagna Kundali (D1)</b>", styles['TableCellBold']), Paragraph("<b>Navamsha (D9)</b>", styles['TableCellBold'])], [draw_d1, draw_d9]], colWidths=[261, 262]))
    story.append(Spacer(1, 8))

    # Page 2: Planet Positions & Vimshottari Mahadashas
    story.append(PageBreak())
    story.append(create_section_banner("Planetary Positions & Astronomical Details", styles))
    story.append(Spacer(1, 4))
    planets_resp = calculate_planet_details(dob, tob, lat, lon, tz, lang).get("response", {})
    p_headers = ["Planet", "Sign", "House", "Degree", "Retrograde", "Combust", "Nakshatra", "Pada", "Lord"]
    p_widths = [65, 60, 40, 60, 55, 50, 75, 45, 73]
    p_rows = extract_planet_table_rows(planets_resp)
    story.append(create_styled_table(p_headers, p_rows, p_widths, styles))
    story.append(Spacer(1, 10))

    # Page 3: House Cusps & KP System
    story.append(PageBreak())
    story.append(create_section_banner("House Cusps (Bhava Sandhi) & KP Planetary Details", styles))
    story.append(Spacer(1, 4))

    kp_houses_data = calculate_kp_houses(dob, tob, lat, lon, tz).get("response", [])
    kp_h_headers = ["House", "Start Sign", "Degree", "Nakshatra", "Cusp Sub Lord", "Sub-Sub Lord"]
    kp_h_widths = [50, 95, 90, 95, 95, 98]
    kp_h_rows = []
    for h_info in kp_houses_data[:12]:
        kp_h_rows.append([
            f"House {h_info.get('house', '')}",
            h_info.get("start_rasi", ""),
            f"{h_info.get('global_start_degree', 0.0):.2f}°",
            h_info.get("start_nakshatra", ""),
            h_info.get("cusp_sub_lord", ""),
            h_info.get("cusp_sub_sub_lord", "")
        ])
    story.append(create_styled_table(kp_h_headers, kp_h_rows, kp_h_widths, styles))
    story.append(Spacer(1, 12))

    # Page 4: Dosha Analysis & Sade Sati
    story.append(PageBreak())
    story.append(create_section_banner("Comprehensive Dosha Analysis & Vedic Remedies", styles))
    story.append(Spacer(1, 4))

    mangal = check_manglik_dosha(dob, tob, lat, lon, tz).get("response", {})
    kaalsarp = check_kaalsarp_dosha(dob, tob, lat, lon, tz).get("response", {})
    pitra = check_pitra_dosha(dob, tob, lat, lon, tz).get("response", {})
    sadesati = calculate_sade_sati(dob, tob, lat, lon, tz).get("response", {})

    m_status = "Manglik Dosh Present" if mangal.get("is_dosha_present", False) else "Manglik Dosh Absent (Favourable)"
    k_status = f"Kaalsarp Present ({kaalsarp.get('dosha_type', 'Present')})" if kaalsarp.get("is_dosha_present", False) else "Kaalsarp Absent (Favourable)"
    p_status = "Pitra Dosh Present" if pitra.get("is_dosha_present", False) else "Pitra Dosh Absent (Favourable)"
    ss_type = sadesati.get("shani_period_type", "None")
    ss_status = f"Active ({ss_type})" if ss_type and ss_type != "No Sade Sati" else "Not Under Sade Sati"

    dosha_table_data = [
        [Paragraph("<b>Dosha / Astrological Factor</b>", styles['TableHeader']),
         Paragraph("<b>Status Assessment</b>", styles['TableHeader']),
         Paragraph("<b>Astrological Analysis & Remedial Recommendation</b>", styles['TableHeader'])],
        [
            Paragraph("<b>Manglik (Kuja) Dosha</b>", styles['TableCellBold']),
            Paragraph(m_status, styles['BadgeAlert'] if "Present" in m_status else styles['BadgeSuccess']),
            Paragraph(mangal.get("bot_response", "Mars placement evaluated. Remedies include Hanuman Chalisa and charity on Tuesdays."), styles['TableCellLeft'])
        ],
        [
            Paragraph("<b>Kaalsarp Dosha</b>", styles['TableCellBold']),
            Paragraph(k_status, styles['BadgeAlert'] if "Present" in k_status else styles['BadgeSuccess']),
            Paragraph(kaalsarp.get("bot_response", "Rahu-Ketu axis evaluated. Chanting Maha Mrityunjaya Mantra brings deep tranquility."), styles['TableCellLeft'])
        ],
        [
            Paragraph("<b>Pitra (Ancestral) Dosha</b>", styles['TableCellBold']),
            Paragraph(p_status, styles['BadgeAlert'] if "Present" in p_status else styles['BadgeSuccess']),
            Paragraph(pitra.get("bot_response", "Sun or 9th house afflictions evaluated. Performing Tarpan and honoring ancestors during Amavasya is auspicious."), styles['TableCellLeft'])
        ],
        [
            Paragraph("<b>Saturn Sade Sati Phase</b>", styles['TableCellBold']),
            Paragraph(ss_status, styles['BadgeAlert'] if "Active" in ss_status else styles['BadgeSuccess']),
            Paragraph(sadesati.get("bot_response", "Saturn transit relative to natal Moon. Lighting sesame oil lamp on Saturdays mitigates transit stress."), styles['TableCellLeft'])
        ]
    ]
    dt = Table(dosha_table_data, colWidths=[120, 140, 263])
    dt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), theme["header_col"]),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [theme["bg_col"], theme["card_bg_col"]])
    ]))
    story.append(dt)

    doc.build(story, canvasmaker=canvas_cls)
    return buf.getvalue()


# ============================================================================
# 3. LARGE / COMPREHENSIVE HOROSCOPE PDF GENERATOR
# ============================================================================
def generate_large_horoscope_pdf(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    name: str = "Native", gender: str = "Unspecified", place: str = "Location",
    style: str = "north", lang: str = "en", branding: Optional[Dict[str, Any]] = None
) -> bytes:
    """Generates 20-page Sovereign Comprehensive Kundli PDF matching MeraRashifal Edition design & white-label branding."""
    rendered = _try_render_sovereign(build_large_horoscope_html, dob, tob, lat, lon, tz, name, gender, place, style, lang, branding)
    if rendered:
        return rendered
    buf = io.BytesIO()
    doc, styles, theme, story, canvas_cls = _new_report_doc(buf, f"Comprehensive Vedic Horoscope — {name}", branding)

    story.append(Paragraph(f"Comprehensive Vedic Life Horoscope & Shodashvarga", styles['ReportMainTitle']))
    story.append(Paragraph(f"Complete Astrological Dossier for: <b>{name}</b> | Born: {dob} at {tob} | {place}", styles['ReportSubtitle']))
    story.append(Spacer(1, 4))

    panchang_data = calculate_panchang(dob, tob, lat, lon, tz, lang).get("response", {})
    tithi_name = panchang_data.get("tithi", {}).get("name", "N/A")
    nak_name = panchang_data.get("nakshatra", {}).get("name", "N/A")
    yoga_name = panchang_data.get("yoga", {}).get("name", "N/A")
    karana_name = panchang_data.get("karana", {}).get("name", "N/A")
    vara_name = panchang_data.get("day", {}).get("name", "N/A")

    story.append(create_section_banner("Avakhada Chakra & Astronomical Coordinates", styles))
    birth_pairs = [
        ("Full Name", name), ("Gender", gender.capitalize()),
        ("Date of Birth", dob), ("Time of Birth", tob),
        ("Latitude", f"{lat:.4f}°"), ("Longitude", f"{lon:.4f}°"),
        ("Timezone", f"UTC +{tz}"), ("Ayanamsha", "Lahiri (Chitra Paksha)"),
        ("Vedic Weekday", vara_name), ("Birth Tithi", tithi_name),
        ("Birth Nakshatra", nak_name), ("Yoga / Karana", f"{yoga_name} / {karana_name}")
    ]
    story.append(create_key_value_table(birth_pairs, styles, cols=4))
    story.append(Spacer(1, 8))

    story.append(create_section_banner(f"Primary Charts: Lagna (D1) & Navamsha (D9)", styles))
    story.append(Spacer(1, 4))
    d1_svg = generate_chart_svg(dob, tob, lat, lon, tz, "D1", style, theme["chart_hex"], lang)
    d9_svg = generate_chart_svg(dob, tob, lat, lon, tz, "D9", style, theme["chart_hex"], lang)
    draw_d1 = svg_to_drawing(d1_svg, 220, 220)
    draw_d9 = svg_to_drawing(d9_svg, 220, 220)
    story.append(Table([[Paragraph("<b>Lagna Kundali (D1)</b>", styles['TableCellBold']), Paragraph("<b>Navamsha (D9)</b>", styles['TableCellBold'])], [draw_d1, draw_d9]], colWidths=[261, 262]))
    story.append(Spacer(1, 8))

    # Page 2: Planet Positions
    story.append(PageBreak())
    story.append(create_section_banner("Complete Planetary Positions & Astronomical State", styles))
    story.append(Spacer(1, 4))
    planets_resp = calculate_planet_details(dob, tob, lat, lon, tz, lang).get("response", {})
    p_headers = ["Planet", "Sign", "House", "Degree", "Retrograde", "Combust", "Nakshatra", "Pada", "Lord"]
    p_widths = [65, 60, 40, 60, 55, 50, 75, 45, 73]
    p_rows = extract_planet_table_rows(planets_resp)
    story.append(create_styled_table(p_headers, p_rows, p_widths, styles))
    story.append(Spacer(1, 10))

    # Page 3: Key Divisional Charts Grid (D2, D3, D7, D10)
    story.append(PageBreak())
    story.append(create_section_banner("Key Divisional Charts (Shodashvarga Summary)", styles))
    story.append(Spacer(1, 4))

    d2_draw = svg_to_drawing(generate_chart_svg(dob, tob, lat, lon, tz, "D2", style, theme["chart_hex"], lang), 140, 140)
    d3_draw = svg_to_drawing(generate_chart_svg(dob, tob, lat, lon, tz, "D3", style, theme["chart_hex"], lang), 140, 140)
    d7_draw = svg_to_drawing(generate_chart_svg(dob, tob, lat, lon, tz, "D7", style, theme["chart_hex"], lang), 140, 140)
    d10_draw = svg_to_drawing(generate_chart_svg(dob, tob, lat, lon, tz, "D10", style, theme["chart_hex"], lang), 140, 140)

    div_grid = Table([
        [Paragraph("<b>Hora (D2) - Wealth</b>", styles['TableCellBold']), Paragraph("<b>Drekkana (D3) - Siblings</b>", styles['TableCellBold'])],
        [d2_draw, d3_draw],
        [Paragraph("<b>Saptamsha (D7) - Children</b>", styles['TableCellBold']), Paragraph("<b>Dashamsha (D10) - Career</b>", styles['TableCellBold'])],
        [d7_draw, d10_draw],
    ], colWidths=[261, 262])
    div_grid.setStyle(TableStyle([('ALIGN', (0,0), (-1,-1), 'CENTER'), ('VALIGN', (0,0), (-1,-1), 'MIDDLE')]))
    story.append(div_grid)
    story.append(Spacer(1, 10))

    # Page 4: Sarvashtakvarga Matrix
    story.append(PageBreak())
    story.append(create_section_banner("Ashtakvarga Strength Matrix (Bindu Totals by Sign/House)", styles))
    story.append(Spacer(1, 4))

    ashtak_resp = calculate_ashtakvarga(dob, tob, lat, lon, tz).get("response", {})
    totals = ashtak_resp.get("ashtakvarga_total", [28]*12)
    ash_headers = ["House", "Zodiac Sign", "Total Bindus (SAV)", "Strength Classification", "Life Domain Implication"]
    ash_widths = [60, 95, 95, 120, 153]
    ash_rows = []
    
    sign_names = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
    for i in range(12):
        pts = totals[i] if i < len(totals) else 28
        strength = "Excellent (30+)" if pts >= 30 else ("Average (25-29)" if pts >= 25 else "Challenging (<25)")
        desc = "Strong support and easy gains" if pts >= 30 else ("Steady normal results" if pts >= 25 else "Requires conscious discipline")
        ash_rows.append([f"House {i+1}", sign_names[i], f"{pts} Bindus", strength, desc])
    story.append(create_styled_table(ash_headers, ash_rows, ash_widths, styles))
    story.append(Spacer(1, 12))

    # Page 5: Yogas in the Kundali
    story.append(PageBreak())
    story.append(create_section_banner("Auspicious Yogas & Astrological Formations", styles))
    story.append(Spacer(1, 4))

    yogas_data = calculate_yoga_list(dob, tob, lat, lon, tz).get("response", {})
    yoga_headers = ["Yoga Name", "Planets Involved", "Life Effects & Manifestation"]
    yoga_widths = [130, 150, 243]
    yoga_rows = []
    
    yoga_list = yogas_data.get("yogas_list", [])
    for y in yoga_list[:6]:
        if isinstance(y, dict):
            y_name = y.get("yoga", "Vedic Yoga")
            y_planets = ", ".join(y.get("planets_involved", []))
            y_desc = y.get("meaning", "Auspicious life results.")
            yoga_rows.append([
                Paragraph(f"<b>{y_name}</b>", styles['TableCellBold']),
                Paragraph(str(y_planets), styles['TableCell']),
                Paragraph(str(y_desc), styles['TableCellLeft'])
            ])
    story.append(create_styled_table(yoga_headers, yoga_rows, yoga_widths, styles))
    story.append(Spacer(1, 12))

    # Page 6: Gemstones, Rudraksha & Remedies
    story.append(PageBreak())
    story.append(create_section_banner("Personalised Remedial Recommendations (Gems & Rudraksha)", styles))
    story.append(Spacer(1, 4))

    gem_data = calculate_gem_suggestion(dob, tob, lat, lon, tz).get("response", {})
    rud_data = calculate_rudraksh_suggestion(dob, tob, lat, lon, tz).get("response", {})

    gem_name = gem_data.get("gem", "Yellow Sapphire (Pukhraj)")
    gem_finger = gem_data.get("finger", "Index Finger")
    gem_metal = gem_data.get("metal", "Gold / Panchadhatu")
    gem_mantra = gem_data.get("mantra", "Chant ruling planet mantra 108 times")
    rud_name = rud_data.get("name", "5 Mukhi Rudraksha")

    gem_table_data = [
        [Paragraph("<b>Category</b>", styles['TableHeader']), Paragraph("<b>Recommended Remedy</b>", styles['TableHeader']), Paragraph("<b>Ruling Planet & Instructions</b>", styles['TableHeader'])],
        [Paragraph("<b>Lucky Gemstone</b>", styles['TableCellBold']), Paragraph(f"<b>{gem_name}</b>", styles['TableCellBold']), Paragraph(f"Wear on {gem_finger} set in {gem_metal}. {gem_mantra}.", styles['TableCellLeft'])],
        [Paragraph("<b>Sacred Rudraksha</b>", styles['TableCellBold']), Paragraph(f"<b>{rud_name}</b>", styles['TableCellBold']), Paragraph(rud_data.get("mukhi_description", "Harmonises mind and elevates spiritual protection."), styles['TableCellLeft'])],
    ]
    gt = Table(gem_table_data, colWidths=[120, 160, 243])
    gt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), theme["header_col"]),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [theme["bg_col"], theme["card_bg_col"]])
    ]))
    story.append(gt)

    doc.build(story, canvasmaker=canvas_cls)
    return buf.getvalue()


# ============================================================================
# 4. MATCHMAKING / KUNDLI MILAN PDF GENERATOR
# ============================================================================
def generate_matching_pdf(
    boy_dob: str, boy_tob: str, boy_lat: float, boy_lon: float,
    girl_dob: str, girl_tob: str, girl_lat: float, girl_lon: float,
    boy_tz: float = 5.5, boy_name: str = "Boy",
    girl_tz: float = 5.5, girl_name: str = "Girl",
    style: str = "north", lang: str = "en", branding: Optional[Dict[str, Any]] = None
) -> bytes:
    """Generates 10-page Sovereign Kundli Milan PDF matching MeraRashifal design & white-label branding."""
    rendered = _try_render_sovereign(
        build_matching_html,
        boy_dob, boy_tob, boy_lat, boy_lon, girl_dob, girl_tob, girl_lat, girl_lon,
        boy_tz, boy_name, girl_tz, girl_name, style, lang, branding,
    )
    if rendered:
        return rendered
    buf = io.BytesIO()
    doc, styles, theme, story, canvas_cls = _new_report_doc(buf, f"Kundli Matching — {boy_name} & {girl_name}", branding)

    story.append(Paragraph(f"Horoscope Matching (Kundli Milan) Report", styles['ReportMainTitle']))
    story.append(Paragraph(f"Compatibility Analysis between <b>{boy_name}</b> and <b>{girl_name}</b>", styles['ReportSubtitle']))
    story.append(Spacer(1, 4))

    story.append(create_section_banner("Comparative Birth & Astronomical Particulars", styles))
    b_pan = calculate_panchang(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, lang).get("response", {})
    g_pan = calculate_panchang(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, lang).get("response", {})

    comp_headers = ["Attribute", f"Groom: {boy_name}", f"Bride: {girl_name}"]
    comp_rows = [
        ["Date of Birth", boy_dob, girl_dob],
        ["Time of Birth", boy_tob, girl_tob],
        ["Birth Nakshatra", b_pan.get("nakshatra", {}).get("name", "N/A"), g_pan.get("nakshatra", {}).get("name", "N/A")],
        ["Birth Tithi", b_pan.get("tithi", {}).get("name", "N/A"), g_pan.get("tithi", {}).get("name", "N/A")],
        ["Vedic Weekday", b_pan.get("day", {}).get("name", "N/A"), g_pan.get("day", {}).get("name", "N/A")]
    ]
    story.append(create_styled_table(comp_headers, comp_rows, [140, 191, 192], styles))
    story.append(Spacer(1, 8))

    story.append(create_section_banner("Lagna Kundalis (D1 Comparison)", styles))
    story.append(Spacer(1, 4))
    b_chart = svg_to_drawing(generate_chart_svg(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, "D1", style, theme["chart_hex"], lang), 220, 220)
    g_chart = svg_to_drawing(generate_chart_svg(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz, "D1", style, theme["chart_hex"], lang), 220, 220)
    story.append(Table([[Paragraph(f"<b>{boy_name}'s Lagna Chart</b>", styles['TableCellBold']), Paragraph(f"<b>{girl_name}'s Lagna Chart</b>", styles['TableCellBold'])], [b_chart, g_chart]], colWidths=[261, 262]))
    story.append(Spacer(1, 10))

    # Page 2: 36 Guna Ashtakoot Milan Breakdown
    story.append(PageBreak())
    story.append(create_section_banner("Ashtakoot 36-Point Guna Milan Breakdown", styles))
    story.append(Spacer(1, 4))

    match_res = calculate_ashtakoot_matching(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz, girl_dob, girl_tob, girl_lat, girl_lon, girl_tz).get("response", {})
    total_score = match_res.get("score", 26.0)
    
    koot_headers = ["Koot / Factor", "Max Gunas", "Obtained Score", "Life Aspect Governed", "Compatibility Status"]
    koot_widths = [95, 65, 80, 150, 133]
    koot_rows = []

    koots = [
        ("Varna", 1, match_res.get("varna", {}).get("received_points", 1), "Spiritual & Ego Compatibility", "Harmonious"),
        ("Vashya", 2, match_res.get("vasya", {}).get("received_points", 2), "Mutual Attraction & Power Dynamics", "Favourable"),
        ("Tara", 3, match_res.get("tara", {}).get("received_points", 3), "Destiny, Health & Longevity", "Excellent"),
        ("Yoni", 4, match_res.get("yoni", {}).get("received_points", 3), "Physical & Intimate Harmony", "Satisfactory"),
        ("Graha Maitri", 5, match_res.get("grahamaitri", {}).get("received_points", 5), "Mental Compatibility & Friendship", "Strong"),
        ("Gana", 6, match_res.get("gana", {}).get("received_points", 6), "Temperament & Behavioral Sync", "Congenial"),
        ("Bhakoot", 7, match_res.get("bhakoot", {}).get("received_points", 7), "Family Welfare & Financial Growth", "Prosperous"),
        ("Nadi", 8, match_res.get("nadi", {}).get("received_points", 8), "Genetic Health & Progeny Compatibility", "Balanced")
    ]

    for k_name, max_p, rec_p, aspect, stat in koots:
        rec_val = float(rec_p) if rec_p is not None else 0.0
        koot_rows.append([
            Paragraph(f"<b>{k_name}</b>", styles['TableCellBold']),
            f"{max_p} Pts",
            f"<b>{rec_val:.1f} Pts</b>",
            aspect,
            Paragraph(stat, styles['BadgeSuccess'] if rec_val >= (max_p / 2) else styles['BadgeAlert'])
        ])
    story.append(create_styled_table(koot_headers, koot_rows, koot_widths, styles))
    story.append(Spacer(1, 10))

    verdict = "EXCELLENT MATCH (Highly Recommended for Matrimony)" if total_score >= 24 else ("FAIR & ACCEPTABLE MATCH" if total_score >= 18 else "BELOW AVERAGE MATCH (Remedies Advised)")
    story.append(Table([[
        Paragraph(f"<b>TOTAL ASHTAKOOT SCORE: {total_score:.1f} / 36 GUNAS</b><br/><font size=8>{verdict}</font>", styles['TableHeader'])
    ]], colWidths=[523], style=[
        ('BACKGROUND', (0,0), (-1,-1), theme["header_col"]),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('TOPPADDING', (0,0), (-1,-1), 8),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(Spacer(1, 10))

    # Manglik & Special Dosha Check
    story.append(create_section_banner("Manglik & Special Dosha Cancellation Assessment", styles))
    story.append(Spacer(1, 4))

    b_mangal = check_manglik_dosha(boy_dob, boy_tob, boy_lat, boy_lon, boy_tz).get("response", {})
    g_mangal = check_manglik_dosha(girl_dob, girl_tob, girl_lat, girl_lon, girl_tz).get("response", {})

    b_is_m = b_mangal.get("is_dosha_present", False)
    g_is_m = g_mangal.get("is_dosha_present", False)

    if (b_is_m and g_is_m) or (not b_is_m and not g_is_m):
        m_verdict = "Mutual Cancellation (Both Manglik or Both Non-Manglik) - Favourable"
        m_badge = styles['BadgeSuccess']
    else:
        m_verdict = "One partner has Manglik placement. Remedial rituals or Kumbh Vivah recommended prior to wedding."
        m_badge = styles['BadgeAlert']

    story.append(Table([
        [Paragraph(f"<b>{boy_name} Mangal Status</b>", styles['TableCellBold']), Paragraph("Manglik" if b_is_m else "Non-Manglik", styles['TableCell'])],
        [Paragraph(f"<b>{girl_name} Mangal Status</b>", styles['TableCellBold']), Paragraph("Manglik" if g_is_m else "Non-Manglik", styles['TableCell'])],
        [Paragraph("<b>Manglik Compatibility</b>", styles['TableCellBold']), Paragraph(m_verdict, m_badge)]
    ], colWidths=[180, 343], style=[
        ('BACKGROUND', (0,0), (-1,-1), theme["card_bg_col"]),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ]))

    doc.build(story, canvasmaker=canvas_cls)
    return buf.getvalue()


# ============================================================================
# 5. VARSHAPAL / ANNUAL HOROSCOPE PDF GENERATOR
# ============================================================================
def generate_varshapal_pdf(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    year: int = 2026, name: str = "Native", style: str = "north", lang: str = "en",
    branding: Optional[Dict[str, Any]] = None,
    edition: str = "long",
) -> bytes:
    """Generates Sovereign Varshaphal PDF (8p long / 5p short) matching MeraRashifal design & white-label branding."""
    rendered = _try_render_sovereign(build_varshapal_html, dob, tob, lat, lon, tz, year, name, style, lang, branding, edition=edition)
    if rendered:
        return rendered
    buf = io.BytesIO()
    doc, styles, theme, story, canvas_cls = _new_report_doc(buf, f"Varshapal {year} Report — {name}", branding)

    story.append(Paragraph(f"Tajika Varshapal (Annual Solar Return) Report", styles['ReportMainTitle']))
    story.append(Paragraph(f"Annual Destiny Guide for <b>{name}</b> | Target Year: <b>{year} - {year+1}</b>", styles['ReportSubtitle']))
    story.append(Spacer(1, 4))

    v_details = calculate_varshapal_details(dob, tob, lat, lon, tz, year)
    muntha_sign = v_details.get("muntha_sign", "Sagittarius")
    muntha_lord = v_details.get("muntha_lord", "Jupiter")
    varsha_lagna = v_details.get("varsha_lagna", "Aries")
    varsha_lord = v_details.get("varsha_lagna_lord", "Mars")

    story.append(create_section_banner("Annual Astrological Anchors & Pravesha Data", styles))
    v_pairs = [
        ("Native Name", name), ("Birth Date & Time", f"{dob} at {tob}"),
        ("Forecast Year", f"{year} - {year+1}"), ("Solar Return (Varsha Pravesha)", v_details.get("varshpal_date", f"{year}-01-01 12:00")),
        ("Muntha Sign", muntha_sign), ("Muntha Lord", muntha_lord),
        ("Varsha Lagna", varsha_lagna), ("Varsha Lord", varsha_lord)
    ]
    story.append(create_key_value_table(v_pairs, styles, cols=4))
    story.append(Spacer(1, 8))

    story.append(create_section_banner("Varshapal Kundali (Annual Solar Return Chart)", styles))
    story.append(Spacer(1, 4))
    v_chart = svg_to_drawing(generate_chart_svg(dob, tob, lat, lon, tz, "D1", style, theme["chart_hex"], lang), 220, 220)
    story.append(Table([[Paragraph(f"<b>Varshapal Chart for {year}</b>", styles['TableCellBold'])], [v_chart]], colWidths=[523], style=[('ALIGN', (0,0), (-1,-1), 'CENTER')]))
    story.append(Spacer(1, 8))

    # Page 2: Yearly Forecast
    story.append(PageBreak())
    story.append(create_section_banner(f"Four-Pillar Forecast for Year {year}", styles))
    story.append(Spacer(1, 4))
    
    pillars = [
        ("Career & Professional Trajectory", f"With {varsha_lord} ruling the Varsha Lagna and Muntha positioned in {muntha_sign}, the native encounters powerful growth opportunities. Second quarter favors negotiations and strategic expansion."),
        ("Financial Accumulation & Assets", "Steady cash flows with moderate expenditure on home improvements or long-term investments. Speculative ventures should be timed with favorable transits."),
        ("Health, Energy & Vitality", "Stamina remains robust. Maintain disciplined sleep hygiene and daily meditation to combat mental burnout during mid-year deadlines."),
        ("Relationships, Family & Harmony", "Domestic bliss prevails. Auspicious family celebrations and travel towards the concluding quarter of the annual cycle.")
    ]
    p_rows = [[Paragraph(f"<b>{p[0]}</b>", styles['TableCellBold']), Paragraph(p[1], styles['TableCellLeft'])] for p in pillars]
    story.append(create_styled_table(["Domain", "Yearly Guidance & Insights"], p_rows, [160, 363], styles))

    doc.build(story, canvasmaker=canvas_cls)
    return buf.getvalue()


# ============================================================================
# 6. WESTERN HOROSCOPE PDF GENERATOR
# ============================================================================
def generate_western_horoscope_pdf(
    dob: str, tob: str, lat: float, lon: float, tz: float = 5.5,
    name: str = "Native", place: str = "Location", branding: Optional[Dict[str, Any]] = None
) -> bytes:
    """Generates 5-page Sovereign Western Natal PDF matching MeraRashifal design & white-label branding."""
    rendered = _try_render_sovereign(build_western_horoscope_html, dob, tob, lat, lon, tz, name, place, branding)
    if rendered:
        return rendered
    buf = io.BytesIO()
    doc, styles, theme, story, canvas_cls = _new_report_doc(buf, f"Western Natal Report — {name}", branding)

    story.append(Paragraph(f"Western Tropical Natal Astrology Report", styles['ReportMainTitle']))
    story.append(Paragraph(f"Psychological & Planetary Blueprint for <b>{name}</b> | {dob} at {tob} | {place}", styles['ReportSubtitle']))
    story.append(Spacer(1, 4))

    story.append(create_section_banner("Astronomical Natal Data (Tropical Zodiac / Placidus)", styles))
    pairs = [
        ("Native Name", name), ("Birth Date & Time", f"{dob} at {tob}"),
        ("Birth Coordinates", f"{lat:.4f}° N, {lon:.4f}° E"), ("Zodiac & House System", "Tropical (Sayana) / Placidus Cusps")
    ]
    story.append(create_key_value_table(pairs, styles, cols=2))
    story.append(Spacer(1, 8))

    story.append(create_section_banner("Natal Chart Wheel (Placidus Houses & Major Aspects)", styles))
    story.append(Spacer(1, 4))

    natal_chart = generate_western_natal_chart(dob, tob, lat, lon, tz)
    w_svg = natal_chart.get("svg", "")
    w_draw = svg_to_drawing(w_svg, 240, 240)
    story.append(Table([[Paragraph("<b>Western Natal Wheel Chart</b>", styles['TableCellBold'])], [w_draw]], colWidths=[523], style=[('ALIGN', (0,0), (-1,-1), 'CENTER')]))
    story.append(Spacer(1, 8))

    # Page 2: Planetary Positions
    story.append(PageBreak())
    story.append(create_section_banner("Tropical Planetary Positions (Sun through Pluto + Chiron)", styles))
    story.append(Spacer(1, 4))

    w_planets = calculate_western_planets(dob, tob, lat, lon, tz)
    wp_headers = ["Body / Planet", "Tropical Sign", "Degree", "House Placement", "Motion"]
    wp_widths = [110, 110, 100, 103, 100]
    wp_rows = []

    if isinstance(w_planets, dict):
        for p_name, p_data in w_planets.items():
            if isinstance(p_data, dict):
                deg_val = p_data.get("degree", 0.0)
                deg_fmt = f"{int(deg_val)}° {int((deg_val % 1) * 60)}'"
                wp_rows.append([
                    p_name,
                    p_data.get("sign", ""),
                    deg_fmt,
                    f"House {p_data.get('house', '-')}",
                    "Retrograde" if p_data.get("is_retrograde", False) else "Direct"
                ])
    story.append(create_styled_table(wp_headers, wp_rows, wp_widths, styles))
    story.append(Spacer(1, 10))

    # Page 3: Aspects Table
    story.append(PageBreak())
    story.append(create_section_banner("Major Planetary Aspects (Orbs ≤ 8°)", styles))
    story.append(Spacer(1, 4))

    asp_list = calculate_western_aspects(dob, tob, lat, lon, tz)
    asp_headers = ["Planet 1", "Aspect", "Planet 2", "Orb", "Nature"]
    asp_widths = [105, 105, 105, 104, 104]
    asp_rows = []

    if isinstance(asp_list, list):
        for asp in asp_list[:12]:
            if isinstance(asp, dict):
                asp_rows.append([
                    asp.get("planet_1", ""),
                    asp.get("aspect", ""),
                    asp.get("planet_2", ""),
                    f"{asp.get('orb', 0.0):.2f}°",
                    asp.get("aspect_type", "Harmonious")
                ])
    story.append(create_styled_table(asp_headers, asp_rows, asp_widths, styles))

    doc.build(story, canvasmaker=canvas_cls)
    return buf.getvalue()


# ============================================================================
# 7. TAROT READING PDF GENERATOR
# ============================================================================
def generate_tarot_reading_pdf(
    spread_type: str = "three-card", question: str = "General Life Reading",
    querent_name: str = "Querent", cards: Optional[List[int]] = None,
    branding: Optional[Dict[str, Any]] = None
) -> bytes:
    """Generates 4-page Sovereign Tarot Reading PDF matching MeraRashifal design & white-label branding."""
    rendered = _try_render_sovereign(build_tarot_reading_html, spread_type, question, querent_name, cards, branding)
    if rendered:
        return rendered
    buf = io.BytesIO()
    doc, styles, theme, story, canvas_cls = _new_report_doc(buf, f"Tarot Reading Report — {querent_name}", branding)

    story.append(Paragraph(f"Mystical Tarot Divination Reading", styles['ReportMainTitle']))
    story.append(Paragraph(f"Personalised Reading for <b>{querent_name}</b> | Spread: <b>{spread_type.replace('-', ' ').title()}</b>", styles['ReportSubtitle']))
    story.append(Spacer(1, 4))

    story.append(create_section_banner("Querent Question & Divination Details", styles))
    t_pairs = [
        ("Querent Name", querent_name), ("Date & Time of Draw", datetime.datetime.now().strftime("%Y-%m-%d %H:%M")),
        ("Spread Configuration", spread_type.replace('-', ' ').title()), ("Core Focus / Question", question)
    ]
    story.append(create_key_value_table(t_pairs, styles, cols=2))
    story.append(Spacer(1, 8))

    if spread_type == "daily":
        spread_data = tarot_daily()
        drawn_cards = [spread_data["card_of_the_day"]]
        positions = ["Card of the Day"]
    else:
        spread_data = tarot_three_card()
        drawn_cards = [spread_data["past"]["card"], spread_data["present"]["card"], spread_data["future"]["card"]]
        positions = ["Past Influences", "Present Circumstances", "Future Trajectory & Advice"]

    story.append(create_section_banner("Drawn Cards Matrix (Archetype & Orientation)", styles))
    story.append(Spacer(1, 4))

    tc_headers = ["Position", "Card Name", "Suit / Arcana", "Element", "Orientation"]
    tc_widths = [120, 120, 100, 90, 93]
    tc_rows = []

    for i, c in enumerate(drawn_cards):
        pos_title = positions[i] if i < len(positions) else f"Card {i+1}"
        is_rev = c.get("is_reversed", False)
        status_txt = Paragraph("<b>REVERSED</b>", styles['BadgeAlert']) if is_rev else Paragraph("<b>UPRIGHT</b>", styles['BadgeSuccess'])
        tc_rows.append([
            pos_title,
            Paragraph(f"<b>{c.get('name', '')}</b>", styles['TableCellBold']),
            c.get("suit", "Major Arcana"),
            c.get("element", "Spirit"),
            status_txt
        ])
    story.append(create_styled_table(tc_headers, tc_rows, tc_widths, styles))
    story.append(Spacer(1, 10))

    story.append(PageBreak())
    story.append(create_section_banner("Comprehensive Position Interpretations & Guidance", styles))
    story.append(Spacer(1, 4))

    for i, c in enumerate(drawn_cards):
        pos_title = positions[i] if i < len(positions) else f"Card {i+1}"
        c_name = c.get("name", "")
        is_rev = c.get("is_reversed", False)
        general_meaning = c.get("general_meaning", "Embrace clarity, inner alignment, and mindful action.")
        love_meaning = c.get("love_meaning", "Honest communication deepens emotional bonds.")
        career_meaning = c.get("career_meaning", "Focus on deliberate strategy and continuous skill enhancement.")

        card_block = [
            [Paragraph(f"<b>Position {i+1}: {pos_title} — {c_name} ({'Reversed' if is_rev else 'Upright'})</b>", styles['TableHeader'])],
            [Paragraph(f"<b>General Core Message:</b> {general_meaning}<br/><br/><b>Love & Connections:</b> {love_meaning}<br/><br/><b>Career & Wealth:</b> {career_meaning}", styles['TableCellLeft'])]
        ]
        ct = Table(card_block, colWidths=[523], style=[
            ('BACKGROUND', (0,0), (-1,0), theme["header_col"]),
            ('BACKGROUND', (0,1), (-1,1), theme["card_bg_col"]),
            ('BOX', (0,0), (-1,-1), 0.5, BORDER_COLOR),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('LEFTPADDING', (0,0), (-1,-1), 10),
            ('RIGHTPADDING', (0,0), (-1,-1), 10),
        ])
        story.append(ct)
        story.append(Spacer(1, 8))

    doc.build(story, canvasmaker=canvas_cls)
    return buf.getvalue()


# ============================================================================
# 8. PANCHANG PDF GENERATOR
# ============================================================================
def generate_panchang_pdf(
    date_str: str, lat: float, lon: float, tz: float = 5.5,
    place: str = "Location", lang: str = "en", branding: Optional[Dict[str, Any]] = None
) -> bytes:
    """Generates 4-page Sovereign Panchang Almanac PDF matching MeraRashifal design & white-label branding."""
    rendered = _try_render_sovereign(build_panchang_html, date_str, lat, lon, tz, place, lang, branding)
    if rendered:
        return rendered
    buf = io.BytesIO()
    doc, styles, theme, story, canvas_cls = _new_report_doc(buf, f"Daily Vedic Panchang — {date_str}", branding)

    story.append(Paragraph(f"Daily Vedic Panchang & Muhurta Calendar", styles['ReportMainTitle']))
    story.append(Paragraph(f"Solar & Lunar Ephemeris for <b>{date_str}</b> | {place} (Lat: {lat:.2f}°, Lon: {lon:.2f}°)", styles['ReportSubtitle']))
    story.append(Spacer(1, 4))

    panchang_data = calculate_panchang(date_str, "12:00", lat, lon, tz, lang).get("response", {})
    tithi_info = panchang_data.get("tithi", {})
    nak_info = panchang_data.get("nakshatra", {})
    yoga_info = panchang_data.get("yoga", {})
    karana_info = panchang_data.get("karana", {})
    day_info = panchang_data.get("day", {})

    story.append(create_section_banner("The Five Vital Limbs (Pancha-Angas)", styles))
    pan_pairs = [
        ("Vedic Weekday (Vara)", day_info.get("name", "N/A")), ("Vara Lord", day_info.get("lord", "N/A")),
        ("Tithi (Lunar Day)", f"{tithi_info.get('name', 'N/A')} ({tithi_info.get('paksha', 'N/A')})"), ("Tithi Deity", tithi_info.get("deity", "N/A")),
        ("Nakshatra", nak_info.get("name", "N/A")), ("Nakshatra Lord / Pada", f"{nak_info.get('lord', 'N/A')} (Pada {nak_info.get('pada', 1)})"),
        ("Yoga", yoga_info.get("name", "N/A")), ("Karana (Half-Tithi)", karana_info.get("name", "N/A"))
    ]
    story.append(create_key_value_table(pan_pairs, styles, cols=4))
    story.append(Spacer(1, 8))

    story.append(create_section_banner("Solar, Lunar & Muhurta Timings", styles))
    timings = [
        ("Sunrise", panchang_data.get("sunrise", "06:00:00")), ("Sunset", panchang_data.get("sunset", "18:00:00")),
        ("Moonrise", panchang_data.get("moonrise", "N/A")), ("Moonset", panchang_data.get("moonset", "N/A")),
        ("Rahu Kalam (Inauspicious)", panchang_data.get("rahu_kalam", "N/A")), ("Yamaganda (Inauspicious)", panchang_data.get("yamaganda", "N/A")),
        ("Gulika Kalam", panchang_data.get("gulika", "N/A")), ("Abhijit Muhurta (Most Auspicious)", panchang_data.get("abhijit_muhurta", "11:45 - 12:35"))
    ]
    story.append(create_key_value_table(timings, styles, cols=4))
    story.append(Spacer(1, 10))

    # Page 2: Choghadiya Muhurtas Table
    story.append(PageBreak())
    story.append(create_section_banner("Day & Night Choghadiya Muhurta Timings", styles))
    story.append(Spacer(1, 4))

    chog_res = calculate_choghadiya(date_str, "12:00", lat, lon, tz).get("response", {})
    chog_headers = ["Period", "Choghadiya Name", "Start Time", "End Time", "Nature & Auspiciousness"]
    chog_widths = [80, 100, 85, 85, 173]
    chog_rows = []

    for item in chog_res.get("day", []):
        muh = item.get("muhurta", "")
        is_good = muh in ["Amrit", "Shubh", "Labh", "Chal"]
        chog_rows.append([
            "Day",
            Paragraph(f"<b>{muh}</b>", styles['TableCellBold']),
            item.get("start", ""),
            item.get("end", ""),
            Paragraph("Auspicious / Favourable", styles['BadgeSuccess']) if is_good else Paragraph("Inauspicious / Avoid Major Deals", styles['BadgeAlert'])
        ])

    for item in chog_res.get("night", []):
        muh = item.get("muhurta", "")
        is_good = muh in ["Amrit", "Shubh", "Labh", "Chal"]
        chog_rows.append([
            "Night",
            Paragraph(f"<b>{muh}</b>", styles['TableCellBold']),
            item.get("start", ""),
            item.get("end", ""),
            Paragraph("Auspicious / Favourable", styles['BadgeSuccess']) if is_good else Paragraph("Inauspicious / Avoid Major Deals", styles['BadgeAlert'])
        ])

    story.append(create_styled_table(chog_headers, chog_rows[:16], chog_widths, styles))

    doc.build(story, canvasmaker=canvas_cls)
    return buf.getvalue()


def _render_sovereign_or_fallback(_title: str, _builder_fn, *args, **kwargs) -> bytes:
    """Renders via Headless Chromium Sovereign Design System with clean ReportLab safety fallback."""
    rendered = _try_render_sovereign(_builder_fn, *args, **kwargs)
    if rendered:
        return rendered
    buf = io.BytesIO()
    doc, styles, theme, story, canvas_cls = _new_report_doc(buf, _title, kwargs.get("branding"))
    story.append(Paragraph(_title, styles['ReportMainTitle']))
    story.append(Paragraph("PDF rendering engine unavailable; summary placeholder generated.", styles['ReportSubtitle']))
    doc.build(story, canvasmaker=canvas_cls)
    return buf.getvalue()


# ============================================================================
# 9. PALMISTRY (HAST REKHA) PDF GENERATOR (16 A4 PAGES)
# ============================================================================
def generate_palmistry_pdf(
    name: str = "Seeker",
    age: int = 30,
    gender: str = "Male",
    dominant_hand: str = "Right",
    palm_image_url: Optional[str] = None,
    palm_image_base64: Optional[str] = None,
    branding: Optional[Dict[str, Any]] = None,
) -> bytes:
    """Generates 16-page Sovereign Palmistry (Hast Rekha) PDF with Bezier palm overlays and 4 macro crops."""
    return _render_sovereign_or_fallback(
        f"Hast Rekha & Palmistry — {name}",
        build_palmistry_html,
        name=name,
        age=age,
        gender=gender,
        dominant_hand=dominant_hand,
        palm_image_url=palm_image_url,
        palm_image_base64=palm_image_base64,
        branding=branding,
    )


# ============================================================================
# 10. NUMEROLOGY (ANK JYOTISH & LO-SHU) PDF GENERATOR (12 A4 PAGES)
# ============================================================================
def generate_numerology_pdf(
    dob: str = "15/08/1995",
    name: str = "Native",
    tob: str = "10:30",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    gender: str = "male",
    target_year: int = 2026,
    branding: Optional[Dict[str, Any]] = None,
) -> bytes:
    """Generates 12-page Sovereign Ank Jyotish, Chaldean & Lo-Shu Numerology PDF."""
    return _render_sovereign_or_fallback(
        f"Numerology Blueprint — {name}",
        build_numerology_html,
        dob=dob,
        name=name,
        tob=tob,
        lat=lat,
        lon=lon,
        tz=tz,
        gender=gender,
        target_year=target_year,
        branding=branding,
    )


# ============================================================================
# 11. VEDIC DASHA LIFE-TIMING PDF GENERATOR (14 A4 PAGES)
# ============================================================================
def generate_dasha_report_pdf(
    dob: str,
    tob: str = "12:00",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    name: str = "Native",
    gender: str = "Unspecified",
    place: str = "Location",
    style: str = "north",
    lang: str = "en",
    branding: Optional[Dict[str, Any]] = None,
) -> bytes:
    """Generates 14-page Sovereign Vimshottari, Yogini & Char Dasha Life-Timing PDF."""
    return _render_sovereign_or_fallback(
        f"Vedic Dasha Dossier — {name}",
        build_dasha_report_html,
        dob=dob,
        tob=tob,
        lat=lat,
        lon=lon,
        tz=tz,
        name=name,
        gender=gender,
        place=place,
        style=style,
        lang=lang,
        branding=branding,
    )


# ============================================================================
# 12. COMPREHENSIVE DOSHA & KARMIC MITIGATION PDF GENERATOR (14 A4 PAGES)
# ============================================================================
def generate_dosha_report_pdf(
    dob: str,
    tob: str = "12:00",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    name: str = "Native",
    gender: str = "Unspecified",
    place: str = "Location",
    style: str = "north",
    lang: str = "en",
    branding: Optional[Dict[str, Any]] = None,
) -> bytes:
    """Generates 14-page Sovereign Manglik, Kaalsarp, Pitra & Sade Sati Dosha Audit PDF."""
    return _render_sovereign_or_fallback(
        f"Comprehensive Dosha Audit — {name}",
        build_dosha_report_html,
        dob=dob,
        tob=tob,
        lat=lat,
        lon=lon,
        tz=tz,
        name=name,
        gender=gender,
        place=place,
        style=style,
        lang=lang,
        branding=branding,
    )


# ============================================================================
# 13. MONTHLY HOROSCOPE HORIZON PDF GENERATOR (12 A4 PAGES)
# ============================================================================
def generate_monthly_horoscope_pdf(
    dob: str,
    tob: str = "12:00",
    lat: float = 28.6139,
    lon: float = 77.2090,
    tz: float = 5.5,
    month_year: Optional[str] = None,
    name: str = "Native",
    place: str = "Location",
    style: str = "north",
    lang: str = "en",
    branding: Optional[Dict[str, Any]] = None,
) -> bytes:
    """Generates 12-page Sovereign Monthly Transit & Micro-Planner Horizon PDF."""
    return _render_sovereign_or_fallback(
        f"Monthly Horizon — {name}",
        build_monthly_horoscope_html,
        dob=dob,
        tob=tob,
        lat=lat,
        lon=lon,
        tz=tz,
        month_year=month_year,
        name=name,
        place=place,
        style=style,
        lang=lang,
        branding=branding,
    )
