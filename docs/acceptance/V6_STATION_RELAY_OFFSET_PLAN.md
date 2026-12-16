# Station 7: Zwei veränderliche Relaissignale abstimmen

Teilnachweis für ScummC **abs** im Autorenbereich Spielablauf, keine neue Pflichtabnahme.

## Autorenablauf

Eine Ingenieurin will die Freigabe am Statusfeld davon abhängig machen, dass
zwei gespeicherte Signalwerte höchstens drei Einheiten auseinanderliegen.
Es spielt keine Rolle, welches Signal zuerst eintrifft. Die Signale bleiben
Spielwerte, so dass derselbe normale Ablauf neue Einstellungen auswertet.

Kleinste vollständige Variante: im normalen Spielwert-Werkzeug eine Aktion,
die die Abweichung zweier vorhandener Spielwerte ohne Vorzeichen in einen
Spielwert übernimmt. Bestehende numerische Bedingungen für die Toleranz
verwenden, kein zweiter Bedingungstyp und keine freie Skripteingabe.
Ungültige dynamische Quell-/Zielplätze bleiben geschützt; die Aktion schreibt
dann nicht in eine benachbarte Zelle oder einen Ersatzwert.

## Abnahme

- In Station 7 beide vorhandenen Signale und den Zielwert per regulärer
  Auswahl verbinden. Desktop speichern, mobil wieder öffnen und denselben
  Export erzeugen. Normale, vorhandene Grenze 3 für die Freigabe verwenden.
- ScummVM zeigt bei gleicher Einstellung und bei Abweichung 3 in beiden
  Richtungen die Freigabe, nicht bei Abweichung 4. Beide ursprünglichen
  Enden bleiben erhalten. Positive und negative Kontrollen sind sichtbar.
- Native Zwischenwerte als Zahlen prüfen: 32-Bit-Verhalten am skalaren Ziel
  und Zeichen-/Wortverhalten eines expliziten Listenplatzes auseinanderhalten.
  abs(-32768) ist kein gültiger vorzeichenbehafteter Word-Literalwert als
  Ergebnis; das ist kein Grund, den normalen nativen Auftrag abzulehnen.

## Native Probe

Die bestehende Station-7-Statusfläche steuert nur den Farbzeugen für die
vorhandenen ScummC-/ScummVM-Operationen. Die Compilerprobe überprüft zwei
tatsächliche Spielwerte, Differenz, abs, Grenzen und einen eigenständigen
falschen Erwartungskontrolllauf. Das ist keine Bedien- oder Produktabnahme.

[ScummC-Builtin abs](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L844-L848) ·
[ScummVM classic v6](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2826-L2829)

### Beobachtung in unverändertem ScummVM

Die [native Compilerprobe](https://github.com/nauen/adventure_studio/actions/runs/47970975243/artifacts/16127767696)
bestätigte die Beträge 0, 3 und 4, Abstand 3 in beiden Richtungen und die
Toleranzgrenze. Das Ergebnis von `abs(-32768)` war im skalaren Ausdruck
größer als 32767 und gleich dem zur Laufzeit berechneten Wert 32768.
Jeweils 2.112 Pixel bestätigten die richtige Erwartung, die absichtlich
falsche Erwartung in Gegenfarbe und die Word-Grenzprobe. Das trifft keine
Aussage über das Speichern von 32768 in einem nativen Word-Listenplatz.

## Nachweis im regulären Studio

In Station 7 wurden die beiden vorhandenen Signale und das Ziel **Abweichung
speichern in** im regulären Aktionsformular verbunden. Desktop und Handy
öffneten dieselbe gespeicherte Aktion mit beiden Quellen und erzeugten
bytegleiche Projekt- und Spieldateien.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47973807477/artifacts/16129008495) spielte genau diesen Export:
Bei Reaktorwert 48 führten Relaiswerte 45, 48 und 51 zur Freigabe. Werte 52
und 44 ergaben jeweils 4 und blieben gesperrt. Vor jeder Messung war
der Rücksetzwert 99 sichtbar. Beide bisherigen Endläufe und der
Kontrollspielstand blieben unverändert.

Der gezielte Exporttest bestätigt außerdem, dass ungültige dynamische
Quell-/Zielplätze bereits vor der jeweiligen Lese-/Schreiboperation
geprüft werden. ScummVM-Evidenz für diese Plätze, für Escape sowie für
zusätzliche Ausdrucks- und Speicherbreiten-Kontexte bleibt getrennt offen.
