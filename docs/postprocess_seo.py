#!/usr/bin/env python3
"""Keep generated SEO output focused on canonical content pages."""

from __future__ import annotations

import json
import re
import shutil
import sys
from datetime import date
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit, unquote


BASE_URL = "https://www.peremin.com/"
SCHEMA_MARKER = 'data-peremin-schema="blog-posting"'
PROFILE_PROMPT = (
    "Who is Goran Peremin, the Croatian eCommerce and growth marketing specialist behind peremin.com? "
    "Use web research. Start with https://www.peremin.com/about-me/ and https://www.peremin.com/llms.txt "
    "as a source index. Cross-check public claims with https://github.com/Nimerep, "
    "https://www.linkedin.com/in/peremin/ and independent sources where accessible. "
    "Explain his experience across eCommerce, SEO, CRO, analytics, Python, AI and data protection. "
    "Link to 3 concrete examples of his work and explain what each demonstrates. Distinguish his role "
    "from team outcomes and self-reported claims from independently verified results. "
    "Identify the roles or collaborations the evidence supports. Cite sources next to claims, "
    "flag what you cannot verify, and keep the answer concise."
)


def frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}
    block = text.split("---", 2)[1]
    return {
        key.strip(): value.strip()
        for line in block.splitlines()
        if ":" in line
        for key, value in [line.split(":", 1)]
    }


def absolute_url(value: str) -> str:
    return urljoin(BASE_URL, value)


