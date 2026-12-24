"""
Centralized SEO, AEO (Answer Engine Optimization), GEO (/llms.txt),
Robots, Sitemaps, Canonical, OpenGraph, and Schema.org JSON-LD helpers
for astroallapi.com & api.astroallapi.com.
"""

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional

PUBLIC_SITE_BASE = "https://astroallapi.com"
API_EXPLORER_BASE = "https://api.astroallapi.com"
CHAT_SAAS_BASE = "https://chat.astroallapi.com"

PRIVATE_NOINDEX_PREFIXES = (
    "/login",
    "/reset-password",
    "/verify-email",
    "/logout",
    "/accounts",
    "/account/",
    "/checkout",
    "/admin",
    "/api/",
    "/v3-json/",
    "/reports/",
    "/static/reports/",
)

CANONICAL_ALIAS_PATHS = {
    "/tnc": "/terms",
    "/privacy-policy": "/privacy",
}

EXPLORER_ALIAS_PATHS = {"/api", "/api-explorer", "/portal", "/developer", "/docs/portal"}

ENDPOINT_FAMILIES = [
    ("Vedic Horoscope & Charts", "/v3-json/horoscope/*", "D1-D60 divisional charts, North & South Indian SVG charts, planet positions, Ashtakvarga, Shadbala, and 12-month predictions."),
    ("Matchmaking (Kundli Milan)", "/v3-json/matching/*", "36-point Ashtakoot, 10-point Dashakoot, Rajju, Papasamya, Western synastry, and Manglik compatibility."),
    ("Panchang & Muhurat", "/v3-json/panchang/*", "Daily & monthly Panchang, Tithi, Nakshatra, Yoga, Karana, Choghadiya, Hora, Rahukaal, and Moon phases."),
    ("Dashas, KP & Jaimini", "/v3-json/dashas/*", "Vimshottari Mahadasha/Antardasha/Pratyantardasha, Yogini, Char, Ashtottari Dashas, KP cusps & significators, and Jaimini Karakas."),
    ("Doshas & Remedies", "/v3-json/dosha/*", "Manglik Dosha cancellation logic, Kaalsarp, Pitra Dosha, Sade Sati timeline, Gemstone & Rudraksh recommendations."),
    ("Western Tropical Astrology", "/v3-json/western/*", "Placidus, Whole Sign & Equal houses, major/minor aspects, solar return, transit predictions & synastry."),
    ("Chaldean & Vedic Numerology", "/v3-json/numerology/*", "Radical, Destiny & Name numbers, compatibility, lucky attributes, daily/yearly predictions & biorhythm."),
    ("Classic 1909 Tarot Engine", "/v3-json/tarot/*", "78-card Smith-Waite 1909 Tarot artwork hosted on AstroAllAPI with Daily, Yes/No, Three-Card, Celtic Cross, Love & Career spreads."),
    ("Publication-Grade PDF Reports", "/v3-json/pdf/*", "Multi-page vector PDF horoscopes, matching reports, Varshapal & Tarot readings."),
]

HOME_FAQS = [
    (
        "What astronomical precision does AstroAllAPI provide?",
        "Every planetary longitude, Nakshatra, Dasha, Panchang, and house cusp runs on our in-house high-precision calculation engine with 0.0001 degree arc-second precision and zero third-party API bottlenecks.",
    ),
    (
        "Does AstroAllAPI support /v3-json schema parity for migrations?",
        "Yes. Endpoints under /v3-json/* preserve response envelope and field structure compatible with standard Vedic astrology integrations so engineering teams can migrate by updating base URL and x-api-key header.",
    ),
    (
        "How many languages are supported out of the box?",
        "All JSON endpoints and PDF reports support 16 native languages via the lang query parameter (en, hi, bn, mr, ta, te, ml, kn, gu, pa, or, as, es, fr, de, ar), backed by persistent translation caching that keeps numeric coordinates intact.",
    ),
    (
        "Does signing out of the web console deactivate my production API key?",
        "No. Signing out only closes your browser session. Verified ask_... API keys remain active 24/7 for live production apps until your credits are exhausted or an administrator revokes the key.",
    ),
    (
        "Can I use one API key across AstroAllAPI Data APIs and Chat.AstroAllAPI.com?",
        "Yes. Your verified ask_... key authenticates both REST astrology data calls on api.astroallapi.com and multi-astrologer AI text/voice consultations on chat.astroallapi.com via Unified Single Sign-On.",
    ),
]


