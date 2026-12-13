#!/usr/bin/env python3
"""Notify IndexNow after deployment; --dry-run plans without network submission."""
from __future__ import annotations

import argparse
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = 'https://www.bing.com/indexnow'
STATE = 'indexnow-state'
SHA = re.compile(r'[0-9a-f]{40}')


class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected and urlsplit(newurl).hostname != urlsplit(req.full_url).hostname:
            redirected.remove_header('Authorization')
        return redirected


def request(url, payload=None, token=None):
    headers = {'User-Agent': 'ByteWave-IndexNow/1.0'}
    if token:
        if urlsplit(url).netloc != 'api.github.com':
            raise ValueError('GitHub credentials are restricted to api.github.com')
        headers['Authorization'] = f'Bearer {token}'
    data = None
    if payload is not None:
        data = json.dumps(payload).encode('utf-8')
        headers['Content-Type'] = 'application/json; charset=utf-8'
    with build_opener(SafeRedirect()).open(Request(url, data=data, headers=headers), timeout=30) as response:
        return response.status, response.read()


def git(*args, root=ROOT):
    return subprocess.check_output(['git', *args], cwd=root)


def ensure_commit(revision):
    if not SHA.fullmatch(revision):
        raise ValueError('Expected a full commit SHA')
    if subprocess.run(['git', 'cat-file', '-e', revision + '^{commit}'], cwd=ROOT,
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        subprocess.run(['git', 'fetch', '--filter=blob:none', '--depth=1', 'origin', revision],
                       cwd=ROOT, check=True)


def canonical(origin, path):
    parts = urlsplit(path)
    if not path.startswith('/') or path.startswith('//') or parts.netloc or parts.scheme or parts.query or parts.fragment:
        raise ValueError(f'Expected a canonical site path: {path!r}')
    if '..' in path.split('/') or '\\' in path or any(ord(c) < 32 for c in path):
        raise ValueError(f'Invalid site path: {path!r}')
    return origin + quote(path, safe="/:@-._~!$&'()*+,;=%")


def page(path, source, oid, origin):
    if any(part.startswith(('.', '_')) for part in PurePosixPath(path).parts):
        return None
    if not source.startswith('---\n'):
        return None
    meta = yaml.safe_load(source.split('---', 2)[1]) or {}
    if (not meta.get('lang') or meta.get('sitemap') is False or meta.get('redirect_to') is not None
            or 'noindex' in str(meta.get('robots', '')).lower()):
        return None
    route = meta.get('permalink')
    if not route:
        route = '/' + str(PurePosixPath(path).with_suffix('.html'))
        if route.endswith('/index.html'):
            route = route[:-10]
    return {'url': canonical(origin, route), 'lang': meta['lang'],
            'key': meta.get('translation_key'), 'oid': oid}


def snapshot(revision, origin, root=ROOT):
    """Read Git text blobs only; never load the site's multi-gigabyte media."""
    tree = {}
    for entry in git('ls-tree', '-r', '-z', revision, root=root).split(b'\0'):
        if entry:
            metadata, path = entry.split(b'\t', 1)
            _, kind, oid = metadata.decode().split()
            if kind == 'blob':
                tree[path.decode()] = oid
    paths = [p for p in tree if p.endswith(('.html', '.md')) or p.startswith('_data/')]
    ids = list(dict.fromkeys(tree[p] for p in paths))
    raw = subprocess.check_output(['git', 'cat-file', '--batch'], cwd=root,
                                  input=('\n'.join(ids) + '\n').encode()) if ids else b''
    stream, blobs = io.BytesIO(raw), {}
    for oid in ids:
        header = stream.readline().decode().split()
        if len(header) != 3 or header[1] != 'blob':
            raise ValueError(f'Cannot read source blob {oid}')
        blobs[oid] = stream.read(int(header[2])).decode('utf-8')
        stream.read(1)
    pages, data = {}, {}
    for path in paths:
        source = blobs[tree[path]]
        if path.startswith('_data/'):
            data[path] = source
        elif info := page(path, source, tree[path], origin):
            pages[path] = info
    return {'tree': tree, 'pages': pages, 'data': data}


def plan(before, after, origin, initial_paths=()):
    changed = {p for p in before['tree'].keys() | after['tree'].keys()
               if before['tree'].get(p) != after['tree'].get(p)}
    urls = {canonical(origin, path) for path in initial_paths}
    old, new = before['pages'], after['pages']
    for path in changed:
        urls.update(pages[path]['url'] for pages in (old, new) if path in pages)
    pages = list(old.values()) + list(new.values())
    # Shared presentation/navigation edits can affect every rendered page.
    if any(p.startswith(('_layouts/', '_includes/', 'assets/css/', 'assets/js/'))
           or p in {'_config.yml', 'robots.txt', 'sitemap.xml'} for p in changed):
        urls.update(p['url'] for p in pages)
    for path in sorted(p for p in changed if p.startswith('_data/')):
        lang = PurePosixPath(path).stem
        scoped = [p for p in pages if p['lang'] == lang]
        if path.startswith('_data/blog_index/'):
            a = yaml.safe_load(before['data'].get(path, '{}')) or {}
            b = yaml.safe_load(after['data'].get(path, '{}')) or {}
            ac, bc = a.get('cards', {}), b.get('cards', {})
            keys = {PurePosixPath(k).stem for k in ac.keys() | bc.keys() if ac.get(k) != bc.get(k)}
            other_changed = {k: v for k, v in a.items() if k != 'cards'} != {k: v for k, v in b.items() if k != 'cards'}
            urls.update(p['url'] for p in scoped if other_changed or p['key'] in keys | {'blog-index'})
        elif path.startswith('_data/home_previews/'):
            urls.update(p['url'] for p in scoped if p['key'] == 'home')
        else:
            # Locale data can be shared by multiple layouts. Global data may
            # affect all languages; notify conservatively rather than miss it.
            urls.update(p['url'] for p in (scoped or pages))
    return sorted(urls)


def prior_state(api):
    runs = api('/actions/workflows/indexnow.yml/runs?branch=main&status=success&per_page=100')['workflow_runs']
    for run in runs:
        if run['event'] not in {'workflow_run', 'workflow_dispatch'}:
            continue
        for artifact in api(f"/actions/runs/{run['id']}/artifacts")['artifacts']:
            if artifact['name'] == STATE and not artifact['expired']:
                _, raw = request(artifact['archive_download_url'], token=os.environ['GH_TOKEN'])
                with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                    state = json.loads(archive.read('state.json'))
                if state.get('version') != 1 or not SHA.fullmatch(state.get('revision', '')):
                    raise ValueError('Invalid saved IndexNow state')
                return state
    return None


def submit(urls, origin, key, send=request):
    key_url = f'{origin}/{key}.txt'
    status, raw = send(key_url)
    if status != 200 or raw.decode('utf-8').strip() != key:
        raise ValueError('The deployed IndexNow ownership file does not match; retry after deployment')
    receipts = []
    for offset in range(0, len(urls), 10000):
        batch = urls[offset:offset + 10000]
        payload = {'host': urlsplit(origin).netloc, 'key': key, 'keyLocation': key_url, 'urlList': batch}
        status, _ = send(ENDPOINT, payload=payload)
        if status not in {200, 202}:
            raise ValueError(f'IndexNow rejected the batch: HTTP {status}')
        receipts.append({'count': len(batch), 'http_status': status})
        print(f'IndexNow received {len(batch)} URLs: HTTP {status}' +
              (' (ownership verification pending)' if status == 202 else ''))
    return receipts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--base', help='Full baseline SHA for a local dry run')
    parser.add_argument('--revision', help='Full deployed SHA; defaults to HEAD')
    parser.add_argument('--output', type=Path, default=Path(os.environ.get('RUNNER_TEMP', '/tmp')) / STATE)
    args = parser.parse_args()
    config = json.loads((ROOT / '.github/indexnow.json').read_text())
    origin, key = config['origin'], config['key']
    if origin != 'https://bytewaveai.com' or not re.fullmatch(r'[0-9a-f]{32}', key):
        raise ValueError('Invalid IndexNow site configuration')
    revision = args.revision or git('rev-parse', 'HEAD').decode().strip()
    ensure_commit(revision)
    previous = None
    if not args.dry_run:
        if args.base:
            raise ValueError('--base is only supported with --dry-run')
        repo, token = os.environ['GITHUB_REPOSITORY'], os.environ['GH_TOKEN']
        def api(path):
            return json.loads(request(f'https://api.github.com/repos/{repo}{path}', token=token)[1])
        deployments = api('/actions/runs?branch=main&status=success&per_page=100')['workflow_runs']
        deployed = next((r for r in deployments if r['path'] == 'dynamic/pages/pages-build-deployment'), None)
        if not deployed or deployed['head_sha'] != revision:
            raise ValueError('This revision is not the latest successful Pages deployment; rerun on deployed main')
        previous = prior_state(api)
    base = args.base or (previous['revision'] if previous else config['baseline_sha'])
    ensure_commit(base)
    urls = plan(snapshot(base, origin), snapshot(revision, origin), origin,
                () if previous or args.base else config['initial_paths'])
    report = {'base': base, 'revision': revision, 'urls': urls, 'dry_run': args.dry_run}
    print(json.dumps(report, indent=2))
    if args.dry_run:
        return
    # Write a new checkpoint only when every batch was received. Failed runs
    # keep using the last successful checkpoint on the next deployment/retry.
    report['receipts'] = submit(urls, origin, key)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'state.json').write_text(json.dumps({'version': 1, 'revision': revision}) + '\n')
    (args.output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a') as f:
            f.write(f'IndexNow received **{len(urls)} URLs** for `{revision[:12]}`.\n\n')
            f.write('This confirms receipt, not indexing. HTTP 202 means key verification is pending.\n\n')
            f.write('\n'.join(f'- {url}' for url in urls))


if __name__ == '__main__':
    main()
