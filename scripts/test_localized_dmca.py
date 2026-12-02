#!/usr/bin/env python3
"""Check complete DMCA translations, unchanged contacts and local footer routes."""
from collections import Counter
from html.parser import HTMLParser
import json
import re

from validate_site import BASE, ROOT, SOURCE_ROOT, PageParser, REQUIRED, locale_slug

DIRECTORY = 'https://www.copyright.gov/dmca-directory/'
STATUTE = 'https://www.copyright.gov/title17/92chap5.html#512'
CONTACTS = ('Cody Peter', '910 Tryon Hill Dr', 'Unit 300', 'Raleigh, NC 27603',
            '(612) 802-5259', 'peter.cody14@gmail.com', 'DMCA-1083412')
CONTENT_DATE = '2026-11-23'


class Text(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.parts = []
        self.tags = []
        self.feed(raw)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.parts.append(data)


def plain(raw):
    return ' '.join(' '.join(Text(raw).parts).split())


def shape(value):
    if isinstance(value, dict):
        return {key: shape(child) for key, child in value.items()}
    if isinstance(value, list):
        return [shape(child) for child in value]
    assert isinstance(value, str) and value.strip(), 'Empty translation field'
    return 'text'


def check_article(article, copy):
    parsed = Text(article)
    assert sum(tag == 'li' for tag, _ in parsed.tags) == 6, 'Keep all six notice requirements'
    assert sum(tag == 'bdi' for tag, _ in parsed.tags) == 9, 'Isolate contact details for RTL'
    assert all(attrs.get('dir') == 'ltr' for tag, attrs in parsed.tags if tag == 'bdi'), 'Keep phone and address order in RTL'
    text = plain(article)
    for value in (*CONTACTS, *copy['labels'].values(), *copy['notice_items'],
                  *(copy[key] for key in ('heading', 'updated_label', 'updated_display',
                    'intro', 'agent_heading', 'country', 'registration_text',
                    'notice_heading', 'notice_intro', 'notice_sources'))):
        assert plain(value) in text, f'Missing source contact or translated content: {value}'
    links = Counter(attrs.get('href') for tag, attrs in parsed.tags if tag == 'a')
    assert links == Counter({DIRECTORY: 2, STATUTE: 1, 'tel:+16128025259': 1,
                             'mailto:peter.cody14@gmail.com': 1}), 'Preserve notice contact and source URLs'
    assert f'<time datetime="{CONTENT_DATE}">' in article, 'Preserve the source content date'


def check_regressions(article, copy):
    for changed in (
        article.replace('DMCA-1083412', 'DMCA-0000000'),
        article.replace('mailto:peter.cody14@gmail.com', 'mailto:wrong@example.org'),
        re.sub(r'<li>.*?</li>', '', article, count=1, flags=re.S),
    ):
        try:
            check_article(changed, copy)
        except AssertionError:
            continue
        raise AssertionError('DMCA check accepted a changed contact or missing requirement')


def main():
    locales = {path.stem for path in (SOURCE_ROOT / '_data/i18n').iterdir()
               if path.suffix in ('.json', '.yml', '.yaml')}
    data_dir = SOURCE_ROOT / '_data/dmca'
    assert {path.stem for path in data_dir.glob('*.json')} == locales, 'Complete locale coverage'
    english = json.loads((data_dir / 'en.json').read_text())
    for lang in sorted(locales):
        copy = json.loads((data_dir / f'{lang}.json').read_text())
        assert shape(copy) == shape(english), (lang, 'Incomplete translation schema')
        for key, value in copy.items():
            if key in ('registration_text', 'notice_sources'):
                assert Text(value).tags == Text(english[key]).tags, (lang, key, 'Changed source anchors')
        if lang != 'en':
            for key in ('heading', 'description', 'intro', 'notice_intro'):
                assert copy[key] != english[key], (lang, key, 'Untranslated copy')
            assert all(a != b for a, b in zip(copy['notice_items'], english['notice_items'])), lang
        relative = 'dmca.html' if lang == 'en' else f'{locale_slug(lang)}/dmca.html'
        source = (SOURCE_ROOT / relative).read_text()
        assert 'translation_key: dmca' in source and 'layout: localized-dmca' in source, lang
        assert f'last_modified_at: "{CONTENT_DATE}"' in source, lang
        raw = (ROOT / relative).read_text()
        page = PageParser(); page.feed(raw)
        assert page.lang == lang and page.canonicals == [f'{BASE}/{relative}'], lang
        assert page.h1 == page.main_count == 1 and {'main', 'designated-agent', 'notice'} <= page.ids, lang
        assert all(page.metas.get(key, '').strip() for key in REQUIRED), lang
        assert page.title == copy['seo_title'] + ' - ByteWave', lang
        assert page.metas['description'] == copy['description'], lang
        alternates = dict(page.alternates)
        assert locales <= alternates.keys(), (lang, 'Missing language alternate')
        for other in locales:
            target = '/dmca.html' if other == 'en' else f'/{locale_slug(other)}/dmca.html'
            assert alternates[other] == BASE + target and target in page.links, (lang, other)
        assert alternates['x-default'] == BASE + '/dmca.html', lang
        assert ('dir="rtl"' in raw.split('<head>')[0]) == (lang == 'ar'), lang
        article = re.search(r'<article\b[^>]*>(.*?)</article>', raw, re.S)[1]
        check_article(article, copy)
        if lang == 'en':
            check_regressions(article, copy)
        assert '{{' not in raw and '{%' not in raw, lang
        schema = json.loads(page.jsonld[0])
        assert schema['@type'] == 'WebPage' and schema['inLanguage'] == lang, lang
        assert schema['url'] == BASE + '/' + relative and schema['dateModified'] == CONTENT_DATE, lang
        assert schema['description'] == copy['schema_description'], lang
    footer_count = 0
    for path in ROOT.rglob('*.html'):
        page = PageParser(); page.feed(path.read_text())
        if page.lang not in locales or not page.footer_links:
            continue
        expected = '/dmca.html' if page.lang == 'en' else f'/{locale_slug(page.lang)}/dmca.html'
        assert expected in page.footer_links, (path, 'Missing localized DMCA footer link')
        if page.lang != 'en':
            assert '/dmca.html' not in page.footer_links, (path, 'Stale English DMCA footer')
        footer_count += 1
    print(f'Validated {len(locales)} complete DMCA pages, preserved contacts and six notice requirements, and {footer_count} local footer destinations.')


if __name__ == '__main__':
    main()
