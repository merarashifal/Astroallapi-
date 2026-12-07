"""
email_service.py — Email Standardization, Anti-Disposable/Junk Filtering,
and Zoho Mail SMTP Delivery via noreply@astroallapi.com.
"""
from __future__ import annotations

import os
import re
import ssl
import smtplib
import html as html_lib
from email.message import EmailMessage
from email.utils import formataddr
from typing import Any, Dict, List, Optional, Set, Tuple

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
except Exception:
    pass


# RFC-compatible strict local & domain patterns
_RE_LOCAL = re.compile(r"^[a-z0-9.!#$%&'*+/=?^_`{|}~-]+$")
_RE_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_RE_TLD = re.compile(r"^[a-z]{2,24}$")

# Suspicious temp-mail keyword heuristic in domain labels
_RE_TEMP_DOMAIN_HINT = re.compile(
    r"(?:^|[.-])("
    r"temp-?mail|tempmail|10min(?:ute)?mail|20min(?:ute)?mail|throwaway|trash-?mail|"
    r"guerrilla|mailinator|yopmail|dispos(?:able|table)|burner-?mail|fake-?mail|fakeinbox|"
    r"dropmail|1secmail|tmpmail|spambox|getnada|discardmail|mohmal|maildrop|mailsac|incognitomail"
    r")(?:[.-]|$)",
    re.IGNORECASE,
)

# Common domain typos to reject early with a helpful standardization hint
DOMAIN_TYPO_SUGGESTIONS: Dict[str, str] = {
    "gamil.com": "gmail.com",
    "gmial.com": "gmail.com",
    "gmaill.com": "gmail.com",
    "gnail.com": "gmail.com",
    "gmail.con": "gmail.com",
    "gmail.co": "gmail.com",
    "gmail.cm": "gmail.com",
    "gmai.com": "gmail.com",
    "yaho.com": "yahoo.com",
    "yahooo.com": "yahoo.com",
    "yhoo.com": "yahoo.com",
    "yahoo.con": "yahoo.com",
    "yahho.com": "yahoo.com",
    "hotmial.com": "hotmail.com",
    "hotmal.com": "hotmail.com",
    "hotmail.con": "hotmail.com",
    "outlok.com": "outlook.com",
    "outllok.com": "outlook.com",
    "outlook.con": "outlook.com",
    "iclod.com": "icloud.com",
    "icoud.com": "icloud.com",
    "protonmal.com": "protonmail.com",
}

RESERVED_OR_JUNK_DOMAINS: Set[str] = {
    "example.com", "example.org", "example.net", "example.edu",
    "test.com", "test.org", "test.net", "mail.test", "testing.com",
    "localhost", "localhost.localdomain", "localdomain",
    "fake.com", "dummy.com", "junk.com", "spam.com", "asdf.com", "qwerty.com",
    "nomail.com", "noemail.com", "none.com", "null.com", "invalid.com",
    "abc.com", "xyz.com", "123.com", "aaa.com", "zzz.com",
}

JUNK_LOCAL_PARTS: Set[str] = {
    "noreply", "no-reply", "no_reply", "donotreply", "do-not-reply",
    "mailer-daemon", "postmaster", "null", "none", "void",
}

