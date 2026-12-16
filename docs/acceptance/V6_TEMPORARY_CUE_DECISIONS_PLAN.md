# Mit einem temporären Ablaufwert über den weiteren Ablauf entscheiden

Zwei gleichzeitig laufende Wartungsprüfungen berechnen getrennte
Zwischenwerte. Der Autor soll schon **im selben Hintergrundablauf**
entscheiden können, welchen Zweig jede Instanz nimmt. Der vorhandene
Weg „als Spielwert speichern“ ist für Ergebnisse außerhalb des Ablaufs
sinnvoll, verfälscht hier aber den Vergleich: Beide Instanzen würden
denselben veröffentlichten Wert lesen.

- In den vorhandenen Bedingungen (Wenn/Sonst, Fortsetzen falls sowie
  Fallauswahl) temporäre Ablaufwerte neben Spielwerten und, wo bereits
  möglich, festen Zahlen anbieten. Gleiche sichtbare Namen mit der
  Speicherkategorie unterscheiden. Ein lokaler Name verweist nur auf
  den gewählten Ablauf; kein gemeinsamer globaler Ersatz und keine
  zusätzliche Deklaration für einen reinen Lesezugriff.
- Alte globale Referenzen bleiben unverändert. Ein neu gespeicherter
  lokaler Operand muss seine Kategorie behalten. Fehlende Referenzen
  beim Speichern, Export oder Entfernen der Definition klar melden.
  Weiterhin keine lokalen Lesezugriffe im Stop-/Aufräumteil. Vorhandene
  native Grenzen für die lokalen Plätze bleiben maßgeblich.
- Vorhandene native Adressierung nutzen: Im Compiler prüfen, dass
  die Vergleiche `ASCueLocal`-Slots statt `ASGameVar` lesen. Die Laufzeit
  entscheidet erst am Wartepunkt innerhalb der richtigen Instanz.

**Kleine Abnahme:** Zwei überlappende Aufrufe derselben Wartungsprüfung
berechnen 8 und 42; nach der Wartezeit nehmen sie verschiedene Zweige.
Die Zweige zeigen oder speichern zwei unterscheidbare Ergebnisse.
Ein gleichnamiger globaler Wert und ein Abbruch dienen als Gegenproben.
Die vorhandene Fallauswahl mit festem oder lokalem Wert, die Rückkehr in
den gemeinsamen Ablauf und zwei gewöhnliche Studio-/ScummVM-Exporte
prüfen. Keine neue Ansicht und keine manuelle JSON-Bearbeitung.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48801244416/artifacts/16530289000):
In Station 7 im vorhandenen Wenn/Sonst-Schritt von „Messergebnis“
(gleichnamiger Spielwert 20) auf „Temporär: Messergebnis“ umstellen,
speichern und in einer frischen Sitzung bei 430 px wieder öffnen. Beide
Studio-Exporte sind bytegleich (`d68a51df28318530960f15e6e80a257d345aeb1c4a3c8f9476ab2b86dc85cefd`).
Zwei gleichzeitig laufende Wartungsprüfungen zeigen nach ihrer Wartezeit
die Ergebnisse 8 und 42 und nehmen verschiedene Zweige. Die Gegenprobe
prüft den Stopp vor dem Abschluss; beide Spielenden und der Kontrollspielstand
bleiben erhalten.

Gezielte Modell- und Compiler-Tests decken außerdem einen temporären Wert
in der Fallauswahl und bei „Fortsetzen falls“ sowie abgelehnte fehlende
Referenzen ab. Diese Wege wurden nicht separat in ScummVM gespielt.
