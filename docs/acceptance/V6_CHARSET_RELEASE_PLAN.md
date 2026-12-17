# Nicht mehr sichtbare Alternativschrift freigeben

Im normalen Interaktionseditor zuerst **Standard-Spielschrift verwenden**,
direkt danach eine feste **Raummeldung anzeigen**. Anschließend **Nicht mehr
benötigte Alternativschrift freigeben** wählen. Die Standardmeldung stellt
sicher, dass der native Renderer die alternative Ressource nicht mehr benutzt.
Der Schritt ändert den sichtbaren Standardtext nicht.

## Nachweis im normalen Studio

[Vorher](https://github.com/nauen/adventure_studio/actions/runs/50168485969):
Der getrennte Freigabeschritt fehlt.

[9 gezielte Tests, Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/50171531738/job/154720571072):
Desktop und Handy (430 px) speichern, öffnen und exportieren bytegleich.
[Der exakte Export](https://github.com/nauen/adventure_studio/actions/runs/50171531738/artifacts/17171749214) lädt zunächst Schriftressource 2.
Ohne Freigabe verursacht die erneute Wahl der Alternative kein neues
Laden. Nach der Standardmeldung protokolliert Stock ScummVM
`nukeResource(charset,2)`; erst die nächste Wahl schreibt erneut
`loadResource(charset,2)`. Die alternativen Pixelmasken sind vor und
nach dem Wiederladen gleich; der Standardtext bleibt beim Freigeben
pixelgleich. Beide Station-7-Endläufe und der Kontrollspielstand bleiben
erhalten.

Abgenommen für die alternative Projektschrift in einer nicht
überspringbaren Interaktion und den eingebauten Alternativ-Font der
Referenz. Keine Freigabe der gerade sichtbaren Schrift, kein Speicherdrucktest.
