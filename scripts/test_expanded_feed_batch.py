#!/usr/bin/env python3
"""Check complete feed/creator-control translations and their connected reading paths."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from test_expanded_provenance_batch import Structure as SourceStructure
from validate_site import PageParser, REQUIRED

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = json.loads((ROOT / '_data/expanded_languages.json').read_text())
SLUGS = (
    'reduce-ai-videos-facebook-feed',
    'reduce-ai-content-tiktok-feed',
    'tired-of-ai-videos-social-media',
    'youre-not-alone-wanting-less-ai',
    'your-feed',
    'how-bytewave-feed-works-without-server-watch-history',
    'disable-youtube-ai-remix',
    'turn-off-youtube-automatic-dubbing',
    'google-photos-ai-memories-dont-need-fixing',
    'tiktok-ai-avatars-product-ads',
)


class Structure(SourceStructure):
    def __init__(self, raw, lang=None):
        self.labels = []
        super().__init__(raw, lang)

    def handle_starttag(self, tag, attrs):
        normalized = []
        for key, value in attrs:
            if key in ('aria-label', 'alt', 'title'):
                self.labels.append((key, value))
                value = '<localized text>'
            normalized.append((key, value))
        super().handle_starttag(tag, normalized)


def front(raw):
    return {key: json.loads(value) for line in raw.split('---', 2)[1].splitlines()
            if line.strip() for key, value in [line.split(':', 1)]}


def main():
    for slug in SLUGS:
        original = (ROOT / 'blog' / f'{slug}.html').read_text()
        original_meta = front(original)
        source = Structure(original.split('---', 2)[2])
        for lang in LANGUAGES:
            path = ROOT / lang / 'blog' / f'{slug}.html'
            raw = path.read_text()
            meta = front(raw)
            article = Structure(raw.split('---', 2)[2], lang)
            assert article.events == source.events, (lang, slug, 'changed source structure or destinations')
            assert article.text != source.text, (lang, slug, 'untranslated body')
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
            if slug == 'youre-not-alone-wanting-less-ai':
                text = ''.join(article.text)
                for number in ('57', '42', '65', '50', '30', '2026', '9', '13', '2'):
                    assert re.search(r'(?<!\d)' + number + r'(?!\d)', text), (lang, slug, 'poll figure', number)
                assert re.search(r'2[.,\s\u00a0]?545', text), (lang, slug, 'poll sample size')
    for lang in LANGUAGES:
        for relative, slugs in (
            ('index.html', SLUGS[:3] + ('how-bytewave-feed-works-without-server-watch-history',)),
            ('about.html', ('how-bytewave-feed-works-without-server-watch-history',)),
        ):
            raw = (ROOT / '_site' / lang / relative).read_text()
            for slug in slugs:
                assert f'href="/{lang}/blog/{slug}.html"' in raw, (lang, relative, slug, 'missing localized reading link')
                assert f'href="/blog/{slug}.html"' not in raw, (lang, relative, slug, 'stale English reading link')
    print(f'Validated {len(SLUGS) * len(LANGUAGES)} complete feed/creator translations, source-check dates and incoming links.')


if __name__ == '__main__':
    main()
