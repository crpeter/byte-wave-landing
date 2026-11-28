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
the live site. A follow-up will generate web media and localized posters, map
App Store locales to site locales, and select the corresponding first and third
previews. Keep the approved text-free music video shared. Edit locally sources
are already brightness corrected; preserve their SDR color metadata.
