# Ein laufender Hintergrundablauf kann einen Hinweis geben

Noch nicht umgesetzt. Vorhandene Raummeldungen lassen sich über
Objektinteraktionen zeigen, nicht als Schritt des bestehenden Editors
für benannte Hintergrundabläufe. Damit fehlt ein normaler Autorenweg
für zeit- oder zustandsabhängige Hinweise ohne weiteren Spieler-Klick.

**Kleinste vollständige Abnahme:** In Station 7 einen Hintergrundablauf
über das Alarmpult starten, zwei Sekunden warten und im Technikgang
eine normale Raummeldung anzeigen. Sowohl Warten als auch Meldung im
vorhandenen Ablaufeditor bearbeiten, speichern und bei 430 px wieder
öffnen. Beide Exporte müssen bytegleich sein.

**Stock ScummVM:** Vor dem Ablauf und bei sofortigem Stoppen kein
Hinweis. Nach Ablauf ohne weiteren Klick sichtbarer Hinweis im
Technikgang; normales Gehen/Interagieren bleibt möglich. Beim
Verlassen vor Ablauf darf der Hinweis nicht im Folgeraum erscheinen.
Beide Referenzenden und der Kontrollspielstand bleiben erhalten.
Der Schritt nutzt die normale nichtmodale Raummeldung, nicht das
Bestätigungsfenster. Eine Meldung darf im Stop-/Aufräumteil nicht
versehentlich eine blockierende Wartezeit erzeugen.

Der gezielte Service-Test zeigt zunächst den tatsächlichen fehlenden
Speicherpfad. Er ersetzt weder die Bedienprobe noch die Laufzeitabnahme.
