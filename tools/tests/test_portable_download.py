# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the release-only download path without HTTP or local game files."""
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "setup"))
import portable_download as dl


class PortableDownload(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.install = Path(temp.name).resolve() / "existing install 旧目录"
        self.install.mkdir()
        self.cache = self.install.parent / ".xc3-downloads"
        self.body = b"sample zip" * 150000
        self.hash = hashlib.sha256(self.body).hexdigest()
        self.events = []
        self.opener = Mock()
        self.response(self.body)

    def response(self, data, status=200, length=None):
        r = io.BytesIO(data)
        r.status = status
        r.headers = {"Content-Length": str(length)} if length is not None else {}
        self.opener.open.return_value = r

    def get(self, *, version="0.2.0", digest=None, size=None, callback=None):
        return dl.fetch(self.install, version, digest or self.hash, len(self.body) if size is None else size,
                        callback or (lambda *args: self.events.append(args)), self.opener)

    def test_verified_download_rechecks_cache_without_repeating_request(self):
        self.assertFalse(self.get())
        self.assertEqual(self.opener.open.call_args.args[0].full_url,
                         "https://github.com/jacobswin/xc3-ns2-recomp/releases/download/v0.2.0/XC3-Recomp-0.2.0-Windows-x64.zip")
        self.assertEqual(self.events[0], (0, len(self.body)))
        self.assertEqual(self.events[-1], (len(self.body), len(self.body)))
        self.assertTrue(self.get())
        self.opener.open.assert_called_once()
        cached, = self.cache.rglob("*.zip")
        cached.write_bytes(b"!" * len(self.body))
        with self.assertRaisesRegex(ValueError, "Cached ZIP"):
            self.get()
        self.assertEqual(list(self.install.iterdir()), [])
        self.assertEqual(cached.read_bytes(), b"!" * len(self.body))

    def test_invalid_size_redirect_metadata_and_channel(self):
        for args in ({"version": "0.2.0-rc.1"}, {"version": "../0.1.1"}, {"version": "0.02.0"},
                     {"digest": "0" * 63}, {"size": 0}, {"size": dl.LIMIT + 1}):
            with self.assertRaises(ValueError):
                self.get(**args)
        self.opener.open.assert_not_called()
        source = urllib.request.Request(dl.BASE)
        redirect = dl.ReleaseRedirect()
        for url in ("http://github.com/", "https://example.com/", "https://github.com.example.com/",
                    "https://github.com@evil.invalid/", "https://github.com:1234/"):
            with self.assertRaises(ValueError):
                redirect.redirect_request(source, None, 302, "", {}, url)
        target = "https://release-assets.githubusercontent.com/download"
        self.assertEqual(redirect.redirect_request(source, None, 302, "", {}, target).full_url, target)

    def test_truncation_hash_mismatch_http_failures_and_cancel_leave_no_files(self):
        for data, status, length in [(b"", 403, None), (self.body, 200, 1), (self.body, 206, None),
                                     (b"!", 200, None), (self.body + b"!", 200, None),
                                     (b"?" * len(self.body), 200, None)]:
            self.response(data, status, length)
            with self.assertRaises(ValueError):
                self.get()
        self.response(self.body)
        def cancel(done, total):
            if done:
                raise ValueError("cancelled")
        with self.assertRaisesRegex(ValueError, "cancelled"):
            self.get(callback=cancel)
        self.assertFalse(any(p.is_file() for p in self.cache.rglob("*")))
        self.assertEqual(list(self.install.iterdir()), [])

    def test_refuse_low_space_and_external_cache_link(self):
        with patch.object(dl.shutil, "disk_usage", return_value=Mock(free=0)):
            with self.assertRaisesRegex(ValueError, "space"):
                self.get()
        self.opener.open.assert_not_called()
        self.cache.rename(self.cache.with_name("old-cache"))
        try:
            self.cache.symlink_to(self.install, target_is_directory=True)
        except OSError:
            self.skipTest("directory symlinks unavailable")
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.get()
        self.assertEqual(list(self.install.iterdir()), [])
