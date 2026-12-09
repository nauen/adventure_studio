# Professor: Die Aktionsleiste nach einem Gespräch wiederherstellen

**Vorbereitung, keine Umsetzung oder Abnahme.** Im normalen
Interaktionseditor ein sichtbares Spielverb und einen benannten
Aktionssatz wählen. Einen Ausgangssatz ablegen, zeitweise eine andere
Aktion sichtbar machen und später den Ausgangssatz wiederherstellen.
Das Spielmenü und der reguläre Spielstand bleiben unverändert.

Der native Befehl [verschiebt den vorhandenen Eintrag aus der aktiven
Leiste](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2583-L2617).
Er erzeugt keine unveränderliche Kopie. Wiederherstellen ersetzt den
aktiven Eintrag mit derselben Verb-ID und verbraucht den abgelegten
Eintrag. Löschen eines abgelegten Eintrags verändert aktive Verben nicht.
Nicht zwischen den Verben liegende IDs eines numerischen Bereichs
mitbewegen: zunächst eine Aktion pro ausgewähltem Verb, ohne Quote auf
die Zahl der Schritte. Satznamen stabil auf positive native IDs abbilden;
0 bedeutet aktiv und ist kein Ablagefach. Der zur Laufzeit breitere
Wert wird im [v6-Spielstand als Byte serialisiert](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L1123-L1135).
Nur 1–255 bleiben über echtes Speichern und Laden identisch.

## Spielbeweis

- Im vorhandenen Professor-Referenzprojekt die Büroaktion ändern, über
  das reguläre Studio speichern, mobil wieder öffnen und unverändert
  exportieren.
- Das Ausgangsverb mit einer eindeutigen Beschriftung und Taste prüfen.
  Ablegen; die Klickfläche und Taste müssen ausfallen, das Nachbarverb
  funktioniert unverändert. Ein Ersatz mit derselben Verb-ID erhält eine
  andere Beschriftung und Taste. Wiederherstellen zeigt den ursprünglichen
  Text und reagiert nur auf die ursprüngliche Taste. Ein als Grafik
  dargestelltes Verb braucht denselben unabhängigen Nachweis mit Bild,
  sichtbarer Verfügbarkeit und Text in der Satzzeile.
- Einen zweiten Satz derselben Verb-ID befüllen, gezielt löschen und
  zeigen, dass der aktive Satz und der erste abgelegte Satz erhalten bleiben.
  Einen Spielstand dazwischen anlegen, laden und erst danach den ersten
  Satz wiederherstellen und prüfen.
  Bei Escape darf kein bereits ausgeführtes Ablegen ein zweites Mal
  stattfinden. Die vorhandenen Laborwege und Enden bleiben erhalten.
- Prüfen, ob die Studio-übliche Verfügbarkeits- und Textalias-Kennzeichnung
  dem jeweiligen nativen Eintrag folgt. Eine globale Variable pro Verb-ID
  allein kann den aktiven und abgelegten Zustand nicht unterscheiden.