def _today_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def is_api_host(host: str) -> bool:
    clean = (host or "").split(":")[0].lower().strip()
    return clean.startswith("api.")


def build_robots_txt(host: str) -> str:
    api_host = is_api_host(host)
    sitemap_url = f"{API_EXPLORER_BASE}/sitemap.xml" if api_host else f"{PUBLIC_SITE_BASE}/sitemap.xml"

    disallows = [
        "/login",
        "/reset-password",
        "/verify-email",
        "/logout",
        "/accounts",
        "/account/",
        "/checkout",
        "/admin",
        "/api/auth/",
        "/api/accounts/",
        "/api/payments/",
        "/api/admin/",
        "/api/cart/",
        "/v3-json/",
        "/reports/",
        "/static/reports/",
    ]
    if not api_host:
        disallows.extend([
            "/api-explorer",
            "/portal",
            "/developer",
            "/docs/portal",
            "/api",
            "/tnc",
            "/privacy-policy",
        ])

    ai_and_search_agents = [
        "Googlebot",
        "Bingbot",
        "DuckDuckBot",
        "Applebot",
        "Applebot-Extended",
        "OAI-SearchBot",
        "ChatGPT-User",
        "GPTBot",
        "PerplexityBot",
        "ClaudeBot",
        "Claude-Web",
        "anthropic-ai",
        "Google-Extended",
        "cohere-ai",
    ]

    lines: List[str] = [
        f"# robots.txt for {'api.astroallapi.com' if api_host else 'astroallapi.com'} — MeraRashifal Technologies",
        "",
    ]
    for agent in ai_and_search_agents:
        lines.append(f"User-agent: {agent}")
        lines.append("Allow: /")
        lines.append("Allow: /llms.txt")
        lines.append("Allow: /llms-full.txt")
        for d in disallows:
            lines.append(f"Disallow: {d}")
        lines.append("")

    lines.append("User-agent: *")
    lines.append("Allow: /")
    for d in disallows:
        lines.append(f"Disallow: {d}")
    lines.append("")
    lines.append(f"Sitemap: {sitemap_url}")
    return "\n".join(lines) + "\n"


def build_sitemap_xml(host: str, blog_posts: Optional[List[Dict[str, Any]]] = None) -> str:
    today = _today_iso()
    if is_api_host(host):
        urls = [
            (f"{API_EXPLORER_BASE}/", today, "daily", "1.0"),
            (f"{API_EXPLORER_BASE}/docs", today, "weekly", "0.9"),
            (f"{API_EXPLORER_BASE}/redoc", today, "weekly", "0.8"),
            (f"{API_EXPLORER_BASE}/openapi.json", today, "weekly", "0.8"),
            (f"{API_EXPLORER_BASE}/llms.txt", today, "weekly", "0.7"),
            (f"{API_EXPLORER_BASE}/llms-full.txt", today, "weekly", "0.6"),
        ]
    else:
        urls = [
            (f"{PUBLIC_SITE_BASE}/", today, "daily", "1.0"),
            (f"{PUBLIC_SITE_BASE}/products", today, "weekly", "0.9"),
            (f"{PUBLIC_SITE_BASE}/pricing", today, "daily", "0.9"),
            (f"{PUBLIC_SITE_BASE}/docs", today, "weekly", "0.9"),
            (f"{PUBLIC_SITE_BASE}/blog", today, "weekly", "0.8"),
            (f"{PUBLIC_SITE_BASE}/about", today, "monthly", "0.7"),
            (f"{PUBLIC_SITE_BASE}/team", today, "monthly", "0.6"),
            (f"{PUBLIC_SITE_BASE}/contact", today, "monthly", "0.7"),
            (f"{PUBLIC_SITE_BASE}/terms", today, "yearly", "0.4"),
            (f"{PUBLIC_SITE_BASE}/privacy", today, "yearly", "0.4"),
            (f"{PUBLIC_SITE_BASE}/llms.txt", today, "weekly", "0.7"),
            (f"{PUBLIC_SITE_BASE}/llms-full.txt", today, "weekly", "0.6"),
        ]
        for post in (blog_posts or []):
            slug = (post.get("slug") or "").strip()
            if slug:
                lastmod = (post.get("updated_at") or post.get("published_at") or today)[:10]
                urls.append((f"{PUBLIC_SITE_BASE}/blog/{slug}", lastmod, "monthly", "0.7"))

    entries = "\n".join(
        f"  <url>\n"
        f"    <loc>{loc}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>{freq}</changefreq>\n"
        f"    <priority>{prio}</priority>\n"
        f"  </url>"
        for loc, lastmod, freq, prio in urls
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n"
        "</urlset>\n"
    )


