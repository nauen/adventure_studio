# Professor: Während eines Gesprächs die richtigen Aktionen anbieten

**Quellabgleich mit Abnahmekriterien, keine Produktabnahme.**
Vorhandene Aktionen sollen im normalen Studio gemäß der Aufgabe
umgeschaltet und kontextgerecht wiederhergestellt werden. Die
Quellprüfung unterscheidet unsichtbar, sichtbar deaktiviert und
aus einem gespeicherten Satz gelöscht. Ein gespeicherter Satz ist
kein Spielstand. Die überladene native Kommandoliste soll nicht
als Expertenoberfläche erscheinen.

- **Aktionssatz wechseln.** Im Professor wählt ein Gespräch einen
  alternativen Satz. Vor/her und nach dem Verlassen werden die
  richtigen Bilder, Beschriftungen, Klickflächen und Tasten sichtbar.
  Beim Überspringen wird exakt der richtige Ausgangssatz wiederhergestellt.
  Gespeicherte und aktive Sätze müssen im Gegenversuch unabhängig
  sein. Die drei bereits vorgesehenen Wege und bestehenden Enden
  bleiben unverändert.
- **Eingabe bewusst unterbrechen.** Ausblenden des Mauszeigers,
  Pausieren und Eingabe einer neuen Aktion sind drei verschiedene
  Zustände. Abbrechen eines Spielerauftrags verwirft nicht das
  Spiel oder bereits Gelöstes. Relative Szenenschalter bleiben
  verschachtelbar; ein absoluter Schalter darf nicht stillschweigend
  eine andere Szene freigeben.
- **Sichtbares Verhalten belegen.** Interaktionsbild und dynamischer
  Aktionstext werden anhand eines gespeicherten Spielzustands
  nachgewiesen. Die bereits vorhandene statische Aktion ist keine
  Abnahme für den Laufzeitwechsel. Nur kleine, isolierte Proben für
  seltene Start-/Pause-/Neustartfälle, ohne bestehende Spielstände
  zu verändern.

Wie immer den regulär gespeicherten und wieder geöffneten
Studioexport in unverändertem ScummVM abnehmen. Der Quellabgleich
fremder Engineprofile ersetzt den Nachweis im v6-Zielprofil nicht.
