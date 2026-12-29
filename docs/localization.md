# Website localization

The [ByteWave 1.3.23 release notes](https://apps.apple.com/us/app/bytewave-video-editor/id6752225642)
announce **59 app interface languages and regional variants**. The U.S. listing
showed version 1.3.23 on December 29, 2026. The count comes from the release
notes. At that check, the separate Languages field showed “English and 57 more.”
Availability varies by storefront. Caption translation depends on Apple’s supported language pairs
and downloaded resources. [Apple Intelligence availability](https://support.apple.com/en-us/121115)
also varies by device, language and region.

The homepage, tutorial directory and twelve tutorial destinations cover **40
website locales**, including both European and Brazilian Portuguese. Existing
Norwegian pages use `no` for Norwegian Bokmål (`nb`). There is no duplicate
`/nb/` tree. The app announcement adds no website routes or hreflang entries.

`_data/editor_features.json` supplies the shared product copy keyed by website
locale. The 1.3.23 release added on-device generation of editable, reusable
templates under Advanced → Templates. Generation requires Apple Intelligence.
Speed ramps were introduced in 1.3.16. The [VN listing](https://apps.apple.com/us/app/vn-photo-video-editor/id1343581380)
also describes reusable templates, beat-synced editing and speed curves.
Keep these distinctions in the localized comparison, guide and blog cards.
New translations are machine-assisted and need native-speaker review.

The 23 additional locales are listed in `_data/expanded_languages.json`.
Each has a homepage, tutorial index, Layout guide, and eleven pages under
`tutorials/`. Content uses the existing shared layouts and video assets.
The added `_data/i18n/*.json` files contain homepage copy and shared interface
strings; existing locales retain their YAML files.

Gallery, About, Press, Privacy Policy, and Free Expression / Appeals also cover
all 40 locale variants. The 23 additional locales include the full source text,
metadata, gallery descriptions, press copy controls, and policy/appeal details.
Each additional language has a complete blog index with five translated topic
sections, all 87 translated articles, and six localized tutorial cards.
The original nine guides cover:
editing without an account, the airplane-mode editing test, private editing without
cloud uploads, free video editors without watermarks, free slow-motion editing
on iPhone, location clues in photos and videos, Content Credentials privacy,
the effect of metadata removal on AI labels, and why a missing AI label does not
prove a video is real.
The two newer opinion articles cover Anthropic and democratic control, and
Google school search access. Ten further articles connect upload-free C2PA checks,
accessible media-verification tools, ByteWave signed exports, newsroom workflows,
Facebook AI labels and filters, covering children's faces before sharing,
photo-access inferences, unpublished camera-roll photos, and creator consent.
Ten more cover Facebook and TikTok feed controls, unwanted AI video, attitudes
toward AI, feed choice, ByteWave local personalization, YouTube remixing and
automatic dubbing, Google Photos edits, and TikTok generated product ads.
The next ten cover CapCut alternatives, upload privacy and availability, VN and
Meta comparisons, the broader editor comparison, keyframes and caption translation,
custom and community filters, and Metal shaders.
Ten more cover Muse privacy and its incident timeline, nonuser profiles, shared
chats, disconnecting access, Meta AI advertising signals, the Italian gallery-access
fine, Ray-Ban recordings, and the New Mexico privacy judgment.
The next ten cover Meta account suspensions, X enforcement, TikTok ownership,
Russian influence operations and geographic restrictions, Starlink, payment processors,
Adobe’s Venezuela restriction, and European technology dependence.
Ten more cover Adobe Firefly partner models, AI investment risk, Anthropic,
California’s OpenAI lawsuit, generated artist signatures and image-generation ads,
Sora, WhatsApp support instructions, YouTube likeness detection, and GTA Online analytics.
The final ten cover App Store commissions, the free-software manifesto, Gates-funded
education, Nest support, classroom AI and spelling errors, Meta’s youth-safety
settlement, the editor-first network strategy, and TikTok child-safety accountability.
This completes the current English blog article catalogue in all 23 expanded languages.
The indexes use the shared editorial catalogue and full layout, including the Meta
topic section and its 25 articles. Article, tutorial, and Meta-section links stay
in the selected language; the old partial-archive footer shortcut is removed.
Language menus and hreflang alternates list only real translations
of the current page. The sitemap discovers the new pages automatically.

The new translations are machine-assisted. Quechua in particular needs
native-speaker review before publication; structural and link checks do not
establish linguistic accuracy.

Arabic pages set `dir="rtl"`. Code and comparison-video labels keep a left-to-right
order so labels match the unchanged video halves. Thai and Khmer headings have
additional line height and normal letter spacing.

After a Jekyll build, run:

```sh
python3 scripts/validate_site.py
python3 scripts/test_expanded_languages.py
```

The expansion check also runs in the site-validation workflow. It verifies the
322 homepage/tutorial pages, metadata, tutorial destinations, disclosure presence,
translation data structure, Arabic direction and localized blog destinations.

Run `python3 scripts/test_expanded_secondary_pages.py` after building to check
the additional 115 company, policy, press, and gallery pages. It checks complete
translation data and rendered text, reciprocal language alternates, same-language
navigation, localized blog links, Arabic RTL, and the original contact links.

The secondary-page translations are machine-assisted drafts. Native-speaker
review, especially for Quechua and policy wording, remains necessary; structural
checks do not certify linguistic or legal equivalence. Source policy and press
fact dates are retained; page modification dates record the translation update.

Run `python3 scripts/test_expanded_blog_guides.py` after building to check the
23 complete blog indexes and 1863 translated articles. It checks source-complete
article structure, preserved source dates and product links, same-language
navigation, related reading and topic destinations, reciprocal language
alternates, and Arabic RTL. Slow-motion checks also retain all five steps, frame-rate
examples, and links to the localized FRC tutorial and watermark-free guide.
Privacy checks preserve source citations, localized metadata/C2PA tutorial links,
and incoming links from the private-editor guide and location-metadata tutorial.
The AI-label guide retains the source citations and study result, distinguishes
embedded credentials from visible watermarks and platform labels, and preserves
the preprint's unreviewed status and limits on generalizing its findings. Both
privacy guides and the metadata tutorial link to the translated AI-label guide.
The missing-label guide preserves the Oversight Board case, C2PA limitations,
and the preprint's 33% result for its selected sample, without generalizing it
to all social media. It and the metadata guide link to each other's translations.
The localized secondary-page suite also runs it.
Editorial source and update dates are retained rather than changed to the
translation date; commercial-interest and AI-assistance disclosures remain visible.

Run `python3 scripts/test_expanded_provenance_batch.py` after building for the
230-page connected provenance/privacy batch. This compares complete HTML
structure, attributes, source citations and dates, and checks local destinations,
fragment anchors, JSON-LD, and homepage/About/tutorial incoming links. Native
language review remains pending; structural checks do not establish linguistic
accuracy. No publication dates are reset by the translation rollout.

Run `python3 scripts/test_expanded_feed_batch.py` after building for the next
230 feed and creator-control translations. It checks complete source structure,
localized accessibility text, original publication/update/source-check dates,
company-list coverage, poll figures, internal anchors and incoming homepage/About
links. All 81 articles per expanded language remain covered by the blog suite.

Run `python3 scripts/test_expanded_editor_batch.py` after building for the
230 editor comparison and feature-guide translations. It preserves complete
comparison tables, localized accessibility labels, all instructional steps,
source dates and hardware/version figures, and the verbatim Metal code example.
It also checks homepage and related-guide links to the new translations.

Run `python3 scripts/test_expanded_muse_batch.py` after building for the
230 Meta/Muse privacy translations. It checks complete source structure and
citations, original dates, numerical facts, incident anchors and incoming links.
Links to the Meta topic section now resolve within the same language. These
structural checks do not certify translation quality.

Run `python3 scripts/test_expanded_control_batch.py` after building for the
230 platform-control translations. It checks complete source structure and citations,
original dates, numerical facts, local policy/tutorial links and incoming reading
links. Historical reporting, company responses and editorial qualifications are
translated without refreshing the source dates. Native-speaker review remains pending.

Run `python3 scripts/test_expanded_ai_batch.py` after building for the
230 AI-trust and privacy translations. It checks complete source structure, citations,
original dates, numerical facts, brand-logo metadata, local tutorial links and incoming
reading links. Company responses, allegations, historical examples and limits of the
evidence remain part of each full translation. Native-speaker review remains pending.

Run `python3 scripts/test_expanded_final_batch.py` after building for the final
230 article translations. It checks complete structure, dates, numerical facts,
localized accessibility labels, all four editor-first stages, and the intentional
English spelling examples. It verifies all 81 English blog articles are present
in each expanded language and no article links still fall back to English.
The 138 existing related-reading pages now link to the final translated articles.
Native-speaker review remains pending, especially for Quechua.

Run `python3 scripts/test_expanded_blog_hubs.py` after building to check the
23 complete blog indexes: five topic sections and 87 ordered cards per language
(81 articles and six tutorials). Tutorial titles and summaries reuse the existing
localized tutorial-hub copy. The check covers all 92 incoming Meta-section links,
localized topic labels, complete metadata, source card order, live fragment targets,
and removal of the old English-archive footer shortcut. Blog index modification
dates record this substantive expansion; article publication and update dates remain
unchanged. Native-speaker review of the new hub copy remains pending.

Run `python3 scripts/test_localized_reading_links.py` after building to check
article and tutorial links against the rendered language alternates. It rejects
English reading destinations when a translation exists, including destinations
whose source is Markdown or whose translated slug differs from English. Explicit
language-menu choices, external citations, and genuinely untranslated destinations
remain available. The secondary-page suite also runs this check.
The cleanup localizes 1,035 tutorial/gallery/blog links in the 23 expanded languages
and 39 publisher links in the private-editor guides, without changing article text
or publication, modification, or source-check dates.

The DMCA contact page now covers all 40 website locale variants. Shared contact
markup preserves the registered service provider and designated agent, mailing
address, telephone, email, and registration number exactly. Each translation keeps
the same six US notice elements and Copyright Office source links; it does not adapt
the requirements to local law. The original November 23, 2026 content date is retained.
Localized footers link to the corresponding DMCA page, and language menus, canonical
URLs, reciprocal hreflang alternates and sitemap discovery cover every variant.

Run `python3 scripts/test_localized_dmca.py` after building. It checks complete copy,
all six notice elements, exact contacts and source URLs, metadata and source dates,
RTL isolation, all language destinations and the DMCA footer link on every page.
Mutation cases reject a changed registration/email and a missing notice element.
The secondary-page suite also runs it, and its browser checks include DMCA pages.
Translations are machine-assisted; native-speaker review of legal terminology,
especially Quechua and Khmer, remains pending. Structural checks do not establish
linguistic accuracy or legal equivalence.

New articles may declare a `locales` list in `_data/blog_sections.json` when
they launch before translations. Cards without that field retain their existing
visibility in every language. Scoped cards render only in the named languages;
each visible card must have copy and an article in that language. Add complete translations and localized card copy before extending a card’s locale list.

The five December 13, 2026 Meta updates now declare all 40 website locales,
including European and Brazilian Portuguese. The rollout adds 195 complete
translations with localized titles, descriptions, source labels, related reading,
and blog cards. The catalogue now contains 87 articles and six tutorial cards
per locale; the Meta section contains 25 articles. Publication, modification,
and source-check dates remain December 13, 2026 for these five article families.
Blog hub modification dates record the new coverage. Shared layouts provide
reciprocal language alternates, language menus, metadata, disclosures, and Arabic
RTL; the sitemap discovers all 200 article variants automatically.

Run `python3 scripts/test_meta_december_translations.py` after building for this
batch, or use `--source-only` for source checks without a Jekyll build. It checks
full HTML/text-node coverage, original citations and anchors, numerical facts,
source dates, localized metadata and related links, five cards in the expected
order, reciprocal alternates, JSON-LD, disclosures, and Arabic RTL. Named months
and written-out source numbers may become digits in localized text. Translation
uses ChatGPT; structural checks do not establish native-level linguistic accuracy.
Native-speaker review remains useful, particularly for Quechua and Khmer.
