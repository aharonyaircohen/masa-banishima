"""Verify the retired GitHub Pages entry point redirects to the portal landing page."""
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORTAL = 'https://tdspace.onrender.com/courses/masa-banishima'


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta, self.links, self.anchors, self.scripts = [], [], [], []
        self.anchor = None
        self.script = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta':
            self.meta.append(attrs)
        elif tag == 'link':
            self.links.append(attrs)
        elif tag == 'a':
            self.anchor = [attrs.get('href'), '']
        elif tag == 'script':
            self.script = ''

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor[1] += data
        if self.script is not None:
            self.script += data

    def handle_endtag(self, tag):
        if tag == 'a' and self.anchor is not None:
            self.anchors.append(tuple(self.anchor))
            self.anchor = None
        elif tag == 'script' and self.script is not None:
            self.scripts.append(self.script)
            self.script = None


html = (ROOT / 'index.html').read_text()
page = Page()
page.feed(html)
assert '<html lang="he" dir="rtl">' in html
refresh = [m['content'] for m in page.meta if m.get('http-equiv', '').lower() == 'refresh']
assert refresh == [f'0; url={PORTAL}'], refresh
assert any(m.get('name') == 'robots' and 'noindex' in m.get('content', '') for m in page.meta), 'noindex'
assert [l['href'] for l in page.links if l.get('rel') == 'canonical'] == [PORTAL]
assert page.anchors == [(PORTAL, 'העמוד עבר לכתובת חדשה')], page.anchors
assert len(page.scripts) == 1 and f"location.replace('{PORTAL}'" in page.scripts[0]
assert 'github.io/masa-banishima' not in html, 'No links back to the retired page'
assert 'src=' not in html, 'The redirect page loads nothing else'
print('PASS redirect: meta refresh 0, location.replace, canonical, noindex and a visible Hebrew link to the portal')
