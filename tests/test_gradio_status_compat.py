"""Serving the profiled asset must not change unrelated application routes."""
from hashlib import sha256
import importlib.util
import unittest
from unittest.mock import patch

from adventure_studio.studio_gradio_status_compat import (
    _ASSET, _ORIGINAL, _patch, GradioLoadingStateCompatibility,
)


class GradioStatusCompatibilityTest(unittest.TestCase):
    def test_patch_requires_exact_fingerprint_and_occurrence(self):
        blob = b"prefix" + _ORIGINAL + b"suffix"
        self.assertIsNone(_patch(blob))
        with patch("adventure_studio.studio_gradio_status_compat._UPSTREAM_SHA",
                   sha256(blob).hexdigest()):
            adjusted = _patch(blob)
            self.assertTrue(adjusted.startswith(b"prefix"))
            self.assertTrue(adjusted.endswith(b"suffix"))
            self.assertIn(b"previous.get(id) === digest", adjusted)
            self.assertNotIn(_ORIGINAL, adjusted)

    @unittest.skipUnless(importlib.util.find_spec("gradio"), "Studio dependencies unavailable")
    def test_get_head_and_other_routes(self):
        import gradio
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        if gradio.__version__ != "6.33.0":
            self.skipTest("Different Gradio bundles are deliberately unpatched")
        from starlette.middleware import Middleware

        app = FastAPI(middleware=[Middleware(GradioLoadingStateCompatibility)])

        @app.get("/assets/{asset}")
        def unchanged(asset: str):
            return {"asset": asset}

        client = TestClient(app)
        actual = client.get(f"/assets/{_ASSET}")
        self.assertEqual(actual.status_code, 200)
        self.assertIn(b"previous.get(id) === digest", actual.content)
        self.assertEqual(actual.headers["cache-control"], "no-store")
        head = client.head(f"/assets/{_ASSET}")
        self.assertEqual(head.headers["content-length"], str(len(actual.content)))
        self.assertEqual(head.content, b"")
        self.assertEqual(client.get("/assets/other.js").json(), {"asset": "other.js"})
