#!/usr/bin/env python3
"""Check source-complete platform-control translations and their reading paths."""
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
    'meta-angie-nixon-instagram-suspension',
    'meta-no-kings-instagram-suspension',
    'meta-technical-errors-political-accounts',
    'x-free-speech-account-control',
    'tiktok-us-deal-bytedance-china-ties',
    'russia-geoblocking-disinformation',
    'starlink-ukraine-cell-service-trust',
    'payment-processors-itch-io-content-control',
    'adobe-venezuela-creative-cloud-access',
    'europe-digital-sovereignty-cloud-dependence',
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
    incoming = {'how-bytewave-feed-works-without-server-watch-history': ('tiktok-us-deal-bytedance-china-ties',), 'reduce-ai-content-tiktok-feed': ('tiktok-us-deal-bytedance-china-ties',), 'anthropic-tegmark-democratic-control': ('europe-digital-sovereignty-cloud-dependence',)}
    for lang in LANGUAGES:
        for source_slug, targets in incoming.items():
            raw = (ROOT / '_site' / lang / 'blog' / f'{source_slug}.html').read_text()
            for slug in targets:
                assert f'href="/{lang}/blog/{slug}.html"' in raw, (lang, source_slug, slug, 'missing local reading link')
                assert f'href="/blog/{slug}.html"' not in raw, (lang, source_slug, slug, 'stale English reading link')
    print(f'Validated {len(SLUGS) * len(LANGUAGES)} complete platform-control translations, source dates, numerical facts and reading links.')


if __name__ == '__main__':
    main()
