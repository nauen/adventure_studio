# Geprüfter KI-Vorschlag bis zum spielbaren Leuchtturm (4-KI / 4-PLAY)

**Vorbereitung, keine Phasenabnahme.** Die vorhandene KI-Story-Regie soll
ein Regel- und Ressourcenpaket für eine normale Szene vorschlagen: Ein
Messingsiegel liegt im Hafen und öffnet die Werkstatt. Der bisherige
Schlüssel bleibt sichtbar im Spiel, öffnet die Werkstatt aber nicht mehr.
Die Änderung soll vor der Übernahme nachvollziehbar sein und danach im
normalen Studio bearbeitet werden können.

1. Im vorhandenen, vollständigen Leuchtturm-Projekt den Wunsch eingeben.
   Gegen eine feste Antwort an der Provider-Grenze prüfen: neuer
   Gegenstand, Position und geänderte Rätselbedingung im Prüfbericht.
   Keine API-Schlüssel oder Projektdaten ins Testnetz senden.
2. Vor der Bestätigung bleibt die heruntergeladene Projektdatei fachlich
   unverändert. Nach ausdrücklicher Übernahme sind in derselben Datei
   der neue Gegenstand und die neue Türbedingung vorhanden. Eine zweite,
   unabhängige Vorschau verwerfen; sie darf nicht versehentlich übernehmbar
   bleiben. Nicht unterstützte oder veraltete Vorschläge nicht anwenden.
3. Das Siegel danach im gewöhnlichen Szeneneditor verschieben. Am Desktop
   speichern, am Handy öffnen und bytegleich exportieren. Im unveränderten
   ScummVM als Gegenprobe erst den alten Schlüssel verwenden (Tür bleibt
   zu), danach das Siegel am geänderten Ort holen und verwenden (Werkstatt
   erreichbar). Regulären Weg bis zum Ende und Speichern/Laden bewahren.

Der feste Provider prüft die tatsächliche UI, den Parser, die
Story-Validierung und den Exportvertrag, nicht die Qualität oder
Erreichbarkeit eines bezahlten KI-Dienstes. Ein Live-Anbieter-Smoke ist
getrennt und benötigt einen ausdrücklich aktivierten Testzugang. Keine
neue Laufzeit, kein zweiter Projektzustand und kein Export-Rohskript.

## Bereits nachgewiesen

Auf dem Vorbereitungszweig mit Basis #948 erneut geprüft:
[Positiver Chrome- und ScummVM-Lauf](https://github.com/nauen/adventure_studio/actions/runs/49073228063/artifacts/16659217058)
und [Chrome-Negativtest](https://github.com/nauen/adventure_studio/actions/runs/49073228109/artifacts/16659201465).
Der positive Desktop-/Handy-Export ist bytegleich mit dem früheren
Nachweis. Der zuvor sichtbare Schlüssel öffnet die Werkstatt weiterhin
nicht, das bearbeitete Siegel schon. Der Negativtest bestätigt, dass weder
eine nicht unterstützte Änderung noch ein Vorschlag aus einem zuvor
geöffneten Projekt übernommen werden kann. Beide Tests verwenden den
festen Anbieter ausschließlich im Testprozess.


In Chrome am Stand #926 erzeugte der reguläre KI-Knopf einen sichtbaren
Prüfbericht. Vor Bestätigung enthielt der heruntergeladene gemeinsame
Projektstand keine Änderung. Nach ausdrücklicher Übernahme enthält
derselbe Download das Siegel an X152/Y100; die erzeugte Türregel verlangt
das Siegel und der frühere Schlüssel bleibt ein Inventargegenstand.

Auf diesem Vorbereitungszweig ließ sich der zweite Vorschlag in Chrome
verwerfen; der Übernahme-Knopf war danach deaktiviert. Anschließend wurde
das Siegel im normalen Szeneneditor auf X96/Y100 verschoben und das
gesamte Projekt wieder gespeichert. Der exakte Story-Abgleich enthält
nur die gewollte Positionsänderung; die geänderte Türregel bleibt bestehen; der
verworfene Vorschlag wurde nicht übernommen. [GitHub Actions mit Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/49000879804/artifacts/16628371572)
belegt, dass das wieder geöffnete 430-px-Projekt bytegleich zum
Desktop exportiert (`56ef30c43ab0a91035899f1c5636b719e51f43d4ed1975e9a1c06493a429b5fa`).
Im unveränderten ScummVM sperrt die Werkstatt den bisherigen Schlüssel,
das bei X96/Y100 aufgenommene Siegel öffnet sie. Das Spiel erreicht
das Ende direkt und aus einem selbst angelegten Spielstand. Die
bisherige Werkstatt-Rezeptlogik wurde in demselben Spiel geprüft.

[Separater Chrome-Negativtest mit Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/49003307658/artifacts/16629331926):
Eine nicht unterstützte Änderung wird sichtbar abgewiesen, kann nicht
bestätigt werden und lässt den vollständigen Projektdownload unverändert.
Nach einer gültigen Vorschau und dem Öffnen einer anderen Projektversion
sind Übernehmen und Verwerfen deaktiviert; der Download ist bytegleich
mit der neu geöffneten Version.

Beide Nachweise stammen aus dem Vorbereitungszweig und verwenden eine
feste Anbieterantwort. Ein Live-Anbieter-Smoke war nicht Teil der Prüfung.
Keine Integration und keine formale Abnahme von 4-KI oder 4-PLAY.

Für den lokalen Test die feste Anbieterantwort nur im Testprozess
einsetzen und die übliche Studio-App starten:

```sh
PYTHONPATH=src:tests:. python -c 'from adventure_studio import ai_provider; from adventure_studio.studio_gradio import main; from gradio_browser_review_ai_story import fixture_provider; ai_provider.generate_openai_operations = fixture_provider; main()'
PYTHONPATH=src:tests:. python tests/gradio_browser_review_ai_story.py /tmp/studio-ki-nachweis
```

## Erneut auf Basis von `9d2fc49` geprüft

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49332427721/artifacts/16780905748):
Desktop und Handy exportieren das bytegleiche Spielpaket
`56ef30c43ab0a91035899f1c5636b719e51f43d4ed1975e9a1c06493a429b5fa`.
Der alte Schlüssel öffnet die Werkstatt nicht, das im Szeneneditor
verschobene Siegel schon. Das Spiel erreicht das Ende direkt und erneut
nach Laden. Eine nicht unterstützte Änderung lässt den gespeicherten
Stand unberührt; beim Öffnen einer anderen Version wird ein alter
Vorschlag ungültig. Nachweis mit festen Testantworten auf dem
Vorbereitungszweig, ohne Live-Anbieter und ohne formale Phase-4-Abnahme.
