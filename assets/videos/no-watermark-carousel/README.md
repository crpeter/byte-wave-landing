# No-watermark carousel example

The complete 54.733-second ByteWave export supplied for the no-watermark article.

- `original.m3u8`, `init.mp4` and `segment-*.m4s`: the original 2160 × 3840, 30 fps HEVC Main 10 HLG video and AAC audio, remuxed into two-second HLS segments without re-encoding. Segment boundaries follow source keyframes.
- `compatible.mp4`: 720 × 1280 H.264/AAC fallback with fast-start metadata. Converted from HLG/BT.2020 to SDR/BT.709 with FFmpeg zscale and Mobius tone mapping, CRF 23, 1.5 Mbps maximum video rate. Full duration and audio retained.
- `poster.jpg`: an SDR frame at 8 seconds.
- `source-checks.json`: source and output hashes for reproduction and upload verification.

The shared site player loads media only after play, uses native controls, and switches to the compatible MP4 if the HLS stream cannot play. All article languages share these media files and provide localized captions and player labels. No autoplay.

HLS preserves the compressed video and audio streams, not the original MOV container or its file-level provenance metadata. The web assets do not claim to carry the original export's provenance signatures.
