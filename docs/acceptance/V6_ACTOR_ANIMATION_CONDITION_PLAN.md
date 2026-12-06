# Station 7: Ein Bedienfeld auf den Schritt einer Figurenanimation abstimmen

Reguläre Interaktionen sollen auf einen tatsächlich erreichten
Animationsmarker einer Figur reagieren können, nicht auf eine feste
Wartezeit oder eine zusätzlich gepflegte Story-Variable. Die vorhandenen
speziellen COUNT-Regeln für Raumstart und einen einzelnen Eingabefall
bleiben bestehen. Dieses Paket macht einen Marker im normalen
Bedingungsformular verfügbar, z.B. „Robot: Animationsmarker < 2“ und
„Robot: Animationsmarker ≥ 2“ für dieselbe Bedienaktion am Statusfeld.

**Kleinste vollständige Lösung:** Figur wählen, im vorhandenen Zahlenvergleich
eine Markerschwelle setzen und die anschließende Aktion normal bearbeiten.
Beide Seiten der Schwelle belegen, widersprüchliche Varianten abweisen und
keine veralteten Marker einer Figur in einem anderen Raum verwenden. Für
den Export den bereits im Projekt eingesetzten nativen
`getActorAnimCounter1`-Pfad nutzen, keine zeitbasierte Nachbildung.

**Abnahme im bestehenden Station-7-Projekt:**

1. Derselben normalen Aktion zwei komplementäre Reaktionen hinzufügen.
   Die betreffende Figur erhält in ihrer Animation sichtbare Marker;
   die bisherigen Alarm- und Endpfade bleiben unangetastet.
2. Beide Varianten speichern, neu öffnen und regulär als spielbares
   Archiv exportieren. Für den gezielten Test laufen zwei
   Animationsgeschwindigkeiten, damit eine feste Zeit nicht beide Fälle
   treffen kann.
3. In unverändertem ScummVM vor und ab der Grenze dieselbe Aktion
   verwenden. Der Unterschied muss sichtbar sein. Ein Neustart der
   Testanimation bzw. ein Raumwechsel darf nicht fälschlich den vorherigen
   Marker verwenden. Beide bisherigen Endpfade unverändert prüfen.

Das belegt nicht jeden Costume-Kanal, Freeze/Override oder eine
allgemeine Timeline-Abnahme.

Die Engine hält den Marker als vorzeichenlosen 16-Bit-Zähler
([ScummVM 2.8.1: CostumeData](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/actor.h#L50)).
Der Getter legt den Wert unverändert auf den Stack, während numerische
Wortliterale mit Vorzeichen eingelesen werden
([Getter](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp#L1642-L1645), [pushWord](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp#L489-L491)).
Schwellen von 32768 bis 65535 vergleichen deshalb nach derselben Verschiebung
auf beiden Seiten, ohne den native Wertebereich einzuschränken.

## Nachweis

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47627192009/artifacts/15978746152): zwei Farbvarianten am Statusfeld im normalen Studio
  erstellt und bearbeitet, im gemeinsamen Projekt gespeichert, neu geöffnet
  und als natives Spiel heruntergeladen.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47627192009/artifacts/15978522256): im identischen ZIP wechselt das Statusfeld
  nach dem zweiten Marker von Rot zu Türkis. Bei langsamerer Animation ist
  der Zielmarker erst nach 4,36 statt 1,10 beobachteten Sekunden erreicht.
  Nach erneutem Start ist die frühe Reaktion wieder möglich. Die Schwelle
  65535 löst bei einem niedrigen Zähler nicht durch Vorzeichenumbruch aus.
  Beide bisherigen Endläufe und der gespeicherte Prüfpunkt bleiben erhalten.

Die Anwesenheitsprüfung steht im generierten Code. Ein tatsächlicher
Raumwechsel der Figur bei derselben Marker-Interaktion und Abfragen in
laufenden Szenenschritten sind nicht in diesem Nachweis enthalten.
