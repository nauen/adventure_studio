# Station 7: sichtbare Verkleidung und darauf reagierende Interaktion

Abgenommener Teilpfad für Phase 2 ([#645](https://github.com/nauen/adventure_studio/pull/645)).
Ein Kostüm ist eine Spielressource und nicht nur eine Farbe. Im regulären
Interaktionseditor kann dieselbe Figur ein anderes vorhandenes Kostüm
anziehen und ein Rätsel auf das tatsächlich getragene Kostüm reagieren.

- [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47449268046/artifacts/15902515518):
  beide angelegten Varianten in einer neuen Sitzung geöffnet, Werte geprüft
  und genau diese Datei kompiliert und verlinkt.
- [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47453099247/artifacts/15902873213):
  derselbe Export, Original → Verkleidung → stabil → Original. Zweite Figur
  unverändert, bisheriger Alarm sichtbar und hörbar, beide Endläufe Exit 0.
  Hashes beider Spieldateien und der gespeicherten Browser-Datei abgeglichen.

## Prüfumfang und offene Varianten

- ScummC: [getActorCostume (v6, 0x91)](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L288)
  liest [die wirkliche Kostümressource](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1622-L1625).
  [setActorCostume (0x9D4C)](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L416)
  betrifft [die ausgewählte Figur](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L2024-L2041).
  Keine zweite Spielvariable, keine Ersatzfigur, kein Färben als Kostümwechsel.
- Im regulären Interaktionseditor den freien Zug am Statuspanel im
  Technikgang verwenden. Das unveränderte Referenzprojekt enthält
  `SpeakerTechnician` (orange, `StationTechnicianCostume`) und
  `SpeakerRobot` (blau, `StationRobotCostume`). Zwei Varianten desselben
  Verbs: Trägt die Technikerin den Originalanzug, Roboterkostüm setzen;
  trägt sie das Roboterkostüm, Originalanzug setzen. Alle Eingaben über
  vorhandene Projektbezeichnungen statt native Nummern auswählen.
  Weder Druck/Alarmquittierung am Statuspanel noch Roboter ändern.
- Kleinste vollständige Lösung: Kostümreferenz als Teil von Aktion und
  Bedingung; fehlende Figur oder Ressource vor Speicherung/Export sichtbar
  ablehnen. Zwei Vergleiche desselben Actors mit unterschiedlichen
  Kostüm-IDs sind disjunkt; nach dem Wechsel darf derselbe Klick nicht
  auch die zweite Variante auslösen. Keine Annahme gemeinsamer
  Animationsindizes: Die beim Start gesetzten Rollen gegen das Zielkostüm
  prüfen und nötige Stand-/Lauf-/Sprechrollen aus dessen Daten übernehmen.
  [Classic COST blendet eine sichtbare Figur aus und ein und setzt die
  Palettenzuordnung zurück](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/actor.cpp#L3210-L3250).
  Daher nicht still Erhalt der vorherigen Zuordnung versprechen.
- Im Browser zwei Varianten speichern, öffnen, deren Auswahl erneut
  ablesen und von dort exportieren. Bereits gespeicherte Alarm- und
  NPC-Bindungen vergleichen. Der verlinkte Quelltext enthält beide nativen
  Kostümvergleiche und Aktionen, aber keinen neu angelegten Spiegelzustand.
  Gespeicherte Datei und beide verlinkten Spieldateien per Hash zuordnen.
- In unverändertem ScummVM vor dem Alarm: Standbild Original → ein Zug
  (Verkleidung) → stabil bei zwei Beobachtungen → ein Zug (Original).
  Die native Bildprüfung prüft tatsächliche Kostümpixel an derselben
  Figur, die unveränderte zweite Figur und schließt einen bloß leeren
  Platz aus. Anschließend den normalen Alarmablauf und beide bestehenden
  Endläufe spielen. Den bestehenden Statuspanel-Push ausdrücklich prüfen.
- Zunächst sichtbare Nebenfigur und vorhandene Classic-COST-Ressourcen.
  Spielerfigur, deaktiviertes Kostüm, eigene Animationen mit anderen
  Rollennummern, Persistenz über Raumwechsel und natives Speichern/Laden
  sowie weitere Aufrufkontexte nur als belegt führen, wenn tatsächlich
  geprüft. Zielprofilgrenzen getrennt von noch offenen Studio-Pfaden halten.
