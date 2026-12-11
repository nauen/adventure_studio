# Gesprochene Zeile nach einem Raumtransfer

**Zu prüfen, nicht abgenommen.** Eine Figur, die im Autorenablauf in einen
anderen Raum versetzt werden kann, soll dort im vorhandenen Schritt
„Gesprochene Zeile“ auswählbar sein. Der Vorbehalt für Aufnahmen bleibt:
Die optionale VOC-Datei gehört zum Raum der Zeile. Keine Änderung an der
Figurdefinition, keine Kopie der Figur und kein zusätzlicher Editor.

1. Im vorhandenen Station-7-Transfer vom Technikgang zum Kontrollraum
   den Roboter als Sprecher am Werkzeug wählen, Zeile speichern und bei
   430 px neu öffnen. Mit dem vorhandenen Export beide ZIPs vergleichen.
   Der Prüftest darf die Zeile nicht in die Eingabedatei schreiben.
2. In einem separaten ScummVM-Aufruf im Kontrollraum zunächst ohne
   Roboter dieselbe Aktion am Werkzeug auslösen. Danach im Technikgang
   am Alarmpult den normalen Transfer auslösen, in den Kontrollraum
   zurückkehren und dieselbe Aktion wiederholen. Dabei den Roboter vor
   der Zeile im Zielraum über seine native Kostümfarbe erkennen.
3. Aus dem realen Renderbild die Schrift oberhalb der Figur gegen
   denselben Bildbereich ohne Zeile vergleichen. Mauszeiger außerhalb
   halten; Figur/Kostüm und Leiste nicht in die Schriftmessung einbeziehen.
   Vor dem Transfer und nach Ablauf der Zeile darf die Schriftprobe
   nicht anschlagen. Abweichenden tatsächlich beobachteten Laufzeitfall
   prüfen, nicht aus dem Namen von actorSay ableiten.
4. Dasselbe ZIP unverändert für beide Station-7-Enden und den
   Kontrollspielstand verwenden. Den Speziallauf in einem getrennten
   Spielstart ausführen, damit der Transfer die Normalroute nicht
   beeinflusst. Ausgangspunkt: vorhandene Station-Probe mit
   `service_observer` und `service_check_only`; aus dem Technikgang führt
   der Ausgang bei (240,400) zurück, Werkzeug bei (304,400).
