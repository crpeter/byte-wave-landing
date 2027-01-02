# English homepage product previews

These English assets are the defaults for the homepage previews. The Layout and effects panels use localized media when supplied in `_data/home_preview_media_localized.json`; otherwise they retain these English assets with translated headings, captions, image descriptions and player labels. The text-free music video remains shared.

| Source upload | Website asset | Use |
| --- | --- | --- |
| `2.mp4` | `edit-locally.mp4` | English Edit locally preview, supplied for the brightness-corrected version |
| `source-assets/music-wakes-the-light/BBF59C2D-705B-43B1-A19D-05F31195F936-stamped.MOV` | `music-wakes-the-light-gamut.mp4` | Full 2:59 English Music wakes the light preview, including the supplied ending credit |
| `06-code-your-own-effects.png` | `code-your-own-effects.png` | Original effects screenshot; no effects video supplied yet |

## Templates

The English-only demo uses the full 11.67-second Templates recording. The 720 × 1418 H.264 MP4 is 30 fps SDR Rec.709 with fast-start headers. The silent audio track and recording metadata were removed. The poster comes from 00:00:10, after Frost Line Passage appears.

## Edit locally

The HLS version retains the original H.264 video and AAC audio, 886 × 1920 resolution, frame rate and Rec.709 metadata. It was packaged with stream copy. Its 4-second fragmented-MP4 segments use `split_by_time` and are not advertised as independent.

The standalone MP4 is 720 × 1560, H.264 CRF 20, maximum video rate 2400 kb/s, original AAC audio, Rec.709 metadata and fast-start headers. No tone mapping or brightness adjustment was applied. Its poster is the original frame at 00:00:01. The effects PNG is unchanged.

## Music wakes the light

The full uploaded source is 1080 × 1920, 10-bit HEVC HLG, with Display P3 primaries and BT.2020 non-constant-luminance matrix metadata. The primary HLS stream is **720 × 1280 H.264 SDR Rec.709**, 30 fps, CRF 20 with a 2400 kb/s ceiling. The compatibility-only MP4 is 360 × 640, 30 fps, CRF 23 with a 330 kb/s ceiling to fit the upload connector’s 16 MiB request limit. The MP4 has fast-start headers. Both copy the original AAC audio without changing its level. Duration is approximately 179.32 seconds. No crop or trim is applied; the supplied ending credit remains part of the video. The source is retained in Git LFS and excluded from the published site.

Color conversion uses libplacebo's Hable tone mapping with **perceptual gamut mapping** to SDR Rec.709. The earlier App Store CPU recipe used `desat=0` and a direct P3-to-709 matrix conversion; it retained excessively saturated magenta/cyan in this HDR globe. The replacement compresses colors into the SDR gamut instead of hard-clipping them. It reads the source's Display P3 primaries, HLG transfer and BT.2020 matrix independently. Peak detection and contrast recovery are disabled, so the conversion stays fixed as the globe pulses. No global saturation, brightness or contrast adjustment is added.

The exact filter, producing the 720 × 1280 primary stream, is:

```text
zscale=w=720:h=1280,libplacebo=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv:tonemapping=hable:gamut_mode=perceptual:peak_detect=0:contrast_recovery=0,format=yuv420p,fps=30
```

Run `bash source-assets/music-wakes-the-light/render-web.sh` to reproduce both encodes, the HLS package and poster. It requires FFmpeg with libplacebo and a Vulkan device; a software Vulkan implementation also works. This runs only when replacing the media, never in GitHub Actions or the Jekyll build.
The HLS stream packages the 2400 kb/s encode into 4-second fragmented-MP4 segments, with a keyframe at each segment boundary. Its playlist advertises independent segments. The poster comes from that encode at 00:00:05. The converted 720 × 1280 frames are split before encoding; one branch is resized to 360 × 640 for the fallback, both at 30 fps. The fallback is not re-encoded from the HLS copy. The primary stream retains its higher resolution and bitrate. New `music-wakes-the-light-gamut` filenames prevent reusing cached media from the previous color conversion.

The final five seconds credit **“Helios” by Scott Buckley, released under CC BY 4.0**, including the track and license URLs. See [track](https://www.scottbuckley.com.au/library/helios/), [license](https://creativecommons.org/licenses/by/4.0/) and `source-assets/music-wakes-the-light/credit.yml`. This web conversion copies the supplied audio unchanged; it does not assume the edits used in the earlier preview.

The page initially loads posters, with video loading on play. Playback starts muted; sound and playback use the video player’s built-in controls. The open-video fallback link appears only if playback fails, or when JavaScript is unavailable. The existing shared video player pauses other videos when one starts playing.

## Copy and layout

The section heading is:

**Edit on your device.**

There is no repeated “Make something real” heading or explanatory paragraph.

Localized copy lives in `_data/home_previews/`, and shared asset mappings live in `_data/home_preview_media.yml`, rendered by `_includes/home-product-previews.html`. English opts into the two-column feature grid via `feature_grid` and lists demos awaiting footage under `upcoming`. The other locales keep their three equal-height previews. A media entry with a `lang` key only renders for that locale. The 9:16 music video is wider than the App Store screenshots; nothing is cropped, stretched or letterboxed. On mobile, panels stack and each retains its source ratio. To promote a tool from the English preview list, move its copy from `upcoming` to `items` under its ID, then supply a matching `lang: en` media entry with video, poster and dimensions.

Localized media overrides are selected independently for each panel. See `source-assets/localized-product-previews/README.md` for the App Store locale mappings and reproducible web preparation.

## Adding or replacing assets

Copy only the needed English files into this folder. No complete render folder or ZIP is necessary. Preserve the source renders separately and keep MOV extensions if the sources are MOV files. Update the data mapping if a filename changes.
