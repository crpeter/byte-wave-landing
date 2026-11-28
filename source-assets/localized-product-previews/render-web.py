#!/usr/bin/env python3
"""Prepare uploaded SDR previews for the website; run manually, never in CI."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SOURCES = Path(__file__).resolve().parent
LOCALES = {
    'ar': 'ar-SA', 'cs': 'cs', 'da': 'da', 'de': 'de-DE', 'el': 'el',
    'es': 'es-ES', 'fi': 'fi', 'fr': 'fr-FR', 'hr': 'hr', 'it': 'it',
    'ja': 'ja', 'ko': 'ko', 'nl': 'nl-NL', 'no': 'no', 'pl': 'pl',
    'pt-BR': 'pt-BR', 'pt-PT': 'pt-PT', 'ro': 'ro', 'sk': 'sk',
    'sl': 'sl-SI', 'sv': 'sv', 'th': 'th', 'tr': 'tr', 'uk': 'uk',
    'vi': 'vi', 'zh-Hant': 'zh-Hant',
    'bg': 'bg', 'bs': 'bs', 'et': 'et', 'ha': 'ha', 'is': 'is',
    'km': 'km', 'lt': 'lt', 'lv': 'lv', 'mk': 'mk', 'qu': 'qu',
    'sq': 'sq', 'sw': 'sw', 'yo': 'yo',
}


def probe(path):
    return json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)
    ]))


def render(entry):
    locale, source_locale = entry
    source = SOURCES / source_locale
    movie = source / 'edit-locally.mp4'
    screenshot = source / 'code-your-own-effects.png'
    info = probe(movie)
    video = next(s for s in info['streams'] if s['codec_type'] == 'video')
    assert all(video.get(k) == 'bt709' for k in ('color_space', 'color_transfer', 'color_primaries')), movie
    assert (video['width'], video['height']) == (886, 1920), movie
    with screenshot.open('rb') as stream:
        header = stream.read(24)
    assert header[:8] == b'\x89PNG\r\n\x1a\n', screenshot
    image_width, image_height = struct.unpack('>II', header[16:24])
    relative = Path('assets/landing/product-previews') / locale
    output = ROOT / relative
    output.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(movie),
        '-map', '0:v:0', '-map', '0:a?',
        '-vf', 'scale=720:1560:flags=lanczos,setsar=1',
        '-c:v', 'libx264', '-threads', '3', '-preset', 'medium', '-crf', '20',
        '-maxrate', '2400k', '-bufsize', '4800k', '-pix_fmt', 'yuv420p',
        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
        '-color_range', 'tv', '-c:a', 'copy', '-movflags', '+faststart',
        str(output / 'edit-locally.mp4'),
    ], check=True)
    subprocess.run([
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', '1', '-i', str(movie),
        '-frames:v', '1', '-q:v', '2', str(output / 'edit-locally.jpg'),
    ], check=True)
    shutil.copy2(screenshot, output / screenshot.name)
    prefix = '/' + relative.as_posix()
    print(f'{locale}: rendered from {source_locale}', flush=True)
    return locale, {
        'source_locale': source_locale,
        'items': {
            'edit-locally': {
                'id': 'edit-locally', 'video': prefix + '/edit-locally.mp4',
                'poster': prefix + '/edit-locally.jpg', 'width': 886, 'height': 1920,
            },
            'code-your-own-effects': {
                'id': 'code-your-own-effects', 'image': prefix + '/code-your-own-effects.png',
                'width': image_width, 'height': image_height,
            },
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--locales', nargs='+', choices=sorted(LOCALES),
                        help='Render only these site locales and preserve existing mappings')
    args = parser.parse_args()
    target = ROOT / '_data/home_preview_media_localized.json'
    manifest = json.loads(target.read_text()) if args.locales and target.exists() else {}
    selected = {locale: LOCALES[locale] for locale in (args.locales or LOCALES)}
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        manifest.update(pool.map(render, selected.items()))
    manifest = dict(sorted(manifest.items()))
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(f'Wrote media mappings for {len(manifest)} site locales.', flush=True)


if __name__ == '__main__':
    main()
