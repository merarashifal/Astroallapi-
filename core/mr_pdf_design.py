"""
mr_pdf_design.py — Shared Sovereign A4 Design System & Vector SVG Components
Reproduces MeraRashifal's print-grade HTML/CSS typography, double-bordered A4 frames,
KPI grids, symbol bars, strategic takeaway boxes, and geometric chart SVGs while
applying every white-label customer color, font, logo, and brand token dynamically.
"""
from __future__ import annotations

import html
import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from core.pdf_branding import FONT_CSS_MAP, resolve_brand_logo_data_uri, sanitize_pdf_branding


def esc(val: Any) -> str:
    return html.escape("" if val is None else str(val), quote=True)


def _hex_to_rgba(hex_col: str, alpha: float) -> str:
    h = (hex_col or "#C45738").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return f"rgba(196, 87, 56, {alpha})"
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return f"rgba({r}, {g}, {b}, {alpha})"
    except ValueError:
        return f"rgba(196, 87, 56, {alpha})"


def _planet_color(abbr: str) -> str:
    low = (abbr or "").lower()
    if "ma" in low or "मं" in low:
        return "#C45738"
    if "ju" in low or "गु" in low:
        return "#B45309"
    if "ve" in low or "शु" in low:
        return "#047857"
    if "mo" in low or "चं" in low:
        return "#1D4ED8"
    if "su" in low or "सू" in low:
        return "#B91C1C"
    if "me" in low or "बु" in low:
        return "#059669"
    if "sa" in low or "श" in low:
        return "#374151"
    if "ra" in low or "ke" in low or "रा" in low or "के" in low:
        return "#6B7280"
    return "#111827"


