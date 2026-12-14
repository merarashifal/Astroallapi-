"""
payments.py — Razorpay Checkout Integration (Orders, HMAC Signature Verification, Webhooks)
and Server-Side ReportLab PDF Invoice / Receipt Generator with AstroAllAPI Logo.
"""
from __future__ import annotations

import hmac
import hashlib
import io
import json
import os
import time
from typing import Any, Dict, Optional

import httpx
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
except Exception:
    pass

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
LOGO_PNG_PATH = os.path.join(BASE_DIR, "static", "img", "merarashifal-logo.png")
if not os.path.exists(LOGO_PNG_PATH):
    LOGO_PNG_PATH = os.path.join(BASE_DIR, "static", "img", "logo.png")
DEFAULT_SELLER_ADDRESS = "Mall Road, Ashinsa Khand 2, Indirapuram, Ghaziabad, U.P. Pin: 202014."


def get_razorpay_config() -> Dict[str, str]:
    return {
        "key_id": (os.getenv("RAZORPAY_KEY_ID") or "").strip(),
        "key_secret": (os.getenv("RAZORPAY_KEY_SECRET") or "").strip(),
        "webhook_secret": (os.getenv("RAZORPAY_WEBHOOK_SECRET") or "").strip(),
        "payment_mode": (os.getenv("PAYMENT_MODE") or "").strip().lower(),
    }


def is_razorpay_configured() -> bool:
    cfg = get_razorpay_config()
    return bool(cfg["key_id"] and cfg["key_secret"])


def is_sandbox_recharge_allowed() -> bool:
    cfg = get_razorpay_config()
    if cfg["payment_mode"] == "sandbox":
        return True
    if cfg["payment_mode"] == "live" or is_razorpay_configured():
        return False
    return True


def create_razorpay_order(
    *,
    amount_paise: int,
    currency: str = "INR",
    receipt: str,
    notes: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    cfg = get_razorpay_config()
    if not cfg["key_id"] or not cfg["key_secret"]:
        raise RuntimeError("Razorpay keys are not configured on the server.")
    if amount_paise < 100:
        raise ValueError("Order amount must be at least ₹1.00 (100 paise).")

    payload: Dict[str, Any] = {
        "amount": int(amount_paise),
        "currency": currency,
        "receipt": receipt[:40],
        "payment_capture": 1,
    }
    if notes:
        payload["notes"] = {str(k): str(v)[:200] for k, v in notes.items()}

    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            "https://api.razorpay.com/v1/orders",
            json=payload,
            auth=(cfg["key_id"], cfg["key_secret"]),
        )
    if resp.status_code >= 400:
        try:
            err_msg = resp.json().get("error", {}).get("description") or resp.text
        except Exception:
            err_msg = resp.text
        raise RuntimeError(f"Razorpay order creation failed ({resp.status_code}): {err_msg}")
    return resp.json()


def fetch_razorpay_payment(payment_id: str) -> Optional[Dict[str, Any]]:
    cfg = get_razorpay_config()
    if not cfg["key_id"] or not cfg["key_secret"] or not payment_id:
        return None
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(
                f"https://api.razorpay.com/v1/payments/{payment_id}",
                auth=(cfg["key_id"], cfg["key_secret"]),
            )
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return None


