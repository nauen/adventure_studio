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

### Minimaler Integrationsvertrag

- Neben „Mit Escape überspringbar“ in derselben vorhandenen Sequenz
  zwei unabhängige Einstellungen anbieten: „Eingaben während der Szene
  sperren“ und „Mauszeiger während der Szene ausblenden“. An der
  ausgewählten Variante gemeinsam speichern. Wenn eine andere Variante
  ausgewählt wurde, darf ein verspätetes Speichern ihre Werte nicht
  überschreiben. Ohne Auswahl keine Änderung.
- Im Modell zusätzliche Flags standardmäßig weglassen; ein bestehendes
  Projekt ohne Flags bleibt unverändert. Erwartete vier Fälle: weder
  Regler noch Cursor ändern; nur Eingabe; nur Cursor; beide. Falsche
  Typen nicht still in Wahrheitswerte umwandeln.
- In `playable_sequence` die passenden weichen Off-Aufrufe einmal
  vor dem normalen oder überspringbaren Ablauf ausgeben. Die umgekehrten
  On-Aufrufe einmal hinter dem gemeinsamen Ablauf und vor dem vorhandenen
  terminalen `startRoom`/`shutdown` ausgeben. Keine harten Ein-/Aus-
  Aufrufe: eine äußere Sperre darf auch nach normalem Ende oder Escape
  noch bestehen. Die bereits vorhandene Escape-Endzustandslogik bleibt
  unverändert. Das gilt für die Sequenz, nicht für asynchrone Raum-Cues.
- Kleiner Modell-/Exporttest: Flag-freies Projekt und Exportquelle bleiben
  gleich; alle vier Kombinationen bleiben nach Speichern/Wiederöffnen
  getrennt; die Aufrufreihenfolge bleibt auch mit terminalem Raumwechsel
  intakt. In der Browserprobe zwei Varianten verschieden einstellen,
  wechseln und erneut öffnen. Die Stock-Abnahme prüft zusätzlich echte
  Klicks normal und nach Escape, die unabhängige Cursor-Sichtbarkeit und
  erhaltene äußere Sperre. Ein bestehender Wartepunkt reicht als Szene;
  keine neue Timeline oder Runtime dafür einführen.

### Erkenntnis aus der ersten Studio-Abnahme

[Desktop und Mobil](https://github.com/nauen/adventure_studio/actions/runs/47989130212)
erzeugten denselben gespeicherten Stand und verlinkten Export. Das
unveränderte ScummVM zeigte bei einer überspringbaren Szene mit reiner
Eingabesperre dennoch keinen Zeiger (sichtbarer positiver Kontrollfall
vorher). ScummC Roads beide Cutscene-Hooks schalten Zeiger *und* Eingabe
fest aus und wieder ein. Nur ausdrücklich konfigurierte Szenen erhalten
deshalb einen eigenen Szenentyp: Die vorhandenen Hooks überlassen
ihnen die beiden separaten weichen Zähler, während der native
Escape-Override unverändert aktiv bleibt. Projekte ohne diese
Einstellungen behalten den unveränderten Bootstrap.

### Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47992998925/artifacts/16136949740):
Beide Optionen wurden an zwei verschiedenen Interaktionen eingestellt,
gespeichert und mobil erneut geöffnet. Desktop und Mobil erzeugten
dasselbe Spiel-ZIP. In beiden Durchläufen ignorierte die Eingabesperre
den echten Klick (je 18 gemessene Frames), ließ den Zeiger aber bei
300 gemessenen Cursor-Pixeln sichtbar. Erst ein neuer Klick nach dem
normalen Abschluss oder Escape löste Schließen aus. Bei der getrennten
Zeigeroption fiel die sichtbare Änderung auf 0 Pixel; nach dem
Raumwechsel waren der Zeiger und eine neue Tür-Eingabe wieder verfügbar.
Beide ursprünglichen Endläufe und der Kontrollspielstand bestanden.

Der frühere direkt native Zählertest ist weiterhin ein eigener Nachweis;
verschachtelte Studioprojekte sind damit nicht vollständig abgenommen.
