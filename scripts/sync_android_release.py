#!/usr/bin/env python3
"""Keep the Android section of the LOADERS site in step with the latest GitHub release.

Reads https://api.github.com/repos/ziaddotdev/loaders-media-collector/releases/latest, and when the
page still shows an older version it rewrites the version, date, size, SHA-256, download links and
adds a history entry. Nothing else on the page is touched. Run with --check to report only.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

REPO = "ziaddotdev/loaders-media-collector"
INDEX = Path(__file__).resolve().parent.parent / "index.html"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
APK_NAME = "app-release.apk"
EMULATOR_APK_NAME = "app-release-x86_64-emulator-only.apk"

# The history is a product record, not a build log: an entry only earns its place with a real note.
# GitHub's generated "Full Changelog" body and a version bump for the in-app updater are not notes.
HISTORY_LIMIT = 6
NOISE = re.compile(
    r"see the release notes for everything this version changes"
    r"|version bump"
    r"|bump(ed)? (the )?version"
    r"|\btest release\b"
    r"|no functional changes",
    re.IGNORECASE,
)


def fetch_json(url: str) -> dict:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "loaders-site-sync",
        },
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def apk_sha256(url: str) -> str:
    digest = hashlib.sha256()
    request = urllib.request.Request(url, headers={"User-Agent": "loaders-site-sync"})
    with urllib.request.urlopen(request, timeout=600) as response:
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def human_date(iso: str) -> str:
    parsed = datetime.strptime(iso[:10], "%Y-%m-%d")
    return f"{parsed.day} {parsed.strftime('%B %Y')}"


def size_mb(size_bytes: int) -> str:
    return f"{round(size_bytes / 1_000_000)} MB"


def current_version(page: str) -> str | None:
    match = re.search(r'<h2 class="sec-title">Version (\d+\.\d+\.\d+)</h2>', page)
    return match.group(1) if match else None


def has_real_note(text: str) -> bool:
    """True when the words say something about the release rather than just its existence."""
    cleaned = " ".join((text or "").split())
    if not cleaned:
        return False
    return NOISE.search(cleaned) is None


def summarize(body: str) -> str | None:
    """The release's opening paragraph, or None when it says nothing worth a history entry."""
    text = (body or "").strip()
    if not text:
        return None
    paragraph: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            if paragraph:
                break
            continue
        if stripped.startswith("#"):
            continue
        paragraph.append(stripped)
    if not paragraph:
        return None
    if len(paragraph) == 1 and "Full Changelog" in paragraph[0]:
        return None
    first = " ".join(paragraph)
    if not has_real_note(first):
        return None
    return html.escape(first[:400], quote=False)


def history_entry(version: str, date: str, note: str) -> str:
    return (
        "      <li>\n"
        f'        <div class="v-head"><span class="title-medium">{version}</span> '
        f'<span class="body-medium v-date">{date}</span></div>\n'
        f'        <p class="body-medium">{note}</p>\n'
        f'        <p class="body-medium v-links"><a class="with-icon" '
        f'href="https://github.com/{REPO}/releases/tag/v{version}">'
        '<svg class="ms ico" aria-hidden="true" focusable="false"><use href="#i-description"/></svg>'
        f'Release notes for {version}</a> &middot; '
        f'<a href="https://github.com/{REPO}/releases/latest/download/{APK_NAME}">{APK_NAME}</a></p>\n'
        "      </li>\n"
    )


def has_entry(page: str, version: str) -> bool:
    """True only when the version is already one of the history entries, not just on the page."""
    start = page.find('<ol class="versions"')
    if start == -1:
        return False
    close = page.find("</ol>", start)
    if close == -1:
        return False
    return f'<span class="title-medium">{version}</span>' in page[start:close]


def insert_entry(page: str, entry: str) -> str:
    return page.replace(
        '    <ol class="versions" id="version-list" data-source="static">\n',
        '    <ol class="versions" id="version-list" data-source="static">\n' + entry,
        1,
    )


def prune_history(page: str, limit: int = HISTORY_LIMIT) -> str:
    """Drop entries with no real note and keep the newest `limit` of the rest."""
    start = page.find('<ol class="versions"')
    if start == -1:
        return page
    open_end = page.find(">", start) + 1
    close = page.find("</ol>", open_end)
    if open_end == -1 or close == -1:
        return page
    block = page[open_end:close]
    entries = re.findall(r"<li>.*?</li>", block, re.DOTALL)
    kept = []
    for entry in entries:
        body = re.search(r'<p class="body-medium">(.*?)</p>', entry, re.DOTALL)
        text = html.unescape(body.group(1)) if body else ""
        if has_real_note(text):
            kept.append(entry.strip())
    kept = kept[:limit]
    rebuilt = "\n" + "".join(f"      {entry}\n" for entry in kept) + "    "
    return page[:open_end] + rebuilt + page[close:]


