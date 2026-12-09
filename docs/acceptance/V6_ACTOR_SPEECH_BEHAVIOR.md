# Figurenverhalten: ein Spielablauf bei der Sprechanimation

Im normalen Figurenwerkzeug einen vorhandenen spielweiten Hintergrundablauf
wählen oder die Auswahl entfernen. Der Ablauf reagiert auf den nativen
Sprechbildwechsel, nicht auf den bloßen Klick auf eine Figur. Ein
bestehendes Sprechbild bleibt dabei erhalten, auch ohne zugewiesenen Ablauf.

[ScummC](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L522-L528)
setzt das native Skript an der Figur.
[ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L3522-L3560)
übergibt Figur und ausgewählten Frame **statt** der normalen Animation;
der Export gibt den Frame zuerst wieder und startet dann den gewählten
Ablauf. Ein leerer Eintrag nutzt direkt das bisherige Spielverhalten.
Raumlokale Skriptnummern werden nicht als dauerhafte, raumübergreifend
wirksame Verweise angeboten.

Kleine Abnahme: Im Professor eine vorhandene Routine im Figurenformular
auswählen, bei 430 px wieder öffnen und exportieren. Im gleichen
unveränderten Spiel vor und nach der Zeile den bestätigten Spielwert
lesen, offene und geschlossene Sprechpose sehen und beide bestehenden
Endläufe durchspielen. Auswahl im Studio wieder entfernen; der Ablauf
bleibt für andere Verwendungen vorhanden. Die getrennte Laufbindung ist
kein Teil dieses Nachweises.

[Browser- und Laufzeitnachweis](https://github.com/nauen/adventure_studio/actions/runs/48270281216/artifacts/16267903787): Auswahl, Wiederöffnung
und Entfernen bestanden. Identische exportierte Spieldateien zeigen den
vorherigen und danach den veränderten Spielwert, beide Sprechbilder und
beide unveränderten Professor-Endläufe.
