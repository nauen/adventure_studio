# Rätsel reagieren auf das Betreten oder Verlassen einer Laufzone

**2-V6, Vorbereitung.** In einem Raum einen vorhandenen benannten
Laufbereich und eine Figur wählen. Beim tatsächlichen Wechsel in die Zone
oder aus ihr startet der gewählte lokale Hintergrundablauf, ohne dass
Spielende ein Objekt anklicken müssen. Beispiel: Ein Roboter öffnet den
Wartungszugang, wenn er links ankommt; beim Weggehen schließt er ihn wieder.

Der normale Interaktionseditor kann eine vorhandene Laufbox schon als
Bedingung abfragen. Das ist kein automatischer Zonenwechsel. Die neue
Auslösung gehört zu den normalen Startbedingungen im bestehenden
Hintergrundablauf, nicht zu einem separaten Skript- oder Experteneditor.

- Die bestätigte zugewiesene Laufbox der Figur mit Raumprüfung
  wiederverwenden (`getActorWalkBox`, nicht eine selbst berechnete
  Bildschirmregion). Der tatsächliche native Laufbereich zählt auch an
  Boxgrenzen; eine unsichtbare, nicht zugewiesene Überlappung ist nicht
  dasselbe. Box beim Bearbeiten mit Namen anzeigen und beim Löschen/
  Umnummerieren dieselben Referenzregeln wie bei Box-Bedingungen benutzen.
- Eine lokale, kooperative Beobachtung pro gebundener Auslösung. Nach
  dem regulären Raumeintritt den Anfangszustand erfassen und erst auf
  Wechsel reagieren. Eine auf der Zone platzierte Figur löst nicht
  versehentlich „Betreten“ aus; für den Startzustand gibt es bereits
  „Beim Betreten des Raums“. Ein laufender Beobachter wartet pro
  Scheduler-Schritt und darf kein Spiel blockieren.
- Raumwechsel beendet die Beobachtung ohne künstliches Verlassen-Ereignis.
  Der normale Raum-Verlassen-Ablauf bleibt hiervon getrennt. Die getrennte
  Beobachtung und der gestartete Autorenablauf dürfen sich nicht gegenseitig
  blockieren. Mehrere Bindungen nach nativen Skriptgrenzen prüfen, nicht an
  einer willkürlichen Anzahl im Formular festmachen.

## Gezielter Nachweis

**Vorprobe:** unverändertes ScummVM setzt zwei tatsächlich begehbare
Station-7-Boxen ein. Der Roboter startet rechts, läuft links, bleibt
stehen, geht zurück und wieder hinein. Der Ereignisverlauf muss genau
„Betreten, Verlassen, Betreten“ zeigen. Ohne Bewegung und unmittelbar
nach Raumstart darf kein zusätzliches Ereignis entstehen.

**Reguläre Abnahme:** dieselbe Auslösung im normalen Editor anlegen und
den Zugang sichtbar umschalten lassen. Bei Desktop und 430 px speichern,
frisch öffnen, bytegleich exportieren und im unveränderten ScummVM
einschließlich Raumwechsel, beiden bisherigen Enden und unverändertem
Kontrollspielstand prüfen. Ein kompiliertes Quell-Experiment ist noch
kein Nachweis für Bedienung, Projektformat oder Gesamtabnahme 2-V6.
