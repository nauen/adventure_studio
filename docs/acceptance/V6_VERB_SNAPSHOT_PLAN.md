# Spielmenü: Spielaktionen ausblenden und dieselben Aktionen zurückholen

Eine Szene mit vorübergehend eingeschränkter Bedienung soll ausgewählte
Spielaktionen kurz aus der Leiste nehmen und danach genau diese Aktionen,
inklusive Name, Symbol, Position und Tastenkürzel, zurückbringen. Andere
Aktionen bleiben bedienbar. Dazu im normalen Interaktionseditor mehrere
vorhandene Spielaktionen auswählen und eine Satznummer zuordnen. Das
Verwerfen betrifft den gemerkten Satz, nicht die Projektdefinition.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L603-L611)
  hat drei Operationen aus demselben Block. [Unverändertes ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2570-L2620)
  verschiebt bei „merken“ nur aktive Einträge, stellt bei „zurückholen“
  die gemerkten Einträge wieder aktiv und verwirft bei „löschen“ nur die
  Einträge der gewählten Satznummer. Wiederherstellen kann einen aktiven
  Eintrag derselben Aktion ersetzen. Ausgewählte Symbole einzeln als
  inklusive Bereiche mit identischem Anfang und Ende ausgeben. Nicht
  dazwischenliegende, nicht ausgewählte Aktionen mitnehmen.
- [VerbSlot](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/verbs.h#L47-L55)
  hält intern eine 16-Bit-Kennung, [das Format](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L1127-L1135)
  speichert sie als Byte. 0 bedeutet aktiv, nicht „gemerkt“. Positive
  Satznummern 1–255 bleiben beim Spielen und Speichern bytegetreu.
- Native Menüfunktionen operieren auf Spielaktionsslots, nicht bloß auf
  verschiedenen Bildstilen. Die vorhandene Aktion zum Umbenennen oder
  Ein-/Ausblenden bleibt davon getrennt. Prüfen, wie die Bootstrap-Menüpflege
  auf fehlende aktive Slots reagiert, bevor man die Funktion als frei
  mischbar mit Raumwechsel oder Ersetzen von Aktionen bezeichnet.
- Erster Spielnachweis: Zwei getrennte Aktionen auswählen, merken und
  nach einem sichtbaren Zwischenzustand wiederherstellen. Eine
  nicht ausgewählte Aktion bleibt sichtbar und klickbar. Bilder oder
  Text und ein Tastenkürzel nach der Wiederherstellung bestätigen. In
  einem zweiten Satz Verwerfen prüfen; Wiederherstellen soll aus diesem
  Satz nichts zurückbringen. Auslöser zum Zurückholen sind nicht selbst
  Teil des ausgeblendeten Satzes. Normale Chrome-/430px-Wiederöffnung,
  derselbe exportierte Build, beide bisherigen Referenzendungen.
