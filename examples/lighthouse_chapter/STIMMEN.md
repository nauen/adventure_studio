# Deutsche Sprachausgabe: Credits

Die Dialogaufnahmen in dieser Fassung sind synthetisch und wurden lokal
mit Piper erzeugt: Fenna mit [eva_k](https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/de/de_DE/eva_k/x_low/MODEL_CARD),
Mara mit [Ramona](https://huggingface.co/rhasspy/piper-voices/blob/v1.0.0/de/de_DE/ramona/low/MODEL_CARD).
Das Spiel enthält nur die erzeugten Dialogzeilen, keine Modelle und
keine Sprachaufnahmen aus dem Trainingsdatensatz.

Training data for both voices was provided by M-AILABS
and its contributors. Copyright (c) 2017–2019 by the original creators at
M-AILABS. [Dataset license and disclaimer](https://github.com/i-celeste-aurora/m-ailabs-dataset#license).

Die Einspielung liegt in `stimmen.json.gz`. Das Studio exportiert sie
ohne Piper oder Internetzugriff. Um die Stimmen neu einzuspielen:
`python -m examples.lighthouse_chapter.render_voices PROJEKT.json MODELLORDNER`
mit lokal installiertem Piper und FFmpeg ausführen. Neue oder geänderte
Zeilen erscheinen im Sprachmanifest und müssen neu eingespielt werden.
