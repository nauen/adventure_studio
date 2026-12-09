# Leuchtturm: Einen Bildausschnitt begrenzen, ohne Laufwege zu sperren

**Vertikaler Teilnachweis.** Der [v6-Raum-Befehl](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L373-L374)
setzt zwei horizontale Grenzen für den **Mittelpunkt** der Kamera. Der
[Spielcode](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/script_v6.cpp#L2087-L2100)
begrenzt beide auf den geometrisch darstellbaren Bereich. Identische Grenzen
halten ein Bild fest, statt die Figur anzuhalten. Die bestehende Figur,
Laufbereiche, Raumgrafik und Türlogik bleiben unberührt.

Im normalen Kamera-/Interaktionswerkzeug die linke und rechte
Kameragrenze eines breiten Hafenbilds festlegen und später mit einer
zweiten Aktion freigeben. Die Freigabe ergibt sich aus der tatsächlichen
Raumbreite, nicht aus alten Beispielpixeln. Falsch herum gewählte Grenzen
verständlich melden; keine unnötigen Grenzen für gültige Räume.

## Native Abnahme

Nach Save/Reopen im normalen Studio aus demselben Export links und
rechts über die Grenzen laufen. Zwei unverwechselbare Bildmerkmale
zeigen den eingeschränkten Mittelpunkt, die Figur erreicht auf beiden
Seiten ihre vorab bekannten Weltziele. Im gleichen Projekt wieder
freigeben und mit den vorhandenen äußeren Bildmerkmalen beide Seiten
der normalen Fahrt bestätigen. Die Aktion auch nach Escape prüfen:
Kamera relativ zum bereits ausgeführten Schritt, Spielfigur weiterhin
steuerbar. Der Leuchtturm-Rätselweg und Rückweg bleiben wie vorher.
Ein Prüflauf für einen breiten Raum ist keine Prüfung aller Raumgrößen.

## Nachweis im regulären Studio

[Browser-Export und ScummVM-Replay](https://github.com/nauen/adventure_studio/actions/runs/48246174356/artifacts/16257385701). Im bei 430 px wieder geöffneten Leuchtturm-Export bleibt die Kamera bei X224 und X384, während die Spielfigur über beide Grenzen hinausläuft. Nach der Freigabe fährt die Kamera wieder bis X160 und X480. Escape gibt die Bedienung nach 0,189 s statt 3,266 s zurück; beide bisherigen Endläufe bestanden.

| Ablauf | Eingabe zurück | Kamera / Ego begrenzt rechts | links | freigegeben rechts | links |
|---|---:|---:|---:|---:|---:|
| Normal | 3.266 s | 384 / 520.75 | 224 / 127.25 | 480 / 560.75 | 160 / 127.25 |
| Escape | 0.189 s | 384 / 520.75 | 224 / 127.25 | 480 / 560.75 | 160 / 127.25 |
