# Station 7: Eine laufende Objektaktion vom Statuspult aus abbrechen

**Phase 2, native Autorenabnahme offen.** Am Statuspult eine alte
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
  erreichen. Das Ziel muss ein anderes Raumobjekt mit authorierter
  Aktion sein. Ein nachträgliches Aktivieren solcher Optionen in einer
  beliebigen Zielvariante darf die vorhandene Abbruchaktion nicht
  unbemerkt unsicher machen.
