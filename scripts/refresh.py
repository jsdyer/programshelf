"""Import dated ISED Business Benefits Finder workbooks from the official catalogue."""
import calendar
import hashlib
import json
import re
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = "https://open.canada.ca/data/api/3/action/package_show?id="
LIMIT = 25_000_000
FIELDS = ("title", "short", "description", "org", "url")
COLUMNS = ("Title", "Short Description", "Long Description", "Organization", "Organization URL")


def download(url):
    if urlsplit(url).hostname not in ("open.canada.ca", "ouvert.canada.ca", "ised-isde.canada.ca"):
        raise ValueError("Unexpected workbook host")
    request = Request(url, headers={"User-Agent": "CoolCode-ProgramShelf/1.0 (+https://coolcode.ca/programshelf/)"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=55) as response:
                raw = response.read(LIMIT + 1)
            break
        except (TimeoutError, URLError) as exc:
            if attempt == 2 or (isinstance(exc, HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504)):
                raise
            time.sleep(2 ** attempt)
    if len(raw) > LIMIT:
        raise ValueError("Source exceeds size limit")
    return raw


def discover(package, start):
    if package.get("license_id") != "ca-ogl-lgo":
        raise ValueError("Review the source licence before publishing")
    editions = {}
    for row in package["resources"]:
        if urlsplit(row["url"]).path.lower().endswith(".xlsx"):
            name = re.search(r"\b(\d{4})[ -]+([A-Za-z]+)\b", row["name"])
            if not name or name[2].title() not in calendar.month_name:
                raise ValueError("Review the date of the workbook: " + row["name"])
            edition = f"{name[1]}-{list(calendar.month_name).index(name[2].title()):02}"
            if edition >= start:
                if edition in editions and row["url"] != editions[edition]:
                    raise ValueError("Two different workbooks share one edition")
                editions[edition] = row["url"]
    if not editions:
        raise ValueError("No eligible workbooks discovered")
    return editions


def clean_url(value):
    # One November 2023 organization cell contains only a bare slash.
    if value in ("", "/"):
        return ""
    parts = urlsplit(value)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or any(x.isspace() for x in value) or "\\" in value:
        raise ValueError("Unsafe or malformed organization URL in the source")
    return value


def parse_sheet(rows):
    iterator = iter(rows)
    header = [re.sub(r"\s+", " ", str(v or "")).strip().lower() for v in next(iterator)]
    columns = []
    for language in ("English", "French"):
        labels = [f"{field} - {language}".lower() for field in COLUMNS]
        for label in labels:
            if header.count(label) != 1:
                raise ValueError("Missing or ambiguous program column: " + label)
        columns.append([header.index(label) for label in labels])
    rows = []
    for row in iterator:
        if not any(row):
            continue
        if row[columns[0][0]] == "Titre - Anglais":
            continue
        entry = {}
        for lang, positions in zip(("en", "fr"), columns):
            record = {key: str(row[pos] or "").strip() for key, pos in zip(FIELDS, positions)}
            if not record["title"] or not record["org"]:
                raise ValueError("Missing program title or organization")
            record["url"] = clean_url(record["url"])
            entry[lang] = record
        rows.append(entry)
    if not rows:
        raise ValueError("The workbook contained no usable programs")
    return rows


def read_workbook(raw):
    from openpyxl import load_workbook
    book = load_workbook(BytesIO(raw), read_only=True, data_only=True)
    try:
        if len(book.worksheets) != 1:
            raise ValueError("Review the workbook's new sheet layout")
        return parse_sheet(book.active.values)
    finally:
        book.close()


def label(edition):
    return datetime.strptime(edition, "%Y-%m").strftime("%B %Y")


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def refresh():
    config = json.loads((ROOT / "config.json").read_text())
    response = json.loads(download(CATALOGUE + config["dataset_id"]))
    if not response.get("success"):
        raise ValueError("The catalogue could not return the dataset")
    sources = discover(response["result"], config["start_edition"])
    destination = ROOT / "web/data"
    destination.mkdir(exist_ok=True)
    old_path = destination / "status.json"
    old = json.loads(old_path.read_text()) if old_path.exists() else {"editions": []}
    editions = {e["id"]: e for e in old["editions"]}
    if old.get("latest") and max(sources) < old["latest"]:
        raise ValueError("The catalogue unexpectedly lost its most recent edition")
    with tempfile.TemporaryDirectory(dir=destination.parent) as directory:
        stage = Path(directory)
        for edition, url in sorted(sources.items()):
            raw = download(url)
            rows = read_workbook(raw)
            previous = editions.get(edition)
            if previous and len(rows) < 0.8 * previous["count"]:
                raise ValueError("Unexpected row loss in an existing edition; review before publishing")
            filename = f"programs-{edition}.json"
            write(stage / filename, rows)
            editions[edition] = {"id": edition, "label": label(edition), "file": filename, "count": len(rows),
                "organizations": len({r["en"]["org"] for r in rows}), "workbook": url, "sha256": hashlib.sha256(raw).hexdigest()}
        ordered = sorted(editions.values(), key=lambda e: e["id"], reverse=True)
        latest = ordered[0]
        write(stage / "status.json", {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "latest": latest["id"], "program_count": latest["count"], "editions": ordered})
        for file in sorted(stage.glob("programs-*.json")):
            file.replace(destination / file.name)
        (stage / "status.json").replace(old_path)
    manifest = ROOT / "tool.json"
    tool = json.loads(manifest.read_text())
    tool["dataset"]["file"] = "data/" + latest["file"]
    manifest.write_text(json.dumps(tool, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Checked {len(sources)} ISED editions. {latest['label']} has {latest['count']} listings.")


if __name__ == "__main__":
    try:
        refresh()
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(f"ISED refresh failed: {exc}")
