"""Opt-in OpenAI adapter; the deterministic story core never imports an SDK."""

from __future__ import annotations

import os
from dataclasses import dataclass
import base64
import binascii


def generate_openai_operations(system: str, user: str) -> str:
    """Call the Responses API only when the author explicitly requests it."""
    if not os.environ.get("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY ist nicht gesetzt; die KI-Anbindung ist optional")
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ValueError("OpenAI-SDK fehlt: pip install -e '.[ai]'") from exc

    client = OpenAI(timeout=45.0, max_retries=1)
    response = client.responses.create(
        model=os.environ.get("ADVENTURE_STUDIO_AI_MODEL", "gpt-4.1-mini"),
        store=False,
        input=[{"role": "developer", "content": system},
               {"role": "user", "content": user}],
        text={"format": {"type": "json_object"}},
    )
    if not response.output_text:
        raise ValueError("Die KI hat keinen JSON-Vorschlag zurückgegeben")
    return response.output_text


@dataclass(frozen=True)
class GeneratedImage:
    png: bytes
    origin: str


def generate_openai_image(brief: str, *, transparent: bool, size: str, reference: bytes | None = None) -> GeneratedImage:
    """One explicit, paid Images API call. Never invoked during export or automatic refresh."""
    if not os.environ.get("OPENAI_API_KEY"):
        raise ValueError("OPENAI_API_KEY ist nicht gesetzt; du kannst weiterhin ein Original-PNG importieren.")
    try:
        from openai import OpenAI, APIError
    except ImportError as exc:
        raise ValueError("OpenAI-SDK fehlt: pip install '.[ai]'") from exc
    # Images API (developers.openai.com/api/reference/resources/images/methods/generate):
    # GPT Image returns PNG bytes as base64. Disable automatic retry of a
    # possibly billed operation; an author can explicitly request another image.
    model = os.environ.get("ADVENTURE_STUDIO_IMAGE_MODEL", "gpt-image-2.6-sunburst")
    client = OpenAI(timeout=180.0, max_retries=0)
    args = dict(model=model,prompt=brief,n=1,quality="high",size=size,
                background="transparent" if transparent else "opaque",output_format="png")
    try:
        result = (client.images.edit(image=("raumreferenz.png",reference,"image/png"),**args)
                  if reference is not None else client.images.generate(**args))
        if not result.data or len(result.data)!=1 or not result.data[0].b64_json:
            raise ValueError("Der Bildanbieter hat kein einzelnes PNG zurückgegeben.")
        png = base64.b64decode(result.data[0].b64_json,validate=True)
    except APIError as exc:
        raise ValueError("Bildanbieter konnte die Anfrage nicht abschließen. Prüfe Modellzugriff, API-Konfiguration "
                         "und Abrechnung vor einem erneuten Versuch.") from exc
    except binascii.Error as exc:
        raise ValueError("Der Bildanbieter lieferte ungültige Bilddaten.") from exc
    return GeneratedImage(png,f"OpenAI Images API / {model}")