# Curated blocklist of single-use / disposable / burner email providers
DISPOSABLE_EMAIL_DOMAINS: Set[str] = {
    # Mailinator family
    "mailinator.com", "mailinator.net", "mailinator.org", "mailinator2.com",
    "sogetthis.com", "mailinater.com", "zippymail.info", "chammy.info",
    "tradermail.info", "suremail.info", "veryrealemail.com", "binkmail.com",
    "bobmail.info", "notmailinator.com", "devnullmail.com", "letthemeatspam.com",
    "thisisnotmyrealemail.com", "safetymail.info", "spamherelots.com",
    # Guerrilla Mail family
    "guerrillamail.com", "guerrillamail.net", "guerrillamail.org",
    "guerrillamail.biz", "guerrillamail.de", "guerrillamailblock.com",
    "sharklasers.com", "grr.la", "guerrilla.ml", "pokemail.net", "spam4.me",
    # YOPmail family
    "yopmail.com", "yopmail.fr", "yopmail.net", "yopmail.gq",
    "cool.fr.nf", "jetable.fr.nf", "jetable.org", "jetable.net", "courriel.fr.nf",
    "moncourrier.fr.nf", "monemail.fr.nf", "monmail.fr.nf", "nospam.ze.tc",
    "nomail.xl.cx", "mega.zik.dj", "speed.1s.fr", "hide.biz.st", "mymail.infos.st",
    # 10minutemail / Temp-mail family
    "10minutemail.com", "10minutemail.net", "10minutemail.org", "10minutemail.co.uk",
    "10minmail.com", "20minutemail.com", "20minutemail.it", "30minutemail.com",
    "tempmail.com", "tempmail.net", "tempmail.org", "tempmail.de", "tempmail.us",
    "temp-mail.org", "temp-mail.io", "temp-mail.ru", "temp-mail.com",
    "tempmailo.com", "tempmailaddress.com", "tempr.email", "tempail.com",
    "tmpmail.org", "tmpmail.net", "tmail.ws", "tmailor.com", "tempmailgen.com",
    "tempinbox.com", "tempinbox.co.uk", "mytemp.email", "mailtemp.info",
    "mailtemp.net", "temporarymail.com", "temporary-mail.net",
    # 1secmail / Dropmail / GetNada / Maildrop / Mohmal
    "1secmail.com", "1secmail.org", "1secmail.net",
    "esiix.com", "wwjmp.com", "laafd.com", "txcct.com", "icznn.com", "ezztt.com", "vddaz.com",
    "dropmail.me", "getnada.com", "nada.email", "nada.ltd", "inboxkitten.com",
    "maildrop.cc", "mailnesia.com", "mohmal.com", "mohmal.im", "mohmal.in",
    "dispostable.com", "discard.email", "discardmail.com", "discardmail.de",
    "burnermail.io", "burner.kiwi", "emailondeck.com", "crazymailing.com",
    # Throwaway / Trashmail / FakeMailGenerator
    "throwawaymail.com", "throwaway.email", "throwam.com",
    "trashmail.com", "trashmail.me", "trashmail.net", "trashmail.org", "trashmail.de",
    "trash-mail.com", "trash-mail.de", "trashmailer.com", "trashemail.de",
    "fakeinbox.com", "fakemailgenerator.com", "fakemail.net", "fakemail.fr",
    "armyspy.com", "cuvox.de", "dayrep.com", "einrot.com", "fleckens.hu",
    "gustr.com", "jourrapide.com", "rhyta.com", "superrito.com", "teleworm.us", "teleworm.com",
    # Other well-known disposable providers
    "mintemail.com", "harakirimail.com", "spamgourmet.com", "spambox.us",
    "spamfree24.org", "spambog.com", "spambog.de", "spambog.ru",
    "meltmail.com", "anonbox.net", "moakt.com", "moakt.ws", "moakt.cc",
    "linshi-email.com", "linshiyouxiang.net", "eyepaste.com", "filzmail.com",
    "getairmail.com", "mailcatch.com", "mailexpire.com", "mailforspam.com",
    "mailhazard.com", "mailincubator.com", "mailnull.com", "mailscrap.com",
    "mailshell.com", "mailtothis.com", "mailsac.com", "incognitomail.org",
    "incognitomail.com", "instant-mail.de", "instantemailaddress.com",
    "klzlk.com", "mytrashmail.com", "mt2014.com", "mt2015.com", "nobulk.com",
    "nowmymail.com", "objectmail.com", "proxymail.eu", "rcpt.at", "recode.me",
    "rtrtr.com", "saynotospams.com", "selfdestructingmail.com", "sendspamhere.com",
    "shiftmail.com", "shortmail.net", "skeefmail.com", "slopsbox.com", "smellfear.com",
    "snakemail.com", "soodonims.com", "spaminator.de", "spamspot.com", "supergreatmail.com",
    "wegwerfmail.de", "wegwerfmail.net", "wegwerfmail.org", "wegwerfemail.de",
    "spamavert.com", "maildx.com", "spamwc.de", "emeil.in", "emailfake.com",
    "generator.email", "guerrillamail.info", "email-fake.com", "mohmal.tech",
    "tmail.com", "sharklasers.co", "spam.la", "mail-temporaire.fr",
    "yomail.info", "anonmails.de", "spamgourmet.net", "spamgourmet.org",
    "disposablemail.com", "disposable-email.ml", "mailpoof.com", "mailfs.com",
    "getonemail.com", "getonemail.net", "ghosttexter.de", "girlsundertheinfluence.com",
    "gishpuppy.com", "great-host.in", "greensloth.com", "hidemail.de",
    "hidzz.com", "ieh-mail.de", "ihateyoualot.info", "iheartspam.org",
    "imails.info", "inboxalias.com", "inboxclean.com", "inboxclean.org",
    "jetable.com", "jnxjn.com", "kasmail.com", "kaspop.com",
    "keepmymail.com", "killmail.com", "killmail.net", "klassmaster.com",
    "kurzepost.de", "lhsdv.com", "lifebyfood.com", "link2mail.net",
    "lookugly.com", "lopl.co.cc", "lr78.com", "maboard.com",
    "mail-filter.com", "mail.by", "mail.mezimages.net", "mail2rss.org",
    "mailbidon.com", "mailblocks.com", "mailbucket.org", "mailcat.biz",
    "maileater.com", "mailezee.com", "mailfreeonline.com", "mailin8r.com",
    "mailismagic.com", "mailmate.com", "mailme.ir", "mailme.lv",
    "mailmetrash.com", "mailmoat.com", "mailnator.com", "mailpick.biz",
    "mailquack.com", "mailrock.biz", "mailseal.de", "mailsiphon.com",
    "mailslite.com", "mailzilla.com", "makemetheking.com", "manybrain.com",
    "mbx.cc", "mepost.pw", "mierdamail.com", "migumail.com",
    "mjukgansen.nu", "mobi.web.id", "moburl.com", "monumentmail.com",
    "ms9.mailslite.com", "msgos.com", "mvrht.net", "my10minutemail.com",
    "neomailbox.com", "nepwk.com", "nervmich.net", "nervtmich.net",
    "netmails.com", "netmails.net", "netzidiot.de", "neverbox.com",
    "no-spam.ws", "nomail.pw", "nomorespamemails.com", "nospam4.us",
    "nospamfor.us", "nospamthanks.info", "nothingtoseehere.ca", "nypost.ml",
    "obobbo.com", "oneoffemail.com", "onewaymail.com", "online.ms",
    "oopi.org", "ordinaryamerican.net", "otherinbox.com", "ourklips.com",
    "outlawspam.com", "ovpn.to", "owlpic.com", "pancakemail.com",
    "pimpedupmyspace.com", "pjjkp.com", "plexolan.de", "politikerclub.de",
    "poofy.org", "pookmail.com", "privacy.net", "putthisinyourspamdatabase.com",
    "quickinbox.com", "rcpt.at", "reallymymail.com", "recode.me",
    "regbypass.com", "rmqkr.net", "royal.net", "s0ny.net",
    "safe-mail.net", "safersignup.de", "sandelf.de", "saynotospams.com",
    "selfdestructingmail.com", "sendspamhere.com", "sharedmailbox.org",
    "shieldedmail.com", "sibmail.com", "slaskpost.se", "slopsbox.com",
    "smashmail.de", "smellfear.com", "snakemail.com", "sneakemail.com",
    "snkmail.com", "sofimail.com", "sofort-mail.de", "sogetthis.com",
    "soodonims.com", "spam.su", "spam4.me", "spamail.de",
    "spamarrest.com", "spambob.com", "spambob.net", "spambob.org",
    "spamcannon.com", "spamcannon.net", "spamcero.com", "spamcon.org",
    "spamcorptastic.com", "spamcowboy.com", "spamcowboy.net", "spamcowboy.org",
    "spamday.com", "spamex.com", "spamfree24.com", "spamfree24.de",
    "spamfree24.eu", "spamfree24.info", "spamfree24.net", "spamgoes.in",
    "spamherelots.com", "spamhereplease.com", "spamhole.com", "spamify.com",
    "spaminator.de", "spamkill.info", "spaml.com", "spaml.de",
    "spammotel.com", "spamobox.com", "spamoff.de", "spamslicer.com",
    "spamspot.com", "spamthis.co.uk", "spamthisplease.com", "spamtrail.com",
    "spamtroll.net", "supergreatmail.com", "supermailer.jp", "suremail.info",
    "sweetxxx.de", "tafmail.com", "tagyourself.com", "teewars.org",
    "teleworm.com", "tempalias.com", "tempe-mail.com", "tempemail.biz",
    "tempemail.co.za", "tempemail.com", "tempemail.net", "tempinbox.co.uk",
    "tempinbox.com", "tempmail.eu", "tempmail.it", "tempmail2.com",
    "tempmailer.com", "tempmailer.de", "tempomail.fr", "temporarily.de",
    "temporarioemail.com.br", "thanksnospam.info", "thankyou2010.com",
    "thc.st", "thelimestones.com", "thisisnotmyrealemail.com", "thismail.net",
    "throwawayemailaddress.com", "tilien.com", "tittbit.in", "tmailinator.com",
    "toiea.com", "tradermail.info", "trash-amil.com", "trash-mail.at",
    "trash2009.com", "trashdevil.com", "trashdevil.de", "trashemail.de",
    "trickmail.net", "trillianpro.com", "turual.com", "twinmail.de",
    "tyldd.com", "uggsrock.com", "upliftnow.com", "uplipht.com",
    "venompen.com", "veryrealemail.com", "viditag.com", "viewcastmedia.com",
    "viewcastmedia.net", "viewcastmedia.org", "vomoto.com", "vpn.st",
    "vsimcard.com", "vubby.com", "wasteland.rfc822.org", "webemail.me",
    "webm4il.info", "wee.my", "wetrainbayarea.com", "wetrainbayarea.org",
    "wh4f.org", "whyspam.me", "willselfdestruct.com", "winemaven.info",
    "wronghead.com", "wuzup.net", "wuzupmail.net", "wwwnew.eu",
    "xagloo.com", "xemaps.com", "xents.com", "xmaily.com",
    "xoxy.net", "yep.it", "yogamaven.com", "yuurok.com",
    "zehnminuten.de", "zehnminutenmail.de", "zippymail.info", "zoaxe.com",
    "zoemail.net", "zoemail.org",
}


