"""Static publication checks - no third-party dependencies."""
from collections import Counter
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree
import re

ROOT = Path(__file__).resolve().parents[1]

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nodes = []

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))

html = (ROOT / 'index.html').read_text()
p = Page()
p.feed(html)
assert p.nodes[0] == ('html', {'lang': 'he', 'dir': 'rtl'})
ids = Counter(a['id'] for _, a in p.nodes if 'id' in a)
assert not [key for key, n in ids.items() if n > 1], ids
assert sum(tag == 'h1' for tag, _ in p.nodes) == 1
assert sum(tag == 'details' for tag, _ in p.nodes) >= 4
assert ('meta', {'name': 'robots', 'content': 'noindex'}) in p.nodes
assert not any(tag in {'form', 'iframe'} for tag, _ in p.nodes)
assert not any(a.get('name') for tag, a in p.nodes if tag == 'input')
assert 'ההרשמה טרם נפתחה' in html
canonical = 'https://aharonyaircohen.github.io/masa-banishima/'
research = 'https://aharonyaircohen.github.io/breath-and-silence-site/results/'
research_links = {research}
research_markup = re.search(r'<section\b[^>]*\bid="previous-results"[^>]*>(.*?)</section>', html, re.DOTALL)
assert research_markup, 'The published page should include a previous-results section'
assert 'מה דיווחו המשתתפים' in research_markup.group(1)
assert 'כשהתהליך נקרא ״דממה חיה״. היום הוא נקרא ״מסע בנשימה״.' in research_markup.group(1)
assert 'לא תוצאות של מסע בנשימה' not in research_markup.group(1)
section = Page()
section.feed(research_markup.group(1))
assert {a.get('href') for tag, a in section.nodes if tag == 'a'} == research_links, 'Use one secondary source link and show the graphs in place'
assert not any(tag in {'iframe', 'script', 'form', 'img'} for tag, _ in section.nodes)
assert {a.get('aria-labelledby') for tag, a in section.nodes if tag == 'article'} == {'previous-immediate', 'previous-challenge'}
assert 'סך הכול השוואות: 7' in research_markup.group(1)
assert 'סך הכול משתתפים: 5' in research_markup.group(1)
assert 'בהרגשה גופנית כללית נכללו 4 משתתפים שענו בשני השאלונים.' in research_markup.group(1)
values = [a['value'] for tag, a in section.nodes if tag == 'data']
assert values == ['6.7', '3.3', '6', '8.8', '6.8', '8.6', '6.4', '8.2', '7.4', '8.8', '7', '8.4', '7', '8.2', '7', '8.2', '7.2', '8.2', '7.8', '8'], values
widths = [int(a['width']) for tag, a in section.nodes if tag == 'rect']
assert widths == [int(Decimal(v) * 10) for v in values], widths
share_links = [a for tag, a in p.nodes if tag == 'a' and 'data-whatsapp' in a]
assert len(share_links) == 1, 'A direct WhatsApp link must be usable without JavaScript'
share_url = urlsplit(share_links[0]['href'])
assert (share_url.scheme, share_url.netloc, share_url.path) == ('https', 'wa.me', '/')
assert parse_qs(share_url.query) == {'text': [canonical]}
assert share_links[0].get('target') == '_blank' and 'noopener' in share_links[0].get('rel', '').split()
for action in ('data-native-share', 'data-copy'):
    assert any(tag == 'button' and action in a and 'hidden' in a for tag, a in p.nodes), action
for tag, a in p.nodes:
    for attr in ('href', 'src'):
        if attr not in a:
            continue
        url = a[attr]
        split = urlsplit(url)
        if attr == 'href' and ((tag == 'link' and a.get('rel') == 'canonical' and url == canonical) or a is share_links[0] or (tag == 'a' and url in research_links)):
            continue
        assert not split.netloc and not split.scheme and not url.startswith('/'), url
        if split.fragment:
            assert split.fragment in ids, url
        if split.path:
            target = ROOT / split.path
            assert target.is_file(), url
            assert target.resolve().is_relative_to(ROOT), url
    for attr in ('aria-controls', 'aria-labelledby'):
        if attr in a:
            assert all(key in ids for key in a[attr].split()), (tag, attr, a[attr])
    assert not any(k.startswith('on') for k in a), (tag, a)
style = (ROOT / 'assets/design.css').read_text()
for raw in re.findall(r'url\(([^)]+)\)', style):
    url = raw.strip("'\"")
    assert not urlsplit(url).scheme and not url.startswith('/'), url
    assert (ROOT / 'assets' / url).is_file(), url
for f in (ROOT / 'assets').glob('*.svg'):
    tree = ElementTree.parse(f)
    assert tree.getroot().tag.endswith('}svg')
    for el in tree.iter():
        assert el.tag.split('}')[-1] not in ('script', 'foreignObject'), f
        for k, v in el.attrib.items():
            assert not k.startswith('on')
            if k.split('}')[-1] == 'href':
                assert v.startswith('#'), (f, k, v)
assert 'ילד הפנימי' not in html
assert 'שבעה ערבים רצופים' in html and 'עד שעה בערב' in html
print(f'PASS RTL, one h1, FAQ, all internal links and assets, SVG, no form; {len(ids)} unique anchors')
