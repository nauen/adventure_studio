"""Use original generated artwork at the provider boundary; no external API use."""
from hashlib import sha256
from pathlib import Path
import json
import sys
from unittest.mock import patch
from adventure_studio.ai_provider import GeneratedImage
from adventure_studio.studio_gradio import main

assets=Path(sys.argv[1])
calls=Path(sys.argv[2])
def provider(brief,*,transparent,size,reference=None):
    request=json.loads(brief)
    identity=request.get("scene_id") or request.get("target_id")
    filenames={"MeridianChamber":"meridian-room.png","MeridianRoute":"meridian-cabinet-open.png",
               "ItemPolarisLens":"polaris-lens.png"}
    assert identity in filenames, request
    if identity=="MeridianRoute":
        assert not transparent and reference== (assets/"meridian-cabinet-reference.png").read_bytes()
    else:
        assert reference is None and transparent==(identity=="ItemPolarisLens")
    data=(assets/filenames[identity]).read_bytes()
    with calls.open("a") as out:
        out.write(json.dumps({"identity":identity,"prompt_sha256":sha256(brief.encode()).hexdigest(),
                              "reference_sha256":sha256(reference).hexdigest() if reference else None,
                              "png_sha256":sha256(data).hexdigest()},ensure_ascii=False)+"\n")
    return GeneratedImage(data,"OpenAI ImageGen Original / lokaler geprüfter Anbieteradapter, kein Liveaufruf")

with patch("adventure_studio.ai_provider.generate_openai_image",provider):
    main()
