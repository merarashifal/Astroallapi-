"""
blog_db.py — SQLite-backed blog & engineering insights CMS for AstroAllAPI.
"""
from __future__ import annotations

from datetime import datetime, timezone
import html
import re
from typing import Any, Dict, List, Optional

from core.auth_db import get_conn


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def slugify(text: str) -> str:
    s = (text or "").strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:96] or "post"


def render_markdown_safe(md_text: str) -> str:
    """Convert trusted/admin Markdown subset into clean, XSS-safe semantic HTML."""
    raw = (md_text or "").replace("\r\n", "\n").strip()
    if not raw:
        return ""

    def _inline(txt: str) -> str:
        escaped = html.escape(txt, quote=True)
        escaped = re.sub(
            r"\[([^\]]+)\]\((https?://[^\s)]+|/[^\s)]+)\)",
            lambda m: f'<a href="{m.group(2)}" class="text-[#C2410C] font-semibold underline underline-offset-2 hover:text-[#9A3412]">{m.group(1)}</a>',
            escaped,
        )
        escaped = re.sub(
            r"`([^`]+)`",
            r'<code class="px-1.5 py-0.5 rounded bg-stone-100 text-stone-900 border border-stone-200 text-[0.86em] font-mono">\1</code>',
            escaped,
        )
        escaped = re.sub(r"\*\*([^*]+)\*\*", r'<strong class="font-semibold text-stone-900">\1</strong>', escaped)
        escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
        return escaped

    lines = raw.split("\n")
    out: List[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang_label = html.escape(stripped[3:].strip() or "code")
            code_lines: List[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            code_html = html.escape("\n".join(code_lines))
            out.append(
                f'<div class="my-6 rounded-xl overflow-hidden border border-slate-800 bg-[#0F172A]">'
                f'<div class="px-4 py-2 bg-[#0B1120] border-b border-slate-800 text-[11px] font-mono text-slate-400 uppercase tracking-wider">{lang_label}</div>'
                f'<pre class="p-4 text-xs font-mono text-slate-200 overflow-x-auto leading-relaxed"><code>{code_html}</code></pre>'
                f'</div>'
            )
            continue

        # Headings
        if stripped.startswith("### "):
            out.append(f'<h3 class="mt-7 mb-2.5 text-lg font-bold text-stone-900 tracking-tight">{_inline(stripped[4:].strip())}</h3>')
            i += 1
            continue
        if stripped.startswith("## "):
            out.append(f'<h2 class="mt-9 mb-3 text-xl sm:text-2xl font-bold text-stone-900 tracking-tight border-b border-stone-200 pb-2">{_inline(stripped[3:].strip())}</h2>')
            i += 1
            continue

        # Blockquote / Callout
        if stripped.startswith("> "):
            quote_lines: List[str] = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                quote_lines.append(lines[i].strip()[2:].strip())
                i += 1
            out.append(
                f'<blockquote class="my-5 border-l-4 border-[#C2410C] bg-orange-50/60 px-4 py-3 rounded-r-lg text-sm text-stone-800 leading-relaxed">'
                f'{_inline(" ".join(quote_lines))}</blockquote>'
            )
            continue

        # Unordered list
        if stripped.startswith("- ") or stripped.startswith("* "):
            items: List[str] = []
            while i < len(lines) and (lines[i].strip().startswith("- ") or lines[i].strip().startswith("* ")):
                items.append(f'<li class="leading-relaxed">{_inline(lines[i].strip()[2:].strip())}</li>')
                i += 1
            out.append(f'<ul class="my-4 pl-5 list-disc space-y-2 text-stone-700 text-[15px]">{"".join(items)}</ul>')
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_txt = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f'<li class="leading-relaxed">{_inline(item_txt)}</li>')
                i += 1
            out.append(f'<ol class="my-4 pl-5 list-decimal space-y-2 text-stone-700 text-[15px]">{"".join(items)}</ol>')
            continue

        # Paragraph
        para_lines: List[str] = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith("> ")
                or nxt.startswith("- ")
                or nxt.startswith("* ")
                or re.match(r"^\d+\.\s+", nxt)
            ):
                break
            para_lines.append(nxt)
            i += 1
        out.append(f'<p class="my-4 text-[15.5px] leading-relaxed text-stone-700">{_inline(" ".join(para_lines))}</p>')

    return "\n".join(out)


