from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copytree
import json, re
from postprocess_seo import frontmatter, process
root=Path(__file__).resolve().parents[1]
hidden=[src.parent.name for src in (root/'content').glob('*/index.md') if frontmatter(src).get('background')=='true']
with TemporaryDirectory() as folder:
    dist=Path(folder)
    for src in (root/'content').glob('*/index.md'):
        d=frontmatter(src)
        if d.get('type') not in {'blog-post','page'}: continue
        p=dist/src.parent.name/'index.html';p.parent.mkdir(parents=True,exist_ok=True)
        body_links=''.join(f'<p><a href="{url}">Editorial link</a></p>' for url in re.findall(r'\]\((/[^)]+)\)',src.read_text(encoding='utf-8')))
        site_schema = '<script type="application/ld+json" data-peremin-schema="site">{"@graph":[{"@type":"WebPage","inLanguage":"hr"}]}</script>'
        credentials = '<!-- peremin-credentials -->' if d.get('type') == 'page' else ''
        p.write_text('<html><head>'+site_schema+'</head><body><main><article class="article-shell"><header class="article-header"><h1>Title</h1></header><div class="article-body"><p>Keep body</p>'+body_links+'</div><aside class="related-posts"><h2>Povezani članci</h2><ul><li>Automatic</li></ul></aside></article>'+credentials+'</main></body></html>',encoding='utf-8')
    (dist/'index.html').write_text('<html><head></head><body></body></html>',encoding='utf-8')
    (dist/'alati/index.html').write_text(
        '<html><body><nav><a class="nav-cta nav-cta-primary" href="/alati/">Alati</a></nav>'
        '<main class="site-main"><section class="page-shell"><div class="page-prose"><h1>Alati</h1></div><section><h2>About</h2></section><div class="page-prose"></div></section></main></body></html>',
        encoding='utf-8',
    )
    profile_page = dist/'about-me/index.html'
    profile_page.write_text(profile_page.read_text(encoding='utf-8').replace(
        '<h1>Title</h1>', '<div class="profile-hero-copy"><h1>Goran Peremin</h1></div><!-- peremin-created-tools -->'
    ), encoding='utf-8')
    copytree(root/'content/lab', dist/'lab')
    # Widget integrations have their own tests; these fixtures exercise the shared SEO output.
    import postprocess_seo
    postprocess_seo.add_webshop_selector=lambda p:None
    postprocess_seo.add_eu_launch_planner=lambda p:None
    process(root/'content',dist)
    tools = (dist/'alati/index.html').read_text(encoding='utf-8')
    sitemap = (dist/'sitemap.xml').read_text(encoding='utf-8')
    assert tools.count('<h1 ') == 1 and '<h2>About</h2>' not in tools
    assert 'href="/alati/" aria-current="page"' in tools
    assert tools.count('class="post-card-body tools-card-link"') == 7
    assert '/alati/</loc>' in sitemap
    for tool in (dist/'lab').glob('*/index.html'):
        url = '/' + tool.parent.relative_to(dist).as_posix() + '/'
        assert f'href="{url}"' in tools and f'{url}</loc>' in sitemap
    visible=[]
    for src in (root/'content').glob('*/index.md'):
        d=frontmatter(src)
        if d.get('type')!='blog-post':continue
        html=(dist/src.parent.name/'index.html').read_text(encoding='utf-8')
        assert 'class="article-byline"' in html, src.parent.name+' missing signature'
        assert html.count('class="related-posts"')==1
        assert html.count('href="/about-me/" rel="author"')==2
        assert html.index('class="article-body"') < html.index('class="article-author"') < html.index('class="related-posts"')
        assert 'Automatic' not in html
        graph=json.loads(re.search(r'data-peremin-schema="blog-posting">\s*(.*?)</script>',html,re.S)[1])['@graph']
        webpage=json.loads(re.search(r'data-peremin-schema="site">\s*(.*?)</script>',html,re.S)[1])['@graph'][0]
        assert webpage['inLanguage']==graph[0]['inLanguage']==d.get('language','hr')
        assert webpage['mainEntity']=={'@id':graph[0]['@id']}
        assert webpage['breadcrumb']=={'@id':graph[1]['@id']}
        author=graph[0]['author']
        assert author['name']=='Goran Peremin' and author['@id'].endswith('/about-me/#person')
        assert '<p>Keep body</p>' in html
        if not d.get('image'): assert 'image' not in graph[0]
        for url in re.findall(r'\]\((/[^)]+)\)',src.read_text(encoding='utf-8')):
            assert f'href="{url}"' in html, src.parent.name+' lost an editorial link'
        assert len(re.findall(r'<li><a href=',html))>=3
        if d.get('background')!='true':visible.append(src.parent.name)
        outside_body=re.sub(r'<div class="article-body">.*?</div>','',html,flags=re.S)
        for slug in hidden:
            assert f'href="/{slug}/"' not in outside_body
    about=(dist/'about-me/index.html').read_text(encoding='utf-8')
    profile=json.loads(re.search(r'data-peremin-schema="profile">\s*(.*?)</script>',about,re.S)[1])
    assert '<h1 id="profil-naslov">Goran <span>Peremin</span></h1>' in about
    assert about.count('Alati koje sam napravio') == 1 and 'href="/alati/"' in about
    assert profile['@type']=='ProfilePage'
    assert profile['mainEntity']['@id']=='https://www.peremin.com/about-me/#person'
    assert profile['mainEntity']['mainEntityOfPage']=={'@id':profile['@id']}
    credentials=json.loads((root/'docs/credentials.json').read_text(encoding='utf-8'))
    assert len({credential['id'] for credential in credentials})==len(credentials)
    assert about.count('class="credential-card"')==len(credentials)
    assert about.count('/assets/credentials.js')==1
    proofs={credential['id']:credential['proof'] for credential in credentials if credential.get('proof')}
    actual_proofs={entry['@id'].split('#')[1]:entry['url'] for entry in profile['mainEntity']['hasCredential']}
    assert actual_proofs==proofs
    for key in actual_proofs: assert f'id="{key}"' in about
    for slug in visible: assert f'href="/{slug}/"' in about
    for slug in hidden: assert f'href="/{slug}/"' not in about
    first={p.relative_to(dist):p.read_bytes() for p in dist.rglob('*.html')}
    process(root/'content',dist)
    second={p.relative_to(dist):p.read_bytes() for p in dist.rglob('*.html')}
    for key in first:
        if first[key]!=second[key]:
            import difflib
            print(key, ''.join(difflib.unified_diff(first[key].decode().splitlines(True),second[key].decode().splitlines(True)))[:1200])
    assert first==second, 'Output not idempotent'
print('All article signatures, curated links, author schema, hidden exclusions, profile archive and idempotence passed')
