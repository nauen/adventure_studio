# Station 7: Ein Objekt gibt mehrere zustandsabhängige Hinweise

Bisher lässt die Modellsicherung bei einer zusammengesetzten Bedingung für
ein normales Objektverb nur eine bedingte Variante zu. Das ist keine
Grenze von ScummC oder ScummVM: Für dieselbe Aktion lassen sich mehrere
klar unterscheidbare Zweige erzeugen. Überschneidungen bleiben unzulässig.

Im normalen Interaktionseditor am Statusfeld zwei Varianten für **Ansehen**
anlegen: Alarm an und unquittiert → Hinweis zur Quittierung; Alarm an und
quittiert → Bestätigung. Vor dem Alarm bleibt die ursprüngliche Beschreibung.
Beide Varianten getrennt im Studio speichern und öffnen; keine externen
Änderungen an der Projektdatei. Dasselbe exportierte Spiel muss beide
Hinweise nacheinander sowie die ursprüngliche Beschreibung zeigen. Beide
bisherigen Endläufe und der Kontrollspielstand bleiben erhalten. Ein
zusätzlicher Modelltest weist eine überlappende Variante ab.

Der gezielte Modellsicherungstest reproduzierte die künstliche Ein-Varianten-
Grenze. Die neue Regel nutzt die bereits für Inventar und Übergänge
verwendete Überlappungsprüfung.

## Nachweis

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47748230205/artifacts/16028643288)
legte beide Varianten im regulären Editor an, speicherte das Projekt, öffnete
es erneut und exportierte es. Die bereits vorhandenen Abläufe blieben unverändert.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47748230205/artifacts/16029242126)
verwendete dieselben Spieldateien und zeigte am Statusfeld nacheinander
die ursprüngliche Beschreibung, den Hinweis zur Quittierung und deren
Bestätigung. Beide bisherigen Endläufe und der Kontrollspielstand blieben
erhalten. Weitere Verknüpfungsformen sind durch diese Probe nicht abgenommen.
