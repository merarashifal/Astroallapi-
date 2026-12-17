"""
mr_pdf_renderer.py — Headless Chromium HTML-to-PDF renderer matching MeraRashifal's
print-grade A4 engine (`printBackground`, `@page { size: A4 portrait; margin: 0 }`).
"""
from __future__ import annotations

import contextlib
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from typing import Optional

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None

_CHROME_SEMAPHORE = threading.BoundedSemaphore(3)
_CHROME_GLOBAL_SLOTS = 3
_WIN_INFLIGHT_SEM_LOCK = threading.Lock()
_WIN_INFLIGHT_SEMS: dict = {}


class PDFCapacityBusyError(RuntimeError):
    """Raised when server-wide PDF render queue exceeds configured global_max_pdf_inflight."""


def _configured_pdf_inflight_limit() -> int:
    try:
        from core.pricing_engine import get_pricing_variables
        val = int(get_pricing_variables(apply_due=False).get("global_max_pdf_inflight", 6) or 0)
        return max(0, min(64, val))
    except Exception:
        return 6


@contextlib.contextmanager
def _acquire_pdf_inflight_pass():
    """Fail-fast cross-worker queue cap so excess simultaneous PDFs reject cleanly instead of OOM/swap."""
    limit = _configured_pdf_inflight_limit()
    if limit <= 0:
        yield
        return

    if fcntl is None:
        with _WIN_INFLIGHT_SEM_LOCK:
            sem = _WIN_INFLIGHT_SEMS.get(limit)
            if sem is None:
                sem = threading.BoundedSemaphore(limit)
                _WIN_INFLIGHT_SEMS[limit] = sem
        if not sem.acquire(blocking=False):
            raise PDFCapacityBusyError(
                f"PDF engine is at full queue capacity ({limit} in-flight). Zero credits deducted; retry in 10s."
            )
        try:
            yield
        finally:
            sem.release()
        return

    lock_fh = None
    for idx in range(limit):
        fh = open(f"/tmp/astro_pdf_inflight_{idx}.lock", "w")
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            lock_fh = fh
            break
        except OSError:
            fh.close()
    if lock_fh is None:
        raise PDFCapacityBusyError(
            f"PDF engine is at full queue capacity ({limit} in-flight). Zero credits deducted; retry in 10s."
        )
    try:
        yield
    finally:
        try:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
        finally:
            lock_fh.close()


@contextlib.contextmanager
def _acquire_global_chrome_slot():
    """Caps total concurrent Chromium spawns across all Gunicorn workers (prevents OOM/swap)."""
    if fcntl is None:
        with _CHROME_SEMAPHORE:
            yield
        return

    with _CHROME_SEMAPHORE:
        indices = list(range(_CHROME_GLOBAL_SLOTS))
        lock_fh = None
        while lock_fh is None:
            random.shuffle(indices)
            for idx in indices:
                path = f"/tmp/astro_chrome_slot_{idx}.lock"
                fh = open(path, "w")
                try:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    lock_fh = fh
                    break
                except OSError:
                    fh.close()
            if lock_fh is None:
                time.sleep(0.05)
        try:
            yield
        finally:
            try:
                fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
            finally:
                lock_fh.close()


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

    with _acquire_pdf_inflight_pass(), _acquire_global_chrome_slot(), tempfile.TemporaryDirectory(prefix="astro_pdf_") as tmpdir:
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
