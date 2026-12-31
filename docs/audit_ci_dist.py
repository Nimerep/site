from collections import Counter
from datetime import date
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

root = Path(__file__).parent / "seo-audit-20261231"
origin = "https://www.peremin.com"
host = urlsplit(origin).hostname
hosts = {host, "peremin.com"}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.data = []
        self.scripts = []
        self.script = None
        self.feed(path.read_text(encoding="utf-8-sig"))

    def handle_starttag(self, name, attrs):
        attrs = dict(attrs)
        self.tags.append((name, attrs))
        if name == "script" and attrs.get("type") == "application/ld+json":
            self.script = []

    def handle_data(self, data):
        self.data.append(data)
        if self.script is not None:
            self.script.append(data)

    def handle_endtag(self, name):
        if name == "script" and self.script is not None:
            self.scripts.append("".join(self.script))
            self.script = None

    def find(self, tag, attr, value):
        return [attrs for name, attrs in self.tags
                if name == tag and attrs.get(attr, "").lower() == value]

    @property
    def ids(self):
        return [attrs["id"] for _, attrs in self.tags if attrs.get("id")]


def parse_nodes(data):
    if isinstance(data, list):
        for item in data:
            yield from parse_nodes(item)
    if isinstance(data, dict):
        if data.get("@type"):
            yield data
        yield from parse_nodes(data.get("@graph"))


