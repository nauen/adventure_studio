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
verwendete Überlappungsprüfung. Browser- und Spielnachweis stehen noch aus.
