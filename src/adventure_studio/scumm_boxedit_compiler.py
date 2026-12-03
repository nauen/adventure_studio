"""ScummC room input files for an extracted uppercase walkbox resource."""
from dataclasses import dataclass

from .scumm_boxedit_io import BoxEditResource, write_boxedit


@dataclass(frozen=True)
class NativeBoxeditLayout:
    """Optional document metadata, not a second copy of active room geometry."""
    reserved_zero: bytes
    trailing_order: tuple[bytes, bytes]

    def __post_init__(self):
        if not isinstance(self.reserved_zero, bytes) or len(self.reserved_zero) != 20:
            raise ValueError("Original-BOXD benötigt 20 Bytes für die reservierte Box 0")
        if self.trailing_order not in ((b"BOXM", b"SCAL"), (b"SCAL", b"BOXM")):
            raise ValueError("Original-BOXD benötigt BOXM und SCAL in der gespeicherten Reihenfolge")


@dataclass(frozen=True)
class NativeBoxeditCompilerFiles:
    boxd: bytes
    boxm: bytes
    scal: bytes


def native_boxedit_compiler_files(resource: BoxEditResource) -> NativeBoxeditCompilerFiles:
    """Supply ScummC's separate uppercase room parameters without re-encoding payloads."""
    if resource.variant != "BOXD":
        raise ValueError("Separate Compilerdateien erwarten einen nativen BOXD-Extrakt")
    if resource.matrix_bytes is None or resource.scale_bytes is None:
        raise ValueError("Nativer Compilerexport benötigt BOXD, BOXM und SCAL")
    bundle = write_boxedit(resource)
    blocks = {}
    offset = 0
    while offset < len(bundle):
        end = offset + int.from_bytes(bundle[offset + 4:offset + 8], "big")
        blocks[bundle[offset:offset + 4]] = bundle[offset:end]
        offset = end
    return NativeBoxeditCompilerFiles(blocks[b"BOXD"], blocks[b"BOXM"], blocks[b"SCAL"])
