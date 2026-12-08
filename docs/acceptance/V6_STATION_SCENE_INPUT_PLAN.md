# Station 7: Eine Einspielung vor Eingaben schützen

Offene Phase-2-Arbeit, kein Studio-Nachweis. Solange eine kurze Szene am
Statusfeld läuft, sollen versehentliche Klicks kein Rätsel auslösen.
Danach muss die alte Bedienung sofort wieder funktionieren. Die Autorin
entscheidet getrennt, ob der Zeiger dabei sichtbar bleibt. Kein Menü für
Bytecode, keine pauschale Sperre für den übrigen Spielablauf.

## Native Grundlage

[ScummVM v6](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1085-L1124)
führt Zeigerzustand und Eingabezähler getrennt. Direktes Ein/Aus schreibt
1/0; die verschachtelbaren Operationen ändern den Zähler um eins.
Ein Zeigerwert größer als 1 ist ein gemeldeter Enginefehler, keine
Editorgrenze. [Verb-Eingaben](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/verbs.cpp#L541-L556)
werden bei einem Eingabezähler von 0 oder darunter nicht ausgelöst.
Die ScummC-Symbole
[`VAR_CURSORSTATE`, `VAR_USERPUT`](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/include/scummVars6.s)
sind das native Zustandszeugnis. Der Compiler-/Stock-Lauf prüft außerdem
einen wirklichen gesperrten und einen erfolgreichen späteren Klick. Er
ist keine Abnahme der Studio-Bedienung.

## Nächster Autorenweg und Abnahme

- In der vorhandenen Interaktion Eingaben während einer zeitlich begrenzten
  Szene sperren; Zeigersichtbarkeit getrennt und verständlich bearbeiten.
  Speichern, am Handy erneut öffnen, ohne neue Seiten denselben Export bauen.
- Der Spieler löst die kurze Einspielung mit Ziehen aus. Schließen am selben
  Statusfeld darf währenddessen keine zweite Aktion auslösen. Derselbe Klick
  danach muss sie auslösen, ohne dass der alte Klick nachgeholt wird.
- Normaler Abschluss, Escape und ein Raumwechsel aus der Szene dürfen keine
  Bedienungssperre zurücklassen. Eine fremde fortbestehende Sperre muss nach
  verschachtelter Einspielung erhalten bleiben. Zahlenwerte getrennt vom
  bildlichen und interaktiven Verhalten prüfen; keinen Cursor-Effekt aus
  einem reinen Laufzeitwert allein ableiten.
- Nur das benutzte Paar an Aktionen ist mit diesem Szenario abgenommen.
  Die restlichen Cursor-Optionen (Bild, Hotspot, Transparenz) sind eigenständige
  Autorenfälle. Keine Änderung der bestehenden drei Referenzspiele.

### Native Beobachtung

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47978600855/artifacts/16131762495) bestätigte Zeiger- und Eingabezähler einschließlich der verschachtelten Werte, 28 Frames ohne Auslösen des gesperrten Klicks, anschließende Freigabe und den erfolgreichen neuen Klick. Alle drei Farbzeugen hatten jeweils 2.112 sichtbare Pixel. Escape, Raumwechsel und der normale Autorenweg bleiben offen.
