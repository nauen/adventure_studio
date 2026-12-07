# Station 7: Übergang in einen noch nicht besuchten Raum vorbereiten

## Autorenaufgabe

Nach dem Alarm bleibt die Spielfigur im Technikgang. Eine sichtbare
normale Interaktion am Statusfeld bereitet den Reaktorraum vor.
Der Autor wählt einen vorhandenen Zielraum, keine Nummer und kein
Skript. Erst der spätere Weg durch die bereits vorhandene Tür betritt
den Raum. Diese Aktion gehört zu den Raumaktionen im Interaktionsablauf.
Sie darf weder die Raumkamera noch einen Actor versetzen und ersetzt
den normalen Übergang nicht.

## Gezielte Abnahme

1. Den Reaktorraum über den normalen Studio-Editor als Ziel wählen,
   speichern, neu öffnen und mobil denselben Export erhalten. Das
   Kontrollprojekt hat dieselbe normale Interaktion und dieselbe Tür,
   aber keine Vorladeaktion. Aus dem Studio dürfen keine Daten oder
   Ressourcennummern nachbearbeitet werden.
2. Die bestehende Station-7-Route bis direkt nach Alarm und Quittierung
   nutzen. Der Reaktor ist bis dahin noch nicht betreten. Beide
   Blickpunkte des Nachweises liegen vor dem ersten Reaktor-Durchgang:
   tatsächlicher Klick am Statusfeld, später tatsächlicher Klick am
   östlichen Durchgang. Wiederverwenden lässt sich die vorhandene
   Beobachtung nach der Alarm-Quittierung. Nicht den schon früher
   geladenen Start- oder Technikraum als Testziel verwenden.
3. Im unveränderten ScummVM die echte `loadResource(Room,…)`-Spur
   nur für die Reaktor-Ressource und Screenshots zusammen prüfen.
   Raum-ID aus Linker/Spielspur mit sichtbarem Eintritt in der
   Kontrollfassung abgleichen, nicht aus JSON-Reihenfolge raten.
   Warm: physische Ladung beim Vorbereiten mit unverändertem Bild
   und unveränderter Figurenposition. Kalt: erste physische Ladung
   nach dem Klick an der Tür. Beide Eintrittsbilder müssen vom selben
   Raum und vom regulären Eingang stammen. Eine reine
   `ensureResourceLoaded`-Zeile zählt nicht als physische Ladung.
4. Beide bisherigen Endläufe und unveränderten Kontrollspielstand
   prüfen. `lockRoom`, `unlockRoom`, `nukeRoom`, weitere Raumgrößen
   und Wiedereintritt getrennt behandeln. Ein aktiver Raum ist
   im Interpreter bereits vor Verdrängung geschützt und deshalb
   keine brauchbare Kontrolle für einen expliziten Speicherschutz.

Der eingebaute Startcode des Studios lädt und sperrt seinen Startbereich.
Das ist kein Bedien- oder Abnahmenachweis für einen frei gewählten
Raum. [ScummC-Quellinventur](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L315-L370),
[ScummVM-Handler](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1775-L1879),
[Speicherverwaltung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/resource.cpp#L1079-L1123).

## Geprüfter Kaltstart ohne Vorladen

[Stock ScummVM am bestehenden Studio-Export](https://github.com/nauen/adventure_studio/actions/runs/47864344425/artifacts/16078024862):
Vor dem Statusfeld waren die Raumressourcen 2, 3 und 4 geladen.
Am Statusfeld blieb die Spielfigur bei unveränderter Position im
Technikgang (Pixel `82/105/123`). Der echte Klick an der Osttür
lud erstmals Ressource 1; das Reaktorbild wurde sichtbar
(`49/84/74`). Die Warmfassung muss diese physische Ladung an den
Statusfeld-Klick vorziehen und an der Osttür denselben Raum zeigen.
Die Kaltmessung allein belegt keine neue Autorenfunktion.

## Nachweis im regulären Studio

[Chrome: Desktop und Handy](https://github.com/nauen/adventure_studio/actions/runs/47870987299/artifacts/16081959000): Am
Statusfeld unter **Aktion hinzufügen / bearbeiten → Raum vorladen**
den Reaktor gewählt, gespeichert und erneut geöffnet. Desktop und
Handy erzeugen dieselbe gespeicherte Projektdatei und dasselbe ZIP.
Das Kontrollprojekt unterscheidet sich nur durch das Vorladen.

[Unverändertes ScummVM: dieselben Exporte](https://github.com/nauen/adventure_studio/actions/runs/47871966780/artifacts/16083737124):
In beiden Fassungen bleibt das Statusfeld im Technikgang sichtbar.
Mit Vorladen lädt ScummVM Reaktor-Ressource 1 beim Statusfeld-Klick
und an der Osttür nicht erneut. Ohne Vorladen lädt sie erstmals
an der Osttür. Erst der normale Durchgang zeigt in beiden Fassungen
den Reaktor. Beide bisherigen Endläufe und der unveränderte
Kontrollspielstand sind separat mit derselben Warmfassung bestätigt.
Raumschutz und Freigabe bleiben getrennt zu prüfen.
