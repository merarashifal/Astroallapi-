"""
admin_router.py — Unified Super Admin API router for AstroAllAPI + Chat SaaS.
"""
from __future__ import annotations

import csv
import io
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from core.admin_db import (
    admin_delete_catalog_item,
    admin_delete_coupon,
    admin_dismiss_cart,
    admin_export_invoices_rows,
    admin_get_billing_settings,
    admin_get_user_detail,
    admin_list_abandoned_carts,
    admin_list_catalog,
    admin_list_coupons,
    admin_list_users,
    admin_send_cart_recovery,
    admin_set_invoice_external_bill,
    admin_update_billing_settings,
    admin_update_user,
    admin_upsert_catalog_item,
    admin_upsert_coupon,
    chat_admin_full_data,
    chat_delete_pack,
    chat_update_matrix,
    chat_update_tenant,
    chat_upsert_pack,
    get_admin_overview,
    is_admin_user,
)
from core.auth_db import get_user_by_session, sync_pending_central_invoices
from core.blog_db import admin_delete_blog_post, admin_upsert_blog_post, list_blog_posts
from core.credit_pricing import list_admin_credit_pricing, save_credit_pricing_config
from core.dpdp import admin_list_dpdp_overview, admin_resolve_dpdp_grievance
from core.pricing_engine import (
    apply_scheduled_change_now,
    cancel_scheduled_change,
    compute_model_economics,
    get_pricing_variables,
    list_scheduled_changes,
    save_pricing_variables,
    schedule_pricing_change,
)

router = APIRouter(prefix="/api/admin", tags=["Super Admin"])

SESSION_COOKIE = "astro_session"


def _base_url(request: Request) -> str:
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "http").split(",")[0].strip()
    host = (request.headers.get("host") or request.url.netloc).split(",")[0].strip()
    return f"{proto}://{host}"


def require_admin_user(request: Request) -> Dict[str, Any]:
    token = request.cookies.get(SESSION_COOKIE)
    user = get_user_by_session(token) if token else None
    if not user:
        raise HTTPException(status_code=401, detail={"status": 401, "error": "Please sign in to access admin APIs."})
    if not is_admin_user(user):
        raise HTTPException(status_code=403, detail={"status": 403, "error": "Super Admin privileges required."})
    return user


# ─── Request Models ───────────────────────────────────────────────────────────

class AdminUserUpdateRequest(BaseModel):
    credit_delta: Optional[float] = None
    set_credit_balance: Optional[float] = None
    plan_id: Optional[str] = None
    plan_expires_at: Optional[str] = None
    extend_days: Optional[int] = None
    monthly_quota: Optional[int] = None
    rate_limit_override_rpm: Optional[int] = Field(None, ge=0)
    pdf_rpm_override: Optional[int] = Field(None, ge=0)
    clear_rate_overrides: bool = False
    is_active: Optional[bool] = None
    email_verified: Optional[bool] = None
    note: str = "Admin update"


class AdminCatalogUpsertRequest(BaseModel):
    id: Optional[str] = None
    kind: str = "pack"
    product_scope: str = "api"
    name: str
    price_inr: float = Field(..., ge=0)
    credits: int = Field(0, ge=0)
    chat_credits: int = Field(0, ge=0)
    monthly_quota: int = Field(0, ge=0)
    validity_days: int = Field(30, ge=0)
    rate_limit: str = ""
    rate_limit_rpm: Optional[int] = Field(None, ge=0)
    burst_rps: int = Field(0, ge=0)
    pdf_rpm: int = Field(0, ge=0)
    quota_api_credits: Optional[int] = Field(None, ge=0)
    quota_pdf_credits: Optional[int] = Field(None, ge=0)
    quota_chat_text_credits: Optional[int] = Field(None, ge=0)
    quota_chat_voice_credits: Optional[int] = Field(None, ge=0)
    razorpay_plan_id: str = ""
    badge: str = ""
    features: List[str] = []
    popular: bool = False
    active: bool = True
    sort_order: int = 50
    effective_at: str = ""
    schedule_title: str = ""


