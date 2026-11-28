# Localized homepage preview sources

Run from the website checkout on the Mac containing the App Store renders:

```sh
git lfs install
python3 source-assets/localized-product-previews/collect.py
open source-assets/localized-product-previews
```

The collector copies only translated iPhone Edit locally videos from
`preview-refresh/output/brightness-proof/videos/iphone/<locale>/2.mp4`
and effects screenshots from
`preview-refresh/output/app-store-ready/<locale>/iphone-large/screenshots/06-code-your-own-effects.png`.
Its default project location is `~/Documents/Projects/bytewave-appstore`.
Use `--source /path/to/preview-refresh/output` for another location or
`--dry-run` to list copies without writing them.

Files are organized under their original App Store locale names:

- `<locale>/edit-locally.mp4`
- `<locale>/code-your-own-effects.png`

English sources are skipped. Missing assets are reported; available files are
still collected. Identical existing files are skipped; different existing files
are never overwritten. Originals are not changed or re-encoded.

Upload after reviewing the collection:

```sh
git add source-assets/localized-product-previews
git commit -m "Upload translated product preview sources"
git push
```

MP4 and PNG sources use Git LFS. This folder is already excluded from Jekyll via
the existing `source-assets` exclusion. Uploading these sources does not change
the live site. Edit locally sources are already brightness corrected SDR Rec.709.

## Web preparation

Run `python3 source-assets/localized-product-previews/render-web.py` manually with
FFmpeg and FFprobe installed. This is not part of GitHub Actions or the site build.
It generates the web assets and `_data/home_preview_media_localized.json`.

Each 30-second video becomes a 720 × 1560 H.264 MP4, CRF 20, with a 2400 kb/s
video ceiling, fast-start headers and the original AAC audio copied unchanged.
The original frame rate and SDR Rec.709 metadata are retained. There is no tone
mapping, brightness/saturation adjustment, crop or trim. The poster is the source
frame at one second. Effects screenshots are copied byte for byte at 1320 × 2868.
The template retains the source aspect ratios and uses native MP4 playback with
the existing shared player's recovery and open-video fallback. No duplicate HLS
copy is generated for these short localized videos.

The 27 uploaded locale folders provide 26 site locales. `ar-SA`, `de-DE`, `es-ES`,
`fr-FR`, `nl-NL` and `sl-SI` map to `ar`, `de`, `es`, `fr`, `nl` and `sl`; other
mapped locale codes retain their names. Both Portuguese variants remain separate.
The site has one Spanish page, which uses `es-ES`; `es-MX` is retained as a source
without generating an unused web copy.

English keeps its existing media. The 13 site locales without supplied assets
(`bg`, `bs`, `et`, `ha`, `is`, `km`, `lt`, `lv`, `mk`, `qu`, `sq`, `sw`, `yo`)
fall back to English media with their translated page copy. Only the first and
third panels are overridden. The approved text-free music video, its poster,
color conversion and ending credit remain shared across all 40 homepages.
