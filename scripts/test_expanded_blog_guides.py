#!/usr/bin/env python3
"""Check article coverage and navigation in the expanded-language blog indexes."""
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

SOURCE = Path(__file__).resolve().parents[1]
SITE = SOURCE / '_site'
LANGUAGES = json.loads((SOURCE / '_data/expanded_languages.json').read_text())
SLUGS = (
    'whatsapp-twin-ai-restrictions',
    'tiktok-privacy-settlement-trump-arch',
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
    'adobe-firefly-partner-models-creative-control',
    'ai-investment-oracle-fed-hedge-fund-risk',
    'anthropic-claude-public-trust',
    'california-openai-agent-testing-lawsuit',
    'chatgpt-fake-artist-signatures',
    'chatgpt-image-generation-ads',
    'openai-sora-deepfakes-public-trust',
    'whatsapp-ai-support-hidden-instructions',
    'youtube-likeness-detection-privacy',
    'gta-online-anger-scores-player-privacy',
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
    'meta-muse-ai-privacy-concerns',
    'meta-muse-privacy-security',
    'meta-muse-privacy-security-incidents',
    'meta-muse-profiles-people-who-never-signed-up',
    'meta-muse-shared-chats-exposed',
    'disconnect-meta-muse',
    'meta-ai-chats-feed-ads-personalization',
    'meta-italy-facebook-camera-roll-fine',
    'meta-ray-ban-glasses-unwanted-recordings',
    'meta-25-billion-privacy-judgment',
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
    'anthropic-tegmark-democratic-control',
    'google-schools-ai-search-access',
    'edit-videos-no-account-iphone',
    'offline-video-editor-airplane-mode-test',
    'best-free-video-editor-no-watermark',
    'slow-motion-video-iphone-free',
    'can-photos-videos-reveal-your-address',
    'content-credentials-privacy',
    'does-removing-metadata-remove-ai-labels',
    'no-ai-label-does-not-mean-real',
)
PRIVATE_SLUG = 'best-video-editor-privacy-no-upload'