class AdminCouponUpsertRequest(BaseModel):
    id: Optional[str] = None
    code: str
    description: str = ""
    scope: str = "all"
    discount_type: str = "percent"
    discount_value: float = Field(..., gt=0)
    max_discount_inr: float = Field(0.0, ge=0)
    min_order_inr: float = Field(0.0, ge=0)
    applicable_items: str = ""
    max_uses: int = Field(0, ge=0)
    per_user_limit: int = Field(1, ge=0)
    expires_at: str = ""
    active: bool = True


class CartRecoveryRequest(BaseModel):
    cart_ref: str
    recovery_coupon: str = ""


class CartDismissRequest(BaseModel):
    cart_ref: str


class ChatPackUpsertRequest(BaseModel):
    id: Optional[str] = None
    name: str
    credits: int = Field(..., ge=1)
    price_inr: float = Field(..., ge=0)
    price_usd: float = Field(..., ge=0)
    validity_days: int = Field(365, ge=1)
    badge: str = ""
    active: bool = True
    sort_order: int = 10


class ChatMatrixItem(BaseModel):
    action_key: str
    credits_cost: int = Field(..., ge=0)
    label: str = ""


class ChatMatrixUpdateRequest(BaseModel):
    items: List[ChatMatrixItem]


class ChatTenantUpdateRequest(BaseModel):
    credits_delta: Optional[int] = None
    set_credits: Optional[int] = None
    credits_expires_at: Optional[str] = None
    extend_days: Optional[int] = None
    is_active: Optional[bool] = None
    kundli_provider: Optional[str] = None
    note: str = "Unified Admin adjustment"


# ─── Overview & API Users ─────────────────────────────────────────────────────

@router.get("/overview")
def admin_overview_endpoint(admin: Dict[str, Any] = Depends(require_admin_user)):
    return {"status": 200, "response": get_admin_overview()}


@router.get("/users")
def admin_list_users_endpoint(
    q: str = "",
    status: str = "all",
    limit: int = 100,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    return {"status": 200, "response": admin_list_users(q=q, status_filter=status, limit=limit)}


@router.get("/users/{user_id}")
def admin_user_detail_endpoint(user_id: str, admin: Dict[str, Any] = Depends(require_admin_user)):
    detail = admin_get_user_detail(user_id)
    if not detail:
        raise HTTPException(status_code=404, detail={"status": 404, "error": "User not found."})
    return {"status": 200, "response": detail}


@router.post("/users/{user_id}/update")
def admin_update_user_endpoint(
    user_id: str,
    body: AdminUserUpdateRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        updated = admin_update_user(
            user_id,
            credit_delta=body.credit_delta,
            set_credit_balance=body.set_credit_balance,
            plan_id=body.plan_id,
            plan_expires_at=body.plan_expires_at,
            extend_days=body.extend_days,
            monthly_quota=body.monthly_quota,
            rate_limit_override_rpm=body.rate_limit_override_rpm,
            pdf_rpm_override=body.pdf_rpm_override,
            clear_rate_overrides=body.clear_rate_overrides,
            is_active=body.is_active,
            email_verified=body.email_verified,
            note=body.note,
        )
        return {"status": 200, "response": updated}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})


# ─── API Plans & Packs Catalog ────────────────────────────────────────────────

@router.get("/catalog")
def admin_catalog_list_endpoint(admin: Dict[str, Any] = Depends(require_admin_user)):
    return {"status": 200, "response": admin_list_catalog()}


