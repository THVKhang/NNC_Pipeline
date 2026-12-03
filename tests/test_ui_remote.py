"""Phase 29: the dashboard reachable from another machine (a container, Codespaces) needs the access token."""
import http.client
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from nnc import ui
from nnc.project import Design, ProjectError


class RemoteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        Design.init(self.root / "designs" / "m_x")
        self.db = ui.Dashboard(self.root / "designs", self.root / "inbox", cwd=self.root)
        self.srv = ui.make_server(self.db, "0.0.0.0", 0, token="s3cret-token")
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def req(self, method, path, headers=None, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        c.request(method, path, body=body, headers={"Host": "my-box-8765.app.github.dev", **(headers or {})})
        r = c.getresponse()
        data = r.read().decode("utf-8", "replace")
        c.close()
        return r.status, dict(r.getheaders()), data

    def test_no_token_no_page(self):
        for path in ("/", "/d/m_x", "/api/designs", "/?token=wrong"):
            st, _h, page = self.req("GET", path)
            self.assertEqual(st, 403, path)
        self.assertIn("access token", page)
        self.assertNotIn("m_x", page)
        self.assertEqual(self.req("GET", "/", {"Cookie": "nnc_token=wrong"})[0], 403)

    def test_token_link_sets_the_cookie(self):
        st, h, _ = self.req("GET", "/d/m_x?token=s3cret-token&msg=hi")
        self.assertEqual(st, 303)
        self.assertEqual(h["Location"], "/d/m_x?msg=hi")                # the token leaves the address bar
        self.assertIn("nnc_token=s3cret-token", h["Set-Cookie"])
        self.assertIn("HttpOnly", h["Set-Cookie"])
        self.assertIn("SameSite=Strict", h["Set-Cookie"])
        st, _h, page = self.req("GET", "/d/m_x", {"Cookie": "a=1; nnc_token=s3cret-token"})
        self.assertEqual(st, 200)
        self.assertIn("m_x", page)

    def test_posts_need_the_cookie(self):
        # a form of another site gets no SameSite=Strict cookie, and a token in the address is not taken for a POST
        st, _h, _ = self.req("POST", "/stop/m_x?token=s3cret-token", body=b"")
        self.assertEqual(st, 403)
        st, _h, _ = self.req("POST", "/stop/m_x", {"Cookie": "nnc_token=s3cret-token"}, body=b"")
        self.assertEqual(st, 303)

    def test_a_server_beyond_loopback_needs_a_token(self):
        with self.assertRaises(ProjectError):
            ui.make_server(self.db, "0.0.0.0", 0)
        srv = ui.make_server(self.db, "127.0.0.1", 0, token="ignored")   # loopback: the local rule, no token
        try:
            self.assertIsNone(srv.RequestHandlerClass.token)
        finally:
            srv.server_close()

    def test_public_url(self):
        with mock.patch.dict(os.environ, {"CODESPACE_NAME": "my-box", "GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN":
                                          "app.github.dev"}):
            self.assertEqual(ui.public_url(8765, "t"), "https://my-box-8765.app.github.dev/?token=t")
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ui.public_url(8765, None), "http://127.0.0.1:8765/")


if __name__ == "__main__":
    unittest.main()
