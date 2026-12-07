# Station 7: Ein Spielverb je nach Rätselstatus anbieten

Ein vorhandenes Spielverb soll im normalen Interaktionseditor sichtbar
und anklickbar, sichtbar und gesperrt oder ausgeblendet sein. Kein
zweites Bedienprofil und keine neue Verb-ID; bestehende Beschriftung,
Taste und Objektregel können unverändert bleiben.

Am Statusfeld wird **Ansehen** durch Ziehen ausgeblendet, durch Drücken
sichtbar gesperrt und durch Schließen wieder freigegeben. Der normale
Studio-Speicherstand muss nach mobilem und Desktop-Wiederöffnen alle
drei Werte anzeigen und sich ohne Nacharbeit exportieren lassen. Im
identischen Export in unverändertem ScummVM prüfen:

- Verbzeile: sichtbar → ausgeblendet → sichtbar und gesperrt → sichtbar.
- Klick, L und Rechtsklick lösen den Statushinweis nur vor der Änderung
  und nach der Freigabe aus. Ein Rechtsklick darf nicht über das
  übliche Alternativverb die Sperre umgehen.
- Beide vorhandenen Endläufe und der Kontrollspielstand bleiben erhalten.
  Der lokale Escape-Test prüft den letzten aus der Sequenz übernommenen
  Modus; eine verifizierte Live-Speicherung mitten in der Sperre ist
  ein separater Anwendungsfall.

ScummC stellt `setVerbOn`, `setVerbOff` und `verbDim` bereit. Die
ursprüngliche klassische Oberfläche schaltet die Verben beim Einblenden
und bei der Maus-Aktualisierung erneut an. Der exportierte Ablauf muss
den gewünschten Modus deshalb auch in diesen Wegen berücksichtigen.

## Nachweis

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47741273735/artifacts/16026340995) speicherte die drei Änderungen und öffnete sie auf Handy und Desktop wieder. Die bisherigen Interaktionen blieben unverändert.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47744578678/artifacts/16027422522) prüfte genau denselben Export. Die Verbzeile zeigte 388 → 0 → 388 → 388 Schriftpixel, im gesperrten Zustand in anderer Farbe. Linksklick, L und Rechtsklick zeigten den Hinweis vor der Änderung und nach Freigabe, nicht aber beim ausgeblendeten oder gesperrten Verb. Beide bisherigen Endläufe und der Kontrollspielstand waren unverändert.

Neue Verb-IDs, frei gestaltete Verbflächen und Speichern mitten in der Sperre sind hier nicht nachgewiesen.
