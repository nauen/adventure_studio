# Ein laufender Hintergrundablauf kann einen Hinweis geben

Im normalen Editor für benannte Raumabläufe **Raummeldung anzeigen**
als Schritt auswählen und den Meldungstext eingeben. So kann etwa das
Statuspult nach einer Wartezeit eine Warnung zeigen, ohne dass der Spieler
erneut klickt. Es ist eine nichtmodale Raummeldung und kein
Bestätigungsfenster. Sie steht bewusst nicht in der Liste **Beim Stoppen**.

## Nachweis im regulären Studio

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/48776131608/artifacts/16518174919)
speichert im Technikgang von Station 7 eine Wartezeit von drei Sekunden,
gefolgt von „Hauptleitung noch nicht bereit.“, und öffnet beide Schritte
bei 430 Pixeln wieder. Desktop und Handy liefern dasselbe Spielpaket,
SHA-256 `9de4dc3ff275c99f319c565a73b715e6c1c464313ce2da6d6ecb5047149c9da9`.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48780523900/artifacts/16521463896)
spielte exakt diesen Export. Frühzeitiges Stoppen am Pult zeigt keine
Meldung. Ohne Stopp erscheint der gespeicherte Text ohne weiteren Klick.
Während er sichtbar ist, bleibt der Raumausgang benutzbar. Im
Kontrollraum ist die Meldung verschwunden. Beide bisherigen Spielenden
und der Kontrollspielstand bleiben erhalten. Nicht Teil dieses
Nachweises ist der Raumwechsel vor Ablauf der Wartezeit.
