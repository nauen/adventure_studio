# Zeitverbrauchende Abläufe in einem Wenn-/Sonst-Zweig authorieren

**Vorbereitung (2-V6).** Ein Wartungsvorgang in Station 7 hat je nach
Druck einen sofortigen oder verzögerten Weg. Die Wahl soll in der
laufenden Objektinteraktion erfolgen; kein separater Hintergrundablauf,
kein synchronisierter Hilfswert und kein zweiter Editor. Der bestehende
Zweig erhält zuerst denselben Wartepunkttyp wie der Hauptablauf. Diese
Stufe behauptet keine Abdeckung aller Inszenierungsaktionen.

Im nativen Spiel bleibt der gewählte Arm während seiner Wartezeit fest.
Escape vor der Auswahl liest die dann aktuelle Bedingung; Escape in der
Wartezeit überspringt nur die Zeit und führt die noch offenen dauerhaften
Änderungen desselben Arms einmal aus. Escape nach dem gesamten Arm führt
ihn nicht nochmals aus. Beide Arme teilen den nachfolgenden Schritt.
Verschachtelung darf keine gemeinsame fremde Auswahl oder zusätzlichen
dauerhaften Spielwerte erzeugen. Das bestehende native Verhalten anderer
Schritte bleibt gleich.

**Nachweis:** Im regulären Zweigeditor einen relativen Schritt, einen
Wartepunkt und eine zweite relative Änderung anlegen; „Sonst“ führt
ohne den Wartepunkt zur gemeinsamen Folgeaktion. Desktop speichern, am
Handy wieder öffnen und bytegleich exportieren. Im unveränderten
ScummVM Druckwechsel während des Wartens und Escape davor, darin und
danach prüfen. Die beiden Änderungen werden einzeln beobachtet; keine
nochmalige erste Änderung, keine Wahl des falschen Zweigs, keine Wartezeit
im Escape-Pfad. Zwei Enden und vorhandenen Kontrollspielstand bewahren.

Auf #930 reproduzieren das bestehende Autoren-API und das Projektmodell
die künstliche Ablehnung. Das ist eine RED-Prüfung, keine Abnahme.