def audit(folder: Path, live: bool) -> dict:
    sitemap = ET.parse(folder / "sitemap.xml").getroot()
    urls = [node.text.strip() for node in sitemap.findall(".//{*}loc")]
    url_set = set(urls)
    posts = Counter()
    paths = {}
    issues = []
    checked = Counter()
    external = set()
    all_html = {file.relative_to(folder).as_posix(): Page(file) for file in sorted(folder.rglob("*.html"))}

    def issue(kind, page, detail):
        issues.append({"kind": kind, "page": page, "detail": detail})

    def output_path(path):
        key = unquote(path).strip("/")
        if key and (folder / key).is_file():
            return key
        return (key + "/" if key else "") + "index.html"

    if len(url_set) != len(urls):
        issue("sitemap-duplicate", "/sitemap.xml", "Repeated canonical URLs")
    for modified in sitemap.findall(".//{*}lastmod"):
        try:
            date.fromisoformat(modified.text[:10])
        except (ValueError, TypeError):
            issue("sitemap-date", "/sitemap.xml", str(modified.text))
    for url in urls:
        p = urlsplit(url)
        if p.hostname != host or p.scheme != "https" or p.query or p.fragment:
            issue("sitemap-url", "/sitemap.xml", url)
        key = output_path(p.path)
        if key not in all_html:
            issue("sitemap-missing-page", p.path, url)
        else:
            paths[key] = url
    robots = (folder / "robots.txt").read_text(encoding="utf-8-sig")
    if f"Sitemap: {origin}/sitemap.xml" not in robots:
        issue("robots-sitemap", "/robots.txt", "Missing sitemap declaration")

    for file, page in all_html.items():
        path = "/" + (file.removesuffix("index.html") if file.endswith("index.html") else file)
        current = origin + path
        canonical = [node.get("href") for node in page.find("link", "rel", "canonical")]
        redirect = page.find("meta", "http-equiv", "refresh")
        known_page = file in paths
        if known_page:
            expected = paths[file]
            checked["indexable"] += 1
            if canonical != [expected]:
                issue("canonical", path, f"Expected {expected}; found {canonical}")
            else:
                checked["correct canonical"] += 1
            if redirect or any("noindex" in x.get("content", "").lower() for x in page.find("meta", "name", "robots")):
                issue("sitemap-noindex-or-redirect", path, expected)
            for name in ("description",):
                if not any(node.get("content", "").strip() for node in page.find("meta", "name", name)):
                    issue("missing-metadata", path, name)
            h1 = sum(tag == "h1" for tag, _ in page.tags)
            if h1 != 1:
                issue("heading", path, f"Expected one H1, found {h1}")
            for element_id, count in Counter(page.ids).items():
                if count > 1:
                    issue("duplicate-id", path, element_id)
        elif redirect:
            checked["redirects"] += 1
            if len(canonical) != 1 or canonical[0] not in url_set:
                issue("redirect-canonical", path, str(canonical))
        elif path != "/404.html" and not live:
            issue("indexable-outside-sitemap", path, file)

        schema = []
        for data in page.scripts:
            checked["JSON-LD blocks"] += 1
            try:
                schema.extend(parse_nodes(json.loads(data)))
            except json.JSONDecodeError as error:
                issue("invalid-JSON-LD", path, str(error))
        table = {n["@type"]: n for n in schema if isinstance(n.get("@type"), str)}
        posts.update(table.keys())
        graph = table.get("BlogPosting")
        html_lang = next((attrs.get("lang") for tag, attrs in page.tags if tag == "html"), None)
        if graph and known_page:
            webpage = table.get("WebPage", {})
            breadcrumb = table.get("BreadcrumbList", {})
            if graph.get("url") != paths[file] or graph.get("mainEntityOfPage", {}).get("@id") != webpage.get("@id"):
                issue("schema-page-url", path, "BlogPosting/WebPage/canonical are inconsistent")
            if graph.get("inLanguage") != html_lang or webpage.get("inLanguage") != html_lang:
                issue("schema-language", path, f"HTML {html_lang}, article {graph.get('inLanguage')}, page {webpage.get('inLanguage')}")
            if breadcrumb.get("itemListElement", [{}])[-1].get("item") != paths[file]:
                issue("schema-breadcrumb", path, "Last breadcrumb URL differs from canonical")
            if graph.get("author", {}).get("url") != origin + "/about-me/":
                issue("schema-author", path, "Author profile absent")
            if not any(tag == "a" and attrs.get("rel") == "author" and urljoin(current, attrs.get("href", "")) == origin + "/about-me/" for tag, attrs in page.tags):
                issue("author-link", path, "Visible author link absent")
            if not any(tag == "aside" and attrs.get("class") == "related-posts" for tag, attrs in page.tags):
                issue("related-links", path, "Missing related article section")
        if path == "/about-me/" and "ProfilePage" in table:
            profile = table["ProfilePage"]
            if profile.get("url") != current or profile.get("mainEntity", {}).get("@id") != current + "#person":
                issue("profile-schema", path, "ProfilePage does not resolve to canonical author")
            for credential in profile.get("mainEntity", {}).get("hasCredential", []):
                ident = urlsplit(credential.get("@id", "")).fragment
                if ident not in page.ids or not credential.get("url"):
                    issue("profile-credential", path, str(credential.get("@id")))
                else:
                    checked["credential proofs"] += 1

        for tag, attrs in page.tags:
            if tag not in ("a", "img", "script", "iframe", "link", "source", "video"):
                continue
            reference = attrs.get("href") if tag in ("a", "link") else attrs.get("src")
            if not reference or reference.startswith(("mailto:", "tel:", "data:", "javascript:")):
                continue
            absolute = urljoin(current, reference)
            target = urlsplit(absolute)
            if target.hostname not in hosts:
                if tag == "a" and target.scheme.startswith("http"):
                    external.add(f"{target.scheme}://{target.netloc}{target.path}")
                continue
            checked["internal href/src references"] += 1
            destination = output_path(target.path)
            if live and destination not in all_html:
                if tag == "a" and target.path.endswith("/") and target.path not in ("/",) and not (folder / destination).exists():
                    checked["live non-sitemap links not requested"] += 1
                continue
            if not (folder / destination).is_file():
                issue("broken-local-link", path, f"{tag}: {reference}")
            elif target.fragment and destination in all_html and not target.fragment.startswith(":~:"):
                checked["HTML fragment references"] += 1
                if unquote(target.fragment) not in all_html[destination].ids:
                    issue("missing-anchor", path, f"{tag}: {reference}")
    return {
        "indexable_urls": urls, "html_pages": len(all_html), "schema_types": dict(posts),
        "statistics": dict(checked), "external_anchor_targets": len(external), "issues": issues,
    }


dist = Path(sys.argv[1])
result = audit(dist, live=False)
Path(sys.argv[2]).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
print("HTML pages:", result["html_pages"])
print("Checks:", json.dumps(result["statistics"], ensure_ascii=False))
print("Schema types:", json.dumps(result["schema_types"], ensure_ascii=False))
for finding in result["issues"]:
    print(f'{finding["kind"]}: {finding["page"]}: {finding["detail"]}')
if result["issues"]:
    raise SystemExit(f'SEO audit found {len(result["issues"])} issue(s)')