class Article(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.counts = Counter()
        self.links = []
        self.text = []
        self.feed(raw)

    def handle_starttag(self, tag, attrs):
        self.counts[tag] += 1
        if tag == 'a':
            self.links.append(dict(attrs))

    def handle_data(self, text):
        self.text.append(text)


def body(path):
    return path.read_text().split('---', 2)[2]


def reference_source(slug):
    if slug == 'disconnect-meta-muse':
        # Expanded-language editions have not received the four-locale refresh.
        return json.loads((SOURCE / 'scripts/fixtures/disconnect-meta-muse-2026-10-01.json').read_text())['source']
    return (SOURCE / 'blog' / f'{slug}.html').read_text()


def main():
    english = {slug: Article(reference_source(slug).split('---', 2)[2]) for slug in SLUGS}
    original_guide = (SITE / 'blog' / f'{PRIVATE_SLUG}.html').read_text()
    guide_reference = Article(re.search(r'<article\b[^>]*>(.*?)</article>', original_guide, re.S)[1])
    for lang in LANGUAGES:
        data = json.loads((SOURCE / '_data/blog_index' / f'{lang}.json').read_text())
        urls = {f'/{lang}/blog/{slug}.html' for slug in (*SLUGS, PRIVATE_SLUG)}
        assert not data.get('starter'), lang
        catalog = json.loads((SOURCE / '_data/blog_sections.json').read_text())
        expected_cards = {card['href'] for cards in catalog.values() for card in cards if 'locales' not in card or lang in card['locales']}
        assert set(data['cards']) == expected_cards, lang
        expected_urls = {f'/{lang}{url}' for url in expected_cards}
        index = (SITE / lang / 'blog/index.html').read_text()
        cards = re.findall(r'<a\b[^>]*class="post-card"[^>]*>.*?</a>', index, re.S)
        assert len(cards) == len(expected_cards), (lang, 'blank or extra archive cards')
        assert {Article(card).links[0]['href'] for card in cards} == expected_urls, lang
        assert all(f'hreflang="{lang}"' in card for card in cards), lang
        for card in cards:
            assert re.search(r'<h3>\S.*?</h3>', card, re.S), lang
            assert re.search(r'<p>\S.*?</p>', card, re.S), lang
        assert 'href="/blog/" hreflang="en"' not in index, (lang, 'obsolete English archive shortcut')
        assert f'href="/{lang}/tutorials/"' in index, lang
        assert '{{' not in index and '{%' not in index, lang
        for relative in ['index.html', 'tutorials/check-c2pa-content-credentials/index.html']:
            raw = (SITE / lang / relative).read_text()
            assert f'href="/{lang}/blog/"' in raw, (lang, relative, 'local blog navigation')
            assert 'href="/blog/" hreflang="en"' not in raw, (lang, relative, 'obsolete English archive shortcut')
            # The new index must not redirect links to untranslated articles.
            for link in Article(raw).links:
                href = link.get('href', '')
                if href.startswith(f'/{lang}/blog/'):
                    target = urlsplit(href).path
                    assert target == f'/{lang}/blog/' or target in urls, (lang, href)
        for slug in SLUGS:
            source = SOURCE / lang / 'blog' / f'{slug}.html'
            translated = Article(body(source))
            for tag in ('p', 'h2', 'h3', 'li', 'ol', 'ul', 'strong', 'a'):
                assert translated.counts[tag] == english[slug].counts[tag], (lang, slug, tag, 'incomplete body')
            assert translated.text != english[slug].text, (lang, slug, 'English body')
            raw = (SITE / lang / 'blog' / f'{slug}.html').read_text()
            assert '{{' not in raw and '{%' not in raw, (lang, slug)
            assert '@privacy' not in raw and 'href="@' not in raw, (lang, slug)
            article = Article(re.search(r'<article\b[^>]*>(.*?)</article>', raw, re.S)[1])
            for link in article.links:
                href = link.get('href', '')
                if href.startswith('/blog/'):
                    assert link.get('hreflang') == 'en', (lang, href)
                    assert re.search(re.escape(f'href="{href}"') + r'[^>]*>.*?</a>\s*<small lang="en">\(English\)</small>', raw, re.S), (lang, href, 'unlabelled English fallback')
                if href.startswith(f'/{lang}/'):
                    path = urlsplit(href).path
                    assert (SITE / (path.lstrip('/') + ('index.html' if path.endswith('/') else ''))).is_file(), (lang, href)
            for other in LANGUAGES:
                assert f'hreflang="{other}" href="https://bytewaveai.com/{other}/blog/{slug}.html"' in raw, (lang, other)
            for field in ('published_on', 'updated_on', 'source_updated_on', 'sources_checked_on'):
                match = re.search(rf'^{field}: (.+)$', reference_source(slug), re.M)
                if match:
                    assert f'{field}: {match[1]}' in source.read_text(), (lang, slug, 'changed source date')
            if lang == 'ar':
                assert 'dir="rtl"' in raw.split('<head>')[0], slug
            if slug == 'anthropic-tegmark-democratic-control':
                assert [a['href'] for a in translated.links if a['href'].startswith('https://')] == [
                    a['href'] for a in english[slug].links if a['href'].startswith('https://')
                ], (lang, slug, 'changed source citations')
                assert '50' in ''.join(translated.text), (lang, slug, 'missing study figure')
            if slug == 'google-schools-ai-search-access':
                assert {a['href'] for a in translated.links if a['href'].startswith('https://')} == {
                    a['href'] for a in english[slug].links if a['href'].startswith('https://')
                }, (lang, slug, 'changed source citation')
                assert f'/{lang}/blog/keep-ai-out-of-the-classroom.html' in {a['href'] for a in translated.links}, (lang, 'missing related reading')
            if slug in ('can-photos-videos-reveal-your-address', 'content-credentials-privacy'):
                assert {a['href'] for a in translated.links if a['href'].startswith('https://')} == {
                    a['href'] for a in english[slug].links if a['href'].startswith('https://')
                }, (lang, slug, 'changed source citation')
                article_links = {a.get('href') for a in article.links}
                assert f'/{lang}/tutorials/remove-location-metadata/' in article_links, (lang, slug, 'English metadata tutorial')
                assert f'/{lang}/blog/does-removing-metadata-remove-ai-labels.html' in article_links, (lang, slug, 'missing localized origin-evidence caution')
                assert '/blog/does-removing-metadata-remove-ai-labels.html' not in article_links, (lang, slug, 'stale English origin-evidence caution')
                if slug == 'content-credentials-privacy':
                    assert f'/{lang}/tutorials/check-c2pa-content-credentials/' in article_links, (lang, 'English C2PA tutorial')
                else:
                    for relative in ('tutorials/remove-location-metadata/index.html', f'blog/{PRIVATE_SLUG}.html'):
                        incoming = (SITE / lang / relative).read_text()
                        assert f'href="/{lang}/blog/{slug}.html"' in incoming, (lang, relative, 'missing localized privacy article')
                        assert f'href="/blog/{slug}.html"' not in incoming, (lang, relative, 'stale English privacy article')
            if slug == 'does-removing-metadata-remove-ai-labels':
                assert {a['href'] for a in translated.links if a['href'].startswith('https://')} == {
                    a['href'] for a in english[slug].links if a['href'].startswith('https://')
                }, (lang, slug, 'changed source citation')
                assert '61%' in re.sub(r'\s+', '', ''.join(translated.text)), (lang, 'changed study result')
                article_links = {a.get('href') for a in article.links}
                for target in ('tutorials/remove-location-metadata/', 'tutorials/check-c2pa-content-credentials/', 'blog/can-photos-videos-reveal-your-address.html'):
                    assert f'/{lang}/{target}' in article_links, (lang, slug, 'English related destination', target)
                assert f'/{lang}/blog/no-ai-label-does-not-mean-real.html' in article_links, (lang, 'missing localized evidence caution')
                assert '/blog/no-ai-label-does-not-mean-real.html' not in article_links, (lang, 'stale English evidence caution')
                incoming = (SITE / lang / 'tutorials/remove-location-metadata/index.html').read_text()
                assert f'href="/{lang}/blog/{slug}.html"' in incoming, (lang, 'missing localized metadata tutorial link')
                assert f'href="/blog/{slug}.html"' not in incoming, (lang, 'stale English metadata tutorial link')
            if slug == 'no-ai-label-does-not-mean-real':
                assert {a['href'] for a in translated.links if a['href'].startswith('https://')} == {
                    a['href'] for a in english[slug].links if a['href'].startswith('https://')
                }, (lang, slug, 'changed source citation')
                assert '33%' in re.sub(r'\s+', '', ''.join(translated.text)), (lang, 'changed selected-sample result')
                article_links = {a.get('href') for a in article.links}
                assert f'/{lang}/tutorials/check-c2pa-content-credentials/' in article_links, (lang, 'English C2PA tutorial')
                assert f'/{lang}/blog/does-removing-metadata-remove-ai-labels.html' in article_links, (lang, 'English metadata guide')
                assert f'/{lang}/blog/check-ai-video-without-uploading.html' in article_links, (lang, 'missing localized related guide')
                assert '/blog/check-ai-video-without-uploading.html' not in article_links, (lang, 'stale English related guide')
            if slug == 'slow-motion-video-iphone-free':
                assert len(re.findall(r'<div class="step">', body(source))) == 5, (lang, 'missing slow-motion step')
                assert translated.counts['div'] == english[slug].counts['div'], (lang, 'incomplete step/callout structure')
                for value in ('120', '240', '30', '15', 'FRC'):
                    assert value in ''.join(translated.text), (lang, 'missing frame-rate guidance', value)
                article_links = {a.get('href') for a in article.links}
                for target in ('tutorials/frame-rate-conversion/', 'blog/best-free-video-editor-no-watermark.html', '#download'):
                    assert f'/{lang}/{target}' in article_links, (lang, 'English related destination', target)
                assert f'/{lang}/blog/video-editing-app-comparison-2026.html' in article_links, (lang, 'missing localized comparison')
                assert '/blog/video-editing-app-comparison-2026.html' not in article_links, (lang, 'stale comparison fallback')
            if slug == 'best-free-video-editor-no-watermark':
                assert {a['href'] for a in translated.links if a['href'].startswith('https://')} == {
                    a['href'] for a in english[slug].links if a['href'].startswith('https://')
                }, (lang, 'changed external product link')
                article_links = {a.get('href') for a in article.links}
                assert f'/{lang}/privacy.html' in article_links, (lang, 'English privacy-policy link')
                assert f'/{lang}/#download' in article_links, (lang, 'English download destination')
                incoming = (SITE / lang / 'blog/edit-videos-no-account-iphone.html').read_text()
                assert f'href="/{lang}/blog/{slug}.html"' in incoming, (lang, 'missing related-guide link')
                assert f'href="/blog/{slug}.html"' not in incoming, (lang, 'stale English related-guide link')
        guide_source = (SOURCE / lang / 'blog' / f'{PRIVATE_SLUG}.html').read_text()
        guide = (SITE / lang / 'blog' / f'{PRIVATE_SLUG}.html').read_text()
        guide_article = Article(re.search(r'<article\b[^>]*>(.*?)</article>', guide, re.S)[1])
        for tag in ('h1', 'h2', 'h3', 'p', 'a'):
            assert guide_article.counts[tag] == guide_reference.counts[tag], (lang, 'incomplete private guide', tag)
        assert guide_article.text != guide_reference.text, (lang, 'English private guide')
        assert '{{' not in guide and '{%' not in guide and 'href="@' not in guide, lang
        for date in ('published_on: "2026-04-26"', 'updated_on: "2026-11-29"'):
            assert date in guide_source, (lang, 'changed private-guide source date')
        guide_links = {a.get('href') for a in guide_article.links}
        for target in ('edit-videos-no-account-iphone', 'offline-video-editor-airplane-mode-test'):
            assert f'/{lang}/blog/{target}.html' in guide_links, (lang, target)
        assert f'/{lang}/tutorials/remove-location-metadata/' in guide_links, lang
        for link in guide_article.links:
            href = link.get('href', '')
            if href.startswith('/blog/'):
                assert link.get('hreflang') == 'en', (lang, href)
                assert re.search(re.escape(f'href="{href}"') + r'[^>]*>.*?</a>\s*<small lang="en">\(English\)</small>', guide, re.S), (lang, href)
        for relative in ('index.html', 'blog/edit-videos-no-account-iphone.html'):
            incoming = (SITE / lang / relative).read_text()
            assert f'href="/{lang}/blog/{PRIVATE_SLUG}.html"' in incoming, (lang, relative, 'private guide is not discoverable')
            assert f'href="/blog/{PRIVATE_SLUG}.html"' not in incoming, (lang, relative, 'stale English private-guide link')
        for other in LANGUAGES:
            assert f'hreflang="{other}" href="https://bytewaveai.com/{other}/blog/{PRIVATE_SLUG}.html"' in guide, (lang, other)
        if lang == 'ar':
            assert 'dir="rtl"' in guide.split('<head>')[0], 'Arabic private guide'
            assert 'dir="rtl"' in index.split('<head>')[0], 'Arabic blog index'
    print(f'Validated {len(LANGUAGES)} complete blog indexes and {len(LANGUAGES)*(len(SLUGS)+1)} complete articles, links, dates and RTL.')


if __name__ == '__main__':
    main()
