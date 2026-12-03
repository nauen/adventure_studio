"""Prepare native CHAR from selected scalable fonts and the exact slot plan."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from .localization import LanguageCatalog, LocalizedLine, canonical_catalog_json, charset_plan, parse_catalog
from .studio_native_charset_assignment import NativeCharsetAssignment, verify_custom_charset_for_export


@dataclass(frozen=True)
class PreparedScalableFont:
    assignment: NativeCharsetAssignment
    scumm_bitmap: bytes
    font_sha256: str
    fallback_sha256: str
    catalog_sha256: str


def _digest(path: Path) -> str:
    hasher = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def _font_catalog(source: str | None) -> LanguageCatalog:
    return (parse_catalog(source) if source else
            LanguageCatalog("en", ("en",), (LocalizedLine("font.sample", (("en", "ABC"),)),)))


def prepare_scalable_font(latin_font: Path, char_executable: Path,
                          catalog_source: str | None = None, fallback_font: Path | None = None,
                          *, builder=None) -> PreparedScalableFont:
    """Return a lossless, assignable v6 result without modifying a project."""
    latin = Path(latin_font)
    fallback = Path(fallback_font) if fallback_font else latin
    char_tool = Path(char_executable)
    if any(path.suffix.lower() not in {".ttf", ".otf"} or not path.is_file()
           for path in (latin, fallback)):
        raise ValueError("Für die Spielschrift eine gültige TTF- oder OTF-Datei auswählen.")
    if not char_tool.is_file():
        raise ValueError("Das gebaute ScummC-Werkzeug char fehlt.")
    catalog = _font_catalog(catalog_source)
    canonical = canonical_catalog_json(catalog)
    plan = charset_plan(catalog)
    catalog_hash = sha256(canonical.encode("utf-8")).hexdigest()
    primary_hash = _digest(latin)
    fallback_hash = _digest(fallback)
    if builder is None:
        from .scumm_language_package import build_language_package
        builder = build_language_package
    with TemporaryDirectory(prefix="studio-custom-typeface-") as work:
        staging = Path(work)
        manifest = builder(canonical, latin, fallback, char_tool, staging)
        native = (staging / "multilingual-font.char").read_bytes()
        bitmap = (staging / "multilingual-font.bmp").read_bytes()
    if (manifest.get("format_version") != 1 or manifest.get("catalog_sha256") != catalog_hash
            or manifest.get("char_sha256") != sha256(native).hexdigest()
            or primary_hash != _digest(latin) or fallback_hash != _digest(fallback)):
        raise ValueError("Prüfsumme der Schriftquelle, des Katalogs oder des CHAR-Exports stimmt nicht.")
    expected = {f"{code:02X}": chr(code) for code in range(32, 127)}
    expected.update({f"{slot:02X}": char for char, slot in plan.extra_glyphs})
    if manifest.get("glyph_map") != expected or not bitmap.startswith(b"BM"):
        raise ValueError("Der Schriftgenerator hat die erwartete Glyphen-Zuordnung oder Bitmap nicht geliefert.")
    assignment = NativeCharsetAssignment(native, plan.extra_glyphs)
    verify_custom_charset_for_export(assignment, plan)
    return PreparedScalableFont(assignment, bitmap, primary_hash, fallback_hash, catalog_hash)

@dataclass(frozen=True)
class ScalableFontPreview:
    prepared: PreparedScalableFont
    project_sha256: str


def _project_fingerprint(raw: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Bitte zuerst ein natives Studio-Projekt öffnen.")
    return sha256(raw.encode("utf-8")).hexdigest()


def preview_scalable_font(raw: str, latin_font: Path, char_executable: Path,
                          catalog_source: str | None = None, fallback_font: Path | None = None,
                          *, builder=None) -> ScalableFontPreview:
    project_hash = _project_fingerprint(raw)
    prepared = prepare_scalable_font(latin_font, char_executable, catalog_source, fallback_font,
                                     builder=builder)
    return ScalableFontPreview(prepared, project_hash)


def accept_scalable_font_preview(raw: str, latin_font: Path, catalog_source: str | None,
                                  preview: ScalableFontPreview | None,
                                  fallback_font: Path | None = None) -> NativeCharsetAssignment:
    """Check that the just-rendered resources are still the ones on screen."""
    if preview is None or preview.project_sha256 != _project_fingerprint(raw):
        raise ValueError("Projekt geändert. Die Spielschrift nochmals prüfen.")
    latin = Path(latin_font)
    fallback = Path(fallback_font) if fallback_font else latin
    catalog = _font_catalog(catalog_source)
    catalog_hash = sha256(canonical_catalog_json(catalog).encode("utf-8")).hexdigest()
    prepared = preview.prepared
    if (prepared.font_sha256 != _digest(latin)
            or prepared.fallback_sha256 != _digest(fallback)
            or prepared.catalog_sha256 != catalog_hash):
        raise ValueError("Schriftquelle oder Sprachkatalog geändert. Die Spielschrift nochmals prüfen.")
    verify_custom_charset_for_export(prepared.assignment, charset_plan(catalog))
    return prepared.assignment
