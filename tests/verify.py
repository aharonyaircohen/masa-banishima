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
        self.root = ElementTree.Element('document')
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.nodes.append((tag, attrs))
        node = ElementTree.SubElement(self.stack[-1], tag, {k: v or '' for k, v in attrs.items()})
        if tag not in {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}:
            self.stack.append(node)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        parent = self.stack[-1]
        if len(parent):
            parent[-1].tail = (parent[-1].tail or '') + data
        else:
            parent.text = (parent.text or '') + data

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
whatsapp_group = 'https://chat.whatsapp.com/F1vtwpZK33Z3ZZc3bA03Ie'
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
hero = p.root.find('.//section[@class="hero"]')
assert hero is not None, 'The first screen must retain its hero section'
hero_copy = hero.find('.//div[@class="hero-copy"]')
assert hero_copy is not None
opening = hero_copy.find('./div[@class="hero-questions"]')
assert opening is not None, 'Display the two opening questions in the first screen'
assert [''.join(q.itertext()) for q in opening.findall('p')] == [
    'מה אם העומס הרגשי קשור קשר ישיר לנשימה?',
    'מה אם אימון נשימה יכול ללמד את המוח שקט מחדש?',
]
brand = hero_copy.find('./p[@class="hero-name"]')
assert brand is not None and ''.join(brand.itertext()) == 'מסע בנשימה', 'Keep the brand visible, separate from h1'
heading = hero_copy.find('h1')
assert heading is not None and ''.join(heading.itertext()) == 'ללמוד לעבוד עם הנשימה כדי לשחרר עומס רגשי ולהשקיט את המחשבות', 'Use the exact approved outcome heading'
assert heading.get('id') == hero.get('aria-labelledby')
subtitle = hero_copy.find('./p[@class="hero-sub"]')
assert subtitle is not None and ''.join(subtitle.itertext()) == 'מתרגלים עבודת נשימה בהנחיית יאיר, בשבעה ערבים רצופים במפגשים חיים אונליין.', 'Use the exact approved subtitle'
buttons = hero_copy.findall('./a[@class="button primary"]')
assert len(buttons) == 1 and buttons[0].get('href') == '#details', 'Keep one details CTA, not registration'
button = buttons[0]
assert button.text == 'לפרטי האתגר '
arrow = button.find('span')
assert arrow is not None and arrow.get('aria-hidden') == 'true' and arrow.text == '↙'
children = list(hero_copy)
assert children.index(brand) < children.index(opening) < children.index(heading) < children.index(subtitle) < children.index(button), 'Read brand, questions, outcome, explanation, then details'
assert hero_copy.find('./p[@class="hero-desc"]') is None, 'Replace the old day-after copy rather than adding to it'
assert not any(old in ''.join(hero_copy.itertext()) for old in (
    'שבעה ערבים של נשימה ושקט.', 'משהו לקחת אל היום שאחרי.',
    'נתרגל יחד ונלמד איך לחזור אל הנשימה גם בתוך יום עמוס.',
))
for node in (brand, opening, heading, subtitle, button):
    assert not any(node in list(parent.iter()) for parent in hero.iter() if parent.get('aria-hidden') == 'true' or 'hidden' in parent.attrib), 'Hero copy must remain accessible'
print('PASS hero exact approved copy, separate brand, reading order and details CTA')

practice = p.root.find('.//section[@id="practice"]')
assert practice is not None, 'Keep the practice anchor'
practice_title = 'מה עושים במפגשים?'
practice_copy = 'יאיר מסביר על עבודת הנשימה ומנחה תרגול קבוצתי בשידור חי אונליין, ואתם מתרגלים יחד איתו. אין צורך בניסיון קודם, ואפשר להשתתף בקצב שלכם, להישאר בנשימה טבעית או לעצור.'
practice_headings = practice.findall('.//h2')
assert len(practice_headings) == 1 and ''.join(practice_headings[0].itertext()) == practice_title, 'Use the exact approved practice h2'
assert practice.get('aria-labelledby') == practice_headings[0].get('id')
practice_paragraphs = practice.findall('.//p')
assert len(practice_paragraphs) == 1 and ''.join(practice_paragraphs[0].itertext()) == practice_copy, 'Use one paragraph with the exact approved practice copy'
assert ' '.join(''.join(practice.itertext()).split()) == f'{practice_title} {practice_copy}', 'Remove all old practice headings, labels and copy'
assert not any(node.tag in {'button', 'h3', 'script'} or node.get('role') in {'tablist', 'tab', 'tabpanel'} or 'data-switch' in node.attrib or 'data-panel' in node.attrib for node in practice.iter()), 'Remove the practice tabs and panels'
assert not any('hidden' in node.attrib or node.get('aria-hidden') == 'true' for node in practice.iter() if any(text.strip() for text in node.itertext())), 'The practice copy must be readable without JavaScript'
assert p.root.find('.//nav/a[@href="#practice"]') is not None, 'Keep the existing navigation link to practice'
print('PASS practice exact approved h2 and single paragraph, no old copy or tabs, accessible static content and navigation anchor')

