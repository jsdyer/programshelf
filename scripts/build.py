#!/usr/bin/env python3
"""Build the directory and its source-backed result pages with no network access."""
from html import escape as h
import json
from pathlib import Path
import re
import shutil
import tempfile
from xml.etree import ElementTree as ET

from search_metadata import add_search_metadata

ROOT = Path(__file__).resolve().parents[1]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
BASE = "https://coolcode.ca/programshelf/"
CATALOGUE = "https://open.canada.ca/data/en/dataset/"
LICENCE = "https://open.canada.ca/en/open-government-licence-canada"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fill(template, values):
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    if re.search(r"\{\{[A-Z_]+\}\}", template):
        raise ValueError("Unresolved page placeholder")
    return template


def card(row):
    a = row["en"]
    url = a["url"] or row["fr"]["url"]
    link = ('<a referrerpolicy="no-referrer" href="' + h(url, quote=True) + '">Check with the organization' +
            (' (français)' if not a["url"] else '') + ' ↗</a>') if url else '<p class="meta">The workbook supplies no organization link for this listing.</p>'
    more = (f'<details><summary>Full program description</summary><p>{h(a["description"])}</p></details>'
            if a["description"] and a["short"] and a["description"] != a["short"] else '')
    return (f'<article class="record"><h3>{h(a["title"])}</h3><p class="provider">{h(a["org"])}</p>'
            f'<p class="summary">{h(a["short"] or a["description"])}</p>{more}{link}</article>')


def controls(groups, tag):
    seen = set()
    html = []
    for g in groups:
        key = g["slug"]
        if key in seen or not SLUG.fullmatch(key) or not g["terms"] or not all(t.strip() for t in g["terms"]):
            raise ValueError("Invalid or duplicate program filter")
        seen.add(key)
        attr = f'value="{key}" data-terms="{h(json.dumps(g["terms"]))}" data-note="{h(g["note"])}"'
        if tag == 'button':
            attr += ' type="button" aria-pressed="false"'
        html.append(f'<{tag} {attr}>{h(g["label"])}</{tag}>')
    return ''.join(html)


def topic_matches(rows, topic):
    return [r for r in rows if topic["term"].casefold() in r["en"]["title"].casefold()]


def static_page(title, description, body, relative, depth, tool):
    prefix = "../" * depth
    url = BASE + relative
    return f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · Program Shelf</title><meta name="description" content="{h(description, quote=True)}">
