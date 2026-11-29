"""Verify the share preview of the redirect page points at the portal landing page (no JS or external services)."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://tdspace.onrender.com/courses/masa-banishima'

class Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.meta = []
        self.canonical = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'head':
            self.inside = True
        elif self.inside and tag == 'meta':
            self.meta.append((attrs.get('property', attrs.get('name')), attrs.get('content')))
        elif self.inside and tag == 'link' and attrs.get('rel') == 'canonical':
            self.canonical.append(attrs.get('href'))

    def handle_endtag(self, tag):
        if tag == 'head':
            self.inside = False


head = Head()
head.feed((ROOT / 'index.html').read_text())
meta = dict(head.meta)
required = {
    'og:title', 'og:type', 'og:description', 'og:locale', 'og:site_name', 'og:url',
    'og:image', 'og:image:type', 'og:image:width', 'og:image:height', 'og:image:alt',
    'twitter:card', 'twitter:title', 'twitter:description', 'twitter:image', 'twitter:image:alt',
}
counts = Counter(k for k, v in head.meta if v)
assert all(counts[k] == 1 for k in required), f'Missing or duplicate social fields: {sorted(k for k in required if counts[k] != 1)}'
assert head.canonical == [BASE] and meta['og:url'] == BASE
assert meta['og:title'] == meta['twitter:title'] == 'מסע בנשימה'
assert meta['og:description'] == meta['twitter:description'] and 'שבעה ערבים' in meta['og:description']
assert meta['twitter:card'] == 'summary_large_image'
assert meta['og:image'] == meta['twitter:image'] and meta['og:image:alt'] == meta['twitter:image:alt']
assert meta['og:image:type'] == 'image/jpeg'
assert meta['og:image'] == BASE + '/social-card.jpg', 'Use the portal social card'
assert (int(meta['og:image:width']), int(meta['og:image:height'])) == (1200, 630)
print('PASS share preview in initial HTML points at the portal: canonical URL, Hebrew title and alt text, 1200x630 card')