def main() -> int:
    check_only = "--check" in sys.argv
    original = INDEX.read_text(encoding="utf-8")
    # Pruning runs every time, so a page that already carries build-log entries is cleaned up
    # without waiting for the next release.
    page = prune_history(original)
    release = fetch_json(API)
    version = release["tag_name"].lstrip("v")
    if current_version(page) == version:
        print(f"page already shows {version}")
        if not has_entry(page, version):
            note = summarize(release.get("body"))
            if note is not None:
                date = human_date(release.get("published_at") or release["created_at"])
                page = prune_history(insert_entry(page, history_entry(version, date, note)))
                print(f"added {version} to the history from its release notes")
        if not check_only and page != original:
            INDEX.write_text(page, encoding="utf-8")
            print("release history updated")
        return 0

    assets = {asset["name"]: asset for asset in release.get("assets", [])}
    apk = assets.get(APK_NAME)
    if apk is None:
        print(f"release {version} has no {APK_NAME}", file=sys.stderr)
        return 1
    date = human_date(release.get("published_at") or release["created_at"])
    size = size_mb(apk["size"])
    print(f"updating page to {version} ({date}, {size}, {apk['size']} bytes)")
    if check_only:
        return 0
    digest = apk_sha256(apk["browser_download_url"])

    page = re.sub(
        r"Version \d+\.\d+\.\d+(, Android 7\.0\+)",
        f"Version {version}\\1",
        page,
    )
    page = re.sub(r'<h2 class="sec-title">Version \d+\.\d+\.\d+</h2>',
                  f'<h2 class="sec-title">Version {version}</h2>', page, count=1)
    page = re.sub(
        r'<p class="cta-note">\d+ MB (&middot; Android 7\.0 \(API 24\)\+)',
        f'<p class="cta-note">{size} \\1',
        page,
        count=1,
    )
    page = re.sub(
        r'<p class="specs">Version \d+\.\d+\.\d+ &middot; released [^&]+&middot; \d+ MB &middot; Android 7\.0 \(API 24\) or newer',
        f'<p class="specs">Version {version} &middot; released {date} &middot; {size} &middot; Android 7.0 (API 24) or newer',
        page,
        count=1,
    )
    page = re.sub(r"(<p class=\"hash\">SHA-256 of app-release\.apk\s*<code>)[0-9a-f]{64}(</code>)",
                  f"\\g<1>{digest}\\g<2>", page, count=1)
    # A new build has not been scanned. The line is rewritten rather than dropped: the page must
    # never carry a count for a file it was not run on, and it must never lose the row either —
    # a missing row reads as "no scan exists", and that is how a release went out with no line at
    # all. It says "not scanned yet" against the new hash until a scan replaces it.
    pending_line = (
        '      <p class="scan"><svg class="ms ico" aria-hidden="true" focusable="false">'
        '<use href="#i-gpp_maybe"/></svg><span>VirusTotal: '
        f'<a href="https://www.virustotal.com/gui/file/{digest}">not scanned yet</a>'
        f' &mdash; version {version}</span></p>\n'
    )
    page, replaced = re.subn(
        r'[ \t]*<p class="scan">.*?</p>\n',
        pending_line,
        page,
        count=1,
        flags=re.DOTALL,
    )
    if replaced:
        print("the VirusTotal line now says the new build is not scanned yet")
    else:
        hash_block = f'<code>{digest}</code>\n      </p>\n'
        if hash_block in page:
            page = page.replace(hash_block, hash_block + pending_line, 1)
            print("added a VirusTotal line for the new build")
        else:
            print("no hash block to attach a VirusTotal line to", file=sys.stderr)
            return 1
    # The emulator build is attached to the same release and deserves the same two lines: its
    # hash and its own scan row. Left alone, the row would keep a count from an older build after
    # the next release, which is exactly the stale claim the main row is reset to avoid.
    emulator = assets.get(EMULATOR_APK_NAME)
    if emulator is not None:
        emulator_digest = apk_sha256(emulator["browser_download_url"])
        emulator_hash_block = (
            '      <p class="hash">SHA-256 of app-release-x86_64-emulator-only.apk\n'
            f'        <code>{emulator_digest}</code>\n      </p>\n'
        )
        page = re.sub(
            r"(<p class=\"hash\">SHA-256 of app-release-x86_64-emulator-only\.apk\s*<code>)[0-9a-f]{64}(</code>)",
            f"\\g<1>{emulator_digest}\\g<2>",
            page,
            count=1,
        )
        emulator_pending = (
            '      <p class="scan"><svg class="ms ico" aria-hidden="true" focusable="false">'
            '<use href="#i-gpp_maybe"/></svg><span>VirusTotal: '
            f'<a href="https://www.virustotal.com/gui/file/{emulator_digest}">not scanned yet</a>'
            f' &mdash; x86_64 emulator build, version {version}</span></p>\n'
        )
        emulator_row = re.compile(
            r'(<p class="hash">SHA-256 of app-release-x86_64-emulator-only\.apk.*?</p>\n)'
            r'([ \t]*<p class="scan">.*?</p>\n)',
            re.DOTALL,
        )
        page, emulator_rows = emulator_row.subn(lambda m: m.group(1) + emulator_pending, page, count=1)
        if emulator_rows:
            print("the emulator build's VirusTotal line now says it is not scanned yet")
        else:
            page = page.replace(pending_line, pending_line + emulator_hash_block + emulator_pending, 1)
            print("added a hash and a VirusTotal line for the emulator build")

    page = re.sub(r"<span>LOADERS \d+\.\d+\.\d+ &middot; GPL-3\.0-or-later</span>",
                  f"<span>LOADERS {version} &middot; GPL-3.0-or-later</span>", page, count=1)
    page = re.sub(r'<h2 class="sec-title">What \d+\.\d+\.\d+ does</h2>',
                  f'<h2 class="sec-title">What {version} does</h2>', page, count=1)

    note = summarize(release.get("body"))
    if note is None:
        print(f"{version} has no note of its own, so the history stays as it is")
    else:
        page = prune_history(insert_entry(page, history_entry(version, date, note)))

    INDEX.write_text(page, encoding="utf-8")
    print(f"page updated: {version}, {date}, {size}, sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
