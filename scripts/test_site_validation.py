#!/usr/bin/env python3
"""Make sure the approved content gates reject realistic regressions."""
import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
import validate_site


class LanguageAlternatesTests(unittest.TestCase):
    article = '/blog/meta-scam-ads-eu-findings.html'
    url = validate_site.BASE + article

    def fixture(self, locales=('en',)):
        urls = {lang: validate_site.BASE + ('' if lang == 'en' else '/' + validate_site.locale_slug(lang)) + self.article
                for lang in locales}
        versions = dict(urls)
        for alias, lang in validate_site.REGION_ALIASES.items():
            if lang in urls:
                versions[alias] = urls[lang]
        versions['x-default'] = urls['en']
        pages = {}
        for lang, url in urls.items():
            page = validate_site.PageParser()
            page.feed(f'<html lang="{lang}">' + ''.join(
                f'<link rel="alternate" hreflang="{key}" href="{target}">'
                for key, target in versions.items()) + ''.join(
                f'<a href="{target.removeprefix(validate_site.BASE)}">Language</a>'
                for target in urls.values()))
            pages[url] = page
        return pages, {self.article: set(locales)}

    def check(self, pages, scopes, url=None, relative=None):
        url = url or self.url
        return validate_site.validate_language_alternates(
            url, pages[url], relative or Path(url.removeprefix(validate_site.BASE).lstrip('/')),
            pages, scopes)

    def test_explicit_english_only_article_scope(self):
        pages, scopes = self.fixture()
        self.assertEqual(self.check(pages, scopes), [])

    def test_article_uses_every_locale_in_its_catalogue_scope(self):
        locales = validate_site.BLOG_LOCALE_SCOPES[self.article]
        pages, _ = self.fixture(tuple(sorted(locales)))
        self.assertEqual(self.check(pages, validate_site.BLOG_LOCALE_SCOPES), [])

    def test_added_translation_requires_matching_regional_alias_and_reciprocity(self):
        pages, scopes = self.fixture(('en', 'fr'))
        for url in pages:
            self.assertEqual(self.check(pages, scopes, url), [])
        for page in pages.values():
            page.alternates = [(lang, url) for lang, url in page.alternates if lang != 'fr-FR']
        self.assertTrue(any('missing or incorrect' in e for e in self.check(pages, scopes)))

    def test_scoped_article_still_requires_english_aliases(self):
        pages, scopes = self.fixture()
        pages[self.url].alternates = [(lang, url) for lang, url in pages[self.url].alternates if lang != 'en-GB']
        self.assertTrue(any('missing or incorrect' in e for e in self.check(pages, scopes)))

    def test_scoped_article_cannot_drop_all_alternates(self):
        pages, scopes = self.fixture()
        pages[self.url].alternates = []
        self.assertTrue(any('missing or incorrect' in e for e in self.check(pages, scopes)))

    def test_duplicate_alternates_are_rejected(self):
        pages, scopes = self.fixture()
        pages[self.url].alternates.append(('en', self.url))
        self.assertTrue(any('missing or incorrect' in e for e in self.check(pages, scopes)))

    def test_wrong_default_is_rejected(self):
        pages, scopes = self.fixture()
        pages[self.url].alternates = [(lang, self.url + '/wrong' if lang == 'x-default' else url)
                                       for lang, url in pages[self.url].alternates]
        self.assertTrue(any('missing or incorrect' in e for e in self.check(pages, scopes)))

    def test_missing_translated_page_is_rejected(self):
        pages, scopes = self.fixture(('en', 'fr'))
        del pages[validate_site.BASE + '/fr' + self.article]
        self.assertTrue(any('missing reciprocal fr' in e for e in self.check(pages, scopes)))

    def test_nonreciprocal_translation_is_rejected(self):
        pages, scopes = self.fixture(('en', 'fr'))
        pages[validate_site.BASE + '/fr' + self.article].alternates.pop()
        self.assertTrue(any('missing reciprocal fr' in e for e in self.check(pages, scopes)))

    def test_missing_visible_language_switch_is_rejected(self):
        pages, scopes = self.fixture(('en', 'fr'))
        pages[self.url].links = []
        self.assertTrue(any('missing visible switch to fr' in e for e in self.check(pages, scopes)))

    def test_unscoped_articles_keep_existing_locale_requirements(self):
        pages, _ = self.fixture()
        self.assertTrue(any('missing or incorrect' in e for e in self.check(pages, {})))
        pages, _ = self.fixture(tuple(sorted(validate_site.SITE_LOCALES)))
        self.assertEqual(self.check(pages, {}), [])

    def test_homepage_still_requires_expanded_languages(self):
        pages, _ = self.fixture(tuple(sorted(validate_site.SITE_LOCALES)))
        self.assertTrue(any('missing or incorrect' in e
                            for e in self.check(pages, {}, relative=Path('index.html'))))


result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(LanguageAlternatesTests))
if not result.wasSuccessful():
    sys.exit(1)
if '--alternates-only' in sys.argv:
    sys.exit(0)

