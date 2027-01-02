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
    shared = {'edit-locally', 'music-wakes-the-light', 'code-your-own-effects'}
    assert set(english.media) == shared | {'templates'}, 'English feature grid must include Templates'
    templates = english.media['templates']
    template_path = '/assets/landing/product-previews/en/templates'
    assert (templates['width'], templates['height']) == ('720', '1418')
    assert templates['poster'] == template_path + '.jpg' and templates['preload'] == 'none'
    assert 'data-bw-player' in templates and 'playsinline' in templates
    for extension in ('.jpg', '.mp4'):
        asset = ROOT / (template_path[1:] + extension)
        assert asset.is_file() and asset.stat().st_size > 1024, ('missing Templates media', asset)
    thumbnail = '/assets/landing/bytewave-editor-tools.png'
    assert (ROOT / thumbnail[1:]).stat().st_size > 1024, 'missing English search thumbnail'
    locales = sorted(path.stem for path in (ROOT / '_data/i18n').iterdir() if path.is_file())
    assert set(manifest) == set(locales) - {'en'}, 'Every non-English locale must have translated preview media'
    assert 'en' not in manifest, 'English previews must keep their approved assets'
    for locale in locales:
        slug = {'en': '', 'pt-PT': 'pt', 'pt-BR': 'pt-br', 'zh-Hant': 'zh-hant'}.get(locale, locale)
        home = (rendered / slug / 'index.html').read_text()
        parsed = Previews()
        parsed.feed(home)
        if locale == 'en':
            assert f'"primaryImageOfPage": "https://bytewaveai.com{thumbnail}"' in home
            assert f'<source src="{template_path}.mp4" type="video/mp4">' in home, 'wrong Templates video'
            assert f'href="{template_path}.mp4"' in home, 'missing Templates fallback'
            assert 'product-previews--features' in home and 'preview-upcoming' in home
        else:
            assert thumbnail not in home, (locale, 'English search thumbnail leaked')
            assert set(parsed.media) == shared, (locale, 'unexpected preview set')
            assert 'product-previews--features' not in home and 'preview-upcoming' not in home, locale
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
