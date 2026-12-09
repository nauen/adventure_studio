# Station 7: Einen Hintergrundablauf vorbereiten oder gezielt ablösen

**Quellprüfung und Abnahmevorbereitung. Noch kein neuer Studio- oder
Spielnachweis.** Die Schritte sind Teil eines regulären Hintergrundablaufs,
nicht ein separater Experteneditor. Bereits belegte normale Starts,
Abbrüche und räumliche Lebenszyklen sind keine Nachweise für diese
abweichenden Funktionen.

## Eine Diagnose vorladen, ohne sie auszulösen

Die gleiche spielweite Diagnose bleibt in der vorhandenen Ablaufwahl.
Vorbereiten, im Speicher halten und wieder freigeben erfolgen über
dasselbe benannte Ziel. Der Spielwert bleibt bis zur normalen
Auslösung unverändert. Der Ressourcennachweis trennt in unverändertem
ScummVM ein geladenes Script, ein tatsächlich gestartetes Script und
eine zur späteren Verdrängung vorbereitete Ressource.

- Vorbereiten und Schutz bei einer ersten messbaren Speicheranforderung
  bestätigen; vor dem regulären Start bleibt der Diagnosewert unverändert.
- Schutz lösen und bei zweiter Speicheranforderung dieselbe Ressource
  verdrängen lassen. Die normale Auslösung lädt sie wieder und setzt
  genau den erwarteten Spielwert.
- Ein aktiver globaler Ablauf ist laut [Interpreter als in Verwendung
  markiert](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/resource.cpp#L999-L1012).
  Den Speicherschutz nicht als Pause oder Abbruch anbieten. Die
  entsprechenden Befehle für raumlokale Abläufe nicht aus globalen
  IDs erschließen.

## Eine Diagnose durch einen anderen Ablauf ersetzen

Der zweite Ablauf erhält dieselben vor dem Übergang sichtbaren Werte.
Der bisherige Ablauf führt seinen gekennzeichneten Nachsatz nicht aus.
Ein zweiter, unabhängiger Wartungsauftrag bleibt bestehen. [Der native
Sprung](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1123-L1132)
ist kein neuer paralleler Start und kein Sprung im Editor.

Der [globale Script-Abbruch](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script.cpp#L1112-L1119)
ist davon getrennt: Er überspringt fremde Abschlussaktionen und
löscht deren Override. Keinen “Alles stoppen”-Schalter einführen, bevor
normale Eingabe, Wiederaufnahme und beide bestehenden Rettungswege
im selben auch mobil gespeicherten Export nachgewiesen sind.
