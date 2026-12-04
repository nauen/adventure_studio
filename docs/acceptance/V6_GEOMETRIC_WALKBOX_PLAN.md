# SCUMM v6: Punkt im Laufbereich prüfen

**Station-7-Ablauf abgenommen.** Eine Figur kann sich geometrisch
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
   ScummVM spielen. Eine überlappende, unsichtbare Box 3 dient als
   Sensor: Im selben Bildzustand prüft Schließen die zugewiesene Box 2,
   Öffnen dagegen die geometrische Zugehörigkeit zu Box 3. So prüft der
   reguläre Export den Unterschied unabhängig vom früheren Quellversuch.
5. Boxreferenzen müssen dieselben Regeln für Verschieben,
   Entfernen/Umnummerieren und Import erfüllen wie sonstige Laufbox-
   Bedingungen; die Anfrage unterscheidet sich nur in der nativen Aussage.

## Compilerprüfung ohne Projektdateien

Die [reale Vergleichsprobe](https://github.com/nauen/adventure_studio/actions/runs/47314623251/artifacts/15829298944)
kompiliert ein minimales Raumobjekt ohne Spielassets. Der unveränderte
Compiler weist zwei Argumente zurück. Die gezielt korrigierte Ausgabe
enthält im Skriptcode unmittelbar beide Operanden und das v6-Opcode 0xAF
(die Probe kodiert 3 und 241 als Bytewerte). Der
[Objektleser](../../src/adventure_studio/scumm_walkbox_compiler_profile.py) prüft den tatsächlichen
Skriptchunk, nicht nur den Versionsstring oder beliebige Bytes in Metadaten.
Er wurde am heruntergeladenen Objekt und an drei absichtlich fehlerhaften
Varianten geprüft.

Codespaces installiert ein reproduzierbares, separates Compilerprofil. Bei einem bereits ausgewählten externen
Compiler die Fähigkeit nur prüfen, wenn das Projekt den geometrischen
Befehl tatsächlich braucht. Die Prüfung verändert weder Projektdateien
noch den ausgewählten Compiler. Eine nicht erreichbare Toolchain und ein
nachgewiesen unzureichender Opcode müssen verschiedene Meldungen ergeben.
Keine unvollständige Ausgabe veröffentlichen und nicht auf die zugewiesene
Laufbox als vermeintlich gleichwertige Abfrage ausweichen.


## Regulärer Nachweis

- [Chrome-Autorenlauf und exakte Studio-Datei](https://github.com/nauen/adventure_studio/actions/runs/47373868110/artifacts/15861262574): Unsichtbare Box 3, Zuweisung zu Box 2 und beide geometrischen Varianten angelegt und neu geöffnet.
- [Studio-Export und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47379403974/artifacts/15862339216): Dasselbe gespeicherte Projekt (SHA-256 `c52426557f7bc0a5a45fcd5a52cf63ac2eef64824b72ad5891a967453ce529de`) erneut geöffnet und regulär exportiert. Die beiden Spieldateien stimmen zwischen Browser und Laufzeitprüfung bitgenau überein. Rechts (X=287,75) trafen Zuweisung 2 und Lage in 3 unabhängig zu; links (X=55,75) griff die Gegenvariante. Beide bisherigen Endläufe hatten Exitcode 0.
- Der Test belegt diese Autorenaufgabe, nicht jede mögliche Polygongrenze oder die vollständige ScummC-v6-Abdeckung.
