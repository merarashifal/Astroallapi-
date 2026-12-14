"""
mr_pdf_renderer.py — Headless Chromium HTML-to-PDF renderer matching MeraRashifal's
print-grade A4 engine (`printBackground`, `@page { size: A4 portrait; margin: 0 }`).
"""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import threading
from typing import Optional

_CHROME_SEMAPHORE = threading.BoundedSemaphore(3)


def find_browser_executable() -> Optional[str]:
    """Locate Chromium / Chrome / Edge binary on Linux or Windows."""
    env_path = (os.environ.get("PDF_CHROME_PATH") or "").strip()
    if env_path and os.path.exists(env_path):
        return env_path

    if sys.platform.startswith("win"):
        candidates = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ]
        for path in candidates:
            if os.path.exists(path):
                return path
        for name in ("chrome", "msedge"):
            found = shutil.which(name)
            if found:
                return found
        return None

    linux_candidates = [
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/snap/bin/chromium",
    ]
    for path in linux_candidates:
        if os.path.exists(path):
            return path
    for name in ("chromium", "chromium-browser", "google-chrome"):
        found = shutil.which(name)
        if found:
            return found
    return None


def render_html_to_pdf_bytes(html_content: str, timeout_sec: int = 60) -> bytes:
    """
    Render complete HTML/CSS A4 document to PDF bytes via Headless Chromium.
    Raises RuntimeError if no browser binary is available or rendering fails.
    """
    browser = find_browser_executable()
    if not browser:
        raise RuntimeError("No Chromium/Chrome executable found on host")

    with _CHROME_SEMAPHORE:
        with tempfile.TemporaryDirectory(prefix="astro_pdf_") as tmpdir:
            html_path = os.path.join(tmpdir, "report.html")
            pdf_path = os.path.join(tmpdir, "report.pdf")
            profile_dir = os.path.join(tmpdir, "chrome_prof")
            os.makedirs(profile_dir, exist_ok=True)

            with open(html_path, "w", encoding="utf-8") as fh:
                fh.write(html_content)

            html_uri = pathlib.Path(html_path).resolve().as_uri()

            cmd = [
                browser,
                "--headless",
                "--disable-gpu",
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-extensions",
                "--disable-background-networking",
                "--no-first-run",
                "--no-default-browser-check",
                f"--user-data-dir={profile_dir}",
                "--allow-file-access-from-files",
                "--no-pdf-header-footer",
                "--print-to-pdf-no-header",
                f"--print-to-pdf={pdf_path}",
                html_uri,
            ]

            kwargs = {
                "stdout": subprocess.PIPE,
                "stderr": subprocess.PIPE,
                "timeout": timeout_sec,
            }
            if sys.platform.startswith("win"):
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)

            proc = subprocess.run(cmd, **kwargs)
            if not os.path.exists(pdf_path) or os.path.getsize(pdf_path) < 1000:
                err_tail = (proc.stderr or b"").decode("utf-8", "ignore")[-400:]
                raise RuntimeError(f"Chromium PDF render failed (rc={proc.returncode}): {err_tail}")

            with open(pdf_path, "rb") as pf:
                pdf_bytes = pf.read()

            if not pdf_bytes.startswith(b"%PDF"):
                raise RuntimeError("Rendered artifact is not a valid PDF binary")
            return pdf_bytes
