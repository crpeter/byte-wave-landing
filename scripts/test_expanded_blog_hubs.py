#!/usr/bin/env python3
"""Check complete expanded-language blog hubs and their local topic navigation."""
import json
import re
from html import unescape
from pathlib import Path

from test_expanded_blog_guides import Article
from test_expanded_feed_batch import front
from validate_site import PageParser, REQUIRED

SOURCE = Path(__file__).resolve().parents[1]
SITE = SOURCE / '_site'
LANGUAGES = json.loads((SOURCE / '_data/expanded_languages.json').read_text())
CATALOG = json.loads((SOURCE / '_data/blog_sections.json').read_text())
INCOMING = (
    'whatsapp-twin-ai-restrictions',
    'meta-25-billion-privacy-judgment',
    'meta-italy-facebook-camera-roll-fine',
    'meta-ray-ban-glasses-unwanted-recordings',
    'whatsapp-ai-support-hidden-instructions',
)


def text(markup):
    return ' '.join(unescape(re.sub(r'<[^>]+>', ' ', markup)).split())


def main():
    entries = [card for section in CATALOG.values() for card in section]
    expected = {card['href'] for card in entries}
    assert len(CATALOG) == 5 and len(entries) == len(expected)
    assert expected == set(json.loads((SOURCE / "_data/blog_index/en.json").read_text())["cards"])
    for lang in LANGUAGES:
        visible_catalog = {section: [card for card in cards if 'locales' not in card or lang in card['locales']] for section, cards in CATALOG.items()}
        visible_entries = [card for cards in visible_catalog.values() for card in cards]
        visible_expected = {card['href'] for card in visible_entries}
        copy = json.loads((SOURCE / '_data/blog_index' / f'{lang}.json').read_text())
        hub = json.loads((SOURCE / '_data/tutorial_hub' / f'{lang}.json').read_text())
        assert not any(key in copy for key in ('starter', 'card_order', 'all_articles_label')), lang
        assert set(copy['cards']) == visible_expected, (lang, 'incomplete catalogue')
        assert set(copy['sections']) == set(CATALOG), (lang, 'incomplete topic sections')
        assert {card['tag'] for card in visible_entries}.issubset(copy['tags']), (lang, 'missing category label')
        assert 'LLM' in copy['disclosure'] and 'ByteWave' in copy['disclosure'], lang
        for key in ('seo', 'description', 'subtitle', 'disclosure', 'topics', 'english'):
            assert isinstance(copy[key], str) and copy[key].strip(), (lang, key)
        index_meta = front((SOURCE / lang / 'blog/index.html').read_text())
        assert index_meta['blog_coverage'] == 'full', lang
        raw = (SITE / lang / 'blog/index.html').read_text()
        page = PageParser(); page.feed(raw)
        assert page.lang == lang and page.canonicals == [f'https://bytewaveai.com/{lang}/blog/'], lang
        assert page.h1 == 1 and page.main_count == 1, (lang, 'landmarks')
        assert page.title == copy['seo'] + ' - ByteWave', (lang, 'index title')
        assert page.metas['description'] == copy['description'], (lang, 'index description')
        assert all(page.metas.get(key, '').strip() for key in REQUIRED), lang
        assert set(LANGUAGES).issubset(dict(page.alternates)), (lang, 'language alternates')
        assert copy['subtitle'] in unescape(raw) and copy['disclosure'] in unescape(raw), lang
        topics = re.search(r'<div class="topic-links" aria-label="([^"]+)">(.*?)</div>', raw, re.S)
        assert topics and unescape(topics[1]) == copy['topics'], (lang, 'topic accessibility label')
        assert [a['href'] for a in Article(topics[2]).links] == ['#' + key for key in CATALOG], lang
        assert 'class="article-language"' not in raw, (lang, 'English card fallback')
        assert '/blog/' not in page.footer_links and f'/{lang}/blog/' in page.footer_links, lang
        if lang == 'ar':
            assert 'dir="rtl"' in raw.split('<head>')[0], lang
        for section, cards in visible_catalog.items():
            match = re.search(r'<section\b[^>]*aria-labelledby="' + re.escape(section) + r'"[^>]*>(.*?)</section>', raw, re.S)
            assert match, (lang, section, 'missing topic target')
            rendered_section = match[1]
            assert copy['sections'][section]['title'] in unescape(rendered_section), (lang, section, 'missing heading')
            assert copy['sections'][section]['intro'] in unescape(rendered_section), (lang, section, 'missing introduction')
            rendered_cards = re.findall(r'<a href="([^"]+)" hreflang="([^"]+)" class="post-card">(.*?)</a>', rendered_section, re.S)
            assert len(rendered_cards) == len(cards), (lang, section, 'card count')
            for card, (href, destination_lang, body) in zip(cards, rendered_cards):
                assert href == f'/{lang}' + card['href'] and destination_lang == lang, (lang, section, card['href'], 'card order or destination')
                destination = SITE / href.lstrip('/')
                if href.endswith('/'):
                    destination = destination / 'index.html'
                assert destination.is_file(), (lang, href, 'missing destination')
                assert text(re.search(r'<span class="tag">(.*?)</span>', body, re.S)[1]) == copy['tags'][card['tag']], (lang, href, 'category label')
                title = text(re.search(r'<h3>(.*?)</h3>', body, re.S)[1])
                summary = text(re.search(r'<p>(.*?)</p>', body, re.S)[1])
                assert title and summary, (lang, href, 'blank card copy')
                if 'tutorial' in card:
                    tutorial = hub['cards'][card['tutorial']]
                    assert copy['cards'][card['href']] == {'title': tutorial['title'], 'summary': tutorial['description']}, (lang, href, 'tutorial copy drift')
                    assert title == tutorial['title'] and summary == tutorial['description'], (lang, href, 'wrong tutorial copy')
        for slug in INCOMING:
            article = (SITE / lang / 'blog' / f'{slug}.html').read_text()
            assert f'href="/{lang}/blog/#meta-record"' in article, (lang, slug, 'missing localized topic link')
            assert 'href="/blog/#meta-record"' not in article, (lang, slug, 'stale English topic link')
        for path in (SITE / lang).rglob('*.html'):
            parsed = PageParser(); parsed.feed(path.read_text())
            if parsed.footer_links:
                assert f'/{lang}/blog/' in parsed.footer_links, (path, 'missing local blog footer link')
                assert '/blog/' not in parsed.footer_links, (path, 'obsolete English archive shortcut')
    print(f'Validated {len(LANGUAGES)} complete blog hubs, locale-scoped ordered cards, and {len(LANGUAGES)*len(INCOMING)} local Meta-section links.')


if __name__ == '__main__':
    main()