def _extra_blocked_domains() -> Set[str]:
    raw = os.getenv("EXTRA_BLOCKED_EMAIL_DOMAINS", "")
    return {d.strip().lower() for d in raw.split(",") if d.strip()}


def is_disposable_domain(domain: str) -> bool:
    d = (domain or "").strip().lower()
    if not d:
        return True
    blocked = DISPOSABLE_EMAIL_DOMAINS | _extra_blocked_domains()
    if d in blocked:
        return True
    for b in blocked:
        if d.endswith("." + b):
            return True
    if _RE_TEMP_DOMAIN_HINT.search(d):
        return True
    return False


def canonicalize_email(normalized_email: str) -> str:
    """
    Compute canonical form to prevent duplicate free-credit farming via +aliases
    or Gmail dot-tricks (e.g. a.b+spam@googlemail.com -> ab@gmail.com).
    """
    local, domain = normalized_email.split("@", 1)
    if domain == "googlemail.com":
        domain = "gmail.com"
    if "+" in local:
        local = local.split("+", 1)[0]
    if domain == "gmail.com":
        local = local.replace(".", "")
    return f"{local}@{domain}"


def validate_and_standardize_email(raw_email: str) -> Tuple[str, str]:
    """
    Validate, standardize, and screen an email address against junk/single-use domains.
    Returns (normalized_email, canonical_email) or raises ValueError with a clear reason.
    """
    if not isinstance(raw_email, str):
        raise ValueError("Please enter a valid email address.")

    if any(ch in raw_email for ch in ("\r", "\n", "\t", "\x00")):
        raise ValueError("Invalid characters in email address.")

    cleaned = raw_email.strip().lower()
    if not cleaned or " " in cleaned:
        raise ValueError("Email address cannot be empty or contain spaces.")

    if len(cleaned) > 254 or cleaned.count("@") != 1:
        raise ValueError("Please enter a valid email address (e.g. name@company.com).")

    local, domain = cleaned.split("@", 1)

    if not local or len(local) > 64 or local.startswith(".") or local.endswith(".") or ".." in local:
        raise ValueError("Invalid email username before '@'.")

    if not _RE_LOCAL.match(local):
        raise ValueError("Email address contains unsupported characters.")

    if local in JUNK_LOCAL_PARTS:
        raise ValueError(f"'{local}@...' is reserved and cannot be used to register an account.")

    if not domain or len(domain) > 253 or "." not in domain or domain.startswith(".") or domain.endswith(".") or ".." in domain:
        raise ValueError("Please enter a valid email domain (e.g. name@company.com).")

    labels = domain.split(".")
    if any(not _RE_LABEL.match(lbl) for lbl in labels):
        raise ValueError("Invalid domain format in email address.")

    tld = labels[-1]
    if not _RE_TLD.match(tld):
        raise ValueError("Invalid top-level domain in email address.")

    if domain in DOMAIN_TYPO_SUGGESTIONS:
        suggested = DOMAIN_TYPO_SUGGESTIONS[domain]
        raise ValueError(f"Did you mean '{local}@{suggested}'? Please check your email domain spelling.")

    if domain in RESERVED_OR_JUNK_DOMAINS:
        raise ValueError(f"Junk or placeholder domain '{domain}' is not allowed. Please use your real email address.")

    if is_disposable_domain(domain):
        raise ValueError(
            "Disposable or single-use email addresses are not permitted. "
            "Please sign up with a permanent personal or business email address."
        )

    # Standardize googlemail.com -> gmail.com for clean display/storage consistency
    if domain == "googlemail.com":
        cleaned = f"{local}@gmail.com"

    canonical = canonicalize_email(cleaned)
    return cleaned, canonical


