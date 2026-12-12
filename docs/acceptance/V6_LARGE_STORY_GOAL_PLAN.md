# Größere Rätselgeschichten ohne unnötigen Analyseabbruch

**Vorbereitung.** Im normalen Rätsel-Editor 18 vorhandene Gegenstände
für dieselbe Tür verlangen. Bislang scheitert bereits „Rätseländerung prüfen“:
Die Analyse zählt über 100.000 Reihenfolgezustände, obwohl sich kein
Gegenstand gegenseitig blockiert. Reproduziert über denselben
Studio-Service, vor Export und unabhängig vom ScummC-Linker.

Die vorhandene Reduktion auf für das Ende relevante Aktionen bleibt.
Der neue Beweis verwendet sie nur, wenn Änderungen bereits wahre
Voraussetzungen niemals entfernen und eine Einmal-Bedingung nur durch
ihre eigene Aktion beendet werden kann. Dann können noch ausstehende,
erreichbare Schritte in einer beliebigen Reihenfolge nachgeholt werden
und ein erreichbares Ende bedeutet, dass es keinen Softlock gibt. Auch
eine unerreichbare Tür wird weiterhin abgelehnt. Rezepte, die Zutaten
verbrauchen, und andere nichtmonotone Fälle behalten die exakte Suche
und ihr bisheriges Schutzbudget.

**Abnahme:** Rätsel im normalen Studio ändern, prüfen, übernehmen und
speichern. Bei 430 px frisch wieder öffnen und denselben nativen Export
herunterladen. Im unveränderten ScummVM siebzehn Teile aufnehmen, die
Tür mit dem Schlüssel ausprobieren, das letzte Teil aufnehmen, dieselbe
Tür dann öffnen und den Keller erreichen. Das native Spielpaket wird
nicht neu gebaut. Zusätzlich ein Gegenbeispiel zur Abzweigung prüfen:
Eine andere Aktion kann eine noch nötige Wahl schließen; dieser Fall
muss in der exakten Suche bleiben.
