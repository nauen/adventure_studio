# Prüfen, welche Animation eine Figur gerade verwendet

**Im regulären Studio nutzbar.** Ein Rätsel kann Sperren oder
Reaktionen an eine gerade aktivierte Kostümanimation koppeln, zum Beispiel
solange ein Techniker sich um eine Anlage kümmert. Heute kann der Autor
auf gesetzte Animationsmarken reagieren; diese zählen Ereignisse und
verraten nicht, welche Animation die Figur inzwischen angenommen hat.

## Geklärter Zielvertrag

Im klassischen v6 liefert [Kernel-Abfrage 212](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L3354-L3358)
das Feld `Actor::_frame`. [Der Animationsstart](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L2690-L2752)
setzt es nach dem Auflösen von Lauf-, Ruhe-, Initialisierungs- und
Sprechrollen auf den tatsächlich gestarteten Kostümslot. [Die separaten
Kostümschritte](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L2875-L2888)
ändern diese Slotnummer nicht. Die Abfrage ist weder ein Bildindex
innerhalb der Folge noch eine Aussage, dass eine einmalige Folge
irgendwann zu Ende ist. Auch eine anwesende Figur ohne geladenes Kostüm
darf nicht durch eine alte Slotnummer einen Rätselzweig auslösen.

[Der bestehende Stock-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/48328662809/artifacts/16298370935)
enthält den konkreten ScummC-Quelltext `getActorFrame(Companion) == 24`;
der darin bewirkte Wechsel des sichtbaren Schlüssels tritt ein. Dieser
unveränderte Beleg wird wiederverwendet, er ersetzt aber keinen normalen
Autoren-, Speicher- und Exportpfad.

## Normaler Bedienweg

- Im vorhandenen Bedingungseditor Figur, Kostüm und benannte Animation
  wählen. Beim Export die vorhandene native Kostümzuordnung nutzen,
  mit richtiger Raum-/Kostümprüfung. Keine ungeprüfte nackte Slot-ID als
  Benutzerwert und kein Menü speziell für den Opcode.
- Wenn zwei der Figur zuweisbare Kostüme denselben Slot verwenden, zählt
  der ausgewählte Kostümname mit. Der normale Negationsfall muss auch
  bei einem Kostümwechsel das Gegenstück der Bedingung bleiben.
- Im regulären Editor speichern, bei 430 px öffnen, Desktop-/Handy-Export
  vergleichen. Im unveränderten ScummVM beim Start einer gewählten
  Animation einen Rätselzweig schalten, nach dem Wechsel auf eine zweite
  Animation den anderen Zweig. Bewegung innerhalb der ersten Folge
  verändert den Zustand nicht. Referenzenden und Kontrollspielstand
  als bestehende Regression behalten.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48559918483/artifacts/16413391859) spielen dasselbe
bytegleich exportierte Station-7-Projekt. Die zwei im normalen
Bedingungseditor gespeicherten Varianten reagieren auf das benannte
Kostüm und die aktuelle Animation: Zwei verschiedene Bilder derselben
Animation lösen denselben Rätselzweig aus. Nach Auswahl einer anderen
Animation greift wieder der Gegenweg. Beide bisherigen Enden und der
Kontrollspielstand bleiben erhalten.
