# Deutsche Sprachausgabe: Credits

Die Dialogaufnahmen in dieser Fassung sind synthetisch und wurden lokal
mit Piper erzeugt: Fenna mit [eva_k](https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/de/de_DE/eva_k/x_low/MODEL_CARD),
Mara mit [Ramona](https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/de/de_DE/ramona/low/MODEL_CARD).
Das Spiel enthält nur die erzeugten Dialogzeilen, keine Modelle und
keine Sprachaufnahmen aus dem Trainingsdatensatz.

Training data for both voices was provided by M-AILABS
and its contributors. Copyright (c) 2017–2019 by the original creators at
M-AILABS. [Dataset license and disclaimer](https://github.com/i-celeste-aurora/m-ailabs-dataset#license).

## Stimmen im Adventure Studio bearbeiten

Das Studio-Projekt enthält die zugeordneten Aufnahmen. Spielen, Speichern
und Exportieren benötigen weder Piper noch eine Internetverbindung.

Für neue Aufnahmen installiere die optionale Studio-Sprachfunktion und FFmpeg
lokal. Lege die Piper-ONNX-Modelle mitsamt ihrer jeweiligen
`.onnx.json`-Konfiguration in den durch `ADVENTURE_STUDIO_PIPER_MODELS`
angegebenen Ordner. Siehe die Anleitung **Ganze Rolle vertonen** in der
[Projekt-README](https://github.com/nauen/adventure_studio#readme).

1. Öffne das Leuchtturm-Studio-Projekt und den Reiter **Native Interaktionsabläufe**.
2. Wähle im Bereich **Ganze Rolle vertonen** Fenna oder Mara und das passende lokale Stimmmodell. Lade die Sprechzeilen. Vorhandene Aufnahmen bleiben standardmäßig erhalten; aktiviere deren Ersetzen nur für eine beabsichtigte Neuaufnahme.
3. Korrigiere bei Bedarf den Sprechtext einer Zeile und speichere die Aussprachekorrektur. Der sichtbare Untertitel bleibt unverändert. Die Korrektur gehört zur aktuellen Aufnahmevorbereitung; beim erneuten Laden der Rolle beginnt der Sprechtext wieder mit dem Untertitel.
4. Wähle **Rolle aufnehmen und anhören**, prüfe die vorbereiteten Clips und übernimm sie mit **Geprüfte Stimmen zuordnen**.
5. Speichere das gesamte Studio-Projekt. Die übernommenen Aufnahmen und ihre Zuordnung bleiben beim Wiederöffnen erhalten. Exportiere das normale Spiel-ZIP und entpacke es vollständig zum Spielen in ScummVM.

## Historische Referenz-Erstellung

Die ursprüngliche Einspielung der Kapitelvorlage liegt in `stimmen.json.gz`.
Das damalige Python-Rezept
`python -m examples.lighthouse_chapter.render_voices PROJEKT.json MODELLORDNER`
mit lokalem Piper und FFmpeg dient zur Reproduktion der Referenzvorlage,
nicht als Voraussetzung für die Arbeit im Studio.