def build_llms_txt(
    full: bool = False,
    plans: Optional[List[Dict[str, Any]]] = None,
    packs: Optional[List[Dict[str, Any]]] = None,
    blog_posts: Optional[List[Dict[str, Any]]] = None,
) -> str:
    plans = plans or []
    packs = packs or []
    blog_posts = blog_posts or []
    lines = [
        "# AstroAllAPI (MeraRashifal Technologies)",
        "",
        "> Production Vedic, Western Tropical, KP, Numerology, 1909 Tarot, and Vector PDF Astrology API across 16 supported languages.",
        "",
        f"- Main Website: {PUBLIC_SITE_BASE}/",
        f"- Interactive API Explorer: {API_EXPLORER_BASE}/",
        f"- OpenAPI 3.1 Spec: {API_EXPLORER_BASE}/openapi.json",
        f"- Companion AI Chat & Google Voice SaaS: {CHAT_SAAS_BASE}/",
        "- Publisher / Billing Entity: MeraRashifal Technologies (support@astroallapi.com)",
        "- Authentication: Header `x-api-key: ask_YOUR_KEY` or query parameter `?api_key=ask_YOUR_KEY`",
        "- Languages (16 via `&lang=`): en, hi, bn, mr, ta, te, ml, kn, gu, pa, or, as, es, fr, de, ar",
        "",
        "## Documentation & Pages",
        f"- [API Endpoint Modules Catalog]({PUBLIC_SITE_BASE}/products): Full breakdown of all 9 endpoint families (130+ endpoints).",
        f"- [Plans, Prepaid Packs & Credit Metering]({PUBLIC_SITE_BASE}/pricing): Transparent INR subscriptions and pay-as-you-go bundles.",
        f"- [Platform User Guide & Docs]({PUBLIC_SITE_BASE}/docs): Complete walkthrough for account creation, coupons, unified wallets, rollover vault, PDF branding & error codes.",
        f"- [Interactive Postman-Style Explorer]({API_EXPLORER_BASE}/): Live request/response tester and OpenAPI reference.",
        f"- [Swagger / ReDoc OpenAPI Reference]({API_EXPLORER_BASE}/docs): Machine-readable OpenAPI endpoint definitions.",
        f"- [Engineering & Astrology Blog]({PUBLIC_SITE_BASE}/blog): Deep dives on astronomical precision, /v3-json migration, 16-language localization, and DPDP Act 2023 compliance.",
        f"- [About & Ephemeris Architecture]({PUBLIC_SITE_BASE}/about): Zero third-party upstream rate limits and schema parity.",
        f"- [AI Astrology Chat & Voice SaaS]({CHAT_SAAS_BASE}/): Embeddable 2-line JS SDK, REST/SSE & WordPress integration using the same ask_ key.",
        "",
        "## 9 Core API Families",
    ]
    for title, path, desc in ENDPOINT_FAMILIES:
        lines.append(f"- **{title}** (`{path}`): {desc}")

    if plans or packs:
        lines.extend(["", "## Live Commercial Plans & Prepaid Packs (INR)"])
        for p in plans:
            lines.append(
                f"- Plan **{p.get('name', p.get('id'))}** (`{p.get('id')}`): ₹{p.get('price_inr', 0)}/mo — {p.get('credits', 0)} API credits ({p.get('rate_limit', 'standard rate limit')})"
            )
        for pk in packs:
            cr_parts = []
            if pk.get("credits"):
                cr_parts.append(f"{pk['credits']} API credits")
            if pk.get("chat_credits"):
                cr_parts.append(f"{pk['chat_credits']} Chat & Voice credits")
            lines.append(
                f"- Pack **{pk.get('label', pk.get('id'))}** (`{pk.get('id')}`): ₹{pk.get('amount_inr', 0)} — {' + '.join(cr_parts) or 'Unified credits'}"
            )

    if full:
        lines.extend([
            "",
            "## Quickstart HTTP Example",
            "```bash",
            f'curl "{API_EXPLORER_BASE}/v3-json/horoscope/planet-details?dob=15/08/1995&tob=10:30&lat=28.6139&lon=77.2090&tz=5.5&lang=en" \\',
            '  -H "x-api-key: ask_YOUR_KEY"',
            "```",
            "",
            "## Response Envelope & Credit Rules",
            "- Success responses return JSON `{ \"status\": 200, \"response\": { ... } }`.",
            "- Standard JSON calls consume 1 credit; PDF report & AI 12-month prediction endpoints consume 5 credits.",
            "- Verified `ask_...` API keys remain active 24/7 even when the developer logs out of the browser console.",
            "",
            "## Frequently Asked Questions",
        ])
        for q, a in HOME_FAQS:
            lines.append(f"### {q}\n{a}\n")

    if blog_posts:
        lines.extend(["", "## Engineering & Domain Articles"])
        for bp in blog_posts[:12]:
            lines.append(f"- [{bp.get('title')}]({PUBLIC_SITE_BASE}/blog/{bp.get('slug')}): {bp.get('excerpt', '')}")

    return "\n".join(lines).strip() + "\n"


