"""Offline release checks; no GitHub requests or publication."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('sync_pages', Path(__file__).with_name('sync-pages.py'))
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class ReleaseChecks(unittest.TestCase):
    def fixture(self, version, windows=False):
        bodies = {'web': b'<!doctype html><html><script>/* fixture */</script></html>', 'android': b'apk fixture'}
        names = {'web': f'BayouTavern-Lite-{version}.html', 'android': f'BayouTavern-Lite-{version}-android.apk'}
        if windows:
            bodies['windows'] = b'MZ exe fixture'
            names['windows'] = f'BayouTavern-Lite-{version}.exe'
        urls = {kind: sync.ROOT + 'v' + version + '/' + name for kind, name in names.items()}
        sums = ''.join(hashlib.sha256(bodies[kind]).hexdigest() + '  ' + name + '\n' for kind, name in names.items()).encode()
        content = {urls[kind]: body for kind, body in bodies.items()}
        content[sync.ROOT + 'v' + version + '/SHA256SUMS.txt'] = sums
        release = {'tag_name': 'v' + version, 'published_at': '2026-12-08T00:00:00Z', 'assets': []}
        for url, data in content.items():
            release['assets'].append({'name': url.rsplit('/', 1)[1], 'state': 'uploaded', 'browser_download_url': url, 'size': len(data), 'digest': 'sha256:' + hashlib.sha256(data).hexdigest()})
        return release, content

    def test_current_and_previous_major(self):
        for version, code in [('2.0.16', 20016), ('3.0.0', 30000)]:
            with self.subTest(version=version), tempfile.TemporaryDirectory() as folder:
                release, content = self.fixture(version)
                feed = sync.prepare(release, lambda url, limit: content[url], Path(folder))
                self.assertEqual(feed['versionCode'], code)
                self.assertEqual((Path(folder) / 'index.html').read_bytes(), content[feed['web']['url']])

    def test_optional_windows_asset_and_checksum(self):
        for corrupt in [False, True]:
            with self.subTest(corrupt=corrupt), tempfile.TemporaryDirectory() as folder:
                release, content = self.fixture('3.0.8', windows=True)
                windows = next(a for a in release['assets'] if a['name'].endswith('.exe'))
                if corrupt:
                    windows['digest'] = 'sha256:' + '0' * 64
                    with self.assertRaises(ValueError):
                        sync.prepare(release, lambda url, limit: content[url], Path(folder))
                    self.assertFalse((Path(folder) / 'index.html').exists())
                else:
                    feed = sync.prepare(release, lambda url, limit: content[url], Path(folder))
                    self.assertEqual(feed['windows']['sha256'], hashlib.sha256(content[windows['browser_download_url']]).hexdigest())
                    self.assertEqual(feed['windows']['url'], windows['browser_download_url'])

    def test_rejects_incomplete_or_untrusted_release(self):
        for fault in ['draft', 'prerelease', 'missing-apk', 'wrong-url', 'wrong-digest', 'corrupt-html', 'unsupported-major']:
            with self.subTest(fault=fault), tempfile.TemporaryDirectory() as folder:
                release, content = self.fixture('3.0.0')
                if fault in ('draft', 'prerelease'):
                    release[fault] = True
                elif fault == 'missing-apk':
                    release['assets'] = [a for a in release['assets'] if not a['name'].endswith('.apk')]
                elif fault == 'wrong-url':
                    release['assets'][0]['browser_download_url'] = 'https://example.com/wrong.html'
                elif fault == 'wrong-digest':
                    release['assets'][0]['digest'] = 'sha256:' + '0' * 64
                elif fault == 'corrupt-html':
                    content[release['assets'][0]['browser_download_url']] = b'corrupt'
                else:
                    release['tag_name'] = 'v4.0.0'
                with self.assertRaises(ValueError):
                    sync.prepare(release, lambda url, limit: content[url], Path(folder))
                self.assertFalse((Path(folder) / 'index.html').exists())


if __name__ == '__main__':
    unittest.main()
