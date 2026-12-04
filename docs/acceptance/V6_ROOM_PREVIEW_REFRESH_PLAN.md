# Schneller Raumwechsel ohne veraltete Vorschau-Fehler

Vorbereitung während der Laufbox-Abnahme. Kein zweiter Produktzweig.

Beim Öffnen des bestehenden Station-Projekts steht im Raum Control das
Objekt Tool in der Auslöserauswahl. Beim Wechsel nach Service treffen im
Browser kurz der neue Raum und die alte Objektauswahl zusammen. In
[der Browser-Diagnose](https://github.com/nauen/adventure_studio/actions/runs/47312637299/artifacts/15830371445)
erzeugt diese Kombination fünf Fehler der Dropdown-Vorverarbeitung. Der
Renderer verwirft die alte Objektauswahl danach korrekt. Das ist getrennt von
der Bedingungsentwurf-Korrektur zu bewerten.

Ein direkter Test mit den wirklichen Gradio-Bindings zeigt: Verbindungen,
Ausgangsfelder, Ankunftsvorschau, Hotspot-Vorschau und Objektmaske behandeln
diese Kombination in ihren lesenden Funktionen bereits als leer/ungültig.
Der Fehler entsteht vor dem jeweiligen Handler. Der
[Vertragstest](../../tests/test_native_room_preview_refresh_plan.py) prüft
die lesenden Handler, ihre Bindings und die unveränderte Eingabeprüfung der
Speicheraktionen.

Bei der Abnahme mit dem vorhandenen Spiel schnell Control → Service →
Control wechseln. Nach Service nur Objekte dieses Raums anbieten; in
Control muss der Werkzeug-Hotspot wieder verfügbar sein. Keine alten
Bilder/Felder stehen lassen, keine Fehlerbanner, keine Projektdatei soll
sich allein durch Vorschauen ändern. Vorschauereignisse pro Ansicht
zusammenfassen und späte, veraltete Vorschauen verdrängen. Keine allgemeine
Lockerung der Prüfung für Speichern, Export, Raumverbindungen oder
Maskenänderungen.
