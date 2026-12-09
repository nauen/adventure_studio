# Leuchtturm: Einen Bildausschnitt begrenzen, ohne Laufwege zu sperren

**Vorbereitung.** Der [v6-Raum-Befehl](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L373-L374)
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
