# Referenzadventures – verbindliche fachliche Abnahme

**Entscheidung 30.11.2026.** Drei konkrete Spiele sind Entwicklungs- und
Akzeptanzreferenzen für Adventure Studio. Keine drei Engines, keine
Sonderexporter, keine hartkodierten Spiel-/Raum-/Item-IDs im Produktcode.
Die Spiele werden nacheinander fertiggestellt; gemeinsame Anforderungen
aus allen drei sind von Anfang an bekannt. Produktziel und voller nativer
SCUMM-v6-Scope bleiben bestehen. Diese Spezifikation ist kein Ist-Nachweis.

## R1 – Das Geheimnis des Leuchtturms

**Prämisse:** In einer Sturmnacht ist das Leuchtfeuer ausgefallen. Die
Hafenmeisterin beauftragt die Spielfigur, das Licht wieder einzuschalten.

Räume: Hafen, Werkstatt, Leuchtturm-Maschinenraum, Laternenraum. Eigene
Hintergründe, begehbare Flächen, Vordergrundobjekte und Perspektive.
NPC Hafenmeisterin gibt Hinweise und reagiert auf den Fortschritt.
Gegenstände: Werkstattschlüssel, Draht, defekte Sicherung, reparierte
Sicherung, Notiz. Spielzustände: Werkstatt offen, Strom an, Licht an.

| ID | Spielerablauf / Akzeptanz |
| --- | --- |
| LH01 | Am Hafen mit der Hafenmeisterin sprechen, Schlüssel erhalten; Werkstatt mit Schlüssel öffnen. Falscher Gegenstand öffnet nichts. Hin-/Rückweg erreichbar, Schlüssel bleibt erhalten. |
| LH02 | Draht und defekte Sicherung aufnehmen und kombinieren; beide Eingänge verschwinden, genau eine reparierte Sicherung entsteht. Falsche Kombination verändert nichts; Notiz und Schlüssel bleiben. Rezept unabhängig von Klickreihenfolge, sofern als ungeordnet authoriert. |
| LH03 | Reparierte Sicherung in den Kasten einsetzen; nur sie wird verbraucht, Strom und sichtbare Kastenanzeige wechseln. Ohne Sicherung kein Strom. Rückkehr erhält Zustand. |
| LH04 | Im Laternenraum Lichtschalter betätigen; ohne Strom kein Licht, mit Strom leuchtet der Turm. Hafenmeisterin bestätigt Erfolg, Spielende erreichbar. |
| LH05 | Nach Reparatur Spiel speichern, weitergehen, laden: Inventar, Strom und Zugänge wiederhergestellt; zum selben Ende weiterspielen. |

Erstes vollständiges Spielziel: LH01–LH05 über regulär erstelltes,
gespeichertes und erneut geladenes Studio-Projekt bis zum Spielende
in stock ScummVM. Bestehende Hafen-/Keller-/Ketten- und Rezeptprojekte
auf Wiederverwendung prüfen; nicht neu bauen, was bereits funktioniert.

## R2 – Der verschwundene Professor

**Prämisse:** Eine Ermittlerin sucht einen Professor, der eine riskante
Entdeckung versteckt hat. Zwei unabhängige Hinweise führen zum Versteck.

Räume: Büro, Archiv, Café, Labor/Versteck. NPCs: Assistentin, Archivar,
Zeugin, Professor. Gegenstände: Notizbuch, Archivkarte, Foto, Aktenfragment,
Passierschein. Wissen/Zustände: Hinweis Archiv, Hinweis Zeugin, Zugang,
Entscheidung zur Veröffentlichung.

| ID | Spielerablauf / Akzeptanz |
| --- | --- |
| PF01 | Im Büro Notizbuch finden und Assistentin befragen. Neue Dialogoption nach Hinweis, unbekannte Optionen nicht auswählbar. |
| PF02 | Archivweg: Karte erhalten, Aktenfragment mit Notizbuch abgleichen, Ort erfahren. Alternativer Caféweg: Foto zeigen, Zeugin befragen, Ort erfahren. Beide Wege unabhängig und in beliebiger Reihenfolge lösbar; fehlender Hinweis sperrt Zugang. |
| PF03 | Passierschein aus Archiv oder Gespräch erhalten und Labor betreten. Beide Alternativen verwenden dieselbe allgemeine Zustands-/Bedingungslogik, kein Spiel-ID-Sonderfall. |
| PF04 | Im Labor Professor und Assistentin als getrennte Actors sichtbar; Gespräch mit beiden, unterschiedliche Wissens- und Dialogzustände. Fund kann gezeigt werden, ohne ihn zu verbrauchen. |
| PF05 | Entscheidung veröffentlichen oder schützen; jeweils eigene Konsequenz und erreichbares Ende. Save/Load vor Entscheidung erlaubt beide Enden; erhaltenes Wissen und Inventar stimmen. |

R2 muss mindestens beide unabhängigen Lösungswege und beide Enden über
reguläre Authoring-/Exportpfade nachweisen. Keine kombinatorische Explosion
aller Dialogreihenfolgen; nur fachlich unterschiedliche Pfade.

## R3 – Notfall auf Station 7

**Prämisse:** Ein Stromausfall gefährdet die Raumstation. Die Spielfigur
muss Energieversorgung und Luftschleuse sichern, bevor die Evakuierung beginnt.

Räume: Kontrollraum, Technikgang mit Verdeckung, Reaktorraum, Luftschleuse.
NPCs: Technikerin und Wartungsroboter. Gegenstände: Werkzeug, Ersatzrelais,
Kühlmittel. Zustände: Hauptstrom, Kühlung, Alarm, Schleuse, Countdown.

