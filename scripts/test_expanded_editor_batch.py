#!/usr/bin/env python3
"""Check complete editor/comparison translations, protected code, and reading links."""
import json
import re
from collections import Counter
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit

from test_expanded_feed_batch import Structure, front
from validate_site import PageParser, REQUIRED, locale_slug

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = json.loads((ROOT / '_data/expanded_languages.json').read_text())
SLUGS = (
    'free-capcut-alternative-2026',
    'capcut-privacy-video-upload',
    'is-capcut-banned-2026',
    'bytewave-vs-vn-video-editor-2026',
    'video-editing-app-comparison-2026',
    'bytewave-vs-meta-creative-control',
    'bytewave-advanced-editing-keyframes-translation',
    'custom-video-filters-ai-tutorial',
    'community-filters-bytewave',
    'what-are-metal-shaders-iphone-gpu',
)


def check_editor_features():
    """Check the shared product facts and the two comparison rows in every locale."""
    features = json.loads((ROOT / '_data/editor_features.json').read_text())
    locales = {path.stem for path in (ROOT / '_data/i18n').iterdir() if path.is_file()}
    assert set(features) == locales, 'editor copy must cover the website locales'
    for lang, copy in features.items():
        site = ROOT / '_site' / ('' if lang == 'en' else locale_slug(lang))
        assert copy.keys() == features['en'].keys() and all(copy.values()), lang
        assert '59' in copy['interface'] and '1.3.23' in copy['interface'], lang
        assert 'Apple Intelligence' in copy['generation'], lang
        for name in ('index.html', 'about.html', 'press.html'):
            page = unescape((site / name).read_text())
            assert copy['interface'] in page, (lang, name, 'interface coverage')
            if name == 'index.html':
                for key in ('template_summary', 'capcut_templates', 'capcut_speed'):
                    assert copy[key] in page, (lang, name, key)
            if name != 'about.html':
                for key in ('generation', 'customization', 'speed_example'):
                    assert copy[key] in page, (lang, name, key)
        article = unescape((site / 'blog/bytewave-vs-vn-video-editor-2026.html').read_text())
        rows = dict(re.findall(r'<tr><th scope="row">([^<]+)</th>(.*?)</tr>', article, re.S))
        for key in ('templates', 'speed_ramps'):
            cells = re.findall(r'<td>(.*?)</td>', rows[copy[key]], re.S)
            assert len(cells) == 2 and all(cell.strip() for cell in cells), (lang, key)
            if key == 'templates':
                assert 'Apple Intelligence' in cells[0], (lang, 'generation requirement')
        for fact in ('1.3.16', '1.3.23', '59', 'VN Pro', 'id1343581380', 'ai-disclosure'):
            assert fact in article, (lang, fact)
    print(f'Validated product copy and template and speed comparisons in {len(locales)} locales.')


