# Spielweite Hintergrundabläufe vorladen und freigeben

Im normalen Interaktionseditor einen bereits angelegten spielweiten Ablauf
auswählen, ihn vorladen, im Speicher halten, den Schutz lösen oder ihn für
die Speicherfreigabe vormerken. Das startet oder stoppt den Ablauf nicht.
Der separate Startschritt benutzt weiter denselben Ablauf und dieselbe
Autorendefinition. Ein raumlokaler Ablauf liegt im Raum und ist keine
globale Skriptressource.

- [ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L315-L370)
  bietet loadScript, lockScript, unlockScript und nukeScript.
- [Stock ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1979-L2042)
  verwendet rtScript für globale Ressourcen. Nuke setzt den Verdrängungszähler;
  das ist keine sofortige Entladung. Laufende Skripte und gesperrte Ressourcen
  sind kein geeigneter Kandidat für einen Verdrängungsnachweis.
- Ein separater, echter Start muss danach denselben sichtbaren Rätselablauf
  erzeugen. Eine Browser-/430px-Wiederöffnung muss denselben Export liefern.
  Stock ScummVM mit Ressourcentrace belegt getrennt: Vorladen ohne Ausführung;
  bei stummem Speicherdruck bleibt der geschützte Ablauf physisch geladen,
  nach Lösen des Schutzes und Vormerken kann er verdrängt werden. Ein erneuter
  normaler Start lädt die Ressource und funktioniert; Referenzendungen bleiben.

## Nachweis im regulären Studio

- [Chrome: Desktop, Wiederöffnung bei 430 px und bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/48310814203/artifacts/16290370505).
- [Unverändertes ScummVM: Wiederholung mit genau diesem Browser-Export](https://github.com/nauen/adventure_studio/actions/runs/48315698351/artifacts/16292945577).
  Der erste Speicherschub verdrängt Skript 25 nicht; der zweite verdrängt es
  nach Freigabe und Vormerken. Das Vorladen startet nichts. Erst der getrennte
  Aufruf lädt das Skript neu und löst den Folgehinweis aus. Beide bisherigen
  Station-7-Endläufe und der Kontrollspielstand bleiben erhalten.
