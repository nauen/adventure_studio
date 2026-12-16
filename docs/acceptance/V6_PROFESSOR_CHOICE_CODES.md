# Professor: Archivwerte anhand der Platznummer auswählen

Im normalen Editor ordnet die Aktion **Wert anhand einer Auswahl setzen**
einem Spielwert eine geordnete Liste von Zahlen zu. Die Platznummern beginnen
bei 1. Mit leerem Ersatzwert bleibt der bisherige Zielwert bei ungültigen
Plätzen erhalten; mit einem ausdrücklich gewählten Ersatzwert übernimmt
die Aktion diesen Wert. 100 Werte entsprechen der belegten nativen
Stack-Listenobergrenze, nicht einer kleineren Produktquote.

## Nachweis

- Im Professor-Spiel beide Formen als getrennte Aktionen anlegen, speichern
  und am Desktop sowie am Handy erneut öffnen. Archiv und relevante
  Spielressourcen sind in beiden Exporten bytegleich.
- Unverändertes ScummVM bestätigt die Codes 41, 7 und 83, die Grenzen
  0 und 4 mit und ohne Ersatz, den gespeicherten Ersatzwert nach dem Laden
  und die ursprünglichen Enden.
- Die Auswahl und Veröffentlichung bestehender Interaktionsvarianten bleiben
  unverändert. Die bestehende Variantenabnahme wurde mit demselben Studio-Code wiederholt.

[Autoren- und Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/47960976000/artifacts/16124500878) · [Separate Opcode-Kontrolle](https://github.com/nauen/adventure_studio/actions/runs/47942732132/artifacts/16113159237)
· [Bestehende Variantenabnahme](https://github.com/nauen/adventure_studio/actions/runs/47961419981/job/147124492931)
· [Eigenständige native Leerlistenprüfung](https://github.com/nauen/adventure_studio/actions/runs/47961718024/artifacts/16124520958)

Der Befund zählt als Teilnachweis, nicht als neue Pflichtabnahme.
Native Escape- und dynamische Auswahl-/Zielplätze bleiben separat.

## Mehrere erlaubte Archivcodes

Im vorhandenen Bedingungsformular einen Spielwert oder Wertelistenplatz und
**ist einer von** wählen. Jede Zahl kommt in eine eigene Zeile; ohne Werte
passt die Bedingung nie. Dieselbe Auswahl gibt es in der zweiten und in
weiteren Vergleichszeilen. Zwei Varianten dürfen sich nicht überschneiden.

Das Projekt wurde im normalen Desktop-Studio bearbeitet, gespeichert, auf
Desktop und Handy erneut geöffnet und bytegleich exportiert. In unverändertem
ScummVM akzeptierte eine einzige Bedingung 41, 7 und 83. Code 12 nahm den
separaten Zweig; −8 löste keine der Meldungen aus. Der dynamisch gewählte
Registerplatz 1 passte, Platz 2 sowie ungültige Plätze 0 und 3 nicht, obwohl
0 in der erlaubten Liste stand. Die leere Auswahlaktion erhielt 12 ohne
Ersatzwert; mit Ersatzwert setzte sie −9. Beide bestehenden Endläufe bestanden.

[Desktop- und Handy-Editor](https://github.com/nauen/adventure_studio/actions/runs/47968103127/artifacts/16125174824) ·
[Identischer Export in Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47967451577/artifacts/16126886290) ·
[Bestehende Variantenabnahme](https://github.com/nauen/adventure_studio/actions/runs/47968105450/job/147146918826)

Die Funktionsliste weist konkrete Teilnachweise aus. [Aktuelle Spielwerte
in den Listen](V6_LIVE_SELECTION_OPERANDS_PLAN.md#nachweis-im-regulären-studio)
sind inzwischen im normalen Studio und in ScummVM bestätigt. Freie Ausdrücke
und weitere Aufrufkontexte bleiben offen.