@router.post("/catalog")
def admin_catalog_upsert_endpoint(
    body: AdminCatalogUpsertRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        if (body.effective_at or "").strip():
            payload = body.model_dump()
            eff = payload.pop("effective_at", "")
            stitle = payload.pop("schedule_title", "") or f"Catalog update: {body.name}"
            sched = schedule_pricing_change(
                title=stitle,
                target_type="catalog_item",
                payload=payload,
                effective_at=eff,
                created_by=admin.get("email") or "admin",
            )
            return {"status": 200, "response": {"scheduled": True, "schedule": sched}}

        item = admin_upsert_catalog_item(
            item_id=body.id,
            kind=body.kind,
            product_scope=body.product_scope,
            name=body.name,
            price_inr=body.price_inr,
            credits=body.credits,
            chat_credits=body.chat_credits,
            monthly_quota=body.monthly_quota,
            validity_days=body.validity_days,
            rate_limit=body.rate_limit,
            rate_limit_rpm=body.rate_limit_rpm,
            burst_rps=body.burst_rps,
            pdf_rpm=body.pdf_rpm,
            quota_api_credits=body.quota_api_credits,
            quota_pdf_credits=body.quota_pdf_credits,
            quota_chat_text_credits=body.quota_chat_text_credits,
            quota_chat_voice_credits=body.quota_chat_voice_credits,
            razorpay_plan_id=body.razorpay_plan_id,
            badge=body.badge,
            features=body.features,
            popular=body.popular,
            active=body.active,
            sort_order=body.sort_order,
        )
        return {"status": 200, "response": item}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})


@router.delete("/catalog/{item_id}")
def admin_catalog_delete_endpoint(item_id: str, admin: Dict[str, Any] = Depends(require_admin_user)):
    try:
        ok = admin_delete_catalog_item(item_id)
        if not ok:
            raise HTTPException(status_code=404, detail={"status": 404, "error": "Catalog item not found."})
        return {"status": 200, "response": {"deleted": item_id}}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})


# ─── Discount Coupons ─────────────────────────────────────────────────────────

@router.get("/coupons")
def admin_coupons_list_endpoint(admin: Dict[str, Any] = Depends(require_admin_user)):
    return {"status": 200, "response": admin_list_coupons()}


@router.post("/coupons")
def admin_coupons_upsert_endpoint(
    body: AdminCouponUpsertRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        cpn = admin_upsert_coupon(
            coupon_id=body.id,
            code=body.code,
            description=body.description,
            scope=body.scope,
            discount_type=body.discount_type,
            discount_value=body.discount_value,
            max_discount_inr=body.max_discount_inr,
            min_order_inr=body.min_order_inr,
            applicable_items=body.applicable_items,
            max_uses=body.max_uses,
            per_user_limit=body.per_user_limit,
            expires_at=body.expires_at,
            active=body.active,
        )
        return {"status": 200, "response": cpn}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})


@router.delete("/coupons/{coupon_id}")
def admin_coupons_delete_endpoint(coupon_id: str, admin: Dict[str, Any] = Depends(require_admin_user)):
    ok = admin_delete_coupon(coupon_id)
    if not ok:
        raise HTTPException(status_code=404, detail={"status": 404, "error": "Coupon not found."})
    return {"status": 200, "response": {"deleted": coupon_id}}


# ─── Abandoned Carts ──────────────────────────────────────────────────────────

@router.get("/abandoned-carts")
def admin_abandoned_carts_endpoint(
    min_age_minutes: int = 0,
    include_dismissed: bool = False,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    return {
        "status": 200,
        "response": admin_list_abandoned_carts(
            min_age_minutes=min_age_minutes,
            include_dismissed=include_dismissed,
        ),
    }


@router.post("/abandoned-carts/recover")
def admin_recover_cart_endpoint(
    body: CartRecoveryRequest,
    request: Request,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        res = admin_send_cart_recovery(
            body.cart_ref,
            recovery_coupon=body.recovery_coupon,
            base_url=_base_url(request),
        )
        return {"status": 200, "response": res}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail={"status": 502, "error": str(exc)})


@router.post("/abandoned-carts/dismiss")
def admin_dismiss_cart_endpoint(body: CartDismissRequest, admin: Dict[str, Any] = Depends(require_admin_user)):
    try:
        ok = admin_dismiss_cart(body.cart_ref)
        if not ok:
            raise HTTPException(status_code=404, detail={"status": 404, "error": "Cart item not found."})
        return {"status": 200, "response": {"dismissed": body.cart_ref}}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})


