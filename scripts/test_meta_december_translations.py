#!/usr/bin/env python3
"""Validate all December Meta articles, their sources, and language navigation."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from validate_site import BASE, PageParser, REQUIRED, locale_slug, validate_language_alternates

ROOT = Path(__file__).resolve().parents[1]
LOCALES = sorted(path.stem for path in (ROOT / '_data/blog_index').glob('*.json'))
SLUGS = (
    'meta-scam-ads-eu-findings',
    'meta-smart-glasses-face-blurring-dispute',
    'meta-behavioral-advertising-eu-court',
    'meta-account-recovery-canada',
    'meta-teen-safety-ofcom-commitments',
)
DATE_FIELDS = ('published_on', 'updated_on', 'sources_checked_on')
PRESERVED = DATE_FIELDS + (
    'layout', 'translation_key', 'section_tag', 'store_url', 'show_article_cta',
    'social_image', 'article_logo', 'article_logo_alt', 'article_logo_width', 'article_logo_height',
)
TRANSLATED = (
    'article_title', 'seo_title', 'description', 'published_label', 'display_date',
    'display_sources_check', 'sources_checked_label', 'publisher_note', 'image_alt',
)


def front(raw):
    return {key: json.loads(value) for line in raw.split('---', 2)[1].splitlines()
            if line.strip() for key, value in [line.split(':', 1)]}


class Body(HTMLParser):
    def __init__(self, raw, prefix=''):
        super().__init__(convert_charrefs=True)
        self.events = []
        self.text = []
        self.links = []
        self.ids = set()
        self.prefix = prefix
        self.feed(raw)

    def handle_starttag(self, tag, attrs):
        normalized = []
        for key, value in attrs:
            if key == 'href':
                self.links.append(value)
                if self.prefix and value.startswith(self.prefix + '/blog/'):
                    value = value[len(self.prefix):]
            if key == 'id':
                self.ids.add(value)
            normalized.append((key, value))
        self.events.append(('start', tag, tuple(normalized)))

    def handle_endtag(self, tag):
        self.events.append(('end', tag))

    def handle_data(self, text):
        if text.strip():
            self.text.append(text.strip())


def numbers(body):
    return Counter(re.findall(r'\d+', ' '.join(body.text)))


def numeric_facts_preserved(source, translated):
    """Permit named months and written numbers to become digits in translation."""
    original = numbers(source)
    actual = numbers(translated)
    if original - actual:
        return False
    text = ' '.join(source.text)
    months = {month: str(index) for index, month in enumerate((
        'January', 'February', 'March', 'April', 'May', 'June',
        'July', 'August', 'September', 'October', 'November', 'December'), 1)}
    words = {word: str(index) for index, word in enumerate((
        'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'), 1)}
    permitted = Counter(months[word] for word in re.findall(r'\b[A-Z][a-z]+\b', text) if word in months)
    permitted.update(words[word] for word in re.findall(r'\b[a-z]+\b', text.lower()) if word in words)
    return not (actual - original - permitted)


def check_number_rules():
    english = Body('<p>December 3, 2026: 6%; six months, four reports over two years.</p>')
    assert numeric_facts_preserved(english, Body('<p>2026年12月3日：6%；6个月，2年内4份报告。</p>'))
    assert not numeric_facts_preserved(english, Body('<p>2026年12月3日：7%；6个月，2年内4份报告。</p>'))
    assert not numeric_facts_preserved(english, Body('<p>2026年12月3日：6%；9个月，2年内4份报告。</p>'))
    assert not numeric_facts_preserved(Body('<p>15 days</p>'), Body('<p>16天</p>'))
    assert not numeric_facts_preserved(Body('<p>Meta may respond.</p>'), Body('<p>Meta: 5</p>'))


def check_sources(locales=LOCALES):
    catalogue = json.loads((ROOT / '_data/blog_sections.json').read_text())
    cards = {card['href']: card for section in catalogue.values() for card in section}
    meta_cards = [card['href'] for card in catalogue['meta-record']]
    assert all(meta_cards.count(f'/blog/{slug}.html') == 1 for slug in SLUGS), 'Meta article catalogue coverage'
    scopes = {}
    for slug in SLUGS:
        href = f'/blog/{slug}.html'
        assert set(cards[href]['locales']) == set(LOCALES), (slug, 'incomplete declared locales')
        scopes[href] = set(LOCALES)
        original = (ROOT / href.lstrip('/')).read_text()
        english_meta = front(original)
        english = Body(original.split('---', 2)[2])
        for lang in locales:
            prefix = '' if lang == 'en' else '/' + locale_slug(lang)
            path = ROOT / (prefix + href).lstrip('/')
            raw = path.read_text()
            meta = front(raw)
            body = Body(raw.split('---', 2)[2], prefix)
            assert meta['lang'] == lang and meta['permalink'] == prefix + href, (lang, slug, 'identity')
            for field in PRESERVED:
                assert meta.get(field) == english_meta.get(field), (lang, slug, field)
            for field in TRANSLATED:
                assert isinstance(meta.get(field), str) and meta[field].strip(), (lang, slug, field)
                if lang != 'en':
                    assert meta[field] != english_meta[field], (lang, slug, 'English metadata', field)
            same_day = meta['published_on'] == meta['sources_checked_on']
            assert (meta['display_date'] == meta['display_sources_check']) == same_day, (lang, slug, 'display dates')
            if slug == 'meta-smart-glasses-face-blurring-dispute':
                assert meta['published_on'] == '2026-12-13'
                assert meta['updated_on'] == meta['sources_checked_on'] == '2027-01-01'
                assert '2026' in meta['display_date'] and '2027' in meta['display_sources_check']
            assert body.events == english.events, (lang, slug, 'structure, citations or anchors changed')
            assert len(body.text) == len(english.text), (lang, slug, 'text-node coverage')
            assert numeric_facts_preserved(english, body), (lang, slug, 'dates or numerical facts changed')
            assert not re.search(r'\{\{|\{%|<x\d|\[TRANSLATE|href="@', raw), (lang, slug, 'placeholder')
            if lang != 'en':
                assert body.text != english.text, (lang, slug, 'English body')
                for text, source in zip(body.text, english.text):
                    assert text != source or len(source) < 65, (lang, slug, 'untranslated passage', source)
            copy = json.loads((ROOT / '_data/blog_index' / f'{lang}.json').read_text())['cards'][href]
            assert copy == {'title': meta['article_title'], 'summary': meta['description']}, (lang, slug, 'card copy')
            for link in body.links:
                parts = urlsplit(link)
                if not link.startswith('/') or link.startswith('//'):
                    continue
                assert parts.path.startswith(prefix + '/blog/'), (lang, slug, 'reading link language', link)
                target = ROOT / (parts.path.lstrip('/') + ('index.html' if parts.path.endswith('/') else ''))
                assert target.is_file(), (lang, slug, 'missing reading destination', link)
    return scopes


def check_rendered(site, scopes):
    pages = {}
    records = []
    catalogue = json.loads((ROOT / '_data/blog_sections.json').read_text())
    article_hrefs = {f'/blog/{slug}.html' for slug in SLUGS}
    article_order = [card['href'] for card in catalogue['meta-record'] if card['href'] in article_hrefs]
    for lang in LOCALES:
        prefix = '' if lang == 'en' else '/' + locale_slug(lang)
        index = (site / (prefix + '/blog/index.html').lstrip('/')).read_text()
        linked = re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*class="post-card"', index)
        expected_links = [prefix + href for href in article_order]
        assert [href for href in linked if href in expected_links] == expected_links, (lang, 'card order or destinations')
        for slug in SLUGS:
            relative = Path((prefix + f'/blog/{slug}.html').lstrip('/'))
            rendered = (site / relative).read_text()
            page = PageParser()
            page.feed(rendered)
            url = BASE + '/' + relative.as_posix()
            assert page.lang == lang and page.canonicals == [url], (relative, 'rendered identity')
            assert page.h1 == 1 and page.main_count == 1, (relative, 'landmarks')
            assert all(page.metas.get(key, '').strip() for key in REQUIRED), (relative, 'metadata')
            assert 'class="disclosure ai-disclosure"' in rendered, (relative, 'disclosure')
            assert '{{' not in rendered and '{%' not in rendered, (relative, 'Liquid')
            if lang == 'ar':
                assert 'dir="rtl"' in rendered.split('<head>')[0], (relative, 'Arabic direction')
            article_schemas = []
            for raw in page.jsonld:
                schema = json.loads(raw)
                for node in schema.get('@graph', [schema]):
                    if node.get('@type') == 'BlogPosting':
                        article_schemas.append(node)
            assert len(article_schemas) == 1, (relative, 'article schema')
            meta = front((ROOT / relative).read_text())
            article_schema = article_schemas[0]
            assert article_schema['datePublished'] == meta['published_on'], (relative, 'schema publication date')
            assert article_schema['dateModified'] == meta['updated_on'], (relative, 'schema modification date')
            assert article_schema['inLanguage'] == lang, (relative, 'schema language')
            pages[url] = page
            records.append((url, page, relative))
    for url, page, relative in records:
        assert not validate_language_alternates(url, page, relative, pages, scopes), relative


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-only', action='store_true')
    parser.add_argument('--rendered-dir', type=Path, default=ROOT / '_site')
    args = parser.parse_args()
    check_number_rules()
    scopes = check_sources()
    if not args.source_only:
        check_rendered(args.rendered_dir, scopes)
    print(f'Validated {len(SLUGS)} Meta articles in {len(LOCALES)} locales: complete text structure, sources, dates, cards' +
          ('.' if args.source_only else ', rendered metadata, reciprocal language links and Arabic RTL.'))


if __name__ == '__main__':
    main()
