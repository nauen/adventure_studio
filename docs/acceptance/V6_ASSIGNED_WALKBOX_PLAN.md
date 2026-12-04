# Figurenstellung als Bedingung für ein Rätsel

Offene Abnahme, kein neues Produktverhalten. Nach dem Leuchtturm-Paket soll
ein bestehender Auslöser auf die aktuelle **zugewiesene Laufbox** einer
Figur reagieren. Die Aktion braucht keine zusätzlich gepflegte Spielvariable.

## Durchgehende Autorenaufgabe

1. Im vorhandenen Station-Projekt die begehbare Fläche des Serviceraums
   am gleichen Rand in zwei benannte, verbundene Felder teilen. Maske,
   Perspektive, Fläche und vorhandenen Weg beibehalten. Der Roboter startet
   rechts und läuft nach dem echten Alarm wie bisher nach links. Der
   [Ausgangsvertrag](../../tests/station_assigned_walkbox_fixture_contract.py)
   prüft die tatsächlichen Koordinaten und bestehende Autorenaktionen.
2. StatusPanel / Open reagiert auf die dem Roboter zugewiesene rechte Box.
   Teste dieselbe Aktion vor und nach dem Alarm. Füge bei Bedarf einen
   sichtbaren, reversiblen Marker hinzu, aber verändere weder die bestehenden
   Push-Auslöser noch die Sound- und Figurenbedingungen. Am Ende muss der
   für die alte Route benötigte Markerzustand wiederhergestellt sein.
3. Regulär speichern, frisch öffnen und im selben Editor exportieren. Im
   unveränderten ScummVM beide sichtbaren Seiten des Roboters, den passenden
   und den nicht passenden Klick, die tatsächliche alte Alarmbewegung und
   beide ursprünglichen Enden verifizieren. Klick und Darstellung getrennt
   prüfen. Box-ID oder Raum nicht nur aus einem erwarteten JSON-Wert folgern.
4. Eine gespeicherte Regel darf nach Entfernen, Ersetzen oder Umnummerieren
   von Walkboxen nicht stillschweigend auf ein anderes Feld zeigen. Die
   vorhandenen Regeln und Pfade für Walkbox-Lebenszyklus und geänderte
   BOXD-/BOXM-Importe ausbauen. Nur nicht sicher auflösbare Änderungen
   melden, nicht pauschal das Bearbeiten von Walkboxen mit Regeln verbieten.

## Native Abgrenzung

[ScummVM 2.8.1](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/script_v6.cpp):
getActorWalkBox liest die zugewiesene Box oder 0 bei ignorierten Boxen.
Das ist keine reine Punktabfrage. Prüfe den Actor-Raum vor dem Vergleich,
weil jede Raumgeometrie ihre eigene Boxnummerierung besitzt. isActorInBox
verwendet dagegen zwei Stackwerte und prüft die Koordinaten im Polygon.
Der [gepinnten ScummC-Tabelle](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h)
zufolge hat dieser Eintrag ein Args-Feld von 1, aber zwei Deskriptoren.
Die [reproduzierbare Compilerprobe](https://github.com/nauen/adventure_studio/actions/runs/47310023083/artifacts/15828851052)
bestätigt: Die gepinnte v6-Kompilierung akzeptiert getActorWalkBox(VAR_EGO)
und die Positionsabfragen, lehnt isActorInBox(VAR_EGO,1) als zwei statt
eines Arguments ab und kompiliert die Ein-Argument-Form. Keine dieser
isolierten Ausgaben wurde ausgeführt; insbesondere ist die letztere wegen
der zwei benötigten Stackargumente kein nutzbarer Alternativweg. Das ist
eine belegte Compilergrenze, kein Grund, den geometrischen Anwendungsfall
aus dem v6-Umfang zu streichen. Ein korrektes Compilerprofil und ein
repräsentativer Polygon-Test bleiben offen.

getObjectX/getObjectY können in ScummVM auch Actor-IDs annehmen. Bei echten
Objekten liefern sie nicht zwangsläufig die linke obere Bildkante, sondern
verwenden die objektbezogene Koordinatenauflösung des Interpreters.
Diesen getrennten Autorenvertrag nicht aus dem Box-Lauf ableiten.

## Varianten, Dateiformat und Erhalt gespeicherter Zuordnungen

Der [kleine Wahrheitsvertrag](../../tests/station_assigned_walkbox_overlap_contract.py)
zeigt, warum zugewiesene Boxen derselben Figur nicht als unabhängige
Boolesche Zustände behandelt werden dürfen: zwei verschiedene positive
Boxzuweisungen sind disjunkt; positiv Box 2 und „Figur nicht hier“ sind
ebenfalls disjunkt. Negativ Box 2 umfasst dagegen auch Abwesenheit und den
In-Room-Fall ohne Zuweisung. Der bestehende Variantenprüfer soll einen
gemeinsamen Zahlenbereich für die Box-ID und eine Raumpräsenz verwenden,
statt neue, vermeintlich unabhängige Flags zu erfinden.

Bestehende Sound- und Raumprädikate sollen unverändert serialisiert werden.
Ein neu optionales Boxfeld deshalb nur für Varianten mit dieser Information
schreiben, nicht als neues null-Feld in jede bisherige Projektdatei einfügen.
Boxnummer, Raum-IDs und Figurreferenzen gegen die vorhandenen Ressourcen
validieren. Der Editor darf beim Umbenennen die Beschriftung erneuern, ohne
dass die Regel auf ein anderes Feld springt. Nummer und Namensanzeige sind
nicht identisch; beim Import darf ein identischer Name allein nicht als
einzige Garantie für denselben Ausschnitt dienen.