SEED_BLOG_POSTS: List[Dict[str, Any]] = [
    {
        "slug": "arc-second-astronomical-precision-vedic-western-apis",
        "title": "How We Engineer 0.0001° Arc-Second Precision Across Vedic & Western APIs",
        "subtitle": "Why sub-degree ephemeris drift breaks Nakshatra Pada, Dasha balance, and Sandhi predictions—and how deterministic verification prevents it.",
        "category": "Vedic Computation",
        "tags": "precision, ephemeris, ayanamsha, nakshatra, dasha",
        "author_name": "Tushar Singhal",
        "author_role": "Founder & Chief Architect, MeraRashifal Technologies",
        "read_minutes": 7,
        "excerpt": "When the Moon sits 0.02° away from a Nakshatra boundary, tiny interpolation errors cascade into different Vimshottari Mahadashas and house cusps. Here is how our verification pipeline keeps planetary longitudes within 0.0001°.",
        "featured": 1,
        "published": 1,
        "published_at": "2026-12-08",
        "cta_label": "Inspect Planet Positions in Explorer",
        "cta_url": "https://api.astroallapi.com/#horoscope-planet-details",
        "content_md": """## Why 0.01° Drift Matters in Jyotish and Western Charts

At a casual glance, a 0.05-degree difference in planetary longitude looks negligible. In production astrology software, that small error shifts cusp-border events completely:

- **Nakshatra & Pada flips**: Each Nakshatra spans `13°20'`, and each Pada spans `3°20'`. If a native's Moon is near a Sandhi border, even tiny rounding inaccuracies alter their Janma Nakshatra and starting Mahadasha lord.
- **D-9 Navamsha & D-60 Shashtiamsha sensitivity**: Higher divisional charts compress zodiac boundaries to `0.5°` (in D-60), making fractional arc-second stability mandatory for authentic divisional placement.
- **Dashas down to Prana level**: Vimshottari Mahadasha balance at birth scales linearly with the Moon's exact traversed fraction inside its Nakshatra.

## Continuous Cross-Check & Parity Guardrails

Every core calculation family on **AstroAllAPI** undergoes automated regression checks against reference ephemeris datasets across hundreds of birth timestamps, latitudes, and polar/equatorial coordinates.

> Our production benchmark policy flags any planetary longitude variance above 0.0001° or derived chart mismatch above 1% before any release reaches api.astroallapi.com.

1. **Lahiri Sidereal & Tropical Symmetry**: A single canonical astronomical solver produces true geocentric & sidereal longitudes so Vedic (Vedic/KP/Jaimini) and Western (Placidus/Whole Sign/Equal) endpoints never disagree on base planetary positions.
2. **Timezone & Historical Offset Integrity**: Half-hour offsets such as IST (`+5.5`), Nepal (`+5.75`), and historical DST coordinates resolve cleanly without shifting Sidereal Time or Lagna degrees.
3. **5-Level Dasha Synchronization**: Mahadasha, Antardasha, Paryantardasha, Sookshamadasha, and Pranadasha timelines share one recursive hierarchy solver, guaranteeing `current-mahadasha` and `current-mahadasha-full` always align down to the minute.""",
    },
    {
        "slug": "migrating-legacy-v3-json-astrology-apis-zero-downtime",
        "title": "Migrating Legacy /v3-json Astrology Integrations With Zero Schema Breakage",
        "subtitle": "A practical engineering checklist for moving existing Kundli, Dasha, Panchang, and Matchmaking apps to AstroAllAPI in under 15 minutes.",
        "category": "Engineering",
        "tags": "migration, v3-json, rest-api, sdk, compatibility",
        "author_name": "AstroAllAPI Core Engineering",
        "author_role": "Platform Engineering Team",
        "read_minutes": 5,
        "excerpt": "Switching astrology data providers usually forces weeks of rewriting parsers and database mappers. AstroAllAPI preserves standard /v3-json field structures and response envelopes out of the box.",
        "featured": 0,
        "published": 1,
        "published_at": "2026-12-06",
        "cta_label": "Compare Responses in Explorer",
        "cta_url": "https://api.astroallapi.com",
        "content_md": """## Built as a Drop-In Replacement for Production Teams

Engineering teams building consumer astrology apps, matrimony portals, and consultation platforms often face painful third-party rate limits or brittle upstream outages. Yet rewriting hundreds of frontend templates to match a new JSON schema is rarely realistic.

AstroAllAPI eliminates that rewrite by exposing strict `/v3-json/*` endpoint and payload parity across **130+ REST and PDF endpoints**.

## Step-by-Step Swap Checklist

1. **Generate your unified key**: Sign in at `/login` to receive your persistent `ask_...` API key with 100 free sandbox credits.
2. **Update your base host**: Point your HTTP client from your previous provider to `https://api.astroallapi.com`.
3. **Pass credentials consistently**: Supply `x-api-key: ask_YOUR_KEY` in headers (recommended) or `?api_key=ask_YOUR_KEY` query parameters.
4. **Verify side-by-side**: Run sample payloads in the interactive Explorer across `/horoscope/*`, `/matching/*`, `/panchang/*`, and `/dashas/*`.

```python
import requests

resp = requests.get(
    "https://api.astroallapi.com/v3-json/dashas/current-mahadasha",
    params={
        "dob": "15/08/1995",
        "tob": "10:30",
        "lat": "28.6139",
        "lon": "77.2090",
        "tz": "5.5",
        "lang": "en",
    },
    headers={"x-api-key": "ask_YOUR_KEY"},
    timeout=15,
)
print(resp.json()["response"]["mahadasha"])
```

> Note: Signing out of the AstroAllAPI web console only terminates your browser session—your `ask_...` API key remains active 24/7 in production until quota exhaustion or manual key regeneration.""",
    },
    {
        "slug": "multilingual-astrology-apis-16-indian-global-languages",
        "title": "Supporting 16 Indian & Global Languages Without Corrupting Coordinates",
        "subtitle": "How AstroAllAPI localizes complex Jyotish terms, Dosha explanations, and Dasha timelines cleanly via a single ?lang= parameter.",
        "category": "Engineering",
        "tags": "i18n, hindi, localization, panchang, pdf",
        "author_name": "AstroAllAPI Core Engineering",
        "author_role": "Platform Engineering Team",
        "read_minutes": 6,
        "excerpt": "Naive machine translation corrupts degrees, Sanskrit nouns, and ISO dates. Here is how our localization pipeline translates interpretations across 16 languages while protecting structured telemetry.",
        "featured": 0,
        "published": 1,
        "published_at": "2026-12-04",
        "cta_label": "Explore All 9 API Families",
        "cta_url": "/products",
        "content_md": """## The Hidden Pitfalls of Naive API Translation

When astrology platforms attempt to translate JSON responses dynamically with generic translation wrappers, three failure modes appear immediately:

- **Corrupted structural keys**: JSON keys get renamed or translated, crashing client deserializers.
- **Mangaled numeric & degree fields**: Values like `14°22'48"` or `GMT+0000` timestamps break downstream date parsers.
- **Wrong terminology**: Domain terms like *Panchang*, *Shadbala*, *Ashtakoot*, and *Manglik Dosha* lose classical meaning when translated literally.

## How AstroAllAPI Solves Localization Across 16 Languages

Passing `&lang=hi` (or any of our **16 supported languages**: `en`, `hi`, `bn`, `mr`, `ta`, `te`, `ml`, `kn`, `gu`, `pa`, `or`, `as`, `es`, `fr`, `de`, `ar`) invokes a curated domain glossary combined with structural JSON traversal:

1. **Structural Key Preservation**: All JSON keys (`mahadasha`, `response`, `global_degree`, `bot_response`) stay in canonical English so client code never needs per-language parsers.
2. **Coordinate & Boolean Locking**: Numbers, booleans, coordinates, and SVG geometry bypass translation entirely.
3. **Domain Glossary First**: Planet names, Zodiac signs, Nakshatras, Tithis, Yogas, and Karanas resolve deterministically from verified linguistic tables before contextual text is cached.""",
    },
    {
        "slug": "dpdp-act-2023-compliance-architecture-astrology-ai-apps",
        "title": "Designing DPDP Act 2023 Compliance for Astrology APIs & AI Platforms",
        "subtitle": "Clear Data Fiduciary boundaries, explicit login consent, zero chat-log retention, and 48-hour grievance SLA under India's data protection law.",
        "category": "Compliance & Trust",
        "tags": "dpdp, privacy, security, governance, enterprise",
        "author_name": "Tushar Singhal",
        "author_role": "Founder & Grievance Officer, MeraRashifal Technologies",
        "read_minutes": 6,
        "excerpt": "Birth time, birthplace, and personal consultation queries carry sensitive user context. See how MeraRashifal Technologies enforces explicit consent and ephemeral request processing under India's DPDP Act, 2023.",
        "featured": 0,
        "published": 1,
        "published_at": "2026-12-02",
        "cta_label": "Read DPDP Notice & Grievance Portal",
        "cta_url": "/privacy",
        "content_md": """## Why Privacy Engineering Builds Long-Term Credibility

Businesses embedding Kundli generation, matchmaking, or AI consultation inside consumer apps are accountable under **India's Digital Personal Data Protection Act, 2023 (DPDP Act)** for how personal and birth parameters are collected, processed, and retained.

Treating compliance as an afterthought erodes enterprise trust. At **MeraRashifal Technologies**, privacy architecture is built directly into both `astroallapi.com` and `chat.astroallapi.com`.

## Core Safeguards in Production

- **Explicit Pre-Collection Consent**: Account registration, OTP verification, and social SSO flows require affirmative consent linked directly to our itemised [DPDP Privacy Notice](/privacy) and [Terms & SLA](/terms), with versioned consent timestamps recorded in our database.
- **Zero-Persistence AI Conversation Handling**: Across AI Chat and calculation endpoints, full conversational history is not stored as a permanent record; telemetry logs capture aggregate usage latency and credit metering rather than private conversation transcripts.
- **Clear Fiduciary Boundaries**: We act as Data Fiduciary for developer account and billing records (`support@astroallapi.com`) and honor Section 12–14 Data Principal rights directly from the Developer Console (`/accounts?tab=dpdp`).
- **Automated Grievance Acknowledgement**: Every privacy or erasure request filed via `/privacy#grievance` receives an automated acknowledgement from `noreply@astroallapi.com`, routes immediately to our Grievance Officer (`support@astroallapi.com`), and carries a statutory tracking ID (`DPDP-NNNNN`).""",
    },
    {
        "slug": "grounding-ai-astrologer-chat-deterministic-kundli-data",
        "title": "Why AI Astrology Fails Without Deterministic Chart Grounding",
        "subtitle": "Large language models guess planetary positions and Dasha dates unless anchored to real astronomical computations.",
        "category": "Product Guide",
        "tags": "ai-chat, voice, sso, kundli, architecture",
        "author_name": "AstroAllAPI Core Engineering",
        "author_role": "Platform Engineering Team",
        "read_minutes": 5,
        "excerpt": "Ask a raw language model for someone's active Mahadasha or Manglik cancellation and it will hallucinate plausible-sounding but false placements. Here is how Chat.AstroAllAPI.com grounds every response in verified /v3-json telemetry.",
        "featured": 0,
        "published": 1,
        "published_at": "2026-11-29",
        "cta_label": "Explore AI Chat & Voice SaaS",
        "cta_url": "https://chat.astroallapi.com",
        "content_md": """## The Hallucination Trap in Generic AI Chatbots

Language models excel at empathetic tone, storytelling, and structured explanations—but they are probabilistic text predictors, **not ephemeris calculators**. Asking an ungrounded model for a user's rising Lagna, Nakshatra Pada, or current Antardasha frequently yields confident fabrications.

## Deterministic Grounding + Unified SSO

With **AstroAllAPI** and **Chat.AstroAllAPI.com**, both layers work together automatically under one Single Sign-On account (`ask_...`):

1. **Deterministic Computation First**: Birth date, time, and city coordinates hit our high-precision calculation endpoints first, returning exact D1/D9 placements, Doshas, Yogas, and active 5-level Dashas.
2. **Structured Context Injection**: Only verified chart summaries and active transits enter the astrologer persona prompt—eliminating false sign or house claims.
3. **Custom Multi-Astrologer Personas & Multi-Language Voice**: Configure distinct Vedic, Tarot, or Numerology astrologer profiles, natural voice synthesis, and white-label product CTAs directly inside the Chat SaaS dashboard.""",
    },
]