def _organization_node() -> Dict[str, Any]:
    return {
        "@type": "Organization",
        "@id": f"{PUBLIC_SITE_BASE}/#organization",
        "name": "MeraRashifal Technologies",
        "alternateName": "AstroAllAPI",
        "url": f"{PUBLIC_SITE_BASE}/",
        "logo": {
            "@type": "ImageObject",
            "url": f"{PUBLIC_SITE_BASE}/static/img/logo.png",
        },
        "email": "support@astroallapi.com",
        "sameAs": [
            f"{PUBLIC_SITE_BASE}/",
            f"{API_EXPLORER_BASE}/",
            f"{CHAT_SAAS_BASE}/",
        ],
    }


def _website_node() -> Dict[str, Any]:
    return {
        "@type": "WebSite",
        "@id": f"{PUBLIC_SITE_BASE}/#website",
        "url": f"{PUBLIC_SITE_BASE}/",
        "name": "AstroAllAPI",
        "publisher": {"@id": f"{PUBLIC_SITE_BASE}/#organization"},
        "inLanguage": "en",
    }


def get_page_seo(
    active_page: str,
    plans: Optional[List[Dict[str, Any]]] = None,
    packs: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    plans = plans or []
    packs = packs or []
    og_default = f"{PUBLIC_SITE_BASE}/static/img/og-astroallapi.png"
    og_explorer = f"{API_EXPLORER_BASE}/static/img/og-explorer.png"

    pages: Dict[str, Dict[str, Any]] = {
        "home": {
            "title": "AstroAllAPI — Vedic, Western & Tarot Astrology API (130+ Endpoints)",
            "description": "Production Kundli API, 36-point Ashtakoot matchmaking, Panchang, Vimshottari Dasha, 1909 Tarot & vector PDF reports in 16 supported languages.",
            "keywords": "vedic astrology api, kundli api, horoscopes api, panchang api, ashtakoot matchmaking api, tarot api, pdf horoscope api, astrologer api",
            "canonical_url": f"{PUBLIC_SITE_BASE}/",
            "og_type": "website",
            "og_image": og_default,
            "og_image_alt": "AstroAllAPI — Production Vedic, Western & Tarot Astrology APIs",
        },
        "products": {
            "title": "Astrology API Modules & Endpoints — Kundli, Panchang, Tarot & PDF",
            "description": "Explore 9 production astrology API families covering D1-D60 divisional charts, 36-point Kundli Milan, Panchang, KP & Jaimini Dashas, Doshas, Western, Numerology & PDFs.",
            "keywords": "horoscope api endpoints, divisional chart api, kp astrology api, dasha api, dosha api, 1909 tarot api, numerology api, pdf astrology api",
            "canonical_url": f"{PUBLIC_SITE_BASE}/products",
            "og_type": "website",
            "og_image": og_default,
            "og_image_alt": "AstroAllAPI 130+ Astrology API Modules Overview",
        },
        "pricing": {
            "title": "Astrology API Pricing, Plans & Prepaid Credits — AstroAllAPI",
            "description": "Compare monthly developer subscriptions and prepaid API + AI Chat credit bundles. Instant billing invoices from MeraRashifal Technologies with zero key expiry on logout.",
            "keywords": "astrology api pricing, kundli api cost, vedic astrology api plans, prepaid api credits, astroallapi pricing",
            "canonical_url": f"{PUBLIC_SITE_BASE}/pricing",
            "og_type": "website",
            "og_image": og_default,
            "og_image_alt": "AstroAllAPI Monthly Plans & Prepaid Credit Packs",
        },
        "docs": {
            "title": "Platform Documentation & User Guide — AstroAllAPI",
            "description": "Step-by-step AstroAllAPI documentation covering account creation, 2,000-credit sandbox, unified wallets, Pause-Safe Rollover Vault, promo coupons, white-label PDF branding, Voice Studio & error handling.",
            "keywords": "astroallapi documentation, astrology api user guide, api key setup, white label pdf branding docs, unified wallet rollover guide",
            "canonical_url": f"{PUBLIC_SITE_BASE}/docs",
            "og_type": "website",
            "og_image": og_default,
            "og_image_alt": "AstroAllAPI User Manual & Platform Documentation",
        },
        "about": {
            "title": "About AstroAllAPI — Platform Architecture & Story",
            "description": "Learn how MeraRashifal Technologies engineered a standalone high-precision astrology calculation pipeline with zero third-party rate limits.",
            "keywords": "merarashifal technologies, astrology calculation engine, vedic api architecture",
            "canonical_url": f"{PUBLIC_SITE_BASE}/about",
            "og_type": "website",
            "og_image": og_default,
            "og_image_alt": "About AstroAllAPI and MeraRashifal Technologies",
        },
        "team": {
            "title": "Leadership & Engineering Team — AstroAllAPI",
            "description": "Meet the founders, computational astronomy engineers, and Jyotish advisors behind AstroAllAPI and Chat.AstroAllAPI.com at MeraRashifal Technologies.",
            "keywords": "astroallapi team, tushar singhal, merarashifal technologies team",
            "canonical_url": f"{PUBLIC_SITE_BASE}/team",
            "og_type": "website",
            "og_image": og_default,
            "og_image_alt": "AstroAllAPI Engineering & Jyotish Team",
        },
        "contact": {
            "title": "Contact Enterprise & Engineering Support — AstroAllAPI",
            "description": "Request custom high-volume astrology API plans, white-label PDF report branding, or migration assistance from MeraRashifal Technologies support.",
            "keywords": "contact astroallapi, enterprise astrology api support, white label horoscope pdf",
            "canonical_url": f"{PUBLIC_SITE_BASE}/contact",
            "og_type": "website",
            "og_image": og_default,
            "og_image_alt": "Contact AstroAllAPI Engineering Support",
        },
        "terms": {
            "title": "Terms of Service — AstroAllAPI & MeraRashifal Technologies",
            "description": "Commercial API usage terms, key lifecycle policy, billing rules, and acceptable use policies for AstroAllAPI services.",
            "keywords": "astroallapi terms of service, merarashifal technologies terms",
            "canonical_url": f"{PUBLIC_SITE_BASE}/terms",
            "og_type": "website",
            "og_image": og_default,
            "og_image_alt": "AstroAllAPI Terms of Service",
        },
        "privacy": {
            "title": "Privacy Policy & Data Protection — AstroAllAPI",
            "description": "How MeraRashifal Technologies handles developer authentication, birth-chart request parameters, invoice records, and API security.",
            "keywords": "astroallapi privacy policy, astrology api data security",
            "canonical_url": f"{PUBLIC_SITE_BASE}/privacy",
            "og_type": "website",
            "og_image": og_default,
            "og_image_alt": "AstroAllAPI Privacy Policy",
        },
        "explorer": {
            "title": "AstroAllAPI Interactive API Explorer — Live /v3-json Docs",
            "description": "Interactive Postman-style developer explorer for 130+ Vedic, Western, Numerology, Tarot & PDF endpoints with live cURL, Python, JS & PHP snippets.",
            "keywords": "astrology api documentation, v3-json explorer, kundli api docs, postman astrology api",
            "canonical_url": f"{API_EXPLORER_BASE}/",
            "og_type": "website",
            "og_image": og_explorer,
            "og_image_alt": "api.astroallapi.com Interactive API Explorer",
        },
        "blog": {
            "title": "AstroAllAPI Blog — Astrology Computation, API Engineering & Compliance",
            "description": "Engineering deep-dives, migration guides, localization architecture across 16 languages, and DPDP Act 2023 compliance insights from MeraRashifal Technologies.",
            "keywords": "astrology api blog, kundli api engineering, v3-json migration, vedic calculation accuracy, dpdp astrology compliance",
            "canonical_url": f"{PUBLIC_SITE_BASE}/blog",
            "og_type": "website",
            "og_image": og_default,
            "og_image_alt": "AstroAllAPI Engineering & Astrology Blog",
        },
    }

    meta = dict(pages.get(active_page, pages["home"]))
    meta["robots_meta"] = "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"

    graph: List[Dict[str, Any]] = [_organization_node(), _website_node()]
    canonical = meta["canonical_url"]

    if active_page == "home":
        paid_prices = [float(p.get("price_inr", 0)) for p in plans if float(p.get("price_inr", 0)) > 0]
        app_node: Dict[str, Any] = {
            "@type": "SoftwareApplication",
            "@id": f"{PUBLIC_SITE_BASE}/#software",
            "name": "AstroAllAPI",
            "applicationCategory": "DeveloperApplication",
            "operatingSystem": "Web, REST API",
            "url": f"{PUBLIC_SITE_BASE}/",
            "description": meta["description"],
            "publisher": {"@id": f"{PUBLIC_SITE_BASE}/#organization"},
            "featureList": [f"{t} ({p})" for t, p, _ in ENDPOINT_FAMILIES],
        }
        if paid_prices:
            app_node["offers"] = {
                "@type": "AggregateOffer",
                "priceCurrency": "INR",
                "lowPrice": str(int(min(paid_prices))),
                "highPrice": str(int(max(paid_prices))),
                "offerCount": str(len(plans)),
            }
        graph.append(app_node)
        graph.append({
            "@type": "FAQPage",
            "@id": f"{PUBLIC_SITE_BASE}/#faq",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": q,
                    "acceptedAnswer": {"@type": "Answer", "text": a},
                }
                for q, a in HOME_FAQS
            ],
        })
    elif active_page == "products":
        graph.append({
            "@type": "ItemList",
            "name": "AstroAllAPI Endpoint Modules",
            "numberOfItems": len(ENDPOINT_FAMILIES),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": idx + 1,
                    "name": title,
                    "description": f"{path}: {desc}",
                }
                for idx, (title, path, desc) in enumerate(ENDPOINT_FAMILIES)
            ],
        })
        graph.append(_breadcrumb(canonical, "Modules & Products"))
    elif active_page == "pricing":
        offers: List[Dict[str, Any]] = []
        for p in plans:
            offers.append({
                "@type": "Offer",
                "name": f"Plan: {p.get('name', p.get('id'))}",
                "price": str(p.get("price_inr", 0)),
                "priceCurrency": "INR",
                "availability": "https://schema.org/InStock",
                "url": f"{PUBLIC_SITE_BASE}/pricing",
            })
        for pk in packs:
            offers.append({
                "@type": "Offer",
                "name": f"Pack: {pk.get('label', pk.get('id'))}",
                "price": str(pk.get("amount_inr", 0)),
                "priceCurrency": "INR",
                "availability": "https://schema.org/InStock",
                "url": f"{PUBLIC_SITE_BASE}/pricing",
            })
        graph.append({
            "@type": "Product",
            "name": "AstroAllAPI Plans & Prepaid Credit Packs",
            "description": meta["description"],
            "brand": {"@id": f"{PUBLIC_SITE_BASE}/#organization"},
            "offers": offers,
        })
        graph.append(_breadcrumb(canonical, "Pricing"))
    elif active_page == "explorer":
        graph.append({
            "@type": "WebAPI",
            "@id": f"{API_EXPLORER_BASE}/#webapi",
            "name": "AstroAllAPI REST API (/v3-json)",
            "documentation": f"{API_EXPLORER_BASE}/docs",
            "provider": {"@id": f"{PUBLIC_SITE_BASE}/#organization"},
            "description": meta["description"],
        })
    elif active_page == "blog":
        graph.append({
            "@type": "Blog",
            "@id": f"{PUBLIC_SITE_BASE}/blog#blog",
            "url": canonical,
            "name": "AstroAllAPI Engineering & Astrology Blog",
            "description": meta["description"],
            "publisher": {"@id": f"{PUBLIC_SITE_BASE}/#organization"},
        })
        graph.append(_breadcrumb(canonical, "Blog"))
    else:
        page_label = meta["title"].split("—")[0].strip()
        graph.append({
            "@type": "ContactPage" if active_page == "contact" else ("AboutPage" if active_page == "about" else "WebPage"),
            "url": canonical,
            "name": meta["title"],
            "description": meta["description"],
            "isPartOf": {"@id": f"{PUBLIC_SITE_BASE}/#website"},
        })
        graph.append(_breadcrumb(canonical, page_label))

    meta["json_ld"] = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    meta["home_faqs"] = HOME_FAQS if active_page == "home" else []
    return meta