# Keep the decision screen separate from the unchanged weekly evidence card.
assert hero.find('.//table') is None, 'The hero must not contain a table'
assert not any('quickfacts' in node.get('class', '').split() for node in hero.iter()), 'Remove the quickfacts strip from the hero'
assert 'אתגר חי בהנחיית יאיר' not in ''.join(hero.itertext()), 'Remove the duplicate hero label'
assert hero.find('.//figcaption') is None, 'Remove the old decorative evening/day and 01–07 caption'
summary = p.root.find('.//section[@id="results-summary"]')
assert summary is not None, 'Move the evidence into its own results-summary section'
main = p.root.find('.//main')
assert main is not None
sections = list(main)
assert sections[sections.index(hero) + 1] is summary, 'results-summary must immediately follow the hero'
assert sections[sections.index(summary) + 1] is practice, 'Practice must immediately follow results-summary'
summary_headings = summary.findall('.//h2')
assert len(summary_headings) == 1 and ''.join(summary_headings[0].itertext()) == 'תוצאות מהמחזור הקודם', 'Use the approved results-summary h2'
assert summary_headings[0].get('id') and summary.get('aria-labelledby') == summary_headings[0].get('id'), 'Label the new section with its h2'
cards = p.root.findall('.//aside[@class="hero-evidence"]')
assert len(cards) == 1, 'Keep exactly one evidence card on the whole page'
card = cards[0]
assert summary.find('.//aside[@class="hero-evidence"]') is card, 'The evidence card belongs only in results-summary'
assert len(summary.findall('.//table')) == 1 and summary.find('.//svg') is None, 'Show the existing table once, without repeating the graph'
assert not any(node.get('aria-hidden') == 'true' or 'hidden' in node.attrib for node in summary.iter()), 'The summary section must remain accessible'
assert not any(node.get('aria-hidden') == 'true' or 'hidden' in node.attrib for node in card.iter()), 'All evidence labels and values must be accessible'
assert not any('style' in node.attrib for node in card.iter()), 'Use the existing stylesheet, not inline styles'
table = card.find('table')
assert table is not None, 'Use a semantic table with row and column labels'
caption = table.find('caption')
assert caption is not None and ''.join(caption.itertext()) == 'ציונים ממוצעים לפי דיווח עצמי של 5 משתתפים מהמחזור הקודם', 'Label the card scores as averages'
assert card.get('aria-labelledby') == caption.get('id')
windows = ['פתיחה', 'יום עד יומיים אחרי האתגר']
headers = table.findall('./thead/tr/th')
assert [''.join(th.itertext()) for th in headers] == ['מדד', *windows]
assert all(th.get('scope') == 'col' for th in headers)
expected_summary = [
    ('רוגע ושקט פנימי', ['6', '8.8']),
    ('איכות השינה', ['6.4', '8.2']),
    ('חיוניות ואנרגיה', ['7', '8.4']),
]
rows = table.findall('./tbody/tr')
assert len(rows) == 3, 'Show exactly three weekly measures'
for row, (label, expected_values) in zip(rows, expected_summary):
    heading = row.find('th')
    assert heading is not None and heading.get('scope') == 'row'
    assert ''.join(heading.itertext()) == label
    cells = row.findall('td')
    assert len(cells) == 2
    scores = [cell.find('data') for cell in cells]
    assert all(score is not None and score.get('dir') == 'ltr' for score in scores)
    assert [score.get('value') for score in scores] == expected_values
    assert [score.text for score in scores] == expected_values
assert rows[0].get('class') == 'evidence-primary', 'Emphasize the first measure, not three equal cards'
assert all(row.get('class') != 'evidence-primary' for row in rows[1:])
links = card.findall('.//a')
assert len(links) == 1 and links[0].get('href') == '#previous-challenge'
assert ''.join(links[0].itertext()) == 'לגרף השבועי המלא'
assert 'ציונים מצרפיים' in ''.join(card.itertext())
assert not any(term in ''.join(card.itertext()) for term in ('סטרס', '%', 'שיפור', 'מובטח'))
weekly = p.root.find('.//article[@aria-labelledby="previous-challenge"]')
assert weekly is not None
full_measures = weekly.findall('./ul[@class="result-measures"]/li')
assert [''.join(item.find('h4').itertext()) for item in full_measures] == [
    'רוגע ושקט פנימי', 'הרגשה רגשית', 'איכות השינה', 'נינוחות בגוף',
    'חיוניות ואנרגיה', 'בהירות מחשבתית', 'נוחות הנשימה', 'ריכוז', 'הרגשה גופנית כללית',
], 'Preserve all nine weekly measures in order'
for item in full_measures:
    assert [dt.text for dt in item.findall('.//dt')] == windows
for label, expected_values in expected_summary:
    item = next(item for item in full_measures if item.find('h4').text == label)
    assert [score.get('value') for score in item.findall('.//data')] == expected_values
print('PASS clean hero; adjacent results-summary with accessible h2; one evidence card, three labeled weekly aggregates, full-graph link and all nine full measures')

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
        if attr == 'href' and ((tag == 'link' and a.get('rel') == 'canonical' and url == canonical) or a is share_links[0] or (tag == 'a' and url in research_links) or (tag == 'a' and url == whatsapp_group)):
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
journey = p.root.find('.//section[@id="journey"]')
assert journey is not None and 'נפגשים בכל ערב, עד שעה, בתרגול קבוצתי חי.' in ''.join(journey.itertext()), 'Keep the duration in journey, not a duplicate hero strip'
assert 'שבעה ערבים רצופים' in html
print(f'PASS RTL, one h1, FAQ, all internal links and assets, SVG, no form; {len(ids)} unique anchors')
