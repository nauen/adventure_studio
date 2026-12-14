# Figuren in einem Hintergrundablauf bewegen

Eine Wache kann auf einen Alarm hin selbständig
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
  erstellen und am Handy erneut öffnen. Bereits geladenen Schritt
  unverändert ersetzen; Figur, Ziel und native Exporte bleiben gleich.
- Im Stock-Interpreter den Roboter zwischen Start und Ziel beobachten
  und stoppen. Die Ankunftsmeldung bleibt aus. Ein Neustart führt
  zum tatsächlichen Ziel und erst dann zur Meldung.
- Unveränderte Referenzläufe für beide Enden und Kontrollspielstand
  mit genau dem regulären Export prüfen.

## Nachweis im regulären Studio

[Chrome 1440/430](https://github.com/nauen/adventure_studio/actions/runs/48946204517/artifacts/16605181462):
Station 7 am Desktop bearbeitet, am Handy erneut geöffnet und den
vorhandenen Schritt ersetzt. Beide normalen Exporte sind bytegleich
(SHA-256 `0ecb877a117efb7dddfea5f3190163f356c2865b302744e64f6ba787ca459609`).

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48948710529/artifacts/16605059989)
verwendet exakt diesen Export. Der Roboter läuft von X≈288 los und
steht nach dem Stopp bei X≈232 (39 stabile Messungen). Die
Ankunftsmeldung bleibt aus. Ein Neustart erreicht X≈56 und zeigt
dann die Meldung. Beide bisherigen Enden und der Kontrollspielstand
bleiben unverändert.