| ID | Spielerablauf / Akzeptanz |
| --- | --- |
| ST01 | Alarm löst sicht-/hörbare Sequenz aus; Technikerin und Roboter bewegen sich unabhängig im Gang hinter Vordergrundobjekten. Spieler bleibt im vorgesehenen interaktiven Abschnitt handlungsfähig. |
| ST02 | Werkzeug und Ersatzrelais finden, Relais einsetzen, Kühlung aktivieren. Reihenfolge ist fachlich relevant; falsche Aktion verändert nicht unzulässig den Zustand. Inventar und Objektzustände folgen demselben allgemeinen Modell wie R1/R2. |
| ST03 | Nach Reparatur Zeitfenster starten; rechtzeitige Bedienung öffnet Schleuse, verspätete Bedienung führt zu sichtbarem Alarm und wiederholbarem Versuch, kein Softlock. Kein erfundener Runtime-Opcode. |
| ST04 | Kamera folgt Actors bzw. schwenkt zur Schleuse, Animation, Sound und Musikwechsel sind gekoppelt. Abschlusssequenz überspringbar, mit identischem notwendigen Endzustand. |
| ST05 | Spiel vor Zeitfenster speichern und laden; Alarm/Inventar/Versorgung stimmen, Versuch erneut möglich. Evakuierung auslösen und Ende erreichen. |

R3 wird nach R1/R2 ausgebaut. Keine isolierte Kamera-/Masken-/Actor-Variante
ohne konkreten ST-Akzeptanzbedarf; keine unbelegte volle Engine-Kompatibilität.

## Erweiterungen als Autorenabnahme

Diese Erweiterungen sind neue Abnahmepunkte späterer Phasen; sie ändern
nicht die bereits belegten PF01–PF05, LH01–LH05 und ST01–ST05.

| ID | Änderung im regulären Studio | Erfolg im unveränderten ScummVM |
| --- | --- | --- |
| PF06 | Vorhandenes Professor-Projekt öffnen. Im Café der Zeugin zusätzlich zum Foto das Notizbuch als unabhängigen Hinweisweg geben, eine passende zustandsabhängige Antwort bearbeiten und den Laborzugang für diesen Weg freigeben. Speichern und erneut öffnen. | Ohne den neuen Hinweis kein Zutritt über den neuen Weg. Mit Notizbuch, ohne Foto- oder Archivhinweis, wird der passende Dialog erreichbar; derselbe Passierschein öffnet das Labor. Ein bestehendes Ende ist erreichbar. Beide früheren Wege und vorhandenen Enden bleiben erhalten. |
| LH06 | Am bestehenden Leuchtturmprojekt Raumgrafik, Hotspot, begehbare Flächen und Übergang visuell ändern, speichern und erneut öffnen. | Die bearbeitete Route ist sichtbar und begehbar, Rückweg und vorhandenes Rätsel bleiben intakt. |
| ST06 | In Station 7 die bestehende Alarm-/Evakuierungssequenz über eine visuelle Timeline mit Kamera, Actor-Bewegung und Audio bearbeiten. | Normaler und übersprungener Ablauf erreichen denselben nötigen Spielzustand und das vorhandene Ende. |

**PF06 abgenommen (03.12.2026):** Im echten Browser erstellt, gespeichert und wieder geöffnet; [Browser- und Projektdateien](https://github.com/nauen/adventure_studio/actions/runs/47106427441/artifacts/15721057498) sind exakt gleich zum [nativ geprüften Projekt](https://github.com/nauen/adventure_studio/actions/runs/47086010195/artifacts/15709256052). Die bisherigen Foto- und Archivwege und beide Enden sind [ebenfalls in stock ScummVM geprüft](https://github.com/nauen/adventure_studio/actions/runs/47087311962).

## Gemeinsamer Abnahmevertrag

- Je Spiel echtes Projekt mit eigenen Assets über denselben produktiven
  Modell-/Studio-/Persistenz-/ScummC-Exportpfad; speichern, neu laden,
  weiterbearbeiten, exportieren, unverändertes ScummVM bis zu den Enden.
  Keine nur direkt erzeugte Spezial-Fixture als vollständige Autorenabnahme.
- Bestehendes Spielmaterial, Tests und Helfer zuerst prüfen. Jede neue
  Anforderung mit ID gegen vorhandene Implementierung und Evidenz abgleichen;
  grün/belegt nicht erneut implementieren, ungeprüft nicht grün nennen.
- RED: kleinster aussagekräftiger fehlender Akzeptanzpfad, erwarteter
  fachlicher Fehlschlag dokumentiert (kein Setupfehler). GREEN: kleinste
  allgemein gültige Implementierung. REFACTOR nur wenn konkret vereinfacht.
  Schnelle Modell-/Exporttests zuerst, repräsentativer echter Gameplay-Pfad
  für neue Spielmechanik, nicht jeder Modellgrenzfall als separates Spiel.
- Anforderungen aus allen drei Spielen verhindern Demo-Limits: variable
  Mengen, stabile Referenzen, Verbrauch optional, mehrere NPCs/Räume,
  alternative Bedingungen und Sequenzen als Daten. Nur konkret erforderliche
  Fachlichkeit implementieren; keine vorsorglichen neuen Abstraktionen.
- Bekannte ScummC-/ScummVM-Semantik als Vertrag verwenden; eigene
  Parametrisierung, Steuerung und Integration testen. Historische native
  Forschungsproben und unabhängige Regressionen nicht pauschal löschen;
  Überschneidungen erst bei belegtem gleichwertigem Ersatz oder begründeter
  Umstufung aus Pflichtgates nehmen. Versionswechsel gezielt nachprüfen.
- Der aktuelle Arbeitsstand steht ausschließlich in PROJECT_STATUS.md.
  Funktionsmatrix behält technische IDs und A/I/T/V-Nachweise.
