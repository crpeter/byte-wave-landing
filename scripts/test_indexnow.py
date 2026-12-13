#!/usr/bin/env python3
"""Exercise URL changes, failure recovery and transport without live requests."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request

import indexnow as target

ORIGIN = 'https://bytewaveai.com'
KEY = '0123456789abcdef0123456789abcdef'


class SourceChanges(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'IndexNow test')
        self.git('config', 'user.email', 'indexnow@example.test')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root).decode().strip()

    def write(self, path, value):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(value)

    def article(self, path, route, text='one', lang='en', key='guide', extra=''):
        self.write(path, f'---\nlang: {lang}\ntranslation_key: {key}\npermalink: {route}\n'
                   f'updated_on: "2026-12-13"\n{extra}---\n<p>{text}</p>\n')

    def snapshot(self):
        self.git('add', '.')
        self.git('commit', '-qm', 'test', '--allow-empty')
        return target.snapshot(self.git('rev-parse', 'HEAD'), ORIGIN, root=self.root)

    def test_same_day_edit_is_submitted_but_unchanged_neighbor_is_not(self):
        self.article('blog/a.html', '/blog/a.html')
        self.article('blog/b.html', '/blog/b.html')
        before = self.snapshot()
        self.article('blog/a.html', '/blog/a.html', text='two')
        self.assertEqual(target.plan(before, self.snapshot(), ORIGIN), [ORIGIN + '/blog/a.html'])

    def test_addition_deletion_and_permalink_move(self):
        self.article('old.html', '/old.html')
        self.article('move.html', '/previous.html')
        before = self.snapshot()
        (self.root / 'old.html').unlink()
        self.article('move.html', '/next.html')
        self.article('new.html', '/new.html')
        self.assertEqual(target.plan(before, self.snapshot(), ORIGIN),
                         [ORIGIN + p for p in ['/new.html', '/next.html', '/old.html', '/previous.html']])

    def test_noindex_change_notifies_old_url_but_new_exclusions_do_not(self):
        self.article('page.html', '/page.html')
        before = self.snapshot()
        self.article('page.html', '/page.html', extra='robots: "noindex, follow"\n')
        self.article('redirect.html', '/redirect.html', extra='redirect_to: /page.html\n')
        self.article('hidden.html', '/hidden.html', extra='sitemap: false\n')
        self.assertEqual(target.plan(before, self.snapshot(), ORIGIN), [ORIGIN + '/page.html'])

    def test_blog_card_change_targets_article_and_local_index(self):
        self.article('es/blog/guide.html', '/es/blog/guide.html', lang='es')
        self.article('es/blog/other.html', '/es/blog/other.html', lang='es', key='other')
        self.article('es/blog/index.html', '/es/blog/', lang='es', key='blog-index')
        self.article('blog/guide.html', '/blog/guide.html')
        self.write('_data/blog_index/es.json', json.dumps({'cards': {'/blog/guide.html': {'title': 'Before'}}}))
        before = self.snapshot()
        self.write('_data/blog_index/es.json', json.dumps({'cards': {'/blog/guide.html': {'title': 'After'}}}))
        self.assertEqual(target.plan(before, self.snapshot(), ORIGIN),
                         [ORIGIN + '/es/blog/', ORIGIN + '/es/blog/guide.html'])

    def test_shared_template_change_notifies_pages_but_script_change_does_not(self):
        self.article('a.html', '/a.html')
        before = self.snapshot()
        self.write('scripts/tool.py', 'print(1)')
        middle = self.snapshot()
        self.assertEqual(target.plan(before, middle, ORIGIN), [])
        self.write('_includes/header.html', '<header>New</header>')
        self.assertEqual(target.plan(middle, self.snapshot(), ORIGIN), [ORIGIN + '/a.html'])

    def test_initial_list_is_deduplicated(self):
        self.article('a.html', '/a.html')
        state = self.snapshot()
        self.assertEqual(target.plan(state, state, ORIGIN, ['/a.html', '/a.html']), [ORIGIN + '/a.html'])


class Transport(unittest.TestCase):
    def test_configured_ownership_file_matches_submission_key(self):
        config = json.loads((target.ROOT / '.github/indexnow.json').read_text())
        self.assertRegex(config['key'], r'^[0-9a-f]{32}$')
        self.assertEqual((target.ROOT / (config['key'] + '.txt')).read_text().strip(), config['key'])

    def test_batches_and_pending_key_validation_are_recorded(self):
        calls = []
        def send(url, payload=None):
            calls.append((url, payload))
            return (200, KEY.encode()) if payload is None else (202, b'')
        urls = [ORIGIN + f'/{n}.html' for n in range(10001)]
        receipts = target.submit(urls, ORIGIN, KEY, send)
        self.assertEqual([r['count'] for r in receipts], [10000, 1])
        self.assertEqual(calls[1][1]['keyLocation'], ORIGIN + '/' + KEY + '.txt')
        self.assertEqual(calls[1][1]['host'], 'bytewaveai.com')

    def test_bad_key_prevents_submission(self):
        calls = []
        def send(url, payload=None):
            calls.append(url)
            return 200, b'wrong key'
        with self.assertRaisesRegex(ValueError, 'ownership file'):
            target.submit([ORIGIN + '/'], ORIGIN, KEY, send)
        self.assertEqual(len(calls), 1)

    def test_rejected_batch_does_not_return_a_receipt(self):
        def send(url, payload=None):
            return (200, KEY.encode()) if payload is None else (429, b'')
        with self.assertRaisesRegex(ValueError, '429'):
            target.submit([ORIGIN + '/'], ORIGIN, KEY, send)

    def test_failed_submission_does_not_write_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'state'
            sha = '1' * 40
            def api_request(url, **kwargs):
                if '/actions/runs?' in url:
                    return 200, json.dumps({'workflow_runs': [{'path': 'dynamic/pages/pages-build-deployment', 'head_sha': sha}]}).encode()
                raise AssertionError(url)
            empty = {'tree': {}, 'pages': {}, 'data': {}}
            with patch.dict('os.environ', {'GITHUB_REPOSITORY': 'test/repo', 'GH_TOKEN': 'test'}), \
                 patch('sys.argv', ['indexnow.py', '--revision', sha, '--output', str(output)]), \
                 patch.object(target, 'ensure_commit'), patch.object(target, 'request', api_request), \
                 patch.object(target, 'prior_state', return_value=None), \
                 patch.object(target, 'snapshot', return_value=empty), \
                 patch.object(target, 'submit', side_effect=ValueError('failed')):
                with self.assertRaisesRegex(ValueError, 'failed'):
                    target.main()
            self.assertFalse((output / 'state.json').exists())

    def test_github_auth_is_removed_on_artifact_redirect(self):
        req = Request('https://api.github.com/artifact', headers={'Authorization': 'Bearer test'})
        redirected = target.SafeRedirect().redirect_request(req, None, 302, '', {}, 'https://storage.example.test/a.zip')
        self.assertIsNone(redirected.get_header('Authorization'))

    def test_undeployed_revision_cannot_submit_or_save_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'state'
            payload = {'workflow_runs': [{'path': 'dynamic/pages/pages-build-deployment', 'head_sha': '2' * 40}]}
            with patch.dict('os.environ', {'GITHUB_REPOSITORY': 'test/repo', 'GH_TOKEN': 'test'}), \
                 patch('sys.argv', ['indexnow.py', '--revision', '1' * 40, '--output', str(output)]), \
                 patch.object(target, 'ensure_commit'), \
                 patch.object(target, 'request', return_value=(200, json.dumps(payload).encode())), \
                 patch.object(target, 'submit') as submit:
                with self.assertRaisesRegex(ValueError, 'latest successful Pages deployment'):
                    target.main()
                submit.assert_not_called()
            self.assertFalse(output.exists())

    def test_invalid_host_or_tracking_url_cannot_enter_plan(self):
        for path in ['https://evil.test/', '//evil.test/', '/?tracking=1', '/#fragment', '/../secret', '/a\\b']:
            with self.subTest(path=path), self.assertRaises(ValueError):
                target.canonical(ORIGIN, path)


if __name__ == '__main__':
    unittest.main()
