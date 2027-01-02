"""Use an explicit image-provider response as an ordinary unapproved PNG draft."""
from hashlib import sha256
from pathlib import Path
from tempfile import mkdtemp
from io import BytesIO
from PIL import Image

_GENERATED_PREFIX = "KI-Bildentwurf / "


def generated_draft(shown_brief, current_brief, confirmed, *, transparent, size,
                    reference=None, provider=None):
    if confirmed is not True:
        raise ValueError("Bitte die Übertragung des angezeigten Bildauftrags und mögliche API-Kosten ausdrücklich bestätigen.")
    if not current_brief or shown_brief != current_brief:
        raise ValueError("Bitte den aktuellen Bildauftrag erneut laden.")
    if provider is None:
        from .ai_provider import generate_openai_image
        provider = generate_openai_image
    result = provider(current_brief,transparent=transparent,size=size,reference=reference)
    try:
        with Image.open(BytesIO(result.png),formats=["PNG"]) as image:
            if getattr(image,"n_frames",1)!=1:
                raise ValueError("Bitte ein einzelnes statisches Original-PNG erzeugen.")
            alpha = image.convert("RGBA").getchannel("A")
            low,high=alpha.getextrema()
            if transparent and not (low<255 and high>=128):
                raise ValueError("Das Inventarbild braucht transparenten Hintergrund und sichtbare Bildteile.")
            if not transparent and (low,high)!=(255,255):
                raise ValueError("Die Raum- oder Zustandszeichnung muss deckend sein.")
    except (OSError,Image.DecompressionBombError) as exc:
        raise ValueError("Der Bildanbieter lieferte kein lesbares Original-PNG.") from exc
    path = Path(mkdtemp(prefix="studio-generated-image-"))/"original.png"
    path.write_bytes(result.png)
    digest=sha256(result.png).hexdigest()
    origin=(_GENERATED_PREFIX+result.origin+" / Auftrag SHA256 "+sha256(current_brief.encode()).hexdigest()
            +(" / Raumreferenz SHA256 "+sha256(reference).hexdigest() if reference is not None else "")
            +" / PNG "+digest)
    return str(path),origin


def check_generated_origin(origin, images):
    """The automatically assigned provider provenance belongs to those exact bytes."""
    if isinstance(origin,str) and origin.startswith(_GENERATED_PREFIX):
        if len(images)!=1 or not origin.endswith(" / PNG "+sha256(images[0]).hexdigest()):
            raise ValueError("Das Original-PNG wurde seit der Erzeugung ausgetauscht. Bitte die tatsächliche Herkunft wählen.")