# ─── Chat SaaS Module Bridge ──────────────────────────────────────────────────

@router.get("/chat/overview")
def admin_chat_overview_endpoint(q: str = "", admin: Dict[str, Any] = Depends(require_admin_user)):
    return {"status": 200, "response": chat_admin_full_data(q=q)}


@router.post("/chat/packs")
def admin_chat_upsert_pack_endpoint(
    body: ChatPackUpsertRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        pack = chat_upsert_pack(
            pack_id=body.id,
            name=body.name,
            credits=body.credits,
            price_inr=body.price_inr,
            price_usd=body.price_usd,
            validity_days=body.validity_days,
            badge=body.badge,
            active=body.active,
            sort_order=body.sort_order,
        )
        return {"status": 200, "response": pack}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail={"status": 503, "error": str(exc)})


@router.delete("/chat/packs/{pack_id}")
def admin_chat_delete_pack_endpoint(pack_id: str, admin: Dict[str, Any] = Depends(require_admin_user)):
    try:
        ok = chat_delete_pack(pack_id)
        if not ok:
            raise HTTPException(status_code=404, detail={"status": 404, "error": "Chat pack not found."})
        return {"status": 200, "response": {"deleted": pack_id}}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail={"status": 503, "error": str(exc)})


@router.post("/chat/matrix")
def admin_chat_matrix_endpoint(
    body: ChatMatrixUpdateRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        items = [it.model_dump() for it in body.items]
        updated = chat_update_matrix(items, updated_by=admin.get("email") or "admin")
        return {"status": 200, "response": updated}
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail={"status": 503, "error": str(exc)})


@router.post("/chat/tenants/{tenant_id}/update")
def admin_chat_update_tenant_endpoint(
    tenant_id: str,
    body: ChatTenantUpdateRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        updated = chat_update_tenant(
            tenant_id,
            credits_delta=body.credits_delta,
            set_credits=body.set_credits,
            credits_expires_at=body.credits_expires_at,
            extend_days=body.extend_days,
            is_active=body.is_active,
            kundli_provider=body.kundli_provider,
            note=body.note,
        )
        return {"status": 200, "response": updated}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail={"status": 503, "error": str(exc)})


# ─── Billing Sequence & MeraRashifal Merge ────────────────────────────────────

class BillingSettingsUpdateRequest(BaseModel):
    invoice_prefix: Optional[str] = None
    invoice_next_seq: Optional[int] = Field(None, ge=1)
    seller_name: Optional[str] = None
    seller_subtitle: Optional[str] = None
    seller_email: Optional[str] = None
    seller_gstin: Optional[str] = None
    seller_address: Optional[str] = None
    bill_mode_note: Optional[str] = None
    ga_measurement_id: Optional[str] = None


class ExternalBillRequest(BaseModel):
    external_bill_no: str = ""


@router.get("/billing-settings")
def admin_get_billing_settings_endpoint(admin: Dict[str, Any] = Depends(require_admin_user)):
    return {"status": 200, "response": admin_get_billing_settings()}


@router.post("/billing-settings")
def admin_update_billing_settings_endpoint(
    body: BillingSettingsUpdateRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        updated = admin_update_billing_settings(body.model_dump(exclude_none=True))
        return {"status": 200, "response": updated}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})


@router.post("/invoices/{invoice_id}/external-bill")
def admin_set_external_bill_endpoint(
    invoice_id: str,
    body: ExternalBillRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        updated = admin_set_invoice_external_bill(invoice_id, body.external_bill_no)
        return {"status": 200, "response": updated}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"status": 404, "error": str(exc)})


