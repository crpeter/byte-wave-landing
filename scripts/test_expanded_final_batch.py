#!/usr/bin/env python3
"""Check final blog translations and complete article catalogue coverage."""
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from test_expanded_feed_batch import Structure, front
from validate_site import PageParser, REQUIRED

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = json.loads((ROOT / '_data/expanded_languages.json').read_text())
SLUGS = (
    'apple-app-store-commissions-free-alternatives',
    'free-software-movement-2.0',
    'gates-foundation-ai-in-schools',
    'google-nest-cloud-features-end-support',
    'keep-ai-out-of-the-classroom',
    'meta-settlement-youth-safety-social-media-design',
    'the-ai-teacher-was-wrong',
    'the-next-tiktok-may-start-as-a-video-editor',
    'tiktok-congress-child-safety-platform-accountability',
    'tiktok-internal-child-safety-warnings',
)


def numbers(text):
    text = re.sub(r'(?<=\d)[,.\s\u00a0](?=\d{3}\b)', '', text)
    return Counter(re.findall(r'\d+', text))


def main():
    for slug in SLUGS:
        original = (ROOT / 'blog' / f'{slug}.html').read_text()
        original_meta = front(original)
        source = Structure(original.split('---', 2)[2])
        for lang in LANGUAGES:
            raw = (ROOT / lang / 'blog' / f'{slug}.html').read_text()
            meta = front(raw)
            article = Structure(raw.split('---', 2)[2], lang)
            assert article.events == source.events, (lang, slug, 'changed structure, citations or anchors')
            assert article.text != source.text, (lang, slug, 'English body')
            assert len([t for t in article.text if t.strip()]) == len([t for t in source.text if t.strip()]), (lang, slug, 'incomplete text nodes')
            assert not numbers(' '.join(source.text)) - numbers(' '.join(article.text)), (lang, slug, 'missing dates or numerical facts')
            assert not re.search(r'href="@|id="bw\d+"|\\n', raw), (lang, slug, 'placeholder')
            for field in ('published_on', 'updated_on', 'source_updated_on', 'sources_checked_on', 'store_url', 'show_article_cta', 'article_logo', 'article_logo_alt', 'article_logo_width', 'article_logo_height'):
                assert meta.get(field) == original_meta.get(field), (lang, slug, field)
            for field in ('display_date', 'display_source_update', 'display_sources_check', 'sources_checked_label', 'reading_time'):
                if field in original_meta:
                    assert meta.get(field, '').strip() and meta[field] != original_meta[field], (lang, slug, 'display metadata', field)
            rendered_path = ROOT / '_site' / lang / 'blog' / f'{slug}.html'
            rendered = rendered_path.read_text()
            parsed = PageParser()
            parsed.feed(rendered)
            assert parsed.lang == lang and parsed.canonicals == [f'https://bytewaveai.com/{lang}/blog/{slug}.html'], (lang, slug, 'identity')
            assert parsed.h1 == 1 and parsed.main_count == 1, (lang, slug, 'landmarks')
            assert all(parsed.metas.get(key, '').strip() for key in REQUIRED), (lang, slug, 'SEO metadata')
            assert set(LANGUAGES).issubset(dict(parsed.alternates)), (lang, slug, 'alternates')
            assert '{{' not in rendered and '{%' not in rendered, (lang, slug, 'unrendered Liquid')
            if lang == 'ar':
                assert 'dir="rtl"' in rendered.split('<head>')[0], slug
            for script in parsed.jsonld:
                json.loads(script)
            for href in article.links:
                parts = urlsplit(href)
                if href.startswith('#'):
                    target = rendered_path
                elif href.startswith('/') and not href.startswith('//'):
                    target = ROOT / '_site' / (parts.path.lstrip('/') + ('index.html' if parts.path.endswith('/') else ''))
                else:
                    continue
                assert target.is_file(), (lang, slug, href)
                if parts.fragment:
                    assert parts.fragment in Structure(target.read_text()).ids, (lang, slug, href, 'missing anchor')
            if '/blog/#meta-record' in source.links:
                # Partial indexes do not yet have the full Meta topic section.
                assert 'href="/blog/#meta-record" hreflang="en"' in raw, (lang, slug, 'English topic fallback')
                assert f'href="/{lang}/blog/#meta-record"' not in raw, (lang, slug, 'nonexistent localized topic')
                assert re.search(r'href="/blog/#meta-record"[^>]*>.*?</a>\s*<small lang="en">\(English\)</small>', raw, re.S), (lang, slug, 'unlabelled topic fallback')
    incoming = {'how-bytewave-feed-works-without-server-watch-history': ('meta-settlement-youth-safety-social-media-design',), 'offline-video-editor-airplane-mode-test': ('google-nest-cloud-features-end-support',), 'ai-investment-oracle-fed-hedge-fund-risk': ('free-software-movement-2.0',), 'google-schools-ai-search-access': ('keep-ai-out-of-the-classroom',), 'anthropic-tegmark-democratic-control': ('free-software-movement-2.0',), 'meta-25-billion-privacy-judgment': ('meta-settlement-youth-safety-social-media-design',)}
    for lang in LANGUAGES:
        for source_slug, targets in incoming.items():
            raw = (ROOT / '_site' / lang / 'blog' / f'{source_slug}.html').read_text()
            for slug in targets:
                assert f'href="/{lang}/blog/{slug}.html"' in raw, (lang, source_slug, slug, 'missing local reading link')
                assert f'href="/blog/{slug}.html"' not in raw, (lang, source_slug, slug, 'stale English reading link')
    # The final batch closes the entire English article catalogue for these locales.
    english_cards = json.loads((ROOT / '_data/blog_index/en.json').read_text())['cards']
    expected = {url for url in english_cards if url.startswith('/blog/')}
    for lang in LANGUAGES:
        cards = json.loads((ROOT / '_data/blog_index' / f'{lang}.json').read_text())['cards']
        assert set(cards) == expected, (lang, 'article catalogue gap')
        for slug in SLUGS:
            raw = (ROOT / lang / 'blog' / f'{slug}.html').read_text()
            if slug == 'the-ai-teacher-was-wrong':
                assert '<em>seventeen</em>' in raw and '<strong>seveen</strong>' in raw, (lang, 'English spelling example changed')
                assert re.search(r'\bT\b', raw), (lang, 'English letter example lost')
            if slug == 'the-next-tiktok-may-start-as-a-video-editor':
                assert 'aria-label="How an editor can develop into a network"' not in raw, (lang, 'untranslated accessible label')
                assert raw.count('role="listitem"') == 4, (lang, 'incomplete editor-first loop')
        for path in (ROOT / lang / 'blog').glob('*.html'):
            for href in Structure(path.read_text()).links:
                assert urlsplit(href).path not in expected, (lang, path.name, href, 'stale English article link')
    print(f'Validated {len(SLUGS) * len(LANGUAGES)} complete final blog translations, source dates, numerical facts and reading links.')


if __name__ == '__main__':
    main()
