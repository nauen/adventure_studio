# Rätsel reagieren auf das Betreten oder Verlassen einer Laufzone

**2-V6, Teilnachweis.** In einem Raum einen vorhandenen benannten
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

## Nachweis im normalen Studio

Zwei Startbedingungen mit derselben benannten Laufzone wurden im
gewöhnlichen Station-7-Editor angelegt, mit dem Wartungsroboter als
Figur. Beide blieben beim erneuten Öffnen am Desktop und bei 430 px
erhalten. Die Exporte stimmen bytegenau überein (SHA-256 `980db5773464f42eb4a21641f373a9c88da062454446a19dadf9b2295278d2b2`).

Unverändertes ScummVM bestätigte am Statuspult den Spielwert
`0 → 1 → 1 → 11 → 12`: Beim Raumstart und im Stillstand kein
zusätzlicher Auslöser, dann Betreten, Verlassen und erneutes Betreten.
Beide bisherigen Spielenden und der Kontrollspielstand blieben erhalten.
[Browser- und Spielnachweis](https://github.com/nauen/adventure_studio/actions/runs/49193636344/artifacts/16709981796).
Der separate Laufweg der gerade ausgewählten Spielfigur statt der benannten
Figur sowie die Rückkehr bei bereits laufender Sequenz wurden nicht
eigens bezeugt.

## Zonenwechsel mit wechselnder Spielfigur

Ist „Aktuelle Spielfigur“ gewählt, übernimmt ein Figurenwechsel zuerst
die aktuelle Zone der neuen Figur, ohne einen Betreten- oder
Verlassen-Ablauf zu starten. Erst die folgende Bewegung zählt.
Explizit benannte Figuren bleiben vom Wechsel unbeeinflusst.

[Station 7 am Desktop, bei 430 px und im unveränderten ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49624628886/artifacts/16921825951):
Der bereits rechts stehende Roboter übernimmt die Steuerung ohne
Meldung. Beim tatsächlichen Gehen erscheinen danach Betreten, Verlassen
und erneut Betreten. Beide bisherigen Enden und der Kontrollspielstand
bleiben erhalten; die beiden Exporte sind bytegleich.