@router.post("/invoices/sync-central")
def admin_sync_central_invoices_endpoint(admin: Dict[str, Any] = Depends(require_admin_user)):
    res = sync_pending_central_invoices(limit=100)
    return {"status": 200, "response": res}


@router.get("/invoices/export-csv")
def admin_export_invoices_csv_endpoint(admin: Dict[str, Any] = Depends(require_admin_user)):
    rows = admin_export_invoices_rows()
    buf = io.StringIO()
    cols = [
        "invoice_number",
        "external_bill_no",
        "created_at",
        "payment_status",
        "account_email",
        "billed_to_name",
        "billed_to_email",
        "billed_to_mobile",
        "billed_to_company",
        "billed_to_gstin",
        "billed_to_address",
        "billed_to_city",
        "billed_to_state",
        "billed_to_postal_code",
        "billed_to_country",
        "item_title",
        "original_subtotal",
        "coupon_code",
        "discount_amount",
        "subtotal",
        "tax_rate",
        "tax_amount",
        "total_amount",
        "currency",
        "credits_added",
        "payment_method",
        "gateway",
        "gateway_order_id",
        "gateway_payment_id",
    ]
    writer = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        writer.writerow(r)
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="MeraRashifal-AstroAllAPI-Invoices-Merge.csv"'},
    )


class AdminDPDPResolveRequest(BaseModel):
    status: str = "RESOLVED"
    resolution_note: str = ""


@router.get("/dpdp")
def admin_dpdp_overview_endpoint(admin: Dict[str, Any] = Depends(require_admin_user)):
    return {"status": 200, "response": admin_list_dpdp_overview()}


@router.post("/dpdp/grievances/{grievance_id}/resolve")
def admin_dpdp_resolve_endpoint(
    grievance_id: int,
    body: AdminDPDPResolveRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        updated = admin_resolve_dpdp_grievance(
            grievance_id=grievance_id,
            status_val=body.status,
            resolution_note=body.resolution_note,
            resolved_by=admin.get("email", "admin"),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    return {"status": 200, "response": updated}


# ─── Blog CMS Endpoints ───────────────────────────────────────────────────────

class AdminBlogUpsertRequest(BaseModel):
    id: Optional[int] = None
    slug: Optional[str] = None
    title: str
    subtitle: str = ""
    category: str = "Engineering"
    tags: str = ""
    author_name: str = "Tushar Singhal"
    author_role: str = "MeraRashifal Technologies"
    read_minutes: int = Field(5, ge=1, le=60)
    excerpt: str = ""
    content_md: str
    cta_label: str = "Open Live API Explorer"
    cta_url: str = "https://api.astroallapi.com"
    featured: bool = False
    published: bool = True
    published_at: str = ""


@router.get("/blog")
def admin_list_blog_endpoint(admin: Dict[str, Any] = Depends(require_admin_user)):
    return {"status": 200, "response": {"posts": list_blog_posts(published_only=False)}}


@router.post("/blog")
def admin_upsert_blog_endpoint(
    body: AdminBlogUpsertRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        post = admin_upsert_blog_post(body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})
    return {"status": 200, "response": post}


@router.delete("/blog/{post_id}")
def admin_delete_blog_endpoint(post_id: int, admin: Dict[str, Any] = Depends(require_admin_user)):
    ok = admin_delete_blog_post(post_id)
    if not ok:
        raise HTTPException(status_code=404, detail={"status": 404, "error": "Blog post not found"})
    return {"status": 200, "response": {"deleted": True, "id": post_id}}


# ─── API & PDF Credit Consumption Pricing ─────────────────────────────────────

class CreditOverrideItem(BaseModel):
    endpoint_path: str
    category: str = "API"
    label: str = ""
    credits_cost: float = Field(0.0, ge=0.0)
    reset_to_default: bool = False


class AdminCreditPricingUpdateRequest(BaseModel):
    default_api_credits: Optional[float] = Field(None, ge=0.0)
    default_pdf_credits: Optional[float] = Field(None, ge=0.0)
    overrides: List[CreditOverrideItem] = []
    effective_at: str = ""
    schedule_title: str = ""


class PricingVariablesUpdateRequest(BaseModel):
    variables: Dict[str, Any]
    effective_at: str = ""
    schedule_title: str = ""


@router.get("/pricing-config")
def admin_get_pricing_config_endpoint(admin: Dict[str, Any] = Depends(require_admin_user)):
    v = get_pricing_variables()
    return {
        "status": 200,
        "response": {
            "variables": v,
            "economics": compute_model_economics(v),
            "scheduled_changes": list_scheduled_changes(),
        },
    }


@router.post("/pricing-variables")
def admin_update_pricing_variables_endpoint(
    body: PricingVariablesUpdateRequest,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        if (body.effective_at or "").strip():
            sched = schedule_pricing_change(
                title=body.schedule_title or "Scheduled pricing variables update",
                target_type="variables",
                payload=body.variables,
                effective_at=body.effective_at,
                created_by=admin.get("email") or "admin",
            )
            return {"status": 200, "response": {"scheduled": True, "schedule": sched, "scheduled_changes": list_scheduled_changes()}}

        v = save_pricing_variables(body.variables, updated_by=admin.get("email") or "admin")
        return {
            "status": 200,
            "response": {
                "scheduled": False,
                "variables": v,
                "economics": compute_model_economics(v),
                "scheduled_changes": list_scheduled_changes(),
            },
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})


@router.get("/scheduled-changes")
def admin_list_scheduled_changes_endpoint(admin: Dict[str, Any] = Depends(require_admin_user)):
    return {"status": 200, "response": list_scheduled_changes()}


@router.post("/scheduled-changes/{sched_id}/apply-now")
def admin_apply_scheduled_now_endpoint(sched_id: str, admin: Dict[str, Any] = Depends(require_admin_user)):
    try:
        applied = apply_scheduled_change_now(sched_id)
        v = get_pricing_variables()
        return {"status": 200, "response": {"applied": applied, "variables": v, "economics": compute_model_economics(v)}}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})


