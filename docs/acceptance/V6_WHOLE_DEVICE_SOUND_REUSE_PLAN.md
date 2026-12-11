# Gerätesound als Ganzes wiederverwenden

Ein heruntergeladener SOUN-Block soll über **Gerätevarianten für einen
Raumsound** wieder als eine gemeinsame Sound-ID übernommen werden. Keine
manuelle Trennung nach Geräten. Der Vorschau- und Übernahmeschritt zeigt alle
erkannten Varianten, erlaubt alternativ die vorhandenen Einzeldateien und
verändert keine Tonquelle. Unterstützt sind die belegten ScummC- und
Studio-Linker-Formate. Dateien außerhalb dieser gut abgegrenzten Formate
bleiben im Inspektor als Originalblock verfügbar, werden aber nicht blind
als kompatible Soundquelle eingebettet.

**Abnahme:** Den bereits nativ geprüften AdLib/General-MIDI-SOUN aus dem
Station-7-Archiv über den normalen Inspektor entnehmen. Eine Kopie des
Raumsounds unter anderer ID anlegen, erneut öffnen und das aus Desktop sowie
430 px exportierte Spiel vergleichen. Im unveränderten ScummVM denselben
Interaktionsschritt einmal mit AdLib und einmal mit General MIDI abspielen:
Beide behalten den jeweils bereits gemessenen Ton. Ein ausgetauschter Block
oder ein neues Projekt erfordert eine neue Vorschau. Die vorherige
Einzeldatei-Zuweisung und beide Station-7-Enden bleiben erhalten.