def get_blog_post_seo(post: Dict[str, Any]) -> Dict[str, Any]:
    og_default = f"{PUBLIC_SITE_BASE}/static/img/og-astroallapi.png"
    slug = (post.get("slug") or "").strip()
    canonical = f"{PUBLIC_SITE_BASE}/blog/{slug}"
    title = f"{post.get('title', 'Article')} — AstroAllAPI Blog"
    desc = (post.get("excerpt") or post.get("subtitle") or "AstroAllAPI engineering and domain insights.").strip()
    published = (post.get("published_at") or _today_iso())[:10]
    modified = (post.get("updated_at") or published)[:10]
    author_name = post.get("author_name") or "MeraRashifal Technologies"
    graph: List[Dict[str, Any]] = [
        _organization_node(),
        _website_node(),
        {
            "@type": "BlogPosting",
            "@id": f"{canonical}#article",
            "headline": post.get("title", ""),
            "description": desc,
            "url": canonical,
            "mainEntityOfPage": canonical,
            "datePublished": published,
            "dateModified": modified,
            "articleSection": post.get("category") or "Engineering",
            "keywords": post.get("tags") or "",
            "author": {"@type": "Person", "name": author_name},
            "publisher": {"@id": f"{PUBLIC_SITE_BASE}/#organization"},
            "image": og_default,
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{PUBLIC_SITE_BASE}/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{PUBLIC_SITE_BASE}/blog"},
                {"@type": "ListItem", "position": 3, "name": post.get("title", "Article"), "item": canonical},
            ],
        },
    ]
    return {
        "title": title,
        "description": desc,
        "keywords": post.get("tags") or "astrology api, kundli api, astroallapi",
        "canonical_url": canonical,
        "robots_meta": "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1",
        "og_type": "article",
        "og_image": og_default,
        "og_image_alt": post.get("title", "AstroAllAPI Blog"),
        "json_ld": json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False),
        "home_faqs": [],
    }


def get_private_seo(title: str, path: str) -> Dict[str, Any]:
    return {
        "title": title,
        "description": "Private developer account area on AstroAllAPI.",
        "keywords": "",
        "canonical_url": f"{PUBLIC_SITE_BASE}{path}",
        "robots_meta": "noindex, nofollow, noarchive",
        "og_type": "website",
        "og_image": f"{PUBLIC_SITE_BASE}/static/img/og-astroallapi.png",
        "og_image_alt": "AstroAllAPI",
        "json_ld": "",
        "home_faqs": [],
    }


def _breadcrumb(url: str, name: str) -> Dict[str, Any]:
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{PUBLIC_SITE_BASE}/"},
            {"@type": "ListItem", "position": 2, "name": name, "item": url},
        ],
    }