def prepare_design_ctx(branding: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    b = sanitize_pdf_branding(branding)
    h_font_key = b.get("header_font", "Helvetica")
    t_font_key = b.get("text_font", "Helvetica")
    logo_uri = resolve_brand_logo_data_uri(b)
    return {
        "brand": b,
        "logo_uri": logo_uri,
        "bg": b["bg_color"],
        "card": b["card_bg_color"],
        "hdr": b["header_color"],
        "hdr_txt": b["header_text_color"],
        "acc": b["accent_color"],
        "txt": b["text_color"],
        "hdr_soft": _hex_to_rgba(b["header_color"], 0.08),
        "acc_soft": _hex_to_rgba(b["accent_color"], 0.10),
        "border": "#ECE6DD",
        "border_subtle": "#E2DACF",
        "sattva": "#047857",
        "sage": "#4E7D68",
        "muted": "#4B5563",
        "f_head": FONT_CSS_MAP.get(h_font_key, FONT_CSS_MAP["Helvetica"]),
        "f_body": FONT_CSS_MAP.get(t_font_key, FONT_CSS_MAP["Helvetica"]),
        "company_name": (b.get("company_name") or "").strip(),
        "tagline": (b.get("tagline") or "").strip(),
        "website": (b.get("website") or "").strip(),
        "email": (b.get("email") or "").strip(),
        "phone": (b.get("phone") or "").strip(),
        "address": (b.get("address") or "").strip(),
        "footer_text": (b.get("footer_text") or "").strip(),
    }


def build_base_css(ctx: Dict[str, Any]) -> str:
    return f"""
    <style>
        :root {{
            --bg-page: {ctx['bg']};
            --card-bg: {ctx['card']};
            --text-main: {ctx['txt']};
            --text-muted: {ctx['muted']};
            --border: {ctx['border']};
            --border-subtle: {ctx['border_subtle']};
            --hdr-col: {ctx['hdr']};
            --hdr-txt: {ctx['hdr_txt']};
            --acc-col: {ctx['acc']};
            --hdr-soft: {ctx['hdr_soft']};
            --acc-soft: {ctx['acc_soft']};
            --sattva: {ctx['sattva']};
            --font-head: {ctx['f_head']};
            --font-body: {ctx['f_body']};
        }}
        @page {{
            size: A4 portrait;
            margin: 0;
        }}
        *, *::before, *::after {{
            box-sizing: border-box;
            -webkit-print-color-adjust: exact !important;
            print-color-adjust: exact !important;
        }}
        html, body {{
            margin: 0;
            padding: 0;
            width: 210mm;
            background: var(--bg-page);
            color: var(--text-main);
            font-family: var(--font-body);
            font-size: 13px;
            line-height: 1.48;
            -webkit-font-smoothing: antialiased;
        }}
        .mr-page {{
            width: 210mm;
            height: 297mm;
            min-height: 297mm;
            max-height: 297mm;
            position: relative;
            page-break-after: always;
            page-break-inside: avoid;
            background: var(--bg-page);
            padding: 8.5mm 13mm 9.5mm 13mm;
            overflow: hidden;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            margin: 0 auto;
        }}
        .mr-page:last-child {{
            page-break-after: auto;
        }}
        .mr-page::before {{
            content: "";
            position: absolute;
            top: 6.5mm; left: 6.5mm; right: 6.5mm; bottom: 6.5mm;
            border: 1px solid var(--border);
            pointer-events: none;
            z-index: 1;
        }}
        .mr-page::after {{
            content: "";
            position: absolute;
            top: 8mm; left: 8mm; right: 8mm; bottom: 8mm;
            border: 0.5px solid var(--border-subtle);
            pointer-events: none;
            z-index: 1;
        }}
        .mr-cover-page {{
            text-align: center;
            justify-content: space-between;
            padding: 14mm 18mm 12mm 18mm;
        }}
        .mr-cover-page::before {{
            top: 8mm; left: 8mm; right: 8mm; bottom: 8mm;
            border: 1.5px solid var(--acc-col);
        }}
        .mr-cover-page::after {{
            top: 9.5mm; left: 9.5mm; right: 9.5mm; bottom: 9.5mm;
            border: 0.5px solid var(--border);
        }}
        .mr-page-body {{
            flex: 1 1 auto;
            display: flex;
            flex-direction: column;
            justify-content: flex-start;
            min-height: 0;
            z-index: 2;
            position: relative;
        }}
        .mr-page-bottom-pin {{
            flex-shrink: 0;
            margin-top: auto;
            width: 100%;
            z-index: 2;
            position: relative;
        }}
        .mr-header-bar {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid var(--border);
            padding-bottom: 6px;
            margin-bottom: 9px;
            z-index: 2;
            position: relative;
            flex-shrink: 0;
        }}
        .mr-header-brand-wrap {{
            display: flex;
            align-items: center;
            gap: 10px;
        }}
        .mr-header-logo-img {{
            height: 40px;
            max-width: 170px;
            object-fit: contain;
            display: block;
        }}
        .mr-brand-wordmark {{
            font-family: var(--font-head);
            font-size: 13.5px;
            font-weight: 800;
            color: var(--hdr-col);
            letter-spacing: -0.01em;
        }}
        .mr-brand-sub {{
            font-size: 9.2px;
            color: var(--text-muted);
            font-weight: 600;
        }}
        .mr-header-meta {{
            font-size: 11px;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-weight: 700;
            text-align: right;
        }}
        .mr-footer-bar {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-top: 1px solid var(--border);
            padding-top: 5px;
            font-size: 10.5px;
            color: #6B7280;
            z-index: 2;
            position: relative;
            margin-top: 4px;
            flex-shrink: 0;
        }}
        .mr-page-num {{
            font-weight: 800;
            color: var(--hdr-col);
            font-size: 11.2px;
        }}
        .mr-tag-pill {{
            display: inline-block;
            font-size: 10.5px;
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0.11em;
            padding: 3px 12px;
            border-radius: 12px;
            background: var(--hdr-soft);
            border: 1px solid var(--border-subtle);
            color: var(--hdr-col);
            margin-bottom: 6px;
        }}
        .mr-page-h1 {{
            font-family: var(--font-head);
            font-size: 19px;
            font-weight: 700;
            color: var(--text-main);
            margin: 0 0 4px 0;
            line-height: 1.24;
            letter-spacing: -0.01em;
        }}
        .mr-page-sub {{
            font-size: 12.2px;
            color: var(--text-muted);
            margin-bottom: 10px;
            font-weight: 500;
            line-height: 1.4;
        }}
        .mr-sec-banner {{
            background: var(--hdr-col);
            color: var(--hdr-txt);
            font-family: var(--font-head);
            font-size: 12px;
            font-weight: 700;
            padding: 5px 12px;
            border-radius: 6px;
            margin: 6px 0 6px 0;
            letter-spacing: 0.03em;
            text-transform: uppercase;
        }}
        .mr-grid-2col {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 14px 18px;
        }}
        .mr-grid-3col {{
            display: grid;
            grid-template-columns: 1fr 1fr 1fr;
            gap: 12px 16px;
        }}
        .mr-grid-4col {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 10px 14px;
        }}
        .mr-grid-2x2-charts {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px 18px;
            justify-items: center;
        }}
        .mr-card {{
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 9px 13px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.02);
        }}
        .mr-card-accent {{
            background: var(--acc-soft);
            border: 1.5px solid var(--acc-col);
            border-radius: 8px;
            padding: 9px 13px;
        }}
        .mr-callout-box {{
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-left: 3.5px solid var(--hdr-col);
            border-radius: 6px;
            padding: 9px 14px;
            margin-top: 6px;
        }}
        .mr-kundali-table {{
            table-layout: fixed;
            width: 100%;
            border-collapse: collapse;
            word-wrap: break-word;
            overflow-wrap: break-word;
        }}
        .mr-kundali-table th {{
            background: var(--hdr-col);
            color: var(--hdr-txt);
            font-family: var(--font-head);
            font-weight: 700;
            border: 1px solid var(--border);
            padding: 4.5px 6px;
        }}
        .mr-kundali-table td {{
            border: 1px solid var(--border);
            padding: 3.5px 6px;
            vertical-align: middle;
            word-wrap: break-word;
            overflow-wrap: break-word;
        }}
        .mr-kundali-table tbody tr:nth-child(odd) {{
            background: #FFFFFF;
        }}
        .mr-kundali-table tbody tr:nth-child(even) {{
            background: var(--hdr-soft);
        }}
        .mr-badge {{
            display: inline-block;
            font-size: 9.8px;
            font-weight: 700;
            padding: 1.5px 7px;
            border-radius: 10px;
        }}
        .mr-badge-good {{ background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }}
        .mr-badge-warn {{ background: #FEF3C7; color: #92400E; border: 1px solid #FDE68A; }}
        .mr-badge-high {{ background: var(--hdr-soft); color: var(--hdr-col); border: 1px solid var(--border-subtle); }}
        .mr-offer-card {{
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 10px 14px;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            gap: 12px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.02);
        }}
        .mr-offer-icon {{
            width: 34px;
            height: 34px;
            border-radius: 8px;
            background: var(--hdr-soft);
            border: 1px solid var(--border-subtle);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 16px;
            color: var(--hdr-col);
            flex-shrink: 0;
        }}
    </style>
    """


def render_header(ctx: Dict[str, Any], right_meta: str) -> str:
    logo_uri = ctx["logo_uri"]
    cname = ctx["company_name"]
    tagline = ctx["tagline"]
    if logo_uri and cname:
        left_html = (
            f"<div class='mr-header-brand-wrap'>"
            f"<img src='{esc(logo_uri)}' alt='{esc(cname)}' class='mr-header-logo-img' />"
            f"<div><div class='mr-brand-wordmark'>{esc(cname)}</div>"
            + (f"<div class='mr-brand-sub'>{esc(tagline)}</div>" if tagline else "")
            + "</div></div>"
        )
    elif logo_uri:
        left_html = (
            f"<div class='mr-header-brand-wrap'>"
            f"<img src='{esc(logo_uri)}' alt='Brand Logo' class='mr-header-logo-img' />"
            f"</div>"
        )
    elif cname:
        left_html = (
            f"<div class='mr-header-brand-wrap'><div>"
            f"<div class='mr-brand-wordmark'>{esc(cname)}</div>"
            + (f"<div class='mr-brand-sub'>{esc(tagline)}</div>" if tagline else "")
            + "</div></div>"
        )
    else:
        left_html = (
            "<div class='mr-header-brand-wrap'>"
            "<div class='mr-brand-wordmark'>Astrological Dossier</div>"
            "</div>"
        )
    return f"""
    <div class="mr-header-bar">
        {left_html}
        <span class="mr-header-meta">{esc(right_meta)}</span>
    </div>
    """


def render_footer(ctx: Dict[str, Any], page_num: int, total_pages: int, section_title: str = "") -> str:
    custom = ctx["footer_text"]
    cname = ctx["company_name"]
    if custom:
        left_txt = custom
    elif cname and section_title:
        left_txt = f"{cname} · {section_title}"
    elif cname:
        left_txt = f"Strictly Confidential | {cname}"
    elif section_title:
        left_txt = f"Strictly Confidential · {section_title}"
    else:
        left_txt = "Strictly Confidential & Personalised Astrological Guidance"
    return f"""
    <div class="mr-footer-bar">
        <span>{esc(left_txt)}</span>
        <span class="mr-page-num">Page {int(page_num)} of {int(total_pages)}</span>
    </div>
    """


def render_symbol_guide(items: Dict[str, str], title: str = "Astrological Terms") -> str:
    if not items:
        return ""
    spans = []
    keys = list(items.keys())
    for i, k in enumerate(keys):
        sep = '<span style="color:#CBD5E1; margin-left:6px;">|</span>' if i < len(keys) - 1 else ""
        spans.append(
            f"<span><strong style='color:var(--text-main);'>{esc(k)}:</strong> "
            f"<span style='color:var(--text-muted);'>{esc(items[k])}</span>{sep}</span>"
        )
    return f"""
    <div style="background:var(--hdr-soft); border:1px solid var(--border); border-radius:10px; padding:4px 12px; margin-top:4px; margin-bottom:4px; display:flex; align-items:center; flex-wrap:wrap; font-size:9.5px; line-height:1.3;">
        <span style="font-weight:800; color:var(--hdr-col); text-transform:uppercase; letter-spacing:0.05em; margin-right:8px; flex-shrink:0;">
            ✦ {esc(title)}:
        </span>
        <div style="display:inline-flex; align-items:center; flex-wrap:wrap; gap:2px 6px;">
            {''.join(spans)}
        </div>
    </div>
    """


def render_bottom_synthesis(bullets: Sequence[str], title: str = "Essential Takeaways") -> str:
    if not bullets:
        return ""
    items_html = "".join(
        f"<div style='display:flex; align-items:flex-start;'>"
        f"<span style='color:var(--hdr-col); margin-right:6px; font-weight:800; font-size:12px; line-height:1.2;'>•</span>"
        f"<span>{esc(b)}</span></div>"
        for b in bullets[:4]
    )
    return f"""
    <div style="background:var(--card-bg); border:1px solid var(--border); border-left:4px solid var(--hdr-col); border-radius:8px; padding:6px 13px; margin-top:2px; margin-bottom:3px; box-shadow:0 2px 6px rgba(0,0,0,0.02); width:100%;">
        <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:3px;">
            <div style="font-family:var(--font-head); font-size:12px; font-weight:800; color:var(--text-main); text-transform:uppercase; letter-spacing:0.04em;">
                ⚡ {esc(title)}
            </div>
            <span style="font-size:9px; font-weight:800; color:var(--hdr-col); text-transform:uppercase; letter-spacing:0.05em; background:var(--hdr-soft); padding:1.5px 7px; border-radius:8px; border:1px solid var(--border);">Actionable Strategic Synthesis</span>
        </div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:3px 16px; font-size:10.6px; color:var(--text-main); line-height:1.34;">
            {items_html}
        </div>
    </div>
    """


def render_cover_page(
    ctx: Dict[str, Any],
    *,
    invocation: str,
    title: str,
    motto: str,
    triple_pills: Sequence[Tuple[str, str]],
    prepared_label: str,
    subject_name: str,
    meta_pairs: Sequence[Tuple[str, str]],
    highlight_pills: Sequence[Tuple[str, str]],
    executive_heading: str,
    executive_summary: str,
    doc_id: str,
    total_pages: int,
) -> str:
    logo_uri = ctx["logo_uri"]
    cname = ctx["company_name"]
    tagline = ctx["tagline"]
    contact_bits = [x for x in (ctx["website"], ctx["email"], ctx["phone"], ctx["address"]) if x]

    if logo_uri:
        brand_hero = (
            f"<div style='display:flex; flex-direction:column; align-items:center; margin-bottom:10px;'>"
            f"<img src='{esc(logo_uri)}' style='height:92px; max-width:300px; object-fit:contain; display:block;' alt='{esc(cname or 'Brand Logo')}' />"
            + (f"<div style='font-family:var(--font-head); font-size:14px; font-weight:800; color:var(--hdr-col); margin-top:4px;'>{esc(cname)}</div>" if cname else "")
            + (f"<div style='font-size:11px; color:var(--text-muted);'>{esc(tagline)}</div>" if tagline else "")
            + "</div>"
        )
    elif cname:
        brand_hero = (
            f"<div style='display:inline-block; padding:10px 26px; border:1.5px solid var(--acc-col); border-radius:12px; background:var(--card-bg); margin-bottom:12px;'>"
            f"<div style='font-family:var(--font-head); font-size:20px; font-weight:800; color:var(--hdr-col); letter-spacing:0.01em;'>{esc(cname)}</div>"
            + (f"<div style='font-size:11.5px; color:var(--text-muted); margin-top:2px;'>{esc(tagline)}</div>" if tagline else "")
            + "</div>"
        )
    else:
        brand_hero = "<div style='height:8px;'></div>"

    pills_html = []
    for i, (k, v) in enumerate(triple_pills):
        col = "var(--hdr-col)" if i == 0 else ("#047857" if i == 1 else "var(--acc-col)")
        sep = "<div style='color:#CBD5E1;'>|</div>" if i < len(triple_pills) - 1 else ""
        pills_html.append(
            f"<div><span style='color:{col}; font-weight:700;'>{esc(k)}:</span> "
            f"<strong style='color:var(--text-main);'>{esc(v)}</strong></div>{sep}"
        )

    meta_grid_html = "".join(
        f"<div><strong style='color:var(--text-muted);'>{esc(k)}:</strong> "
        f"<span style='color:var(--text-main); font-weight:700;'>{esc(v)}</span></div>"
        for k, v in meta_pairs
    )

    hl_html = []
    for i, (k, v) in enumerate(highlight_pills):
        sep = "<span>•</span>" if i < len(highlight_pills) - 1 else ""
        hl_html.append(f"<span>{esc(k)}: <strong>{esc(v)}</strong></span>{sep}")

    footer_left = ctx["website"] or cname or "Personalised Report Edition"
    contact_bar = (
        f"<div style='font-size:10.5px; color:var(--text-muted); margin-bottom:4px;'>{' · '.join(esc(x) for x in contact_bits)}</div>"
        if contact_bits else ""
    )

    return f"""
    <div class="mr-page mr-cover-page">
        <div style="z-index:2; position:relative;">
            <div style="font-size:12.5px; font-weight:700; color:var(--hdr-col); letter-spacing:0.13em; text-transform:uppercase; margin-bottom:10px;">
                {esc(invocation)}
            </div>
            {brand_hero}
            <h1 style="font-family:var(--font-head); font-size:25px; font-weight:800; color:var(--text-main); margin:0 0 6px 0; letter-spacing:-0.02em; line-height:1.2;">
                {esc(title)}
            </h1>
            <div style="font-size:15px; font-weight:600; color:var(--acc-col); font-style:italic; margin-bottom:14px;">
                “{esc(motto)}”
            </div>
            <div style="background:var(--card-bg); border:1px solid var(--border); border-radius:28px; padding:7px 20px; display:inline-flex; gap:16px; font-size:12.4px; box-shadow:0 2px 8px rgba(0,0,0,0.03); margin-bottom:10px;">
                {''.join(pills_html)}
            </div>
        </div>

        <div style="background:var(--card-bg); border:1.5px solid var(--acc-col); border-radius:12px; padding:18px 24px; box-shadow:0 4px 16px rgba(0,0,0,0.04); max-width:560px; margin:0 auto; z-index:2; position:relative; width:100%;">
            <div style="font-size:11.8px; font-weight:700; color:#8C7B6B; text-transform:uppercase; letter-spacing:0.12em; margin-bottom:4px;">
                {esc(prepared_label)}
            </div>
            <div style="font-family:var(--font-head); font-size:22px; font-weight:800; color:var(--text-main); margin-bottom:12px; letter-spacing:-0.01em;">
                {esc(subject_name.upper())}
            </div>
            <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px 22px; text-align:left; font-size:12.6px; border-top:1px solid var(--border); padding-top:12px; margin-bottom:12px;">
                {meta_grid_html}
            </div>
            <div style="background:var(--hdr-soft); border:1px solid var(--border); border-radius:8px; padding:9px 12px; font-size:12.4px; color:var(--hdr-col); font-weight:700; display:flex; justify-content:space-around; flex-wrap:wrap; gap:6px;">
                {''.join(hl_html)}
            </div>
        </div>

        <div style="z-index:2; position:relative; max-width:590px; margin:0 auto; padding-top:6px;">
            <div style="font-size:11.8px; font-weight:800; color:var(--text-main); text-transform:uppercase; letter-spacing:0.08em; margin-bottom:3px;">
                {esc(executive_heading)}
            </div>
            <div style="font-size:13.6px; color:var(--text-main); font-weight:600; line-height:1.4; margin-bottom:8px;">
                “{esc(executive_summary)}”
            </div>
            {contact_bar}
            <div style="font-size:7.6px; color:#64748B; line-height:1.36; text-align:justify; background:var(--card-bg); padding:5px 9px; border-radius:4px; border:1px solid var(--border);">
                <strong style="color:var(--text-main);">Statutory Disclaimer &amp; Non-Liability Notice:</strong>
                This report is generated using astronomical computations and automated analytical algorithms based on user-supplied birth or query coordinates. Readings are provided strictly for informational, cultural, and personal insight purposes and do not constitute legal, financial, medical, or psychological advice. Neither the publisher nor its technology providers accept liability for decisions or outcomes arising from reliance on this document.
            </div>
        </div>

        <div style="border-top:1px solid var(--border); padding-top:6px; margin-bottom:6px; font-size:10.8px; color:#8C7B6B; display:flex; justify-content:space-between; z-index:2; position:relative;">
            <span style="font-weight:600; color:var(--text-muted);">{esc(footer_left)}</span>
            <span>Document ID: {esc(doc_id)}</span>
            <span style="font-weight:700; color:var(--hdr-col);">Page 1 of {int(total_pages)}</span>
        </div>
    </div>
    """


def render_sacred_mandala_watermark_svg(accent_col: str = "#C2964C", size: int = 250) -> str:
    rings = ""
    for r in (105, 86, 62, 34):
        rings += f"<circle cx='125' cy='125' r='{r}' fill='none' stroke='{esc(accent_col)}' stroke-width='1.3'/>"
    petals = []
    for k in range(12):
        ang = k * 30
        petals.append(
            f"<ellipse cx='125' cy='50' rx='11' ry='32' fill='none' stroke='{esc(accent_col)}' "
            f"stroke-width='1.1' transform='rotate({ang} 125 125)'/>"
        )
    return (
        f"<svg width='{size}' height='{size}' viewBox='0 0 250 250' xmlns='http://www.w3.org/2000/svg' "
        f"style='opacity:0.15; pointer-events:none;'>"
        f"{rings}{''.join(petals)}"
        f"<polygon points='125,28 208,174 42,174' fill='none' stroke='{esc(accent_col)}' stroke-width='1.2'/>"
        f"<polygon points='125,222 208,76 42,76' fill='none' stroke='{esc(accent_col)}' stroke-width='1.2'/>"
        f"<circle cx='125' cy='125' r='8' fill='{esc(accent_col)}' fill-opacity='0.35'/>"
        f"</svg>"
    )


def _format_house_planets_map(chart_houses: Dict[int, Dict[str, Any]]) -> Dict[int, List[str]]:
    res: Dict[int, List[str]] = {}
    for h in range(1, 13):
        info = chart_houses.get(h) or chart_houses.get(str(h)) or {}
        pls = info.get("planets") or []
        labels: List[str] = []
        for p in pls:
            if isinstance(p, dict):
                nm = p.get("display_name") or p.get("name", "")[:2]
                if p.get("name") == "Ascendant":
                    continue
                if p.get("retro"):
                    nm = f"{nm}(R)"
                labels.append(nm)
            else:
                labels.append(str(p))
        res[h] = labels
    return res


def render_diamond_kundali_svg(
    chart_data: Dict[str, Any],
    *,
    size: int = 340,
    style: str = "north",
    header_col: str = "#C45738",
    accent_col: str = "#C2964C",
    transparent_bg: bool = False,
) -> str:
    """Render crisp MeraRashifal-grade North Indian diamond or South Indian square Kundali SVG."""
    houses = chart_data.get("houses", {})
    lagna_sign_num = int(chart_data.get("lagna_rasi", 1) or 1)
    planets_by_house = _format_house_planets_map(houses)
    s = size

    if str(style).lower() == "south":
        # South Indian 4x4 grid indexed by Rasi 1..12
        rasi_planets: Dict[int, List[str]] = {r: [] for r in range(1, 13)}
        for h in range(1, 13):
            info = houses.get(h) or houses.get(str(h)) or {}
            r_no = int(info.get("rasi_no") or (((lagna_sign_num - 1 + (h - 1)) % 12) + 1))
            rasi_planets[r_no].extend(planets_by_house.get(h, []))

        cell = (s - 12) / 4.0
        south_coords = {
            12: (0, 0), 1: (1, 0), 2: (2, 0), 3: (3, 0),
            11: (0, 1), 4: (3, 1),
            10: (0, 2), 5: (3, 2),
            9: (0, 3), 8: (1, 3), 7: (2, 3), 6: (3, 3),
        }
        bg_style = "transparent" if transparent_bg else "#FFFFFF"
        out = [
            f"<svg width='{s}' height='{s}' viewBox='0 0 {s} {s}' xmlns='http://www.w3.org/2000/svg' "
            f"style='background:{bg_style}; border:2px solid {esc(accent_col)}; border-radius:10px; display:block; margin:0 auto;'>"
        ]
        for r_no, (gx, gy) in south_coords.items():
            x0, y0 = 6 + gx * cell, 6 + gy * cell
            fill_box = "#FAF7F2" if r_no == lagna_sign_num else "none"
            out.append(
                f"<rect x='{x0:.1f}' y='{y0:.1f}' width='{cell:.1f}' height='{cell:.1f}' "
                f"fill='{fill_box}' stroke='{esc(accent_col)}' stroke-width='1.5'/>"
            )
            tag = f"{r_no} (As)" if r_no == lagna_sign_num else str(r_no)
            out.append(
                f"<text x='{x0 + 6:.1f}' y='{y0 + 15:.1f}' fill='{esc(header_col)}' font-size='10.5' "
                f"font-family='sans-serif' font-weight='800'>{esc(tag)}</text>"
            )
            pls = rasi_planets.get(r_no, [])
            for idx, pl in enumerate(pls[:4]):
                py = y0 + 30 + idx * 14
                out.append(
                    f"<text x='{x0 + cell / 2:.1f}' y='{py:.1f}' fill='{_planet_color(pl)}' font-size='11' "
                    f"font-family='sans-serif' font-weight='700' text-anchor='middle'>{esc(pl)}</text>"
                )
        out.append(
            f"<text x='{s/2:.1f}' y='{s/2:.1f}' fill='{esc(header_col)}' font-size='13' "
            f"font-family='sans-serif' font-weight='800' text-anchor='middle'>{esc(chart_data.get('div', 'D1'))} CHART</text>"
        )
        out.append("</svg>")
        return "".join(out)

    # North Indian Diamond SVG (exact proportional centroids)
    half = s / 2.0
    scale = s / 460.0
    bg_css = "transparent" if transparent_bg else "#FFFFFF"
    poly_opacity = "0.14" if transparent_bg else "0.35"

    out = [
        f"<svg width='{s}' height='{s}' viewBox='0 0 {s} {s}' xmlns='http://www.w3.org/2000/svg' "
        f"style='background:{bg_css}; border:2.2px solid {esc(accent_col)}; border-radius:10px; box-shadow:0 4px 14px rgba(0,0,0,0.04); display:block; margin:0 auto; position:relative; z-index:2;'>",
        f"<rect x='5' y='5' width='{s - 10}' height='{s - 10}' fill='none' stroke='{esc(accent_col)}' stroke-width='2.0'/>",
        f"<line x1='5' y1='5' x2='{s - 5}' y2='{s - 5}' stroke='#D8CFBF' stroke-width='1.5'/>",
        f"<line x1='{s - 5}' y1='5' x2='5' y2='{s - 5}' stroke='#D8CFBF' stroke-width='1.5'/>",
        f"<polygon points='{half:.1f},5 {s - 5},{half:.1f} {half:.1f},{s - 5} 5,{half:.1f}' fill='#FAF7F2' fill-opacity='{poly_opacity}' stroke='{esc(accent_col)}' stroke-width='1.6'/>",
        f"<circle cx='{half:.1f}' cy='{half:.1f}' r='{max(5, 11 * scale):.1f}' fill='{esc(accent_col)}' fill-opacity='0.18'/>",
        f"<circle cx='{half:.1f}' cy='{half:.1f}' r='{max(2, 3.2 * scale):.1f}' fill='{esc(header_col)}'/>",
    ]

    house_coords = {
        1:  (0.50, 0.145, 0.50, 0.315),
        2:  (0.36, 0.085, 0.23, 0.125),
        3:  (0.085, 0.15, 0.135, 0.255),
        4:  (0.145, 0.515, 0.31, 0.50),
        5:  (0.085, 0.86, 0.135, 0.72),
        6:  (0.36, 0.925, 0.23, 0.855),
        7:  (0.50, 0.875, 0.50, 0.675),
        8:  (0.64, 0.925, 0.77, 0.855),
        9:  (0.915, 0.86, 0.865, 0.72),
        10: (0.855, 0.515, 0.69, 0.50),
        11: (0.915, 0.15, 0.865, 0.255),
        12: (0.64, 0.085, 0.77, 0.125),
    }

    num_fs = max(10.0, 17.5 * scale)
    pl_fs = max(8.5, 13.0 * scale)
    dy = max(10.5, 16.0 * scale)

    for h in range(1, 13):
        nx_f, ny_f, px_f, py_f = house_coords[h]
        nx, ny, px, py = nx_f * s, ny_f * s, px_f * s, py_f * s
        sign_num = ((lagna_sign_num - 1 + (h - 1)) % 12) + 1
        out.append(
            f"<text x='{nx:.1f}' y='{ny:.1f}' fill='{esc(header_col)}' font-size='{num_fs:.1f}' "
            f"font-family='sans-serif' font-weight='800' text-anchor='middle'>{sign_num}</text>"
        )
        pls = planets_by_house.get(h, [])
        if pls:
            total_h = (len(pls) - 1) * dy
            start_y = py - total_h / 2.0
            for idx, pl in enumerate(pls[:5]):
                yy = start_y + idx * dy
                out.append(
                    f"<text x='{px:.1f}' y='{yy:.1f}' fill='{_planet_color(pl)}' font-size='{pl_fs:.1f}' "
                    f"font-family='sans-serif' font-weight='700' text-anchor='middle'>{esc(pl)}</text>"
                )
    out.append("</svg>")
    return "".join(out)


def render_varga_card_svg(
    chart_data: Dict[str, Any],
    title: str,
    *,
    size: int = 166,
    style: str = "north",
    header_col: str = "#C45738",
    accent_col: str = "#C2964C",
) -> str:
    svg = render_diamond_kundali_svg(
        chart_data,
        size=size,
        style=style,
        header_col=header_col,
        accent_col=accent_col,
        transparent_bg=False,
    )
    return (
        "<div style='display:flex; flex-direction:column; align-items:center;'>"
        f"{svg}"
        f"<div style='font-size:10.5px; font-weight:700; color:var(--text-main); margin-top:4px; text-align:center;'>{esc(title)}</div>"
        "</div>"
    )


def render_shadbala_bars_svg(bars: List[Dict[str, Any]], header_col: str = "#C45738") -> str:
    w, h = 560, 96
    out = [
        f"<svg width='100%' height='96' viewBox='0 0 {w} {h}' xmlns='http://www.w3.org/2000/svg' "
        "style='background:#FFFFFF; border:1px solid #ECE6DD; border-radius:8px; padding:4px; display:block;'>"
    ]
    n = max(1, len(bars))
    col_w = (w - 24) / n
    for i, b in enumerate(bars):
        x = 12 + i * col_w
        bw = max(24, col_w - 16)
        pct = float(b.get("pct", 100) or 100)
        capped = min(max(pct, 25.0), 170.0)
        bh = round((capped / 170.0) * 44.0, 1)
        by = round(58.0 - bh, 1)
        col = b.get("color") or header_col
        cx = x + bw / 2.0
        out.append(f"<rect x='{x:.1f}' y='{by:.1f}' width='{bw:.1f}' height='{bh:.1f}' rx='4' fill='{esc(col)}'/>")
        out.append(f"<text x='{cx:.1f}' y='{by - 3:.1f}' fill='#111827' font-size='10.5' font-family='sans-serif' font-weight='800' text-anchor='middle'>{int(round(pct))}%</text>")
        out.append(f"<text x='{cx:.1f}' y='72' fill='#374151' font-size='10' font-family='sans-serif' font-weight='700' text-anchor='middle'>{esc(b.get('label', ''))}</text>")
        out.append(f"<text x='{cx:.1f}' y='84' fill='#8C7B6B' font-size='9.2' font-family='sans-serif' text-anchor='middle'>{esc(b.get('sub', ''))}</text>")
    out.append("</svg>")
    return "".join(out)


def render_energy_wave_svg(points: List[Dict[str, Any]], header_col: str = "#C45738", accent_col: str = "#C2964C") -> str:
    w, h = 560, 102
    if not points:
        return ""
    xs = [36 + i * ((w - 72) / max(1, len(points) - 1)) for i in range(len(points))]
    coords = []
    for i, pt in enumerate(points):
        score = min(max(float(pt.get("score", 70)), 30.0), 100.0)
        y = 82.0 - ((score - 25.0) / 75.0) * 56.0
        coords.append((xs[i], y, pt))
    d_parts = [f"M {coords[0][0]:.1f},{coords[0][1]:.1f}"]
    for i in range(len(coords) - 1):
        x1, y1, _ = coords[i]
        x2, y2, _ = coords[i + 1]
        mx = (x1 + x2) / 2.0
        d_parts.append(f"C {mx:.1f},{y1:.1f} {mx:.1f},{y2:.1f} {x2:.1f},{y2:.1f}")
    path_d = " ".join(d_parts)
    fill_d = f"{path_d} L {coords[-1][0]:.1f},88 L {coords[0][0]:.1f},88 Z"

    dots = []
    for x, y, pt in coords:
        dots.append(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='4' fill='{esc(header_col)}' stroke='#FFFFFF' stroke-width='1.5'/>")
        dots.append(f"<text x='{x:.1f}' y='{y - 7:.1f}' fill='#111827' font-size='9.5' font-weight='800' font-family='sans-serif' text-anchor='middle'>{int(round(pt['score']))}%</text>")
        dots.append(f"<text x='{x:.1f}' y='97' fill='#4B5563' font-size='9.5' font-weight='700' font-family='sans-serif' text-anchor='middle'>{esc(pt['label'])}</text>")

    return (
        f"<svg width='100%' height='102' viewBox='0 0 {w} {h}' xmlns='http://www.w3.org/2000/svg' style='background:#FFFFFF; border:1px solid #ECE6DD; border-radius:8px; display:block;'>"
        f"<defs><linearGradient id='mrWaveFill' x1='0%' y1='0%' x2='0%' y2='100%'>"
        f"<stop offset='0%' stop-color='{esc(header_col)}' stop-opacity='0.18'/>"
        f"<stop offset='100%' stop-color='{esc(header_col)}' stop-opacity='0.0'/>"
        f"</linearGradient></defs>"
        f"<line x1='28' y1='26' x2='{w - 28}' y2='26' stroke='#F0EAE1' stroke-dasharray='4'/>"
        f"<line x1='28' y1='54' x2='{w - 28}' y2='54' stroke='#F0EAE1' stroke-dasharray='4'/>"
        f"<line x1='28' y1='82' x2='{w - 28}' y2='82' stroke='#F0EAE1' stroke-dasharray='4'/>"
        f"<path d='{fill_d}' fill='url(#mrWaveFill)'/>"
        f"<path d='{path_d}' fill='none' stroke='{esc(accent_col)}' stroke-width='2.8' stroke-linecap='round'/>"
        f"{''.join(dots)}</svg>"
    )


def render_guna_gauge_svg(score: float, max_score: float = 36.0, header_col: str = "#C45738") -> str:
    pct = min(max(float(score) / float(max_score or 36.0), 0.0), 1.0)
    r = 52
    circ = 3.14159 * r
    dash = round(circ * pct, 1)
    arc_col = "#047857" if pct >= 0.6 else ("#D97706" if pct >= 0.5 else header_col)
    return (
        f"<svg width='160' height='100' viewBox='0 0 160 100' xmlns='http://www.w3.org/2000/svg' style='display:block; margin:0 auto;'>"
        f"<path d='M 28 84 A 52 52 0 0 1 132 84' fill='none' stroke='#ECE6DD' stroke-width='12' stroke-linecap='round'/>"
        f"<path d='M 28 84 A 52 52 0 0 1 132 84' fill='none' stroke='{esc(arc_col)}' stroke-width='12' stroke-linecap='round' "
        f"stroke-dasharray='{dash} {circ:.1f}'/>"
        f"<text x='80' y='68' fill='#111827' font-size='21' font-weight='800' font-family='sans-serif' text-anchor='middle'>{score}</text>"
        f"<text x='80' y='84' fill='#6B7280' font-size='10.5' font-weight='700' font-family='sans-serif' text-anchor='middle'>OUT OF {int(max_score)}</text>"
        f"</svg>"
    )


def clean_western_wheel_svg(raw_svg: str, max_px: int = 290) -> str:
    if not raw_svg or "<svg" not in raw_svg.lower():
        return ""
    s = re.sub(r"<\?xml[^>]*\?>", "", raw_svg, flags=re.I)
    s = re.sub(r"<!DOCTYPE[^>]*>", "", s, flags=re.I)
    s = re.sub(
        r"<svg([^>]*)>",
        f"<svg\\1 style='width:100%; max-width:{max_px}px; height:auto; display:block; margin:0 auto; border-radius:12px;'>",
        s,
        count=1,
        flags=re.I,
    )
    return s


def render_dasha_pathway_svg(
    p1_dates: str, p1_label: str, pivot_date: str, pivot_label: str,
    p2_dates: str, p2_label: str, header_col: str = "#C45738", accent_col: str = "#C2964C",
) -> str:
    w, h = 560, 76
    return (
        f"<svg width='100%' height='76' viewBox='0 0 {w} {h}' xmlns='http://www.w3.org/2000/svg' "
        f"style='background:#FFFFFF; border:1px solid #ECE6DD; border-radius:8px; display:block;'>"
        f"<line x1='55' y1='37' x2='505' y2='37' stroke='#ECE6DD' stroke-width='5' stroke-linecap='round'/>"
        f"<line x1='55' y1='37' x2='280' y2='37' stroke='{esc(header_col)}' stroke-width='5' stroke-linecap='round'/>"
        f"<line x1='280' y1='37' x2='495' y2='37' stroke='#047857' stroke-width='5' stroke-dasharray='5 4' stroke-linecap='round'/>"
        f"<circle cx='95' cy='37' r='8' fill='{esc(header_col)}' stroke='#FFFFFF' stroke-width='2'/>"
        f"<text x='95' y='18' fill='#111827' font-size='10.5' font-weight='800' font-family='sans-serif' text-anchor='middle'>{esc(p1_dates)}</text>"
        f"<text x='95' y='59' fill='#4B5563' font-size='10' font-weight='700' font-family='sans-serif' text-anchor='middle'>{esc(p1_label)}</text>"
        f"<circle cx='280' cy='37' r='11' fill='{esc(accent_col)}' stroke='#FFFFFF' stroke-width='2.5'/>"
        f"<text x='280' y='16' fill='{esc(header_col)}' font-size='11' font-weight='800' font-family='sans-serif' text-anchor='middle'>{esc(pivot_date)}</text>"
        f"<text x='280' y='60' fill='#111827' font-size='10.5' font-weight='800' font-family='sans-serif' text-anchor='middle'>{esc(pivot_label)}</text>"
        f"<circle cx='465' cy='37' r='8' fill='#047857' stroke='#FFFFFF' stroke-width='2'/>"
        f"<text x='465' y='18' fill='#111827' font-size='10.5' font-weight='800' font-family='sans-serif' text-anchor='middle'>{esc(p2_dates)}</text>"
        f"<text x='465' y='59' fill='#4B5563' font-size='10' font-weight='700' font-family='sans-serif' text-anchor='middle'>{esc(p2_label)}</text>"
        f"</svg>"
    )


def render_panchamahabhuta_radar_svg(values: Dict[str, float], header_col: str = "#C45738") -> str:
    elements = [
        ("Agni (Fire)", float(values.get("Agni", 0.80)), -90),
        ("Prithvi (Earth)", float(values.get("Prithvi", 0.65)), -18),
        ("Vayu (Air)", float(values.get("Vayu", 0.75)), 54),
        ("Jala (Water)", float(values.get("Jala", 0.70)), 126),
        ("Akash (Space)", float(values.get("Akash", 0.72)), 198),
    ]
    cx, cy, r = 95, 80, 40
    parts = [
        "<svg width='190' height='160' viewBox='0 0 190 160' xmlns='http://www.w3.org/2000/svg' "
        "style='background:#FFFFFF; border:1px solid #ECE6DD; border-radius:8px; display:block; margin:0 auto;'>"
    ]
    for ring in (1, 2, 3):
        rr = r * (ring / 3.0)
        pts = " ".join(
            f"{round(cx + rr * math.cos(math.radians(a)))},{round(cy + rr * math.sin(math.radians(a)))}"
            for _, _, a in elements
        )
        parts.append(f"<polygon points='{pts}' fill='none' stroke='#F0EAE1' stroke-width='1'/>")
    dpts = []
    for name, val, a in elements:
        rad = math.radians(a)
        x_end, y_end = round(cx + r * math.cos(rad)), round(cy + r * math.sin(rad))
        parts.append(f"<line x1='{cx}' y1='{cy}' x2='{x_end}' y2='{y_end}' stroke='#ECE6DD' stroke-width='1'/>")
        dr = r * min(max(val, 0.2), 1.0)
        dx, dy = round(cx + dr * math.cos(rad)), round(cy + dr * math.sin(rad))
        dpts.append(f"{dx},{dy}")
        lx, ly = round(cx + (r + 17) * math.cos(rad)), round(cy + (r + 15) * math.sin(rad)) + 3
        parts.append(f"<text x='{lx}' y='{ly}' fill='#4B5563' font-size='9.5' font-family='sans-serif' font-weight='700' text-anchor='middle'>{esc(name.split()[0])}</text>")
    parts.append(f"<polygon points='{' '.join(dpts)}' fill='{esc(header_col)}' fill-opacity='0.24' stroke='{esc(header_col)}' stroke-width='1.8'/>")
    parts.append("</svg>")
    return "".join(parts)


def render_loshu_grid_svg(counts: Dict[int, int], header_col: str = "#C45738", accent_col: str = "#C2964C") -> str:
    # Classical 3x3 Lo Shu Matrix layout: Top [4,9,2], Mid [3,5,7], Bottom [8,1,6]
    grid_nums = [[4, 9, 2], [3, 5, 7], [8, 1, 6]]
    labels = {4: "Wealth/Mind", 9: "Fame/Will", 2: "Marriage", 3: "Family", 5: "Balance", 7: "Children", 8: "Knowledge", 1: "Career", 6: "Mentors"}
    out = [
        f"<svg width='255' height='255' viewBox='0 0 270 270' xmlns='http://www.w3.org/2000/svg' "
        f"style='background:#FFFFFF; border:2px solid {esc(accent_col)}; border-radius:10px; display:block; margin:0 auto;'>"
    ]
    for r_i, row in enumerate(grid_nums):
        for c_i, num in enumerate(row):
            x, y = 9 + c_i * 84, 9 + r_i * 84
            cnt = int(counts.get(num, 0) or 0)
            fill = _hex_to_rgba(header_col, 0.14) if cnt >= 2 else ("#FAF7F2" if cnt == 1 else "#F9FAFB")
            num_col = header_col if cnt > 0 else "#CBD5E1"
            disp = (str(num) * min(cnt, 4)) if cnt > 0 else f"({num})"
            out.append(f"<rect x='{x}' y='{y}' width='80' height='80' rx='6' fill='{fill}' stroke='{esc(accent_col)}' stroke-width='1.2'/>")
            out.append(f"<text x='{x + 40}' y='{y + 42}' fill='{num_col}' font-size='22' font-family='sans-serif' font-weight='800' text-anchor='middle'>{esc(disp)}</text>")
            out.append(f"<text x='{x + 40}' y='{y + 66}' fill='#4B5563' font-size='9' font-family='sans-serif' font-weight='700' text-anchor='middle'>{esc(labels.get(num, ''))}</text>")
    out.append("</svg>")
    return "".join(out)


def render_palm_topography_svg(hand: str = "Right", header_col: str = "#C45738", accent_col: str = "#C2964C") -> str:
    """Clean Samudrik Shastra vector palm diagram when client does not upload a photo."""
    return (
        f"<svg width='260' height='290' viewBox='0 0 260 290' xmlns='http://www.w3.org/2000/svg' "
        f"style='background:#FAF7F2; border:2px solid {esc(accent_col)}; border-radius:12px; display:block; margin:0 auto;'>"
        "<path d='M80,260 L74,175 Q60,150 44,125 Q38,112 52,108 Q64,106 76,128 L78,70 Q80,50 92,50 Q104,50 105,72 L107,42 Q110,22 124,22 Q137,22 138,44 L141,48 Q144,28 157,28 Q169,28 170,50 L172,74 Q175,58 187,58 Q197,58 197,78 L194,165 Q192,215 168,260 Z' "
        "fill='#FFF7ED' stroke='#D8B48A' stroke-width='2.5'/>"
        f"<path d='M188,115 Q145,120 92,102' fill='none' stroke='{esc(header_col)}' stroke-width='3.2' stroke-linecap='round'/>"
        "<path d='M80,128 Q132,140 185,158' fill='none' stroke='#312E81' stroke-width='3.2' stroke-linecap='round'/>"
        "<path d='M80,128 Q108,168 102,235' fill='none' stroke='#047857' stroke-width='3.4' stroke-linecap='round'/>"
        f"<path d='M132,248 Q134,185 130,108' fill='none' stroke='{esc(accent_col)}' stroke-width='2.8' stroke-dasharray='5 3' stroke-linecap='round'/>"
        f"<text x='130' y='278' fill='{esc(header_col)}' font-size='10.5' font-family='sans-serif' font-weight='800' text-anchor='middle'>{esc(hand.upper())} PALM · SAMUDRIK LINES</text>"
        "</svg>"
    )