# ─── Zoho SMTP Mailer ─────────────────────────────────────────────────────────

def get_smtp_config() -> Dict[str, str]:
    smtp_user = (os.getenv("SMTP_USER") or "noreply@astroallapi.com").strip()
    smtp_from = (os.getenv("SMTP_FROM_EMAIL") or smtp_user).strip()
    return {
        "host": (os.getenv("SMTP_HOST") or "smtp.zoho.com").strip(),
        "port": (os.getenv("SMTP_PORT") or "465").strip(),
        "user": smtp_user,
        "password": (os.getenv("SMTP_PASS") or "").strip(),
        "from_name": (os.getenv("SMTP_FROM_NAME") or "AstroAllAPI").strip(),
        "from_email": smtp_from,
    }


def is_smtp_configured() -> bool:
    cfg = get_smtp_config()
    return bool(cfg["host"] and cfg["user"] and cfg["password"])


def send_email(
    to_email: str,
    subject: str,
    html_body: str,
    text_body: str,
    attachments: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Send transactional email via Zoho Mail SMTP (noreply@astroallapi.com).
    Supports port 465 (SSL) and 587 (STARTTLS).
    """
    cfg = get_smtp_config()
    if not cfg["password"]:
        return {
            "sent": False,
            "reason": "smtp_not_configured",
            "error": "Zoho SMTP password (SMTP_PASS) is not configured on the server.",
        }

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = formataddr((cfg["from_name"], cfg["from_email"]))
    msg["To"] = to_email
    msg["Reply-To"] = cfg["from_email"]
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")
    for att in attachments or []:
        msg.add_attachment(
            att["data"],
            maintype=att.get("maintype", "application"),
            subtype=att.get("subtype", "pdf"),
            filename=att.get("filename", "attachment.pdf"),
        )

    port = int(cfg["port"] or "465")
    timeout_sec = float(os.getenv("SMTP_TIMEOUT", "15"))
    context = ssl.create_default_context()

    try:
        if port == 465:
            with smtplib.SMTP_SSL(cfg["host"], port, timeout=timeout_sec, context=context) as server:
                server.login(cfg["user"], cfg["password"])
                server.send_message(msg)
        else:
            with smtplib.SMTP(cfg["host"], port, timeout=timeout_sec) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(cfg["user"], cfg["password"])
                server.send_message(msg)
        return {
            "sent": True,
            "provider": "zoho_smtp",
            "host": cfg["host"],
            "from": cfg["from_email"],
            "to": to_email,
        }
    except Exception as exc:
        return {
            "sent": False,
            "reason": "smtp_send_failed",
            "error": str(exc),
        }


def _brand_email_html(title: str, preheader: str, greeting: str, intro: str, cta_label: str, cta_url: str, footer_note: str) -> str:
    safe_title = html_lib.escape(title)
    safe_pre = html_lib.escape(preheader)
    safe_greet = html_lib.escape(greeting)
    safe_intro = html_lib.escape(intro)
    safe_cta = html_lib.escape(cta_label)
    safe_url = html_lib.escape(cta_url, quote=True)
    safe_foot = html_lib.escape(footer_note)
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><title>{safe_title}</title></head>
<body style="margin:0;padding:0;background:#070b14;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#e2e8f0;">
  <span style="display:none;max-height:0;overflow:hidden;">{safe_pre}</span>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding:32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" style="max-width:540px;background:#0f172a;border:1px solid #1e293b;border-radius:16px;padding:32px;">
          <tr>
            <td style="text-align:center;padding-bottom:20px;">
              <div style="display:inline-block;background:linear-gradient(135deg,#f97316,#d97706);color:#ffffff;font-weight:800;font-size:18px;padding:8px 14px;border-radius:10px;">
                AstroAllAPI
              </div>
            </td>
          </tr>
          <tr>
            <td style="font-size:20px;font-weight:700;color:#ffffff;padding-bottom:12px;">{safe_title}</td>
          </tr>
          <tr>
            <td style="font-size:14px;line-height:1.6;color:#cbd5e1;padding-bottom:10px;">{safe_greet}</td>
          </tr>
          <tr>
            <td style="font-size:14px;line-height:1.6;color:#cbd5e1;padding-bottom:24px;">{safe_intro}</td>
          </tr>
          <tr>
            <td align="center" style="padding-bottom:24px;">
              <a href="{safe_url}" style="display:inline-block;background:linear-gradient(90deg,#f97316,#d97706);color:#ffffff;text-decoration:none;font-weight:700;font-size:14px;padding:13px 28px;border-radius:10px;">
                {safe_cta}
              </a>
            </td>
          </tr>
          <tr>
            <td style="font-size:12px;line-height:1.5;color:#94a3b8;word-break:break-all;border-top:1px solid #1e293b;padding-top:18px;">
              If the button does not work, copy and paste this link into your browser:<br>
              <a href="{safe_url}" style="color:#fb923c;">{safe_url}</a>
            </td>
          </tr>
          <tr>
            <td style="font-size:12px;line-height:1.5;color:#64748b;padding-top:14px;">
              {safe_foot}
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def send_verification_email(to_email: str, verify_url: str, name: str = "") -> Dict[str, Any]:
    greet = f"Hi {name.strip() or 'Developer'},"
    subject = "Verify your AstroAllAPI email address"
    intro = (
        "Thank you for signing up with AstroAllAPI! Before you can sign in and access your "
        "API console and starter credits, please verify your email address by clicking the button below."
    )
    footer = "This verification link expires in 24 hours. If you did not create an AstroAllAPI account, please ignore this email."
    html_body = _brand_email_html(
        "Verify Your Email Address",
        "Confirm your email to activate your AstroAllAPI account",
        greet,
        intro,
        "Verify Email Address",
        verify_url,
        footer,
    )
    text_body = f"{greet}\n\n{intro}\n\nVerify here: {verify_url}\n\n{footer}\n\n— AstroAllAPI"
    return send_email(to_email, subject, html_body, text_body)


def send_password_reset_email(to_email: str, reset_url: str, name: str = "") -> Dict[str, Any]:
    greet = f"Hi {name.strip() or 'Developer'},"
    subject = "Reset your AstroAllAPI password"
    intro = (
        "We received a request to reset the password for your AstroAllAPI account. "
        "Click the button below to choose a new password."
    )
    footer = "This password reset link expires in 30 minutes and can only be used once. If you did not request a reset, you can safely ignore this email."
    html_body = _brand_email_html(
        "Reset Your Password",
        "Password reset instructions for AstroAllAPI",
        greet,
        intro,
        "Reset Password",
        reset_url,
        footer,
    )
    text_body = f"{greet}\n\n{intro}\n\nReset password link: {reset_url}\n\n{footer}\n\n— AstroAllAPI"
    return send_email(to_email, subject, html_body, text_body)


def send_magic_link_email(to_email: str, magic_url: str) -> Dict[str, Any]:
    greet = "Hi Developer,"
    subject = "Your AstroAllAPI sign-in link"
    intro = "Click the button below for one-click passwordless sign-in to your AstroAllAPI Developer Console."
    footer = "This sign-in link expires in 20 minutes and can only be used once. If you did not request this link, please ignore this email."
    html_body = _brand_email_html(
        "Sign In to AstroAllAPI",
        "Your one-time AstroAllAPI login link",
        greet,
        intro,
        "Sign In to Console",
        magic_url,
        footer,
    )
    text_body = f"{greet}\n\n{intro}\n\nSign in here: {magic_url}\n\n{footer}\n\n— AstroAllAPI"
    return send_email(to_email, subject, html_body, text_body)


def send_invoice_email(
    to_email: str,
    invoice: Dict[str, Any],
    pdf_bytes: bytes,
    base_url: str = "https://astroallapi.com",
    name: str = "",
) -> Dict[str, Any]:
    inv_num = invoice.get("invoice_number", "INV")
    total_amt = float(invoice.get("total_amount") or 0.0)
    credits_added = int(float(invoice.get("credits_added") or 0))
    item_title = invoice.get("item_title") or "API Credits Purchase"
    view_url = f"{base_url.rstrip('/')}/accounts/invoice/{invoice.get('id', '')}"

    greet = f"Hi {name.strip() or 'Developer'},"
    subject = f"Payment Receipt & Invoice {inv_num} — AstroAllAPI"
    intro = (
        f"Thank you for your payment of ₹{total_amt:,.2f} for {item_title}. "
        f"{credits_added:,} API credits have been added to your AstroAllAPI wallet "
        f"(usable across astroallapi.com, api.astroallapi.com, and chat.astroallapi.com). "
        f"Your PDF receipt is attached to this email."
    )
    footer = f"Invoice Number: {inv_num} | Questions? Contact support@astroallapi.com"
    html_body = _brand_email_html(
        f"Payment Confirmed — {inv_num}",
        f"Receipt for ₹{total_amt:,.2f} ({credits_added:,} credits)",
        greet,
        intro,
        "View Invoice Online",
        view_url,
        footer,
    )
    text_body = f"{greet}\n\n{intro}\n\nView online: {view_url}\n\n{footer}\n\n— AstroAllAPI"
    attachments = [
        {
            "data": pdf_bytes,
            "maintype": "application",
            "subtype": "pdf",
            "filename": f"AstroAllAPI-{inv_num}.pdf",
        }
    ] if pdf_bytes else None
    return send_email(to_email, subject, html_body, text_body, attachments=attachments)


def send_abandoned_cart_email(
    to_email: str,
    *,
    item_title: str,
    amount_inr: float,
    checkout_url: str,
    coupon_code: str = "",
    name: str = "",
) -> Dict[str, Any]:
    greet = f"Hi {name.strip() or 'Developer'},"
    clean_coupon = (coupon_code or "").strip().upper()
    subject = f"Complete your AstroAllAPI checkout — {item_title}"
    coupon_note = (
        f" Use promo code {clean_coupon} at checkout to unlock a special discount on your order."
        if clean_coupon
        else ""
    )
    intro = (
        f"We noticed you started checking out {item_title} (₹{float(amount_inr):,.2f}) on AstroAllAPI, "
        f"but your payment was not completed.{coupon_note} Click below to jump right back to your Recharge & Plans console."
    )
    footer = "Your API keys and account data remain safe. Need help with billing? Reply to support@astroallapi.com."
    html_body = _brand_email_html(
        "Complete Your Checkout",
        f"Finish activating {item_title}",
        greet,
        intro,
        "Complete Checkout Now",
        checkout_url,
        footer,
    )
    text_body = f"{greet}\n\n{intro}\n\nContinue here: {checkout_url}\n\n{footer}\n\n— AstroAllAPI"
    return send_email(to_email, subject, html_body, text_body)

