#!/usr/bin/env python3
"""Keep article reading links in the selected language when a translation exists."""
from urllib.parse import urlsplit

from validate_site import BASE, ROOT, PageParser


class ReadingPage(PageParser):
    def __init__(self, raw):
        super().__init__()
        self.in_article = False
        self.reading_links = []
        self.feed(raw)

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag == 'article':
            self.in_article = True
        if tag == 'a' and self.in_article:
            self.reading_links.append(dict(attrs).get('href', ''))

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if tag == 'article':
            self.in_article = False


def stale_links(pages):
    failures = []
    for source, page in pages.items():
        if page.lang == 'en':
            continue
        for href in page.reading_links:
            parts = urlsplit(href)
            if (parts.netloc and parts.netloc != urlsplit(BASE).netloc
                    or parts.scheme not in ('', 'http', 'https')
                    or not parts.path.startswith('/')):
                continue
            target = pages.get(BASE + parts.path)
            if target is None or target.lang != 'en':
                continue
            local = dict(target.alternates).get(page.lang)
            if local and local != BASE + parts.path:
                failures.append((source, href, local))
    return failures


def check_detection():
    # Use alternate URLs, including translated slugs, rather than guessing paths
    # from .html source filenames: many tutorial sources are Markdown.
    english = ReadingPage('''<html lang="en">
      <link rel="alternate" hreflang="fr" href="https://bytewaveai.com/fr/guide/">
      <article><a href="/tutorials/example/">English reading link</a></article>''')
    french = ReadingPage('''<html lang="fr">
      <nav><a href="/tutorials/example/" hreflang="en">English</a></nav>
      <article><a href="/fr/guide/">Local guide</a>
      <a href="/english-only.html" hreflang="en">English-only resource</a>
      <a href="https://example.org/tutorials/example/">Source</a>
      <a href="#section">Section</a></article>''')
    pages = {BASE + '/tutorials/example/': english, BASE + '/fr/article.html': french,
             BASE + '/english-only.html': ReadingPage('<html lang="en">')}
    assert not stale_links(pages), 'Keep language menus, citations and genuine fallbacks'
    french.reading_links.extend(['/tutorials/example/', BASE + '/tutorials/example/?from=article#step'])
    assert stale_links(pages) == [
        (BASE + '/fr/article.html', href, BASE + '/fr/guide/')
        for href in french.reading_links[-2:]
    ], 'Detect both relative and absolute English links with translated counterparts'


def main():
    check_detection()
    pages = {}
    for path in ROOT.rglob('*.html'):
        page = ReadingPage(path.read_text())
        if (len(page.canonicals) == 1 and 'refresh' not in page.metas
                and 'noindex' not in page.metas.get('robots', '').lower()):
            pages[page.canonicals[0]] = page
    assert pages, 'Build the site before checking reading links'
    failures = stale_links(pages)
    assert not failures, (f'{len(failures)} English reading links have translations', failures[:10])
    count = sum(page.lang != 'en' and bool(page.reading_links) for page in pages.values())
    print(f'Validated same-language reading links across {count} translated pages; language menus and English-only destinations remain available.')


if __name__ == '__main__':
    main()
