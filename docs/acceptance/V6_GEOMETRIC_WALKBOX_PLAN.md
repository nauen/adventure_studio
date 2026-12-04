# SCUMM v6: Punkt im Laufbereich prüfen

**Vorbereitung, keine Studio-Abnahme.** Eine Figur kann sich geometrisch
innerhalb eines Polygons befinden, ohne dass ihr diese Laufbox zugewiesen
ist. Die zwei Begriffe müssen in der Bedienung unterscheidbar bleiben.

## Belegte Ausgangslage

- Der [Standardcompiler](https://github.com/nauen/adventure_studio/actions/runs/47310023083/artifacts/15828851052)
  am gepinnten v6-Quellstand lehnt den zweistelligen Aufruf von
  isActorInBox ab. Der einstellige Aufruf erzeugt einen Stack, der nicht
  zum Originalbefehl passt, und darf nicht ausgeführt werden.
- Ein [gezielt korrigierter Compiler](https://github.com/nauen/adventure_studio/actions/runs/47311987530/artifacts/15829706690)
  hat das korrekte Argumentformat. Der eigentliche
  [ScummVM-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47312459429/artifacts/15830410510)
  ist ein separater Quellversuch und keine Übernahme in die Studio-Toolchain.
- Im Quellversuch liefert getActorWalkBox für die kurzzeitig Boxen
  ignorierende Figur 0. Der geometrische Test aktiviert mit demselben
  Verb den Marker rechts (Roboterposition 287,75) und deaktiviert ihn
  links (55,75). Danach werden die ursprünglichen Einstellungen und
  Marker wiederhergestellt. Beide bestehenden Spielenden laufen.

## Anforderungen an den Produktpfad

1. Im vorhandenen Editor eine getrennt benannte Option für „Figur
   geometrisch im Laufbereich“ anbieten. Die Figur und Box ausdrücklich
   wählen. Auch bei Polygonen, die sich überlappen, dürfen mehrere
   geometrische Bedingungen gleichzeitig wahr sein. Das ist nicht der
   disjunkte Zahlenbereich der zugewiesenen Box-ID.
2. Native Raumprüfung mitführen. Den geometrischen Fall nicht durch
   getActorWalkBox, Bildschirmkoordinaten oder eine Bounding-Box ersetzen.
   Grenzpunkte und die native Punktlage der Figur nachweisen; eine
   Nullzuweisung darf die räumliche Abfrage nicht unterdrücken.
3. Über dieselbe reguläre technische Exportgrenze ein dokumentiertes
   Compilerprofil bereitstellen oder ein ausgewähltes Profil gezielt
   prüfen. Der Export soll nur bei tatsächlich verwendeter geometrischer
   Bedingung ein passendes Tool verlangen. Bestehende Exporte brauchen
   keinen anderen Compiler. Keine stillen Fallbacks, keine heimliche
   Änderung am lokalen Compiler des Nutzers und kein manuelles
   Nachbearbeiten der Spielausgabe.
4. Eine vorbereitete Projektdatei normal öffnen, beim selben Verb
   gegensätzliche Zustände für innerhalb/außerhalb autorieren, regulär
   speichern, erneut öffnen und das tatsächliche Ergebnis in unverändertem
   ScummVM spielen. Mit vorübergehend ignorierten Boxen separat belegen,
   dass native Szene und Auswahl nicht auf die zugewiesene Box beruhen.
5. Boxreferenzen müssen dieselben Regeln für Verschieben,
   Entfernen/Umnummerieren und Import erfüllen wie sonstige Laufbox-
   Bedingungen; die Anfrage unterscheidet sich nur in der nativen Aussage.