root = validate_site.ROOT
with tempfile.TemporaryDirectory() as folder:
    fixture = Path(folder)
    for p in root.iterdir():
        if p.name == '.git': continue
        if p.name == 'assets': (fixture / p.name).symlink_to(p, target_is_directory=True)
        elif p.is_dir(): shutil.copytree(p, fixture / p.name)
        else: shutil.copy2(p, fixture / p.name)
    shutil.copy2(validate_site.SOURCE_ROOT / "_config.yml", fixture / "_config.yml")
    validate_site.ROOT = fixture
    def run():
        output = io.StringIO()
        with contextlib.redirect_stdout(output): result = validate_site.main(fixture / "_config.yml")
        return result, output.getvalue()
    assert run()[0] == 0
    cases = [
        ('es/blog/editor-de-video-sin-subir-archivos.html', 'generado con un modelo de lenguaje de IA (LLM)', 'editado', 'disclosure must explicitly identify'),
        ('es/index.html', 'hreflang="en" href="https://bytewaveai.com/"', 'hreflang="en" href="https://bytewaveai.com/es/"', 'missing reciprocal'),
        ('fr/blog/editeur-video-prive-sans-cloud.html', 'texte généré à l’aide d’un modèle de langage', 'texte écrit à la main', 'disclosure must explicitly identify'),
        ('fr/index.html', 'hreflang="en" href="https://bytewaveai.com/"', 'hreflang="en" href="https://bytewaveai.com/fr/"', 'missing reciprocal'),
        ('pt-br/index.html', 'Seus vídeos ficam no seu dispositivo', 'Seus vídeos ficam nseu dispositivo', 'malformed Brazilian Portuguese copy'),
        ('ja/index.html', 'hreflang="en" href="https://bytewaveai.com/"', 'hreflang="en" href="https://bytewaveai.com/ja/"', 'missing reciprocal'),
        ('pt-br/blog/editor-video-privado-sem-nuvem.html', 'modelo de linguagem', 'texto editado', 'disclosure must explicitly identify'),
        ('zh-hant/blog/private-video-editor-no-cloud.html', '語言模型', '一般文字', 'disclosure must explicitly identify'),
        ('tutorials/frame-rate-conversion/index.html', 'class="disclosure ai-disclosure"', 'class="disclosure"', 'expected one visible AI disclosure'),
        ('blog/provenance.html', '"dateModified": "2026-10-18"', '"dateModified": "2026-01-01"', 'disagrees with sitemap'),
        ('about.html', '<a href="/free-expression.html">Free expression</a>', '', 'missing shared footer links'),
        ('pt-br/about.html', 'hreflang="en" href="https://bytewaveai.com/about.html"', 'hreflang="en" href="https://bytewaveai.com/pt-br/about.html"', 'missing reciprocal'),
        ('de/privacy.html', 'hreflang="en" href="https://bytewaveai.com/privacy.html"', 'hreflang="en" href="https://bytewaveai.com/de/privacy.html"', 'missing reciprocal'),
        ('ja/free-expression.html', 'hreflang="en" href="https://bytewaveai.com/free-expression.html"', 'hreflang="en" href="https://bytewaveai.com/ja/free-expression.html"', 'missing reciprocal'),
        ('_config.yml', 'assets/videos/layout/warped-sunset/*', 'assets/videos/layout/warped-sunset', 'linked resource excluded from publication'),
        ('gallery/index.html', 'poster="/assets/videos/layout/warped-sunset-4k/poster.jpg"', 'poster="/assets/videos/layout/warped-sunset-4k/missing.jpg"', 'broken link /assets/videos/layout/warped-sunset-4k/missing.jpg'),
        ('gallery/index.html', 'data-stream="/assets/videos/layout/warped-sunset-4k/original.m3u8"', 'data-stream="/assets/videos/layout/warped-sunset-4k/missing.m3u8"', 'broken link /assets/videos/layout/warped-sunset-4k/missing.m3u8'),
        ('ar/about.html', 'href="/ar/privacy.html"', 'href="/privacy.html"', 'missing shared footer links'),
        ('ar/index.html', 'href="/ar/blog/"', 'href="/blog/"', 'missing shared footer links'),
        ('ar/index.html', 'href="/ar/dmca.html"', 'href="/dmca.html"', 'missing shared footer links'),
        ('ar/tutorials/animated-captions/index.html', '(LLM)', '(edited)', 'disclosure must explicitly identify'),
    ]
    def title_tag(name):
        return '<title>' + (fixture / name).read_text().split('<title>', 1)[1].split('</title>', 1)[0] + '</title>'
    cases.append(('ar/tutorials/animated-captions/index.html',
                  title_tag('ar/tutorials/animated-captions/index.html'),
                  title_tag('ar/index.html'), 'duplicate title'))
    for name, before, after, message in cases:
        p = fixture / name; original = p.read_text(); assert before in original
        p.write_text(original.replace(before, after))
        result, output = run()
        assert result == 1 and message in output, (name, output)
        p.write_text(original)
    validate_site.ROOT = root
print('Site gates reject content regressions, excluded resources, missing posters, and missing video streams.')
