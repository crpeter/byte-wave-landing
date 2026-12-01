#!/usr/bin/env python3
"""Verify the connected provenance/privacy batch against the complete source articles."""
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from validate_site import PageParser, REQUIRED

ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = json.loads((ROOT / '_data/expanded_languages.json').read_text())
SLUGS = (
    'check-ai-video-without-uploading',
    'how-to-check-ai-generated-photos-videos',
    'provenance',
    'tools-newsrooms-check-ai-generated-media',
    'facebook-ai-labels-filters-generated-images',
    'when-ai-filters-change-what-happened',
    'does-emoji-protect-child-face-facebook',
    'photo-access-ai-privacy-inferences',
    'facebook-camera-roll-unposted-photos',
    'ai-training-creator-consent',
)

class Structure(HTMLParser):
    def __init__(self, raw, lang=None):
        super().__init__()
        self.events = []
        self.links = []
        self.ids = set()
        self.text = []
        self.lang = lang
        self.in_label = False
        self.feed(raw)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'small' and a.get('lang') == 'en':
            self.in_label = True
            return
        if 'id' in a:
            self.ids.add(a['id'])
        if tag == 'a':
            href = a.get('href', '')
            self.links.append(href)
            if self.lang and href.startswith(f'/{self.lang}/'):
                a['href'] = href.removeprefix(f'/{self.lang}')
            a.pop('hreflang', None)
        self.events.append(('start', tag, sorted(a.items())))

    def handle_endtag(self, tag):
        if tag == 'small' and self.in_label:
            self.in_label = False
            return
        self.events.append(('end', tag))

    def handle_data(self, text):
        if not self.in_label:
            self.text.append(text)


def main():
    for slug in SLUGS:
        original = (ROOT / 'blog' / f'{slug}.html').read_text()
        source = Structure(original.split('---', 2)[2])
        for lang in LANGUAGES:
            path = ROOT / lang / 'blog' / f'{slug}.html'
            raw = path.read_text()
            article = Structure(raw.split('---', 2)[2], lang)
            assert article.events == source.events, (lang, slug, 'changed source structure, attributes or destinations')
            assert article.text != source.text, (lang, slug, 'untranslated body')
            assert not re.search(r'href="@|id="bw\d+"', raw), (lang, slug, 'translation placeholder')
            for field in ('published_on', 'updated_on', 'source_updated_on', 'store_url', 'show_article_cta'):
                line = re.search(rf'^{field}: .+$', original, re.M)
                if line:
                    assert line[0] in raw, (lang, slug, field)
            for href in article.links:
                parsed = urlsplit(href)
                if href.startswith(f'/{lang}/'):
                    relative = parsed.path.lstrip('/') + ('index.html' if parsed.path.endswith('/') else '')
                    target = ROOT / '_site' / relative
                    assert target.is_file(), (path, href)
                    if parsed.fragment:
                        assert parsed.fragment in Structure(target.read_text()).ids, (path, href, 'missing fragment')
            if slug == 'photo-access-ai-privacy-inferences':
                assert '465' in ''.join(article.text), (lang, 'missing study sample size')
            rendered = (ROOT / '_site' / lang / 'blog' / f'{slug}.html').read_text()
            parsed = PageParser()
            parsed.feed(rendered)
            expected = f'https://bytewaveai.com/{lang}/blog/{slug}.html'
            assert parsed.lang == lang and parsed.canonicals == [expected], (lang, slug, 'page identity')
            assert parsed.h1 == 1 and parsed.main_count == 1, (lang, slug, 'landmarks')
            assert all(parsed.metas.get(key, '').strip() for key in REQUIRED), (lang, slug, 'SEO metadata')
            assert set(LANGUAGES).issubset(dict(parsed.alternates)), (lang, slug, 'language alternates')
            assert '{{' not in rendered and '{%' not in rendered, (lang, slug, 'unrendered template')
            for script in re.findall(r'<script type="application/ld\+json">(.*?)</script>', rendered, re.S):
                json.loads(script)
            assert f'href="https://bytewaveai.com/{lang}/blog/{slug}.html"' in rendered, (lang, slug, 'canonical')
    for lang in LANGUAGES:
        for relative, slug in (
            ('index.html', 'provenance'),
            ('index.html', 'tools-newsrooms-check-ai-generated-media'),
            ('about.html', 'provenance'),
            ('tutorials/check-c2pa-content-credentials/index.html', 'check-ai-video-without-uploading'),
            ('tutorials/remove-location-metadata/index.html', 'does-emoji-protect-child-face-facebook'),
        ):
            raw = (ROOT / '_site' / lang / relative).read_text()
            assert f'href="/{lang}/blog/{slug}.html' in raw, (lang, relative, 'missing localized reading link')
            assert f'href="/blog/{slug}.html' not in raw, (lang, relative, 'stale English reading link')
    print(f'Validated {len(SLUGS) * len(LANGUAGES)} complete provenance/privacy translations and incoming links.')

if __name__ == '__main__':
    main()
