"""One locally selected image, with an explicit provider metadata boundary."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

from PIL import Image


@dataclass(frozen=True)
class LocalObjectImage:
    content: bytes

    def metadata(self):
        if not isinstance(self.content, bytes):
            raise ValueError("Bitte ein lokales PNG für das Objektbild auswählen.")
        try:
            with Image.open(BytesIO(self.content)) as source:
                if source.format != "PNG":
                    raise ValueError("Bitte ein lokales PNG für das Objektbild auswählen.")
                width, height = source.size
                source.verify()
        except (OSError, Image.DecompressionBombError) as error:
            raise ValueError("Das ausgewählte PNG ist nicht lesbar.") from error
        digest = sha256(self.content).hexdigest()
        return dict(source_id="picked-object-image", digest=digest, width=width, height=height,
                    target_kind="item", asset_kind="object_sprite")
