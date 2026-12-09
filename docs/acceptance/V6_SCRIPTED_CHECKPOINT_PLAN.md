# Spielablauf: nativen Zwischenstand aus dem normalen Editor sichern oder laden

**Neue Grundfunktion, kein zusätzliches Standard-Speichermenü.** Im
normalen Interaktionseditor „Zwischenstand sichern“ und „Zwischenstand
laden“ auswählen. Die sichtbare Nummer verbindet beide Aktionen. Eine
laufende Hilfe-/Todesszene kann damit an den letzten vorgesehenen
Spielzustand zurückkehren. Nicht mit dem ererbten ScummVM-Menü oder mit
dem bereits nachgewiesenen Spielneustart verwechseln.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L387-L392)
  bietet saveLoadThing mit zwei Werten. [Stock v6](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2134-L2140)
  nimmt Auftragsart und Nummer an; [Schleife](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/scumm.cpp#L3071-L3108)
  führt erst später 1 = Sichern bzw. 2 = Laden aus. Folgeschritte nicht
  ohne Semantik für den noch laufenden Auftrag behandeln; beim Laden
  darf kein vorbereiteter späterer Übergang des verworfenen Zustands
  weiterlaufen. Naheliegender erster Pfad nach Wiederherstellung der
  Eingabe am Schluss der Interaktion.
- [Slotfeld](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/scumm.h#L943-L947)
  ist ein Byte. 0 bis 255 als Eingabe zulassen, darüber explizit
  ablehnen statt in einen anderen Slot umzubrechen. In der v6-DOTT-
  Spielkennung behandelt der Interpreter Slot 0 bei Ton anders; der
  erste Lauf benutzt deshalb Slot 1 und behauptet nichts über Slot 0.
- [Speicherdatei](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L921-L925)
  benutzt für diesen Antrag .cNN, nicht .sNN wie das normale
  Menü. „Zwischenstand“ heißt hier spielgesteuert und getrennt, nicht
  flüchtig. Sichern auf dieselbe Zwischenstandnummer darf die zuvor
  angelegte **Zwischenstandsdatei** ersetzen, nie den normalen Slot.
- Kleine Abnahme: Im Leuchtturm den Schlüssel holen, im regulären
  Projekt zwei passende Aktionen für Slot 1 anlegen und mobil
  wieder öffnen. Im unveränderten Export den Zwischenstand sichern,
  danach das Inventar/den Rätselzustand sichtbar verändern, dann
  die alte Lage laden. Mit eigenem Test-Save-Verzeichnis außerdem
  .c01 und einen real über das ScummVM-Menü erzeugten .s01
  unterscheiden; dessen Prüfsumme darf sich nicht ändern und
  er muss im üblichen Menü ladbar bleiben. Beide bestehenden
  Endwege bleiben Regression, keine Änderungen an echten Spielständen.

[Browser- und Laufzeitnachweis](https://github.com/nauen/adventure_studio/actions/runs/48274285359/artifacts/16269159754): Der gleich nummerierte
Spiel-Zwischenstand und manuelle Speicherplatz laden je ihren eigenen
Inventarzustand. Die Prüfsummen beider Dateien bleiben beim Laden beim
ursprünglichen Stand. Beide Leuchtturm-Endläufe wurden bestätigt.
