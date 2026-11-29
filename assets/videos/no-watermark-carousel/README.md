# No-watermark carousel example

The complete 54.733-second ByteWave export supplied for the no-watermark article.

- `original.m3u8`, `init.mp4` and `segment-*.m4s`: the original 2160 × 3840, 30 fps HEVC Main 10 HLG video and AAC audio, remuxed into two-second HLS segments without re-encoding. Segment boundaries follow source keyframes.
- `compatible.mp4`: 720 × 1280 H.264/AAC fallback with fast-start metadata. Converted from HLG/BT.2020 to SDR/BT.709 with FFmpeg zscale and Mobius tone mapping, CRF 23, 1.5 Mbps maximum video rate. Full duration and audio retained.
- `poster-srgb.jpg`: a 720 × 1280 frame at 8 seconds, extracted directly from the original HLG video with FFmpeg zscale, Hable tone mapping and sRGB output transfer. Encoded as a quality-92 JPEG with 4:4:4 chroma and an embedded sRGB ICC profile. Its distinct filename avoids cached copies of the previous washed-out poster.
- `poster.jpg`: the previous SDR-fallback frame, retained for existing cached pages.
- `source-checks.json`: source and output hashes for reproduction and upload verification.

The shared site player loads media only after play, uses native controls, and switches to the compatible MP4 if the HLS stream cannot play. All article languages share these media files and provide localized captions and player labels. No autoplay.

HLS preserves the compressed video and audio streams, not the original MOV container or its file-level provenance metadata. The web assets do not claim to carry the original export's provenance signatures.

Poster reproduction (FFmpeg followed by JPEG encoding with Pillow):

```sh
ffmpeg -ss 8 -i SOURCE.mov -frames:v 1 -vf "zscale=w=720:h=1280:t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=iec61966-2-1:m=gbr:r=full,format=rgb24" poster-srgb.png
```

Encode the RGB PNG with `quality=92`, `subsampling=0`, `optimize=True` and an sRGB ICC profile. Do not apply a second transfer conversion during JPEG encoding.
