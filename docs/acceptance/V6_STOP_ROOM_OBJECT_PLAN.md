# Station 7: Eine laufende Objektaktion vom Statuspult aus abbrechen

**Phase 2, dieser Autorenablauf ist abgenommen.** Am Statuspult eine alte
Prüfroutine abbrechen, ohne die zweite Anzeige anzuhalten. Die Aktion
steht neben dem Auslösen und Warten im normalen Interaktionseditor.
Bereits ausgeführte Schritte und eigenständige Folgeabläufe werden nicht
zurückgesetzt. Eine neue Anfrage kann dieselbe Prüfung wieder starten.

- „Andere Objektaktion abbrechen“ an „Schließen“ ergänzen. Das Alarmfeld
  auswählen, speichern, auf einem schmalen Bildschirm erneut öffnen
  und über den normalen Studio-Download exportieren.
- Beide laufenden Aktionen kommen von derselben Spielerinteraktion.
  Die zweite Anzeige muss sich trotz Abbruch sichtbar ändern. Die
  abgebrochene erste darf nach ihrer üblichen Dauer nicht nachziehen,
  muss sich danach aber neu starten lassen. Ein Abbruch im Leerlauf ist
  unschädlich. Beide bisherigen Endläufe und der Kontrollspielstand bleiben.
- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L230)
  beendet über [ScummVM](https://github.com/scummvm/scummvm/blob/750f2373fb100efe08c6444e36b68c01387fc307/engines/scumm/script.cpp#L262-L291)
  die aktiven Slots des gewählten Objekts, nicht nur eines Verbs. Ein
  aktiver Escape-Override darf nicht abgebrochen werden. Aktionen mit
  eigener Eingabe-, Zeiger- oder Hintergrundsperre müssen ihre Freigabe
  erreichen. Das Ziel muss ein anderes Raumobjekt mit im Studio erstellter
  Aktion sein. Ein nachträgliches Aktivieren solcher Optionen in einer
  beliebigen Zielvariante darf die vorhandene Abbruchaktion nicht
  unbemerkt unsicher machen.

## Nachweis im regulären Studio

[Chrome und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48140214745/artifacts/16208685163): Im Statuspult
wurde genau der einmalige Abbruch des Alarmfelds ergänzt. Nach dem frischen
Öffnen bei 390 px lieferte das Studio exakt die beiden in ScummVM
verwendeten Spieldateien.

Ein Abbruch im Leerlauf ließ das Pult bedienbar. Im Parallelversuch wurde
die zweite Anzeige nach 3,020 Sekunden fertig; die abgebrochene erste blieb
auch über ihr ursprüngliches Zeitfenster hinaus stehen. Nach neuem Start
lief sie in 5,036 Sekunden regulär zu Ende. Beide bisherigen Endläufe und
der Kontrollspielstand bleiben erhalten.

Der erste reguläre Export scheiterte an der früheren Deklarationsreihenfolge
für später definierte Raumobjekte. Der korrigierte Export behält denselben
gespeicherten Autorenstand unverändert bei. Auslösen, Warten, Abbruch und
Aktivitätsbedingung auf ein später definiertes Objekt sind zusätzlich
strukturell geprüft.
