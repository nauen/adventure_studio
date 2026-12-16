# Eine Nebenfigur aus der Szene nehmen und zurückholen

Im normalen Interaktionsablauf „Figur aus der Szene nehmen“ wählen und
die Figur angeben. Sie wird ohne Hilfsraum ausgeblendet. Ist sie bereits
nicht in der aktiven Szene oder inzwischen die Spielfigur, bleibt der
Zustand unverändert. „An einem Raumobjekt platzieren“ kann sie später
zurückholen. Das Entfernen setzt die Figur nicht auf ihre Startwerte zurück.

Im [Station-7-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49400372131/artifacts/16815325414)
wurde die Aktion im normalen Editor angelegt, gespeichert und im
430-px-Browser erneut geöffnet. Desktop und Handy erzeugten denselben
regulären Export (`d5385cbee662d1e326d24bc6a87551d8e934e4a76587ce993e39af0fb33103cd`).
Das separate Testspiel meldete in unverändertem ScummVM beide Übergänge:
Service → „in keinem Raum“ und zurück nach Service. Beide echten
Protokolle wurden im Studio geladen und richtig ausgewertet. Beide
bestehenden Spielenden und der Kontrollspielstand blieben erhalten.
Die Escape-Reihenfolge und die Schutzbedingung für die aktuelle
Spielfigur sind gezielt im Quelltest geprüft, nicht separat in ScummVM.
