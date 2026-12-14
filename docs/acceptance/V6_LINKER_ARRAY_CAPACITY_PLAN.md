# Mehr Wertelisten und -tabellen ohne Absturz im fertigen Spiel

**Normaler Studio-Export und unverändertes ScummVM bestätigt.**
Die Linker-Voreinstellung von 100 Array-Plätzen ist keine Beschränkung
der Zahl der Wertelisten. Gemeinsame Listen und Tabellen bleiben vom
Spielstart an geladen; zusätzlich braucht das v6-Spiel eigene Array-Plätze
für die Spielmenü-Texte und einige andere native Zustände.

- Der [gepinnte Linker](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1379-L1397)
  akzeptiert `-max-array` mit einem 16-Bit-Wert. [ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L359-L368)
  reserviert Eintrag 0. Die Option betrifft die Zahl der gleichzeitig
  benutzten Arrays, nicht die Zellen einer einzelnen Tabelle.
- Der normale Export zählt belegbare Speicherorte im erzeugten v6-Startcode
  (Texte der festen Road-Vorlage, Inventarraster, Listen, Tabellen und
  Aktionszustände) und die späteren Speicherorte aus den Studio-Aktionen,
  etwa benannte Texte.
  Dasselbe Ziel zählt einmal, auch wenn es später erneut gesetzt wird.
  Die Position 0 ist reserviert. Wenn alles in die Standardtabelle passt,
  bleibt der Linker-Aufruf unverändert. Es gibt keine zusätzliche Einstellung.
- Derselbe echte Station-7-Quellstand mit 52 Listen und 50 Tabellen
  [scheitert nativ bei 100 und 112 Plätzen](https://github.com/nauen/adventure_studio/actions/runs/48607900087/artifacts/16434697737).
  Mit [berechneter Tabelle von 129 Plätzen](https://github.com/nauen/adventure_studio/actions/runs/48609370531/artifacts/16433884850)
  zeigt unverändertes ScummVM, dass sich die letzte Liste und die letzte
  Tabelle tatsächlich lesen lassen. Bei identischen Linker-Eingaben
  bleibt die .001 bytegleich; im Index ändert sich nur MAXS.
- [Zusammen mit der größeren Inventartabelle](https://github.com/nauen/adventure_studio/actions/runs/48610546267/artifacts/16436640789)
  stehen im selben nativen Spiel 129 Array- und 24 Inventarplätze zur
  Verfügung. Unverändertes ScummVM liest die letzte Liste und Tabelle
  und hält gleichzeitig 21 Gegenstände.
- [Reguläres Studio und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48609735928/artifacts/16436007721):
  Eine weitere Liste ganz normal anlegen, am Desktop speichern und
  bei 430 px frisch öffnen. Beide Exporte sind bytegleich.
  In Station 7 lassen sich die letzten bereits benutzten Werte aus
  der Liste und Tabelle auswerten. Beide bisherigen Endläufe und
  der Kontrollspielstand bleiben erhalten. Keine neue Phasenabnahme.