<meta property="og:title" content="{h(title, quote=True)}"><meta property="og:description" content="{h(description, quote=True)}"><meta property="og:url" content="{url}">
<link rel="canonical" href="{url}"><link rel="stylesheet" href="{prefix}style.css?v=3"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
<body data-tool-id="programshelf"><a class="skip" href="#main">Skip to results</a><header class="site wrap"><a href="{prefix}">Program Shelf</a><a href="https://coolcode.ca/">CoolCode.ca</a></header>
<main id="main" class="wrap article"><h1>{h(title)}</h1><p class="lead">{h(description)}</p>{body}</main>
<footer class="site wrap"><a href="{prefix}">Program Shelf directory</a><a href="{h(tool['source'])}">Source and instructions</a></footer></body></html>"""


def build(root=ROOT):
    tool = read(root / "tool.json")
    config = read(root / "config.json")
    dates = read(root / "web/data/status.json")
    editions = dates["editions"]
    latest = editions[0]
    if dates["latest"] != latest["id"] or tool["id"] != "programshelf":
        raise ValueError("Unexpected tool or edition ID")
    rows = {}
    for e in editions:
        if not re.fullmatch(r"programs-\d{4}-\d{2}\.json", e["file"]):
            raise ValueError("Invalid edition path")
        data = read(root / "web/data" / e["file"])
        if not data or len(data) != e["count"]:
            raise ValueError("Edition count mismatch")
        rows[e["id"]] = data
    ids = [g["slug"] for g in config["goals"] + config["support"]]
    if len(set(ids)) != len(ids):
        raise ValueError("Goal and support slugs must be distinct")
    topics = config["topics"]
    if len({t["slug"] for t in topics}) != len(topics) or not all(SLUG.fullmatch(t["slug"]) and t["term"].strip() for t in topics):
        raise ValueError("Invalid or duplicate topic slug")
    source = CATALOGUE + config["dataset_id"]
    current = rows[latest["id"]]
    links = ''.join(f'<a href="./results/{t["slug"]}/">{h(t["title"])}</a>' for t in topics)
    dataset = {"@type":"Dataset","@id":BASE+"#inventory","name":"Business Benefits Finder program and service editions",
               "description":"Bilingual program and service listings from dated ISED Business Benefits Finder workbooks.",
               "creator":{"@type":"GovernmentOrganization","name":"Innovation, Science and Economic Development Canada"},
               "isBasedOn":source,"license":LICENCE,"inLanguage":["en","fr"],
               "distribution":[{"@type":"DataDownload","contentUrl":e["workbook"],"encodingFormat":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","name":e["label"]} for e in editions]}
    with tempfile.TemporaryDirectory() as directory:
        stage = Path(directory) / "site"
        shutil.copytree(root / "web", stage)
        values = {
            "TITLE":h(tool["title"]), "DESCRIPTION":h(tool["description"]), "SOURCE_URL":h(tool["source"]), "TOOL_ID":h(tool["id"]),
            "VISIT_COUNTER":'<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script>',
            "COMMITMENTS":'<p data-coolcode-commitments><small>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></small></p>',
            "ISSUE_LINK":'<a href="https://coolcode.ca/report/?tool=programshelf" referrerpolicy="no-referrer">Report an issue</a>',
            "EDITION_OPTIONS":''.join(f'<option value="{e["id"]}" data-file="{e["file"]}">{h(e["label"])}</option>' for e in editions),
            "LATEST":h(latest["label"]), "GOALS":controls(config["goals"],"button"), "SUPPORT":controls(config["support"],"option"),
            "TOPIC_BUTTONS":''.join(f'<button type="button" data-topic="{t["slug"]}" data-term="{h(t["term"])}" aria-pressed="false">{h(t["title"])}</button>' for t in topics),
            "SUMMARY":f'{latest["count"]:,} listings in {h(latest["label"])}',
            "SAMPLE_ROWS":''.join(card(r) for r in current[:4]), "TOPIC_LINKS":links, "DATASET":h(source),
            "WORKBOOK":h(latest["workbook"]), "EDITION_NOTE":f'The {h(latest["label"])} workbook contains {latest["count"]:,} entries under {latest["organizations"]:,} distinct English organization names. ISED source checked {h(dates["checked_at"][:10])}.'
        }
        index = stage / "index.html"
        index.write_text(add_search_metadata(fill(index.read_text(),values),tool,category="BusinessApplication",datasets=[dataset]),encoding="utf-8")
        results = stage / "results"
        results.mkdir()
        summary = []
        urls = [BASE,BASE+"results/"]
        for t in topics:
            matches = topic_matches(current,t)
            if not matches:
                raise ValueError("Configured result has no matching listings: " + t["slug"])
            scope = f'English program titles containing “{h(t["term"])}”. Advice or funding described only in a summary can fall outside this search.'
            periods = ''.join(f'<li>{h(e["label"])} · {len(topic_matches(rows[e["id"]],t)):,} matching listings</li>' for e in editions)
            amount = f'{len(matches):,} matching listings among {latest["count"]:,} entries in {h(latest["label"])}.'
            body = (f'<p><strong>{amount}</strong> {scope}</p><h2>{h(t["question"])}</h2><p>{h(t["interpretation"])}</p>'
                    f'<details class="counts"><summary>Counts by inventory edition</summary><ul>{periods}</ul><p>Wording and coverage can change between editions. A listing can remain in an archive after applications close.</p></details>'
                    f'<a class="action" href="../../?topic={t["slug"]}">Narrow these results</a><h2>{h(latest["label"])} listings</h2>'
                    + ''.join(card(r) for r in matches) +
                    f'<section class="sources"><p>Source: <a href="{h(source)}">ISED Business Benefits Finder</a> · <a href="{h(latest["workbook"])}">Download {h(latest["label"])} workbook</a> · <a href="{LICENCE}">Open Government Licence – Canada</a>.</p><p><a href="../">More saved searches</a> · <a href="https://coolcode.ca/granttrail/">Search disclosed awards in Grant Trail</a></p></section>')
            route = f'results/{t["slug"]}/'
            target = stage / route
            target.mkdir()
            (target / "index.html").write_text(static_page(t["title"],t["description"],body,route,2,tool),encoding="utf-8")
            urls.append(BASE + route)
            summary.append(f'<article class="record"><h2><a href="./{t["slug"]}/">{h(t["title"])}</a></h2><p>{amount}</p>{h(t["description"])}</article>')
        (results / "index.html").write_text(static_page("Canadian business program searches","Choose a topic to see programs with those words in their name. Open a listing to check the details with the organization.",''.join(summary),"results/",1,tool),encoding="utf-8")
        sitemap = ET.Element("urlset",xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
        for url in urls:
            ET.SubElement(ET.SubElement(sitemap,"url"),"loc").text=url
        ET.ElementTree(sitemap).write(stage / "sitemap.xml",encoding="utf-8",xml_declaration=True)
        (stage / ".nojekyll").touch()
        output = root / "dist"
        if output.is_symlink():
            raise ValueError("dist must not be a symlink")
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)
    print(f'Built {len(editions)} editions, {latest["count"]:,} latest records and {len(topics)} saved searches.')


if __name__ == "__main__":
    build()