def init_blog_db() -> None:
    conn = get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS blog_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                subtitle TEXT NOT NULL DEFAULT '',
                category TEXT NOT NULL DEFAULT 'Engineering',
                tags TEXT NOT NULL DEFAULT '',
                author_name TEXT NOT NULL DEFAULT 'Tushar Singhal',
                author_role TEXT NOT NULL DEFAULT 'MeraRashifal Technologies',
                read_minutes INTEGER NOT NULL DEFAULT 5,
                excerpt TEXT NOT NULL DEFAULT '',
                content_md TEXT NOT NULL DEFAULT '',
                cta_label TEXT NOT NULL DEFAULT 'Open Live API Explorer',
                cta_url TEXT NOT NULL DEFAULT 'https://api.astroallapi.com',
                featured INTEGER NOT NULL DEFAULT 0,
                published INTEGER NOT NULL DEFAULT 1,
                published_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_blog_posts_pub ON blog_posts(published, published_at)")
        count = conn.execute("SELECT COUNT(*) FROM blog_posts").fetchone()[0]
        if count == 0:
            now = _now_iso()
            for item in SEED_BLOG_POSTS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO blog_posts (
                        slug, title, subtitle, category, tags, author_name, author_role,
                        read_minutes, excerpt, content_md, cta_label, cta_url,
                        featured, published, published_at, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["slug"],
                        item["title"],
                        item["subtitle"],
                        item["category"],
                        item["tags"],
                        item["author_name"],
                        item["author_role"],
                        int(item["read_minutes"]),
                        item["excerpt"],
                        item["content_md"],
                        item["cta_label"],
                        item["cta_url"],
                        int(item["featured"]),
                        int(item["published"]),
                        item["published_at"],
                        now,
                        now,
                    ),
                )
        conn.commit()
    finally:
        conn.close()


