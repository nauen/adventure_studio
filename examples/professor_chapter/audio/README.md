# Originalmusik und lokale Rollenvertonung

Vier eigene 16-Takt-Kompositionen (41,739 s) verwenden ein gemeinsames
Originalmotiv in unterschiedlichen Arrangements: Kammer-Nachtstück im
Büro, zurückhaltendes Archiv, bewegteres Café und tiefes, gespanntes
Laborthema. Die Originaldaten sind die vier unkomprimierten VOCs;
`score.py` reproduziert WAV und VOC mit den bestehenden Studio-Werkzeugen.
Keine fremde Musik, Melodie, Aufnahme oder Samples. Der normale
Studio-Editor spielt jede importierte Datei als wiederholte Raumkulisse
und stoppt sie beim Verlassen. Die Prüfsummen stehen in
`original-music.sha256`.

`story-authoring-manifest.json` ist der Autorenplan mit den tatsächlichen
stabilen Projekt-IDs und Texten, keine ersatzweise erstellte Projektdatei.
`speech-pronunciation-de.json` enthält natürliche deutsche Aussprache
getrennt vom unveränderten Untertitel. Alle Sprachdateien werden im
normalen Studio lokal aus dem gewählten Piper-Modell aufgenommen.

## Stimmen / Quellenangaben

Die konkret verwendeten lokalen Modelle einschließlich Dateigröße,
Prüfsumme und Release stehen in [piper-models.json](piper-models.json).
Modelle und Trainingsdaten sind nicht Teil dieses Repositories:
[Piper Voice Release v1.0.0, deutsche Stimmen](https://huggingface.co/rhasspy/piper-voices/tree/v1.0.0/de/de_DE).
Die Modelle `de_DE-kerstin-low` und `de_DE-thorsten-medium` basieren laut
zugehörigen Model Cards auf CC0-Sprachdaten. Für `de_DE-ramona-low`,
`de_DE-karlsson-low` und `de_DE-eva_k-x_low` wird der M-AILABS
Speech Dataset (M-AILABS, i-celeste-aurora) angegeben:
[Dataset und Lizenzhinweise](https://github.com/i-celeste-aurora/m-ailabs-dataset).
Die mitgelieferten per-voice Model Cards und Dataset-Bedingungen bleiben
maßgeblich. Das CI-Setup installiert lediglich die Release-gepinnten
Binaries lokal, sendet keine Dialogtexte an einen Server und übernimmt
keine vorproduzierte externe Sprachaufnahme.
