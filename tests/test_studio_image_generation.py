"""One reviewed image request: no unapproved or stale provider calls."""
import unittest
from io import BytesIO
from pathlib import Path
from PIL import Image

from adventure_studio.studio_image_generation import generated_draft, check_generated_origin
from adventure_studio.ai_provider import GeneratedImage


class GenerationTest(unittest.TestCase):
    def test_explicit_current_brief_and_original_bytes(self):
        image = BytesIO()
        im = Image.new("RGBA",(24,24),(0,0,0,0)); im.paste((212,165,70,255),(3,3,21,21)); im.save(image,format="PNG")
        data = image.getvalue()
        calls = []
        def provider(prompt, *, transparent, size, reference=None):
            calls.append((prompt,transparent,size,reference))
            return GeneratedImage(data,"Testadapter")
        for shown, confirmed in (("current",False),("old",True)):
            with self.assertRaises(ValueError):
                generated_draft(shown,"current",confirmed,transparent=True,size="1024x1024",provider=provider)
        self.assertEqual(calls,[])
        path,origin = generated_draft("current","current",True,transparent=True,size="1024x1024",provider=provider)
        self.assertEqual(Path(path).read_bytes(),data)
        self.assertEqual(calls,[("current",True,"1024x1024",None)])
        check_generated_origin(origin,(data,))
        with self.assertRaises(ValueError):
            check_generated_origin(origin,(b"another image",))
        # A manual import remains a separate supported route.
        check_generated_origin("Eigenes PNG",(b"another image",))

    def test_sdk_request_without_live_network(self):
        import base64
        import importlib.util
        import json
        import os
        from unittest.mock import patch
        if importlib.util.find_spec("openai") is None:
            self.skipTest("Optional AI SDK unavailable")
        import openai
        import httpx
        from adventure_studio.ai_provider import generate_openai_image
        from types import SimpleNamespace
        image=BytesIO(); Image.new("RGB",(32,32),(20,30,40)).save(image,format="PNG")
        png=image.getvalue()
        requests=[]
        def handler(req):
            requests.append(req)
            return httpx.Response(200,json={"created":1,"data":[{"b64_json":base64.b64encode(png).decode()}]})
        client=openai.OpenAI(api_key="not-a-real-key",http_client=httpx.Client(transport=httpx.MockTransport(handler)),max_retries=0)
        def factory(**kwargs):
            self.assertEqual(kwargs["max_retries"],0)
            return client
        with patch.dict(os.environ,{"OPENAI_API_KEY":"not-a-real-key","ADVENTURE_STUDIO_IMAGE_MODEL":"gpt-image-2.6-sunburst"}),patch("openai.OpenAI",factory):
            self.assertEqual(generate_openai_image("Originalraum",transparent=False,size="1536x1024").png,png)
            self.assertEqual(generate_openai_image("Nur Tür öffnen",transparent=False,size="auto",reference=png).png,png)
        self.assertEqual([r.url.path for r in requests],["/v1/images/generations","/v1/images/edits"])
        body=json.loads(requests[0].content)
        self.assertEqual(body["model"],"gpt-image-2.6-sunburst")
        self.assertEqual(body["prompt"],"Originalraum")
        self.assertEqual((body["n"],body["output_format"],body["background"],body["quality"]),(1,"png","opaque","high"))
        edit=requests[1].content
        self.assertIn(b"raumreferenz.png",edit)
        self.assertIn(png,edit)
        self.assertIn("Nur Tür öffnen".encode(),edit)
        client.close()
