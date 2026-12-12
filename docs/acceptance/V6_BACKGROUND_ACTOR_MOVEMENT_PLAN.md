# Figuren in einem Hintergrundablauf bewegen

**Abnahme noch offen.** Eine Wache kann auf einen Alarm hin selbständig
loslaufen, ohne die Spieleraktion bis zur Ankunft festzuhalten. Im
bestehenden Raumablauf die Figur und einen Zielpunkt wählen, dann mit
„Auf Actor warten“ den nächsten Schritt an die tatsächliche Bewegung
binden. Eine Stoppaktion kann den Weg am aktuellen Punkt beenden.
Ein bloßer Stopp des Ablaufs setzt die Figur nicht zurück: „Figur
anhalten“ gehört bei Bedarf ausdrücklich in „Beim Stoppen“.

Der Autor kann die Figur unabhängig von ihrer Startposition wählen.
Die Schritte greifen nur, wenn sie sich im laufenden Raum befindet;
die Koordinaten beziehen sich auf diesen Raum. Eine Warteaktion ist
kein Sofortschritt beim Verlassen oder Stoppen. Das ist keine neue
Art von Skript, sondern derselbe native
[Lauf- und Wartebefehl](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L1567-L1573)
wie im bisherigen Interaktionseditor
([stock v6 wartet auf den Bewegungszustand](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2633-L2655)).

## Nachweis vor Integration

- Station 7 im vorhandenen Studio öffnen. Wartungsrunde am Desktop
  authorieren und am Handy erneut öffnen. Bereits geladenen Schritt
  unverändert ersetzen; Figur, Ziel und native Exporte bleiben gleich.
- Im Stock-Interpreter den Roboter zwischen Start und Ziel beobachten
  und stoppen. Die Ankunftsmeldung bleibt aus. Ein Neustart führt
  zum tatsächlichen Ziel und erst dann zur Meldung.
- Unveränderte Referenzläufe für beide Enden und Kontrollspielstand
  mit genau dem regulären Export prüfen.