def main():
    check_editor_features()
    for slug in SLUGS:
        original = (ROOT / 'blog' / f'{slug}.html').read_text()
        original_meta = front(original)
        source = Structure(original.split('---', 2)[2])
        protected = re.findall(r'<pre\b[^>]*>.*?</pre>', original, re.S)
        for lang in LANGUAGES:
            path = ROOT / lang / 'blog' / f'{slug}.html'
            raw = path.read_text()
            meta = front(raw)
            article = Structure(raw.split('---', 2)[2], lang)
            assert article.events == source.events, (lang, slug, 'changed source structure or destinations')
            assert article.text != source.text, (lang, slug, 'untranslated body')
            for block in protected:
                assert block in raw, (lang, slug, 'Metal code changed')
            if slug == 'custom-video-filters-ai-tutorial':
                for symbol in ('🎨', '🕵️', '🌊', '📼', '🌅'):
                    assert raw.count(symbol) == original.count(symbol), (lang, slug, 'filter idea symbol', symbol)
            source_numbers = Counter(re.findall(r'\d+', ' '.join(source.text)))
            target_numbers = Counter(re.findall(r'\d+', ' '.join(article.text)))
            assert not source_numbers - target_numbers, (lang, slug, 'missing source numeric facts')
            assert len([t for t in article.text if t.strip()]) == len([t for t in source.text if t.strip()]), (lang, slug, 'text-node coverage')
            assert not re.search(r'href="@|id="bw\d+"|\\n', raw), (lang, slug, 'translation placeholder')
            for field in ('published_on', 'updated_on', 'source_updated_on', 'sources_checked_on', 'store_url', 'show_article_cta'):
                assert meta.get(field) == original_meta.get(field), (lang, slug, field)
            for field in ('display_date', 'display_source_update', 'display_sources_check', 'sources_checked_label', 'reading_time'):
                if field in original_meta:
                    assert meta.get(field, '').strip(), (lang, slug, field)
                    assert meta[field] != original_meta[field], (lang, slug, 'English display metadata', field)
            assert all(value and value.strip() for _, value in article.labels), (lang, slug, 'empty accessible label')
            for translated, english in zip(article.labels, source.labels):
                assert translated != english, (lang, slug, 'English accessible label')
            rendered_path = ROOT / '_site' / lang / 'blog' / f'{slug}.html'
            rendered = rendered_path.read_text()
            for block in protected:
                assert block in rendered, (lang, slug, 'rendered Metal code changed')
            parsed = PageParser()
            parsed.feed(rendered)
            expected = f'https://bytewaveai.com/{lang}/blog/{slug}.html'
            assert parsed.lang == lang and parsed.canonicals == [expected], (lang, slug, 'page identity')
            assert parsed.h1 == 1 and parsed.main_count == 1, (lang, slug, 'landmarks')
            assert all(parsed.metas.get(key, '').strip() for key in REQUIRED), (lang, slug, 'SEO metadata')
            assert set(LANGUAGES).issubset(dict(parsed.alternates)), (lang, slug, 'alternates')
            assert '{{' not in rendered and '{%' not in rendered, (lang, slug, 'unrendered template')
            if lang == 'ar':
                assert 'dir="rtl"' in rendered.split('<head>')[0], slug
            for script in parsed.jsonld:
                json.loads(script)
            if 'sources_checked_on' in meta:
                assert f'<time datetime="{meta["sources_checked_on"]}">{meta["display_sources_check"]}</time>' in rendered, (lang, slug, 'source-check date not rendered')
                assert meta['sources_checked_label'] in rendered, (lang, slug, 'source-check label not rendered')
            for href in article.links:
                parts = urlsplit(href)
                if href.startswith('#'):
                    target = rendered_path
                elif href.startswith(f'/{lang}/'):
                    relative = parts.path.lstrip('/') + ('index.html' if parts.path.endswith('/') else '')
                    target = ROOT / '_site' / relative
                else:
                    continue
                assert target.is_file(), (lang, slug, href)
                if parts.fragment:
                    assert parts.fragment in Structure(target.read_text()).ids, (lang, slug, href, 'missing fragment')
    for lang in LANGUAGES:
        for relative, slugs in (
            ('index.html', ('free-capcut-alternative-2026',)),
            ('blog/reduce-ai-content-tiktok-feed.html', ('free-capcut-alternative-2026',)),
            ('blog/tired-of-ai-videos-social-media.html', ('free-capcut-alternative-2026',)),
            ('blog/slow-motion-video-iphone-free.html', ('video-editing-app-comparison-2026',)),
        ):
            raw = (ROOT / '_site' / lang / relative).read_text()
            for slug in slugs:
                assert f'href="/{lang}/blog/{slug}.html"' in raw, (lang, relative, slug, 'missing localized reading link')
                assert f'href="/blog/{slug}.html"' not in raw, (lang, relative, slug, 'stale English reading link')
    print(f'Validated {len(SLUGS) * len(LANGUAGES)} complete editor/comparison translations, protected Metal code and incoming links.')


if __name__ == '__main__':
    main()
