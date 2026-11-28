#!/usr/bin/env python3
"""Copy the two translated App Store assets needed for homepage previews."""
import argparse
import hashlib
from pathlib import Path
import shutil


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(chunk)
    return result.digest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=Path.home() / 'Documents/Projects/bytewave-appstore/preview-refresh/output')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    source = args.source.expanduser()
    destination = Path(__file__).resolve().parent
    patterns = (
        ('brightness-proof/videos/iphone/*/2.mp4', 'edit-locally.mp4', -2),
        ('app-store-ready/*/iphone-large/screenshots/06-code-your-own-effects.png', 'code-your-own-effects.png', -4),
    )
    assets = {}
    found_types = set()
    for pattern, name, locale_part in patterns:
        for path in sorted(source.glob(pattern)):
            if not path.is_file():
                continue
            locale = path.parts[locale_part]
            if locale.lower().split('-')[0] == 'en':
                continue
            assets.setdefault(locale, {})[name] = path
            found_types.add(name)
    if not assets:
        parser.exit(1, f'No translated assets found under {source}\nCheck the source folder; no files were copied.\n')

    # Check every destination before copying, so a rerun cannot replace sources.
    pending = []
    unchanged = 0
    total = 0
    for locale, files in sorted(assets.items()):
        for name, path in sorted(files.items()):
            target = destination / locale / name
            size = path.stat().st_size
            if size == 0:
                parser.exit(1, f'Empty source file: {path}\nNo files were copied.\n')
            if target.exists():
                if digest(path) != digest(target):
                    parser.exit(1, f'Different file already exists: {target}\nNo files were copied.\n')
                unchanged += 1
                continue
            pending.append((path, target))
            total += size
    for path, target in pending:
        print(('Would copy ' if args.dry_run else 'Copying ') + str(target.relative_to(destination)))
        if not args.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    for _, name, _ in patterns:
        if name not in found_types:
            print(f'NOT FOUND in any locale: {name}')
    for locale, files in sorted(assets.items()):
        missing = [name for _, name, _ in patterns if name not in files]
        if missing:
            print(f'{locale}: missing {", ".join(missing)}')
    action = 'Would copy' if args.dry_run else 'Copied'
    print(f'{action} {len(pending)} files ({total / 1024**2:.1f} MiB); {unchanged} already present; {len(assets)} locale folders.')
    print('Original renders are unchanged. English assets and the music video are not copied.')


if __name__ == '__main__':
    main()
