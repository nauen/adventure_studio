# Beim Wechsel einer SCUMM-Kostümanimation die passenden Ebenen erhalten

**Im normalen Studio teilweise nachgewiesen.** [Originaldaten und Browserbilder](https://github.com/nauen/adventure_studio/actions/runs/47692466772/artifacts/16006145430). Bei einem
mehrschichtigen Kostüm kann eine neue Animation nur einzelne Ebenen
ändern. Ein typischer Fall ist eine Figur mit eigener Mimik oder
einem Gegenstand vor dem Körper. Der Kostümbetrachter soll beim
Wechsel sofort zeigen, welche Ebene weiterläuft, ausgeblendet wird
oder wieder erscheint. Die Vorschau verändert keinen Spielstand.

## Referenzfall

Ein [mit dem verwalteten ScummC kompiliertes Zweiebenen-Kostüm](https://github.com/nauen/adventure_studio/actions/runs/47691296776/artifacts/16004694545)
enthält Stand, Gehen und eine Anweisung zum Wieder-Einblenden. Der
Stand animiert die vordere Ebene. Gehen setzt nur den Körper und
blendet die vordere Ebene aus. Das Wieder-Einblenden darf weder den
Körper zurücksetzen noch der vorderen Ebene ein Startbild erfinden.

- Start in Stand → zweiten Schritt anzeigen → Gehen wählen: Nur der
  Körper bleibt sichtbar. Wieder-Einblenden vor einem weiteren Schritt
  zeigt genau das bisherige zweite Vordergrundbild.
- Dasselbe nach einem weiteren Vorschau-Schritt zeigt wieder das erste
  Vordergrundbild: Ausgeblendete Spuren laufen nativ weiter.
- Beim Öffnen einer anderen Kostümdatei oder nach explizitem
  Vorschau-Reset existiert kein vorheriger Cursor. Ein alleiniges SHOW
  erfindet daher keine Ebene. Ansichtszustand wird nicht ins Projekt
  gespeichert und ist an dieselbe geladene Kostümdatei gebunden.

Gleiches Prinzip im
[ScummC-Viewer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_cost.c#L562-L630)
und in der [Classic-COST-Ausführung von ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/costume.cpp#L1030-L1074):
SHOW/HIDE ändern die Sichtbarkeit, ohne den Cursor der betroffenen
Ebene zu ersetzen. Der [Schrittpfad](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/costume.cpp#L1119-L1179)
hält den Cursor ausgeblendeter aktiver Ebenen nicht an.

Desktop und Handy zeigten dieselben 15 → 9 → 0 → 9 und später wieder
15 Vordergrundpixel. Die Vorschau wurde zurückgesetzt, ohne ein Bild zu
erfinden. Einzelbildvorschau und Abspielen/Pause blieben im selben
Browserlauf grün. Weitere Varianten und Kostümformate bleiben offen.