@router.post("/scheduled-changes/{sched_id}/cancel")
def admin_cancel_scheduled_endpoint(sched_id: str, admin: Dict[str, Any] = Depends(require_admin_user)):
    ok = cancel_scheduled_change(sched_id)
    if not ok:
        raise HTTPException(status_code=404, detail={"status": 404, "error": "Pending scheduled change not found."})
    return {"status": 200, "response": {"cancelled": sched_id}}


@router.get("/credit-pricing")
def admin_get_credit_pricing_endpoint(
    request: Request,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    return {"status": 200, "response": list_admin_credit_pricing(request.app)}


@router.post("/credit-pricing")
def admin_update_credit_pricing_endpoint(
    body: AdminCreditPricingUpdateRequest,
    request: Request,
    admin: Dict[str, Any] = Depends(require_admin_user),
):
    try:
        if (body.effective_at or "").strip():
            sched = schedule_pricing_change(
                title=body.schedule_title or "Scheduled endpoint credit rate update",
                target_type="endpoint_overrides",
                payload={
                    "default_api_credits": body.default_api_credits,
                    "default_pdf_credits": body.default_pdf_credits,
                    "overrides": [o.model_dump() for o in (body.overrides or [])],
                },
                effective_at=body.effective_at,
                created_by=admin.get("email") or "admin",
            )
            return {"status": 200, "response": {"scheduled": True, "schedule": sched}}

        save_credit_pricing_config(
            default_api_credits=body.default_api_credits,
            default_pdf_credits=body.default_pdf_credits,
            overrides=[o.model_dump() for o in (body.overrides or [])],
            updated_by=admin.get("email", "admin"),
        )
        return {"status": 200, "response": list_admin_credit_pricing(request.app)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"status": 400, "error": str(exc)})


