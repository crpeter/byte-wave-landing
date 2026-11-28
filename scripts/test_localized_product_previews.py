#!/usr/bin/env python3
"""Check locale-specific preview media, shared music and complete language coverage."""
from html.parser import HTMLParser
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


class Previews(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.media = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'section' and attrs.get('id') == 'see-bytewave':
            self.active = True
        if not self.active:
            return
        if tag == 'video':
            self.media[attrs['id'].removeprefix('preview-')] = attrs
        if tag == 'img':
            self.media['code-your-own-effects'] = attrs

    def handle_endtag(self, tag):
        if tag == 'section':
            self.active = False


def main(rendered=None):
    rendered = Path(rendered) if rendered else ROOT / '_site'
    manifest = json.loads((ROOT / '_data/home_preview_media_localized.json').read_text())
    english = Previews()
    english.feed((rendered / 'index.html').read_text())
    locales = sorted(path.stem for path in (ROOT / '_data/i18n').iterdir() if path.is_file())
    assert set(manifest) == set(locales) - {'en'}, 'Every non-English locale must have translated preview media'
    assert 'en' not in manifest, 'English previews must keep their approved assets'
    for locale in locales:
        slug = {'en': '', 'pt-PT': 'pt', 'pt-BR': 'pt-br', 'zh-Hant': 'zh-hant'}.get(locale, locale)
        home = (rendered / slug / 'index.html').read_text()
        parsed = Previews()
        parsed.feed(home)
        assert set(parsed.media) == set(english.media), (locale, 'missing preview')
        assert all(
            parsed.media['music-wakes-the-light'].get(key) == english.media['music-wakes-the-light'].get(key)
            for key in ('data-stream', 'data-compatible', 'poster', 'width', 'height')
        ), (locale, 'music media changed')
        overrides = manifest.get(locale, {}).get('items', {})
        if locale in manifest:
            assert set(overrides) == {'edit-locally', 'code-your-own-effects'}, (locale, 'incomplete asset pair')
        for key in ('edit-locally', 'code-your-own-effects'):
            media = parsed.media[key]
            if key in overrides:
                expected = overrides[key]
                for field in ('width', 'height'):
                    assert media[field] == str(expected[field]), (locale, key, field)
                paths = [('image', 'src')] if key == 'code-your-own-effects' else [('poster', 'poster')]
                for field, attr in paths:
                    if field in expected:
                        assert media[attr] == expected[field], (locale, key, attr)
                if 'video' in expected:
                    assert f'<source src="{expected["video"]}" type="video/mp4">' in home, (locale, 'wrong video source')
                    assert f'href="{expected["video"]}"' in home, (locale, 'wrong video fallback')
                    assert 'data-stream' not in media, (locale, 'English stream inherited')
                for field in ('video', 'poster', 'image'):
                    if field in expected:
                        path = ROOT / expected[field].lstrip('/')
                        assert path.is_file() and path.stat().st_size > 1024, (locale, 'missing or pointer asset', path)
            else:
                for attr in ('src', 'poster', 'data-stream', 'data-compatible', 'width', 'height'):
                    assert media.get(attr) == english.media[key].get(attr), (locale, key, 'broken English fallback')
    print(f'Verified translated preview media in {len(manifest)} locales, plus English and shared music across all {len(locales)} homepages.')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
