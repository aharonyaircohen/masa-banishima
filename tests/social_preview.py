"""Verify the share preview in initial HTML (no JS or external services)."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://aharonyaircohen.github.io/masa-banishima/'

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


def jpeg_dimensions(raw):
    assert raw[:2] == b'\xff\xd8', 'Not a JPEG'
    pos = 2
    while pos + 8 < len(raw) and raw[pos] == 255:
        marker = raw[pos + 1]
        size = int.from_bytes(raw[pos + 2:pos + 4], 'big')
        if marker in (192, 193, 194):
            return (int.from_bytes(raw[pos + 7:pos + 9], 'big'), int.from_bytes(raw[pos + 5:pos + 7], 'big'))
        if size < 2 or marker in (217, 218):
            break
        pos += size + 2
    raise AssertionError('Missing JPEG dimensions')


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
image = urlsplit(meta['og:image'])
assert image.scheme == 'https' and image.netloc == urlsplit(BASE).netloc and not image.fragment
local = image.path.removeprefix(urlsplit(BASE).path)
assert local.startswith('assets/') and (ROOT / local).resolve().is_relative_to(ROOT)
raw = (ROOT / local).read_bytes()
assert len(raw) <= 300_000, len(raw)
assert jpeg_dimensions(raw) == (int(meta['og:image:width']), int(meta['og:image:height'])) == (1200, 630)
print(f'PASS social card in initial HTML, canonical URL, Hebrew title and alt text, 1200x630 JPEG ({len(raw)} bytes)')
