#!/usr/bin/env bash
# Offline asset preparation only; never run during the Jekyll/Actions build.
# Requires FFmpeg with libplacebo and a Vulkan device (hardware or software).
set -euo pipefail
root="$(git rev-parse --show-toplevel)"
source_video="${1:-$root/source-assets/music-wakes-the-light/BBF59C2D-705B-43B1-A19D-05F31195F936-stamped.MOV}"
out="$root/assets/landing/product-previews/en"
name=music-wakes-the-light-gamut
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
mkdir -p "$out/$name"

# Trust the source's independent P3 / HLG / BT.2020 matrix tags. Compress
# out-of-gamut colors perceptually, with fixed mapping across every pulse.
# Downscale before upload to reduce the offline Vulkan working set.
ffmpeg -hide_banner -loglevel warning -stats_period 10 -stats -y \
  -init_hw_device vulkan=vk:0 -filter_hw_device vk -i "$source_video" \
  -filter_complex 'zscale=w=720:h=1280,libplacebo=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv:tonemapping=hable:gamut_mode=perceptual:peak_detect=0:contrast_recovery=0,format=yuv420p,fps=30,split=2[hi][lo];[lo]scale=360:640:flags=lanczos[small]' \
  -map '[hi]' -map 0:a:0 -map_metadata -1 \
  -c:v libx264 -threads 4 -preset slow -crf 20 -maxrate 2400k -bufsize 4800k \
  -g 120 -keyint_min 120 -sc_threshold 0 -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
  -c:a copy -movflags +faststart "$work/primary.mp4" \
  -map '[small]' -map 0:a:0 -map_metadata -1 \
  -c:v libx264 -threads 2 -preset slow -crf 23 -maxrate 330k -bufsize 660k \
  -g 120 -keyint_min 120 -sc_threshold 0 -pix_fmt yuv420p \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
  -c:a copy -movflags +faststart "$out/$name.mp4"

ffmpeg -v error -y -i "$work/primary.mp4" -map 0:v:0 -map 0:a:0 -c copy \
  -f hls -hls_time 4 -hls_playlist_type vod -hls_segment_type fmp4 \
  -hls_flags independent_segments -hls_fmp4_init_filename init.mp4 \
  -hls_segment_filename "$out/$name/segment-%03d.m4s" "$out/$name/playlist.m3u8"
ffmpeg -v error -y -ss 5 -i "$work/primary.mp4" -frames:v 1 -q:v 2 \
  -update 1 "$out/$name.jpg"
