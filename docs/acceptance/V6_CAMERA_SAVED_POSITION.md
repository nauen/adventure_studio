# Leuchtturm: Kamera auf einen gemerkten Ort schneiden

**Phase 2, dieser Autorenablauf ist abgenommen.** Eine Szene soll einen zuvor
berechneten oder gemessenen X-Spielwert als horizontale Bildmitte verwenden
können. „Kamera auf gemerkte Position setzen“ bietet im normalen Editor
denselben Spielwert-Picker wie andere Aktionen. Es ist ein direkter Schnitt,
kein Schwenk. Ein X außerhalb des Raums oder ein ungültiger Listenplatz
ändert die Kamera nicht; die v6-Kamera begrenzt eine gültige Bildmitte an
den tatsächlichen Raumrändern.

Der Hafen-Test authoriert eine Folge mit X480, ungültigem X−1, X240 und X160
und öffnet das Projekt mit 430 px frisch. Nur die echte Raumgrafik im
heruntergeladenen ScummVM-Spiel darf die Ziele belegen. Ein späteres
Überschreiben desselben Spielwerts auf 480 darf den letzten Schnitt auf
160 nicht verändern, auch nicht bei frühem Escape. Beide bestehenden
Leuchtturm-Endläufe müssen mit unverändertem ScummVM weiter funktionieren.

## Nachweis im regulären Studio

[Browserexport und ScummVM-Berichte](https://github.com/nauen/adventure_studio/actions/runs/48189681020/artifacts/16231941971).
Im normalen Interaktionseditor wurden vier feste X-Werte durch den
Spielwert Focus ersetzt und Escape aktiviert. Das gespeicherte Projekt
wurde bei 430 px neu geöffnet. Dieselben unveränderten Spieldateien
wechseln in ScummVM von X160 auf X480, bleiben trotz X−1 dort und
schneiden dann auf X240 und X160. Ein Escape-Tastendruck während der
ersten Haltezeit erreicht ebenfalls X160; der später auf 480 geänderte
Spielwert ändert den ausgeführten Schnitt nicht. Die Vordergrundverdeckung
und beide bisherigen Leuchtturm-Endläufe sind erhalten.