def _format_post(row: Any, include_html: bool = False) -> Dict[str, Any]:
    d = dict(row)
    d["featured"] = bool(d.get("featured"))
    d["published"] = bool(d.get("published"))
    d["tags_list"] = [t.strip() for t in (d.get("tags") or "").split(",") if t.strip()]
    if include_html:
        d["content_html"] = render_markdown_safe(d.get("content_md") or "")
    return d


def list_blog_posts(published_only: bool = True, category: Optional[str] = None) -> List[Dict[str, Any]]:
    init_blog_db()
    conn = get_conn()
    try:
        where: List[str] = []
        params: List[Any] = []
        if published_only:
            where.append("published = 1")
        if category and category.strip().lower() not in ("", "all"):
            where.append("LOWER(category) = LOWER(?)")
            params.append(category.strip())
        clause = f"WHERE {' AND '.join(where)}" if where else ""
        rows = conn.execute(
            f"""
            SELECT * FROM blog_posts
            {clause}
            ORDER BY featured DESC, published_at DESC, id DESC
            """,
            params,
        ).fetchall()
        return [_format_post(r, include_html=False) for r in rows]
    finally:
        conn.close()


def list_blog_categories(published_only: bool = True) -> List[str]:
    posts = list_blog_posts(published_only=published_only)
    seen: List[str] = []
    for p in posts:
        cat = (p.get("category") or "").strip()
        if cat and cat not in seen:
            seen.append(cat)
    return seen


