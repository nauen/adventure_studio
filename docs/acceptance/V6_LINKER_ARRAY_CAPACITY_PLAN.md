# Mehr Wertelisten und -tabellen ohne Absturz im fertigen Spiel

**Native Quellprobe bestätigt. Der normale Studio-Ablauf bleibt zu prüfen.**
Die Linker-Voreinstellung von 100 Array-Plätzen ist keine Beschränkung
der Zahl der Wertelisten. Gemeinsame Listen und Tabellen bleiben vom
Spielstart an geladen; zusätzlich braucht das v6-Spiel eigene Array-Plätze
für die Spielmenü-Texte und einige andere native Zustände.

- Der [gepinnte Linker](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_ld.c#L1379-L1397)
  akzeptiert `-max-array` mit einem 16-Bit-Wert. [ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L359-L368)
  reserviert Eintrag 0. Die Option betrifft die Zahl der gleichzeitig
  benutzten Arrays, nicht die Zellen einer einzelnen Tabelle.
- Der normale Export zählt belegbare Speicherorte im erzeugten v6-Startcode
  (pinned Road-Texte, Inventarraster, Listen, Tabellen, Aktionszustände)
  und die getypten späteren Speicherorte (z. B. benannte Texte).
  Dasselbe Ziel zählt einmal, auch wenn es später erneut gesetzt wird.
  Die Position 0 zählt getrennt; unterhalb der vorhandenen Vorgabe bleibt
  der Linker-Aufruf unverändert. Kein Nutzerregler.
- Derselbe echte Station-7-Quellstand mit 52 Listen und 50 Tabellen
  [scheitert nativ bei 100 und 112 Plätzen](https://github.com/nauen/adventure_studio/actions/runs/48607900087/artifacts/16434697737).
  Mit [berechneter Tabelle von 129 Plätzen](https://github.com/nauen/adventure_studio/actions/runs/48609370531/artifacts/16433884850)
  zeigt unverändertes ScummVM, dass sich die letzte Liste und die letzte
  Tabelle tatsächlich lesen lassen. Bei identischen Linker-Eingaben
  bleibt die .001 bytegleich; im Index ändert sich nur MAXS.
- Offen: In den normalen Wertelisten eine weitere Liste erstellen,
  Desktop-Projekt speichern, frisch bei 430 px öffnen, exakt
  denselben Spieleexport erzeugen und beide Station-7-Enden aus
  diesem Export prüfen. Das ist keine neue Phasenabnahme.
