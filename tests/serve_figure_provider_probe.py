"""Actual original figure sheets returned at the provider test boundary, no live request."""
from hashlib import sha256
from pathlib import Path
import json,sys
from unittest.mock import patch
from adventure_studio.ai_provider import GeneratedImage
from adventure_studio.studio_gradio import main
assets,calls=map(Path,sys.argv[1:])
def provider(brief,*,transparent,size,reference=None):
    request=json.loads(brief)
    assert request["costume"]=="RuthOriginal" and request["target_roles"][0]["actor"]=="SpeakerRuth"
    assert transparent and size=="1024x1536" and len(request["rows"])==4
    identity="walk" if len(request["columns"])==4 else "speech"
    assert reference==((assets/"ruth-walk.png").read_bytes() if identity=="speech" else None)
    data=(assets/("ruth-walk.png" if identity=="walk" else "ruth-talk.png")).read_bytes()
    with calls.open("a") as out:
        out.write(json.dumps({"identity":identity,"prompt_sha256":sha256(brief.encode()).hexdigest(),
                              "reference_sha256":sha256(reference).hexdigest() if reference else None,
                              "png_sha256":sha256(data).hexdigest()})+"\n")
    return GeneratedImage(data,"OpenAI ImageGen Original / lokaler geprüfter Anbieteradapter, kein Liveaufruf")
with patch("adventure_studio.ai_provider.generate_openai_image",provider):
    main()