def get_blog_post_by_slug(slug: str, published_only: bool = True) -> Optional[Dict[str, Any]]:
    init_blog_db()
    conn = get_conn()
    try:
        sql = "SELECT * FROM blog_posts WHERE slug = ?"
        if published_only:
            sql += " AND published = 1"
        row = conn.execute(sql, ((slug or "").strip(),)).fetchone()
        return _format_post(row, include_html=True) if row else None
    finally:
        conn.close()


def get_blog_post_by_id(post_id: int) -> Optional[Dict[str, Any]]:
    init_blog_db()
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM blog_posts WHERE id = ?", (post_id,)).fetchone()
        return _format_post(row, include_html=True) if row else None
    finally:
        conn.close()


def admin_upsert_blog_post(payload: Dict[str, Any]) -> Dict[str, Any]:
    init_blog_db()
    conn = get_conn()
    try:
        post_id = payload.get("id")
        title = (payload.get("title") or "").strip()
        if not title:
            raise ValueError("Title is required")

        raw_slug = (payload.get("slug") or "").strip() or title
        slug = slugify(raw_slug)
        subtitle = (payload.get("subtitle") or "").strip()
        category = (payload.get("category") or "Engineering").strip() or "Engineering"
        tags = (payload.get("tags") or "").strip()
        author_name = (payload.get("author_name") or "Tushar Singhal").strip() or "Tushar Singhal"
        author_role = (payload.get("author_role") or "MeraRashifal Technologies").strip() or "MeraRashifal Technologies"
        read_minutes = max(1, min(60, int(payload.get("read_minutes") or 5)))
        excerpt = (payload.get("excerpt") or "").strip()
        content_md = (payload.get("content_md") or "").strip()
        if not content_md:
            raise ValueError("Article content is required")
        cta_label = (payload.get("cta_label") or "Open Live API Explorer").strip()
        cta_url = (payload.get("cta_url") or "https://api.astroallapi.com").strip()
        featured = 1 if payload.get("featured") else 0
        published = 1 if payload.get("published", True) else 0
        published_at = (payload.get("published_at") or "").strip() or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        now = _now_iso()

        # Check slug uniqueness across other IDs
        conflict = conn.execute("SELECT id FROM blog_posts WHERE slug = ?", (slug,)).fetchone()
        if conflict and (not post_id or int(conflict["id"]) != int(post_id)):
            raise ValueError(f"Slug '{slug}' is already used by another post")

        if post_id:
            existing = conn.execute("SELECT id FROM blog_posts WHERE id = ?", (int(post_id),)).fetchone()
            if not existing:
                raise ValueError("Blog post not found")
            conn.execute(
                """
                UPDATE blog_posts SET
                    slug = ?, title = ?, subtitle = ?, category = ?, tags = ?,
                    author_name = ?, author_role = ?, read_minutes = ?, excerpt = ?,
                    content_md = ?, cta_label = ?, cta_url = ?, featured = ?,
                    published = ?, published_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    slug, title, subtitle, category, tags, author_name, author_role,
                    read_minutes, excerpt, content_md, cta_label, cta_url, featured,
                    published, published_at, now, int(post_id),
                ),
            )
            target_id = int(post_id)
        else:
            cur = conn.execute(
                """
                INSERT INTO blog_posts (
                    slug, title, subtitle, category, tags, author_name, author_role,
                    read_minutes, excerpt, content_md, cta_label, cta_url,
                    featured, published, published_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    slug, title, subtitle, category, tags, author_name, author_role,
                    read_minutes, excerpt, content_md, cta_label, cta_url, featured,
                    published, published_at, now, now,
                ),
            )
            target_id = int(cur.lastrowid)

        conn.commit()
        row = conn.execute("SELECT * FROM blog_posts WHERE id = ?", (target_id,)).fetchone()
        return _format_post(row, include_html=False)
    finally:
        conn.close()


def admin_delete_blog_post(post_id: int) -> bool:
    init_blog_db()
    conn = get_conn()
    try:
        cur = conn.execute("DELETE FROM blog_posts WHERE id = ?", (int(post_id),))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()
