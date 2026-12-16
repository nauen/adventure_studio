# Das Startbild eines Raumobjekts festlegen

Im normalen Objektbildeditor unter „Beim Spielstart sichtbares
Objektbild“ ein vorhandenes Bild wählen. „Automatisch“ behält das
bisherige Verhalten; „Zu Beginn unsichtbar“ blendet das Objekt am
Anfang aus. Objekte, die durch ein Rätsel oder einen Dialog sichtbar
werden, bleiben automatisch verborgen. Die Wahl ist keine Aktion beim
Raumeintritt: Zustandswechsel und geladene Spielstände werden nicht
durch das Startbild überschrieben.

[Station 7 am Desktop, bei 430 Pixeln und in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49560844504/artifacts/16893280767):
Die Anzeige startet beim ersten Besuch mit Bild 4. Der bytegleiche
Desktop-/Handy-Export enthält Zustand 4 im nativen DOBJ-Index.
Schließen schaltet auf Bild 1. Nach Verlassen und Wiederbetreten des
Raums bleibt Bild 1 erhalten. Anschließend wird Bild 1 gespeichert,
auf Bild 4 umgeschaltet und Bild 1 durch Laden wiederhergestellt.
Beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.

Die automatische Auswahl und der explizit unsichtbare Start sind im
Modell und generierten Quelltext geprüft, nicht separat in diesem
Spieltest. Der Nachweis betrifft die Anzeige in Station 7, nicht jede
Bildnummer oder jedes Objektprofil.