def verify_razorpay_checkout_signature(order_id: str, payment_id: str, signature: str) -> bool:
    cfg = get_razorpay_config()
    if not cfg["key_secret"] or not order_id or not payment_id or not signature:
        return False
    msg = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(cfg["key_secret"].encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def verify_razorpay_webhook_signature(raw_body: bytes, signature: str) -> bool:
    cfg = get_razorpay_config()
    secret = cfg["webhook_secret"]
    if not secret or not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def create_razorpay_subscription(
    *,
    plan_id: str,
    total_count: int = 120,
    customer_notify: int = 1,
    notes: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Creates a monthly/recurring subscription via Razorpay Subscriptions API (v1/subscriptions)."""
    cfg = get_razorpay_config()
    if not cfg["key_id"] or not cfg["key_secret"]:
        raise RuntimeError("Razorpay keys are not configured on the server.")
    clean_plan = (plan_id or "").strip()
    if not clean_plan:
        raise ValueError("Razorpay Plan ID (plan_...) is missing for this subscription tier.")

    payload: Dict[str, Any] = {
        "plan_id": clean_plan,
        "total_count": max(1, min(int(total_count or 120), 360)),
        "customer_notify": 1 if customer_notify else 0,
    }
    if notes:
        payload["notes"] = {str(k): str(v)[:200] for k, v in notes.items()}

    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            "https://api.razorpay.com/v1/subscriptions",
            json=payload,
            auth=(cfg["key_id"], cfg["key_secret"]),
        )
    if resp.status_code >= 400:
        try:
            err_msg = resp.json().get("error", {}).get("description") or resp.text
        except Exception:
            err_msg = resp.text
        raise RuntimeError(f"Razorpay subscription creation failed ({resp.status_code}): {err_msg}")
    return resp.json()


def fetch_razorpay_subscription(subscription_id: str) -> Optional[Dict[str, Any]]:
    cfg = get_razorpay_config()
    if not cfg["key_id"] or not cfg["key_secret"] or not subscription_id:
        return None
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(
                f"https://api.razorpay.com/v1/subscriptions/{subscription_id}",
                auth=(cfg["key_id"], cfg["key_secret"]),
            )
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return None


def cancel_razorpay_subscription(subscription_id: str, cancel_at_cycle_end: bool = True) -> Dict[str, Any]:
    """Cancels an active Razorpay subscription (default: at end of current billing cycle)."""
    cfg = get_razorpay_config()
    if not cfg["key_id"] or not cfg["key_secret"]:
        raise RuntimeError("Razorpay keys are not configured on the server.")
    with httpx.Client(timeout=15.0) as client:
        resp = client.post(
            f"https://api.razorpay.com/v1/subscriptions/{subscription_id}/cancel",
            json={"cancel_at_cycle_end": 1 if cancel_at_cycle_end else 0},
            auth=(cfg["key_id"], cfg["key_secret"]),
        )
    if resp.status_code >= 400:
        try:
            err_msg = resp.json().get("error", {}).get("description") or resp.text
        except Exception:
            err_msg = resp.text
        raise RuntimeError(f"Razorpay subscription cancellation failed ({resp.status_code}): {err_msg}")
    return resp.json()


def verify_razorpay_subscription_signature(subscription_id: str, payment_id: str, signature: str) -> bool:
    """Verifies Razorpay Checkout Subscription callback HMAC (razorpay_payment_id|razorpay_subscription_id)."""
    cfg = get_razorpay_config()
    if not cfg["key_secret"] or not subscription_id or not payment_id or not signature:
        return False
    msg = f"{payment_id}|{subscription_id}".encode("utf-8")
    expected = hmac.new(cfg["key_secret"].encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


# ─── Central MeraRashifal.com Billing Bridge ──────────────────────────────────

def get_central_billing_config() -> Dict[str, str]:
    raw_secret = (os.getenv("MR_BILLING_SHARED_SECRET") or os.getenv("RAZORPAY_KEY_SECRET") or "").strip()
    return {
        "enabled": "0" if (os.getenv("MR_CENTRAL_BILLING_ENABLED") or "1").strip().lower() in ("0", "false", "no", "off") else "1",
        "url": (os.getenv("MR_CENTRAL_BILLING_URL") or "https://merarashifal.com/wp-json/mr/v1/billing/issue-invoice").strip(),
        "raw_secret": raw_secret,
    }


def _central_billing_signing_key(raw_secret: str) -> str:
    return hmac.new(raw_secret.encode("utf-8"), b"mr-central-billing-v1", hashlib.sha256).hexdigest()


def request_central_invoice_number(invoice: Dict[str, Any]) -> Dict[str, Any]:
    """
    Request an official MT/{FY}/{MM}/{SEQ} invoice number from central MeraRashifal.com
    billing endpoint. Never raises on transient network failures so checkout credits are safe.
    """
    cfg = get_central_billing_config()
    if cfg["enabled"] != "1" or not cfg["url"] or not cfg["raw_secret"]:
        return {"ok": False, "error": "Central billing bridge disabled or missing secret."}

    payload = {
        "source": "astroallapi",
        "external_invoice_id": str(invoice.get("id") or ""),
        "provisional_bill_no": str(invoice.get("invoice_number") or ""),
        "gateway": str(invoice.get("gateway") or "razorpay"),
        "gateway_mode": "live" if (get_razorpay_config().get("payment_mode") == "live" or get_razorpay_config().get("key_id", "").startswith("rzp_live_")) else "test",
        "gateway_order_id": str(invoice.get("gateway_order_id") or ""),
        "gateway_payment_id": str(invoice.get("gateway_payment_id") or ""),
        "item_key": str(invoice.get("item_title") or "api_pack").lower().replace(" ", "_")[:60],
        "item_name": str(invoice.get("item_title") or "AstroAllAPI Credits"),
        "gross_amount": float(invoice.get("original_subtotal") or invoice.get("subtotal") or invoice.get("total_amount") or 0),
        "discount_amount": float(invoice.get("discount_amount") or 0),
        "net_amount": float(invoice.get("total_amount") or 0),
        "currency": str(invoice.get("currency") or "INR"),
        "customer_name": str(invoice.get("billed_to_name") or invoice.get("billed_to_company") or "Developer Account"),
        "customer_email": str(invoice.get("billed_to_email") or ""),
        "customer_phone": str(invoice.get("billed_to_mobile") or ""),
        "billing_company": str(invoice.get("billed_to_company") or ""),
        "billing_gstin": str(invoice.get("billed_to_gstin") or ""),
        "billing_address": str(invoice.get("billed_to_address") or ""),
        "billing_city": str(invoice.get("billed_to_city") or ""),
        "billing_state": str(invoice.get("billed_to_state") or ""),
        "billing_country": str(invoice.get("billed_to_country") or ""),
        "billing_pincode": str(invoice.get("billed_to_postal_code") or ""),
        "coupon_code": str(invoice.get("coupon_code") or ""),
        "credits_added": float(invoice.get("credits_added") or 0),
        "chat_credits_added": int(invoice.get("chat_credits_added") or 0),
    }
    raw_body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    ts = str(int(time.time()))
    signing_key = _central_billing_signing_key(cfg["raw_secret"])
    sig = hmac.new(signing_key.encode("utf-8"), f"{ts}.{raw_body}".encode("utf-8"), hashlib.sha256).hexdigest()

    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (compatible; AstroAllAPI-BillingSync/1.0; +https://astroallapi.com)",
        "X-MR-Billing-Timestamp": ts,
        "X-MR-Billing-Signature": sig,
    }
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.post(cfg["url"], content=raw_body.encode("utf-8"), headers=headers)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("ok") and data.get("invoice_number"):
                return {
                    "ok": True,
                    "invoice_number": str(data["invoice_number"]).strip(),
                    "internal_txn_id": str(data.get("internal_txn_id") or ""),
                    "invoice_url": str(data.get("invoice_url") or ""),
                }
        return {"ok": False, "error": f"HTTP {resp.status_code}: {resp.text[:180]}"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


# ─── PDF Invoice / Receipt Generator ──────────────────────────────────────────

def generate_invoice_pdf_bytes(invoice: Dict[str, Any], user: Dict[str, Any]) -> bytes:
    """
    Generate a publication-grade A4 PDF Invoice / Payment Receipt using ReportLab
    with the AstroAllAPI logo. Uses ASCII 'INR' currency prefix to guarantee clean glyph rendering.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Invoice {invoice.get('invoice_number', '')}",
        author="AstroAllAPI",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "InvBrand",
        parent=styles["Heading1"],
        fontSize=17,
        leading=21,
        textColor=colors.HexColor("#0f172a"),
        fontName="Helvetica-Bold",
        spaceAfter=2,
    )
    muted_style = ParagraphStyle(
        "InvMuted",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#475569"),
    )
    label_style = ParagraphStyle(
        "InvLabel",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#64748b"),
        fontName="Helvetica-Bold",
    )
    val_style = ParagraphStyle(
        "InvVal",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#0f172a"),
    )
    right_val = ParagraphStyle(
        "InvRightVal",
        parent=val_style,
        alignment=2,
    )

    tax_rate = float(invoice.get("tax_rate") or 0.0)
    has_tax = tax_rate > 0.0
    doc_heading = "TAX INVOICE" if has_tax else "INVOICE / PAYMENT RECEIPT"
    currency = invoice.get("currency") or "INR"
    seller_name = (invoice.get("seller_name") or os.getenv("INVOICE_SELLER_NAME") or "MeraRashifal Technologies").strip()
    seller_sub = (
        invoice.get("seller_subtitle")
        or os.getenv("INVOICE_SELLER_SUBTITLE")
        or "AstroAllAPI — Universal Vedic, Western & AI Astrology Infrastructure"
    ).strip()
    seller_email = (invoice.get("seller_email") or os.getenv("INVOICE_SELLER_EMAIL") or "support@astroallapi.com").strip()
    seller_gstin = (invoice.get("seller_gstin") or os.getenv("INVOICE_SELLER_GSTIN") or "").strip()
    seller_address = (invoice.get("seller_address") or os.getenv("INVOICE_SELLER_ADDRESS") or DEFAULT_SELLER_ADDRESS).strip()

    story = []

    # Header with MeraRashifal Logo + Company Name & Address on left, Invoice meta on right
    left_rows = []
    if os.path.exists(LOGO_PNG_PATH):
        logo_img = RLImage(LOGO_PNG_PATH, width=77, height=36)
        logo_img.hAlign = "LEFT"
        left_rows.append([logo_img])

    seller_lines = f"<b>{seller_name}</b><br/><font size='7.5' color='#475569'>{seller_address}</font><br/><font size='8' color='#475569'>{seller_sub}<br/>{seller_email} | https://astroallapi.com</font>"
    if seller_gstin:
        seller_lines += f"<br/><font size='8' color='#334155'>GSTIN: {seller_gstin}</font>"
    brand_text = Paragraph(seller_lines, ParagraphStyle("SellerTxt", parent=styles["Normal"], fontSize=12.5, leading=13.5))
    left_rows.append([brand_text])

    left_hdr = Table(left_rows, colWidths=[295])
    left_hdr.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))

    inv_num = invoice.get("invoice_number", "")
    ext_bill = (invoice.get("external_bill_no") or "").strip()
    inv_date = str(invoice.get("created_at", ""))[:10]
    inv_status = invoice.get("payment_status", "PAID")
    is_temp_bill = str(inv_num).upper().startswith("TMP-")
    bill_subline = f"<font size='7.5' color='#b45309'>Provisional Temp Bill No.</font><br/>" if is_temp_bill else ""
    if ext_bill and ext_bill != inv_num:
        bill_subline += f"<font size='8' color='#334155'>MeraRashifal Bill: <b>{ext_bill}</b></font><br/>"

    right_hdr = Paragraph(
        f"<font size='8' color='#64748b'><b>{doc_heading}</b></font><br/>"
        f"<font size='12' color='#0f172a'><b>{inv_num}</b></font><br/>"
        f"{bill_subline}"
        f"<font size='8.5' color='#475569'>Date: {inv_date}</font><br/>"
        f"<font size='8.5' color='#059669'><b>Status: {inv_status}</b></font>",
        right_val,
    )

    hdr_tbl = Table([[left_hdr, right_hdr]], colWidths=[300, 190])
    hdr_tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    story.append(hdr_tbl)
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1")))
    story.append(Spacer(1, 12))

    # Billed To (prefer frozen invoice snapshot, fallback to user profile) + Payment Meta
    b_name = invoice.get("billed_to_company") or invoice.get("billed_to_name") or user.get("company_name") or user.get("name") or "Developer Account"
    b_person = invoice.get("billed_to_name") or user.get("name") or ""
    b_email = invoice.get("billed_to_email") or user.get("email") or ""
    b_gstin = invoice.get("billed_to_gstin") or user.get("gstin") or ""
    b_addr = invoice.get("billed_to_address") or user.get("billing_address") or ""
    b_city = (invoice.get("billed_to_city") or user.get("billing_city") or "").strip()
    b_state = (invoice.get("billed_to_state") or user.get("billing_state") or "").strip()
    b_postal = (invoice.get("billed_to_postal_code") or user.get("billing_postal_code") or "").strip()
    b_country = (invoice.get("billed_to_country") or user.get("billing_country") or "").strip()
    raw_mob = str(user.get("mobile") or "")
    b_mob = (invoice.get("billed_to_mobile") or ("" if raw_mob.startswith("user:") else raw_mob)).strip()

    cust_lines = [f"<b>{b_name}</b>"]
    if b_person and b_person != b_name:
        cust_lines.append(f"Attn: {b_person}")
    if b_email:
        cust_lines.append(b_email)
    if b_mob:
        cust_lines.append(f"Mobile: {b_mob}")
    if b_gstin:
        cust_lines.append(f"Customer GSTIN: {b_gstin}")
    if b_addr:
        cust_lines.append(b_addr)
    loc_bits = [p for p in [b_city, b_state] if p]
    region_line = ", ".join(loc_bits)
    if b_postal:
        region_line = f"{region_line} - {b_postal}" if region_line else b_postal
    if b_country:
        region_line = f"{region_line}, {b_country}" if region_line else b_country
    if region_line:
        cust_lines.append(region_line)

    pay_lines = [
        f"<b>Billing Entity:</b> {seller_name}",
        f"<b>Method:</b> {invoice.get('payment_method', 'Razorpay')}",
        f"<b>Currency:</b> {currency}",
        f"<b>Credits Provisioned:</b> {int(float(invoice.get('credits_added') or 0)):,}",
    ]
    if invoice.get("gateway_payment_id"):
        pay_lines.append(f"<b>Payment ID:</b> {invoice['gateway_payment_id']}")
    if invoice.get("gateway_order_id"):
        pay_lines.append(f"<b>Order ID:</b> {invoice['gateway_order_id']}")

    meta_tbl = Table(
        [
            [Paragraph("BILLED TO", label_style), Paragraph("PAYMENT DETAILS", ParagraphStyle("RLabel", parent=label_style, alignment=2))],
            [Paragraph("<br/>".join(cust_lines), val_style), Paragraph("<br/>".join(pay_lines), right_val)],
        ],
        colWidths=[260, 230],
    )
    meta_tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 4),
    ]))
    story.append(meta_tbl)
    story.append(Spacer(1, 16))

    # Line items table
    subtotal = float(invoice.get("subtotal") or 0.0)
    discount_amount = float(invoice.get("discount_amount") or 0.0)
    original_subtotal = float(invoice.get("original_subtotal") or subtotal)
    coupon_code = (invoice.get("coupon_code") or "").strip()
    tax_amount = float(invoice.get("tax_amount") or 0.0)
    total_amount = float(invoice.get("total_amount") or 0.0)
    item_title = invoice.get("item_title") or "API Credits Purchase"

    items_tbl = Table(
        [
            [Paragraph("<b>DESCRIPTION</b>", label_style), Paragraph("<b>AMOUNT</b>", ParagraphStyle("RTH", parent=label_style, alignment=2))],
            [Paragraph(item_title, val_style), Paragraph(f"{currency} {original_subtotal:,.2f}", right_val)],
        ],
        colWidths=[370, 120],
    )
    items_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f8fafc")),
        ("LINEABOVE", (0, 0), (-1, 0), 0.75, colors.HexColor("#cbd5e1")),
        ("LINEBELOW", (0, 0), (-1, 0), 0.75, colors.HexColor("#cbd5e1")),
        ("LINEBELOW", (0, 1), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("TOPPADDING", (0, 0), (-1, -1), 9),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(items_tbl)
    story.append(Spacer(1, 12))

    # Totals summary aligned right
    tax_label = f"GST ({int(tax_rate)}%)" if has_tax else "Tax (No GST Applicable)"
    tot_rows = []
    if discount_amount > 0:
        tot_rows.append(["", Paragraph("Original Amount", muted_style), Paragraph(f"{currency} {original_subtotal:,.2f}", right_val)])
        cpn_lbl = f"Discount ({coupon_code})" if coupon_code else "Promo Discount"
        tot_rows.append(["", Paragraph(cpn_lbl, muted_style), Paragraph(f"- {currency} {discount_amount:,.2f}", right_val)])
    tot_rows.append(["", Paragraph("Subtotal", muted_style), Paragraph(f"{currency} {subtotal:,.2f}", right_val)])
    tot_rows.append(["", Paragraph(tax_label, muted_style), Paragraph(f"{currency} {tax_amount:,.2f}", right_val)])
    tot_rows.append(["", Paragraph("<b>Total Paid</b>", val_style), Paragraph(f"<b>{currency} {total_amount:,.2f}</b>", right_val)])

    tot_idx = len(tot_rows) - 1
    totals_tbl = Table(tot_rows, colWidths=[250, 130, 110])
    totals_tbl.setStyle(TableStyle([
        ("LINEABOVE", (1, tot_idx), (2, tot_idx), 1, colors.HexColor("#0f172a")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (1, 0), (-1, -1), 4),
        ("RIGHTPADDING", (1, 0), (-1, -1), 4),
    ]))
    story.append(totals_tbl)
    story.append(Spacer(1, 28))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#e2e8f0")))
    story.append(Spacer(1, 8))
    foot_note = (
        f"Billing issued by {seller_name} (AstroAllAPI — https://astroallapi.com). "
        + ("Provisional bill number pending consolidation with MeraRashifal.com billing. " if is_temp_bill else "")
        + "Computer-generated receipt; no physical signature required. Contact support@astroallapi.com."
    )
    story.append(
        Paragraph(
            foot_note,
            ParagraphStyle("InvFoot", parent=muted_style, fontSize=8, alignment=1),
        )
    )

    doc.build(story)
    return buf.getvalue()
