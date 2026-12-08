# Leuchtturm: Kamera zu einem gemerkten Ort schwenken

**Phase 2, regulärer Browser-/ScummVM-Nachweis offen.** Eine Szene soll
zu einer erst im Spiel berechneten oder gemessenen X-Position schwenken,
statt einen festen Ausschnitt im Voraus festzulegen. Der normale
Interaktionseditor benutzt denselben Spielwert-Picker wie der Schnitt.
„Auf Kamera warten“ lässt den nächsten Schritt erst am Ziel beginnen.
Ein ungültiger Wert löst keine Kamerabewegung aus; feste Schnitte und
Schwenks bleiben unverändert.

Für die Abnahme den vollen Leuchtturm (mit Vordergrundmaske) öffnen und
in der Hafeninteraktion die vorgesehenen Schwenks auf den Spielwert
Focus umstellen. Das gespeicherte Projekt bei schmaler Ansicht erneut öffnen; den Originalexport
anschließend unverändert in ScummVM spielen. Von X160 zu X480 müssen mehrere
Zwischenpositionen sichtbar sein. Während des Versuchs mit X−1 darf der
Ausschnitt bei X480 bleiben. Ein späteres Überschreiben des Werts darf
den bereits begonnenen Schwenk nicht umleiten. Bei Escape während des
ersten Schwenks muss dieselbe Schlussposition wie beim normalen Ablauf
erreicht werden. Vordergrundverdeckung und beide Spielenden prüfen.