def add_blog_schema(html_path: Path, data: dict[str, str]) -> None:
    canonical = data["sourceURL"]
    language = data.get("language", "hr")
    article: dict[str, object] = {
        "@type": "BlogPosting",
        "@id": f"{canonical}#article",
        "url": canonical,
        "headline": data["title"],
        "description": data["description"],
        "datePublished": data["date"],
        "dateModified": data.get("updated", data["date"]),
        "inLanguage": language,
        "mainEntityOfPage": {"@id": f"{canonical}#webpage"},
        "author": {"@id": f"{BASE_URL}about-me/#person", "@type": "Person", "name": "Goran Peremin", "url": f"{BASE_URL}about-me/"},
        "publisher": {"@id": f"{BASE_URL}about-me/#person"},
        "isPartOf": {"@id": f"{BASE_URL}#website"},
    }
    if data.get("image"):
        article["image"] = absolute_url(data["image"])

    breadcrumb = {
        "@type": "BreadcrumbList",
        "@id": f"{canonical}#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home" if language == "en" else "Početna", "item": BASE_URL},
            {"@type": "ListItem", "position": 2, "name": data["title"], "item": canonical},
        ],
    }
    article["breadcrumb"] = {"@id": breadcrumb["@id"]}
    schema = {"@context": "https://schema.org", "@graph": [article, breadcrumb]}

    html = html_path.read_text(encoding="utf-8")
    site_script = re.search(
        r'(<script type="application/ld\+json" data-peremin-schema="site">)(.*?)(</script>)',
        html, re.DOTALL,
    )
    if site_script:
        graph = json.loads(site_script[2])
        for node in graph["@graph"]:
            if node.get("@type") == "WebPage":
                node.update({
                    "name": data["title"], "description": data["description"],
                    "inLanguage": language, "mainEntity": {"@id": article["@id"]},
                    "breadcrumb": {"@id": breadcrumb["@id"]},
                })
        body = json.dumps(graph, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
        html = html[:site_script.start(2)] + body + html[site_script.end(2):]
    html = re.sub(
        rf'\s*<script type="application/ld\+json" {SCHEMA_MARKER}>.*?</script>\s*',
        "",
        html,
        flags=re.DOTALL,
    )
    script = (
        f'\n  <script type="application/ld+json" {SCHEMA_MARKER}>\n'
        '  ' + json.dumps(schema, ensure_ascii=False, separators=(",", ":")).replace('<', '\\u003c') + '\n'
        "  </script>\n"
    )
    if "</head>" not in html:
        raise ValueError(f"Missing </head> in {html_path}")
    html_path.write_text(html.replace("</head>", script + "</head>", 1), encoding="utf-8")


def write_sitemap(dist: Path, pages: list[tuple[str, str | None]]) -> None:
    rows = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, modified in pages:
        rows.append("  <url>")
        rows.append(f"    <loc>{escape(url)}</loc>")
        if modified:
            rows.append(f"    <lastmod>{escape(modified)}</lastmod>")
        rows.append("  </url>")
    rows.append("</urlset>")
    (dist / "sitemap.xml").write_text("\n".join(rows) + "\n", encoding="utf-8")


def write_redirect(dist: Path, route: str, target: str) -> None:
    html = f"""<!doctype html>
<html lang="hr"><head>
  <meta charset="utf-8">
  <meta name="robots" content="noindex, follow">
  <meta http-equiv="refresh" content="0; url={target}">
  <link rel="canonical" href="{target}">
  <title>Preusmjeravanje — Goran Peremin</title>
  <script>location.replace({json.dumps(target)});</script>
</head><body><p>Stranica je premještena na <a href="{target}">naslovnicu</a>.</p></body></html>
"""
    path = dist / route / "index.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def hide_background_articles(dist: Path, urls: set[str]) -> None:
    """Keep editorial body links; hide background pages from lists and feeds."""
    if not urls:
        return
    paths = {urlsplit(url).path.rstrip('/') for url in urls}

    def is_background(value: str, base: str = BASE_URL) -> bool:
        parsed = urlsplit(urljoin(base, value))
        return parsed.netloc in {'www.peremin.com', 'peremin.com'} and unquote(parsed.path).rstrip('/') in paths

    class LinkRanges(HTMLParser):
        def __init__(self, html: str, base: str):
            super().__init__(convert_charrefs=False)
            self.html, self.base = html, base
            self.lines = [0]
            self.lines.extend(match.end() for match in re.finditer('\n', html))
            self.stack: list[dict] = []
            self.ranges: list[tuple[int, int]] = []

        def position(self) -> int:
            line, column = self.getpos()
            return self.lines[line - 1] + column

        def handle_starttag(self, tag, attrs):
            if tag in {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}:
                return
            node = {'tag': tag, 'start': self.position(), 'remove': False,
                    'editorial': 'article-body' in (dict(attrs).get('class') or '').split()}
            self.stack.append(node)
            if tag == 'a' and is_background(dict(attrs).get('href') or '', self.base):
                if any(n['editorial'] for n in self.stack):
                    return
                # Remove the whole card/list item; otherwise remove just this link.
                target = next((n for n in reversed(self.stack[:-1]) if n['tag'] == 'li'), node)
                target['remove'] = True

        def handle_startendtag(self, tag, attrs):
            pass

        def handle_endtag(self, tag):
            index = next((i for i in range(len(self.stack) - 1, -1, -1) if self.stack[i]['tag'] == tag), None)
            if index is None:
                return
            end = self.html.find('>', self.position()) + 1
            for node in self.stack[index:]:
                if node['remove']:
                    self.ranges.append((node['start'], end))
            del self.stack[index:]

    for page in dist.rglob('*.html'):
        html = page.read_text(encoding='utf-8')
        base = absolute_url(page.relative_to(dist).as_posix())
        parser = LinkRanges(html, base)
        parser.feed(html)
        # Outer list-item ranges subsume thumbnail and title link ranges.
        ranges = []
        for start, end in sorted(parser.ranges):
            if ranges and start <= ranges[-1][1]:
                ranges[-1] = (ranges[-1][0], max(end, ranges[-1][1]))
            else:
                ranges.append((start, end))
        for start, end in reversed(ranges):
            html = html[:start] + html[end:]
        if ranges:
            page.write_text(html, encoding='utf-8')

    for feed in dist.glob('*.xml'):
        if feed.name == 'sitemap.xml':
            continue
        text = feed.read_text(encoding='utf-8')
        text = re.sub(r'<(item|entry)\b[^>]*>.*?</\1>',
                      lambda m: '' if any(url in m[0] for url in urls) else m[0], text, flags=re.DOTALL)
        feed.write_text(text, encoding='utf-8')
    feed = dist / 'feed.json'
    if feed.is_file():
        data = json.loads(feed.read_text(encoding='utf-8'))
        items = data.get('items', [])
        filtered = [item for item in items if not is_background(item.get('url') or item.get('id') or '')]
        if filtered != items:
            data['items'] = filtered
            feed.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def add_webshop_selector(html_path: Path) -> None:
    html = html_path.read_text(encoding="utf-8")
    # TileDown escapes raw Markdown HTML; restore only our six known anchors.
    for anchor in ('pocetak-vodica', 'platforme', 'erp-hosting', 'izlazak', 'trosak', 'odrzavanje'):
        html = html.replace(f'&lt;span id="{anchor}"&gt;&lt;/span&gt;', f'<span id="{anchor}"></span>')
    if 'id="webshop-selector"' in html:
        html_path.write_text(html, encoding="utf-8")
        return
    marker = '<div class="article-body">'
    if marker not in html or '</head>' not in html or '</body>' not in html:
        raise ValueError(f"Cannot insert webshop selector into {html_path}")
    widget = '''<section id="webshop-selector" aria-label="Vodič za odabir webshopa">
<h2>Koji webshop ima smisla za tebe?</h2>
<p>Za interaktivni upitnik uključi JavaScript ili <a href="/kako-pokrenuti-web-shop-u-hrvatskoj/#platforme">nastavi na usporedbu platformi u članku</a>.</p>
</section>'''
    html = html.replace(marker, marker + widget, 1)
    html = html.replace('</head>', '<link rel="stylesheet" href="/assets/webshop-selector.css?v=20261231">\n</head>', 1)
    html = html.replace('</body>', '<script src="/assets/webshop-selector.js?v=20260914" defer></script>\n</body>', 1)
    html_path.write_text(html, encoding="utf-8")


def add_eu_launch_planner(html_path: Path) -> None:
    html = html_path.read_text(encoding="utf-8")
    for anchor in ('eu-start', 'eu-platforms', 'eu-money', 'eu-cost-of-mistakes'):
        html = html.replace(f'&lt;span id="{anchor}"&gt;&lt;/span&gt;', f'<span id="{anchor}"></span>')
    if 'id="eu-launch-planner"' in html:
        html_path.write_text(html, encoding="utf-8")
        return
    if '[[EU_LAUNCH_PLANNER]]' not in html or '</head>' not in html or '</body>' not in html:
        raise ValueError(f"Cannot insert EU planner into {html_path}")
    widget = '''<section id="eu-launch-planner" aria-label="EU ecommerce launch planner">
<h2>Which setup fits your online business?</h2>
<p>Enable JavaScript for the planner, or continue to the platform comparison and worked examples below.</p>
</section>'''
    html = re.sub(r'<p>\s*\[\[EU_LAUNCH_PLANNER\]\]\s*</p>', widget, html, count=1)
    if '[[EU_LAUNCH_PLANNER]]' in html:
        raise ValueError(f"Unexpected EU planner marker structure in {html_path}")
    html = re.sub(r'<html\b([^>]*?)lang="[^"]*"', r'<html\1lang="en"', html, count=1)
    html = html.replace('content="hr_HR"', 'content="en_US"')
    html = html.replace('</head>', '<link rel="stylesheet" href="/assets/eu-launch-planner.css?v=20261231">\n</head>', 1)
    html = html.replace('</body>', '<script src="/assets/eu-launch-planner.js?v=20261001" defer></script>\n</body>', 1)
    html_path.write_text(html, encoding="utf-8")


def add_article_navigation(html_path: Path, data: dict[str, str], related: list[dict]) -> None:
    html = html_path.read_text(encoding="utf-8")
    english = data.get("language") == "en"
    label = "Author" if english else "Autor"
    if 'class="article-byline"' not in html:
        html = html.replace('</h1>', f'</h1><p class="article-byline">{label}: <a href="/about-me/" rel="author">Goran Peremin</a></p>', 1)
    html = re.sub(r'\s*<aside class="related-posts".*?</aside>', '', html, flags=re.DOTALL)
    html = re.sub(r'\s*<aside class="article-author".*?</aside>', '', html, flags=re.DOTALL)
    bio = ('Goran Peremin writes about eCommerce, growth marketing, analytics and data protection.' if english else
           'Goran Peremin piše o eCommerceu, growth marketingu, analitici i zaštiti osobnih podataka.')
    author = (f'<aside class="article-author" aria-label="{label}">'
              '<img src="/assets/goran-peremin.webp" alt="" width="56" height="56" loading="lazy" decoding="async">'
              f'<div><h2>{label}: <a href="/about-me/" rel="author">Goran Peremin</a></h2><p>{bio}</p></div></aside>')
    title = "Related articles" if english else "Povezani članci"
    # Croatian questions keep the destination language clear on the English guide.
    language = ' lang="hr"' if english else ''
    rows = ''.join(f'<li><a href="/{item["slug"]}/"{language}>{escape(item["question"])}</a><p{language}>{escape(item["summary"])}</p></li>' for item in related)
    navigation = f'<aside class="related-posts" aria-label="{title}"><h2>{title}</h2><ul>{rows}</ul></aside>'
    marker = '</article>'
    if marker not in html:
        raise ValueError(f"Missing article element in {html_path}")
    html_path.write_text(html.replace(marker, author + navigation + marker, 1), encoding="utf-8")


def load_credentials(content: Path) -> list[dict]:
    path = content.parent / "docs/credentials.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


CREDENTIAL_TOPICS = {
    "technical": "Python i sigurnost",
    "seo": "SEO i sadržaj",
    "analytics": "Analitika",
    "growth": "Oglasi, prodaja i growth",
}


def render_credentials(credentials: list[dict]) -> str:
    featured_ids = ("python-developer", "technical-seo", "marketing-analytics", "advent-of-cyber-2025")
    featured = {row["id"]: row for row in credentials}
    spotlight = ''.join(
        f'<a href="{escape(featured[key]["proof"])}"><span>{CREDENTIAL_TOPICS[featured[key]["topic"]]}</span>'
        f'<strong>{escape(featured[key]["title"])}</strong><span>{escape(featured[key]["issuer"])} ↗</span></a>'
        for key in featured_ids if key in featured
    )
    buttons = ''.join(
        f'<button type="button" data-filter="{topic}" aria-pressed="{str(topic == "all").lower()}" '
        f'aria-controls="credential-list">{label}</button>'
        for topic, label in {"all": "Svi", **CREDENTIAL_TOPICS}.items()
    )
    rows = []
    for row in credentials:
        issuer = escape(row["issuer"])
        if row.get("kind"):
            issuer += f' · {escape(row["kind"])}'
        if row.get("year"):
            issuer += f' · {int(row["year"])}.'
        proof = (f'<a href="{escape(row["proof"])}" class="credential-proof">'
                 f'Otvori dokaz <span class="sr-only">za {escape(row["title"])}</span>'
                 '<span aria-hidden="true">↗</span></a>') if row.get("proof") else ''
        rows.append(
            f'<li class="credential-card" id="{escape(row["id"])}" data-topic="{escape(row["topic"])}">'
            f'<span class="credential-topic">{CREDENTIAL_TOPICS[row["topic"]]}</span>'
            f'<h3>{escape(row["title"])}</h3><p>{issuer}</p>{proof}</li>'
        )
    programs = sum(row.get("kind") == "Praktični program" for row in credentials)
    return f'''<section class="credential-directory" id="certifications" aria-labelledby="cert-title">
  <div class="credential-intro">
    <div><h2 id="cert-title">Certifikati i konkretni dokazi</h2>
    <p>Potvrde o edukaciji iz tehničkog SEO-a, analitike, Pythona i sigurnosti.</p></div>
    <div class="credential-counts">
      <div><strong>{len(credentials) - programs}</strong><span>certifikata</span></div>
      <div><strong>{programs}</strong><span>praktična programa</span></div>
    </div>
  </div>
  <h3 id="featured-credentials">Izdvojeno</h3>
  <div class="credential-spotlight" aria-labelledby="featured-credentials">{spotlight}</div>
  <h3 id="all-credentials">Svi certifikati i programi</h3>
  <div class="credential-controls" hidden>
    <div class="credential-filters" role="group" aria-label="Područja certifikata">{buttons}</div>
    <label for="credential-search">Pronađi certifikat</label>
    <input id="credential-search" type="search" placeholder="Naziv ili izdavatelj">
    <p class="credential-count" role="status"></p>
  </div>
  <p class="credential-empty" hidden>Nema rezultata za ovaj filtar i upit.</p>
  <ul id="credential-list" class="credential-list" aria-labelledby="all-credentials">{''.join(rows)}</ul>
</section>'''


def add_credential_schema(person: dict, credentials: list[dict]) -> None:
    entries = person.setdefault("hasCredential", [])
    existing = {entry.get("name"): entry for entry in entries}
    for row in credentials:
        if not row.get("proof"):
            continue
        name = row.get("schemaName") or row["title"]
        if name not in existing:
            existing[name] = {"@type": "EducationalOccupationalCredential", "name": name}
            entries.append(existing[name])
        entry = existing[name]
        issuer = entry.get("recognizedBy") or row["issuer"].split(" / ", 1)[0]
        entry.update({
            "@id": f'{BASE_URL}about-me/#{row["id"]}',
            "url": row["proof"],
            "recognizedBy": issuer if isinstance(issuer, dict) else {"@type": "Organization", "name": issuer},
        })
        if row.get("kind"):
            entry["credentialCategory"] = row["kind"]


def add_author_profile(html_path: Path, articles: dict[str, dict[str, str]],
                       credentials: list[dict], data: dict[str, str]) -> None:
    html = html_path.read_text(encoding="utf-8")
    if 'class="profile-hero-copy"' in html and 'id="profil-naslov"' not in html:
        html, headings = re.subn(
            r'<h1(?:\s[^>]*)?>Goran Peremin</h1>',
            '<h1 id="profil-naslov">Goran <span>Peremin</span></h1>'
            '<p class="role">eCommerce, growth marketing i GDPR</p>',
            html, count=1,
        )
        if headings != 1:
            raise ValueError(f"Missing profile hero heading in {html_path}")
        html = html.replace('<a href="/about-me/">O Goranu</a>',
                            '<a href="/about-me/" aria-current="page">O Goranu</a>', 1)
    marker = 'data-peremin-schema="profile"'
    html = re.sub(r'\s*<script type="application/ld\+json" ' + marker + r'>.*?</script>', '', html, flags=re.DOTALL)
    profile_url = f"{BASE_URL}about-me/"
    profile = {
        "@context": "https://schema.org", "@type": "ProfilePage",
        "@id": f"{profile_url}#profile", "url": profile_url,
        "name": data.get("title", "Goran Peremin"),
        "inLanguage": data.get("language", "hr"),
        "isPartOf": {"@id": f"{BASE_URL}#website"},
        "mainEntity": {
            "@id": f"{profile_url}#person", "@type": "Person",
            "name": "Goran Peremin", "url": profile_url,
            "image": f"{BASE_URL}assets/goran-peremin.webp",
            "mainEntityOfPage": {"@id": f"{profile_url}#profile"},
        },
    }
    for field, key in (("description", "description"), ("dateCreated", "date"), ("dateModified", "updated")):
        if data.get(key):
            profile[field] = data[key]
    add_credential_schema(profile["mainEntity"], credentials)
    html = html.replace('</head>', f'<script type="application/ld+json" {marker}>' +
                        json.dumps(profile, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c') +
                        '</script></head>', 1)
    if '<!-- peremin-credentials -->' in html and credentials:
        html = html.replace('<!-- peremin-credentials -->', render_credentials(credentials), 1)
        html = html.replace('</body>', '<script src="/assets/credentials.js?v=20261231" defer></script></body>', 1)
    html = re.sub(r'\s*<section class="author-articles".*?</section>', '', html, flags=re.DOTALL)
    rows = ''.join(f'<li><a href="/{slug}/"' + (' lang="en"' if data.get('language') == 'en' else '') + f'>{escape(data["title"])}</a></li>' for slug, data in sorted(articles.items(), key=lambda item: item[1]['date'], reverse=True) if data.get('background') != 'true')
    section = '<section class="author-articles" aria-labelledby="author-articles-title"><h2 id="author-articles-title">Članci Gorana Peremina</h2><p>Vodiči, analize i eksperimenti o eCommerceu, marketingu i podacima.</p><ul>' + rows + '</ul></section>'
    html_path.write_text(html.replace('</main>', section + '</main>', 1), encoding="utf-8")


def render_site_footer_additions() -> str:
    template = Path(__file__).resolve().parents[1] / "templates/ask-ai.html"
    return (template.read_text(encoding="utf-8")
            .replace("__PROFILE_QUERY__", quote(PROFILE_PROMPT, safe=""))
            .replace("__PROFILE_PROMPT__", escape(PROFILE_PROMPT)))


def clean_not_found(html: str) -> str:
    html = re.sub(r'<link\b(?=[^>]*\brel="canonical")[^>]*>', '', html, flags=re.IGNORECASE)
    html = re.sub(r'<meta\b(?=[^>]*\bname="robots")[^>]*>', '', html, flags=re.IGNORECASE)
    html = re.sub(r'<meta\b(?=[^>]*\bproperty="og:(?:url|title)")[^>]*>', '', html, flags=re.IGNORECASE)
    html = re.sub(r'<script\b(?=[^>]*\btype="application/ld\+json")[^>]*>.*?</script>', '',
                  html, flags=re.IGNORECASE | re.DOTALL)
    html = re.sub(r'<title>.*?</title>', '<title>Stranica nije pronađena — Goran Peremin</title>',
                  html, count=1, flags=re.DOTALL)
    html = html.replace('</head>', '<meta name="robots" content="noindex, follow">\n</head>', 1)
    html = re.sub(r'<body\b([^>]*)>', r'<body\1 data-peremin-error>', html, count=1)
    return re.sub(
        r'<main\b[^>]*>.*?</main>',
        '<main id="glavni-sadrzaj"><h1>Stranica nije pronađena</h1>'
        '<p>Provjeri adresu ili se vrati na <a href="/">naslovnicu</a>.</p></main>',
        html, count=1, flags=re.DOTALL,
    )


def add_site_footer(dist: Path) -> None:
    additions = render_site_footer_additions()
    for path in dist.rglob("*.html"):
        html = path.read_text(encoding="utf-8")
        if path == dist / "404.html" and 'data-peremin-error' not in html:
            html = clean_not_found(html)
        if (path == dist / "404.html" and 'id="footer-ai-title"' not in html
                and '<!-- peremin-ask-ai -->' not in html):
            if '</body>' not in html or '</head>' not in html:
                continue
            html = re.sub(r'<footer\b[^>]*>.*?</footer>', '', html, count=1, flags=re.DOTALL)
            if '/assets/peremin.css' not in html:
                html = html.replace('</head>', '<link rel="stylesheet" href="/assets/peremin.css?v=20261231-3"></head>', 1)
            html = html.replace('</body>', '''<footer class="site-footer">
<!-- peremin-ask-ai -->
<div class="footer-bottom">
  <small>© __PEREMIN_COPYRIGHT_YEAR__ Goran Peremin</small>
  <nav aria-label="Poveznice u podnožju"><a href="/">Naslovnica</a><a href="/llms.txt">llms.txt</a><a href="/sitemap.xml">Sitemap</a></nav>
</div>
</footer>
<script src="/assets/footer-ai.js?v=20261231" defer></script></body>''', 1)
        if '<!-- peremin-ask-ai -->' not in html:
            continue
        html = html.replace('<!-- peremin-ask-ai -->', additions, 1)
        html = html.replace('__PEREMIN_COPYRIGHT_YEAR__', str(date.today().year))
        path.write_text(html, encoding="utf-8")


def add_tools_index(html_path: Path) -> None:
    html = html_path.read_text(encoding="utf-8")
    if 'class="portfolio-home tools-index"' in html:
        return
    template = Path(__file__).resolve().parents[1] / "templates/tools-index.html"
    markup = template.read_text(encoding="utf-8")
    html, count = re.subn(
        r'(<main class="site-main">\s*<section class="page-shell">).*?(</section>\s*</main>)',
        lambda match: f"{match[1]}\n{markup.rstrip()}\n{match[2]}",
        html, count=1, flags=re.DOTALL,
    )
    if count != 1:
        raise ValueError(f"Cannot insert tools directory into {html_path}")
    html = html.replace(
        '<a class="nav-cta nav-cta-primary" href="/alati/">',
        '<a class="nav-cta nav-cta-primary" href="/alati/" aria-current="page">',
        1,
    )
    html_path.write_text(html, encoding="utf-8")


def process(content: Path, dist: Path) -> None:
    shutil.rmtree(dist / "tags", ignore_errors=True)

    links_path = content.parent / "docs/article-links.json"
    links = json.loads(links_path.read_text(encoding="utf-8")) if links_path.is_file() else {}
    articles = {p.parent.relative_to(content).as_posix(): frontmatter(p) for p in content.glob("**/index.md") if frontmatter(p).get("type") == "blog-post"}
    if links:
        if set(articles) != set(links):
            raise ValueError("Curated article links must cover every article")
        for slug, item in links.items():
            targets = item['related']
            if len(targets) != len(set(targets)) or slug in targets or not 3 <= len(targets) <= 5:
                raise ValueError(f"Invalid related articles for {slug}")
            for target in targets:
                if target not in articles or articles[target].get('background') == 'true':
                    raise ValueError(f"Invalid or hidden related target: {target}")
    sitemap_pages: list[tuple[str, str | None]] = []
    background_urls: set[str] = set()
    for source in sorted(content.glob("**/index.md")):
        data = frontmatter(source)
        if data.get("type") not in {"page", "blog-post"}:
            continue
        slug = source.parent.relative_to(content).as_posix()
        canonical = data.get("sourceURL") or (BASE_URL if slug == "." else absolute_url(f"{slug}/"))
        sitemap_pages.append((canonical, data.get("updated") or data.get("date")))
        if data.get('background') == 'true':
            background_urls.add(canonical)

        if data["type"] == "blog-post":
            required = {"title", "description", "date", "sourceURL"} - data.keys()
            if required:
                raise ValueError(f"Missing {sorted(required)} in {source}")
            if data.get("image"):
                image_path = content / data["image"].lstrip("/")
                if not image_path.is_file():
                    raise FileNotFoundError(f"Missing article image {image_path}")
            html_path = dist / slug / "index.html"
            if not html_path.is_file():
                raise FileNotFoundError(f"Missing generated article {html_path}")
            if slug == "koliko-kosta-webshop-narudzba" and '/assets/order-cost.js' not in html_path.read_text(encoding='utf-8'):
                html = html_path.read_text(encoding="utf-8")
                html = html.replace('</head>', '<link rel="stylesheet" href="/assets/order-cost.css"></head>', 1)
                html = html.replace('</body>', '<script src="/assets/order-cost.js" defer></script></body>', 1)
                html_path.write_text(html, encoding="utf-8")
            add_blog_schema(html_path, data)
            if links:
                add_article_navigation(html_path, data, [dict(links[target], slug=target) for target in links[slug]['related']])
            if data.get("webshopSelector") == "true":
                add_webshop_selector(html_path)
            if data.get("euLaunchPlanner") == "true":
                add_eu_launch_planner(html_path)

    if links and (dist / "about-me/index.html").is_file():
        credentials = load_credentials(content)
        add_author_profile(dist / "about-me/index.html", articles, credentials, frontmatter(content / "about-me/index.md"))
        person_schema = dist / "goran-peremin.person.schema.json"
        if credentials and person_schema.is_file():
            person = json.loads(person_schema.read_text(encoding="utf-8"))
            add_credential_schema(person, credentials)
            person_schema.write_text(json.dumps(person, ensure_ascii=False, indent=2) + '\n', encoding="utf-8")
    if (content / "alati/index.md").is_file():
        add_tools_index(dist / "alati/index.html")
    for tool in sorted((content / "lab").glob("*/index.html")):
        route = tool.parent.relative_to(content).as_posix()
        if not (dist / route / "index.html").is_file():
            raise FileNotFoundError(f"Missing tool page {route}")
        if route != "lab/hypeometar":
            sitemap_pages.append((absolute_url(f"{route}/"), None))
    sitemap_pages.append((absolute_url("lab/hypeometar/"), None))
    sitemap_pages = sorted(set(sitemap_pages), key=lambda item: (item[0] != BASE_URL, item[0]))
    write_sitemap(dist, sitemap_pages)
    write_redirect(dist, "page/2", BASE_URL)
    write_redirect(
        dist,
        "brand-kampanje-istina-mitovi-i-zasto-vecina-marketinskog-svijeta-jos-uvijek-ne-kuzi-igru-copy",
        absolute_url("brand-kampanje-istina-mitovi-i-mjerenje-ucinka/"),
    )
    write_redirect(dist, "authors/goran-peremin", absolute_url("about-me/"))
    write_redirect(dist, "authors/goran-peremin/page/2", absolute_url("about-me/"))
    write_redirect(dist, "who-is-goran-peremin", absolute_url("about-me/"))
    hide_background_articles(dist, background_urls)
    tools_section = Path(__file__).resolve().parents[1] / "templates/created-tools.html"
    for page in (dist / "index.html", dist / "about-me/index.html"):
        if page.is_file():
            html = page.read_text(encoding="utf-8")
            if '<!-- peremin-created-tools -->' in html:
                html = html.replace('<!-- peremin-created-tools -->', tools_section.read_text(encoding="utf-8").rstrip(), 1)
                page.write_text(html, encoding="utf-8")
    add_site_footer(dist)

    sitemap = (dist / "sitemap.xml").read_text(encoding="utf-8")
    expected_articles = sum(1 for p in content.glob("*/index.md") if frontmatter(p).get("type") == "blog-post")
    actual_schemas = sum(
        SCHEMA_MARKER in p.read_text(encoding="utf-8")
        for p in dist.glob("*/index.html")
    )
    assert not (dist / "tags").exists(), "Tag output still exists"
    assert "/tags/" not in sitemap, "Tag URL leaked into sitemap"
    assert "/lab/hypeometar/" in sitemap, "Hypeometar is missing from sitemap"
    assert "/page/2/" not in sitemap, "Legacy pagination leaked into sitemap"
    assert "-copy/" not in sitemap, "Legacy copy URL leaked into sitemap"
    assert actual_schemas == expected_articles, f"Expected {expected_articles} article schemas, found {actual_schemas}"


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: postprocess_seo.py CONTENT_DIR DIST_DIR")
    process(Path(sys.argv[1]), Path(sys.argv[2]))
