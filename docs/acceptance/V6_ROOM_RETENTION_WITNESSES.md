# Station 7: Einen vorbereiteten, noch nicht betretenen Raum im Speicher halten

Folgepaket nach dem Vorladen des Reaktors. Erst tatsächliche Verdrängung
und ein richtiger Eintritt belegen die zusätzlichen Raumaktionen.
Den aktiven Raum nicht als Kontrolle wählen: Die Laufzeit schützt
ihn unabhängig von der Autoraktion.

## Kleines sichtbares Autorenpaket

Im normalen Raum-/Interaktionswerkzeug benannten Zielraum wählen.
Im Technikgang den Reaktor vorbereiten und bis zum Weg dorthin im
Speicher halten. Ein zweiter normaler Schritt hebt den Schutz
auf oder merkt den Raum beim nächsten Speicherdruck zur Verdrängung vor.
Weder der aktuelle Raum noch die Tür oder Position werden dadurch geändert.

1. Den Nachweis aus [Reaktor vorladen](V6_ROOM_PRELOAD_PLAN.md) übernehmen:
   vor der Tür ist der Reaktor mit eigener nativer Raum-ID vorbereitet,
   während der Technikgang sichtbar bleibt. Die beiden Kontrollprojekte
   unterscheiden sich nur in der Sperraktion; am Handy denselben Export
   erzeugen.
2. Dieselben beiden stummen VOC-Druckressourcen aus der
   [Ton-Speicherprobe](V6_SOUND_RETENTION_PLAN.md) in den Technikgang
   übernehmen. Erst individuell einen ersten Druckschub auslösen. Der
   geschützte Reaktor bleibt im Speicher; ohne Schutz wird er tatsächlich
   verdrängt. Keine WAV-Wiedergabe und keinen Debugger zum Löschen benutzen.
3. Den Schutz aufheben. Das entlädt den Raum noch nicht. Zweiter gleich
   großer Speicherschub verdrängt ihn dann; der reguläre Klick an der
   Osttür muss ihn physisch neu laden und denselben Reaktor-Eingang zeigen.
   Beide bisherigen Endläufe und unveränderter Kontrollspielstand bleiben
   notwendig.
4. Zum isolierten Nachweis fürs Vormerken zwei unbesuchte Raumressourcen
   (Reaktor und Luftschleuse) im Technikgang nacheinander vorbereiten.
   Zwei ansonsten identische Exporte vergleichen. Nur wenn die tatsächliche
   Verdrängungsreihenfolge der Raum-IDs sich ändert, ist die Variante
   belegt. Vormerken darf keinen Raum betreten oder sofort entladen.

[ScummVM-Handler](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1795-L1856)
setzt oder entfernt die Sperre und behandelt Raumwerte über 0x7f bei
Sperren und Freigabe über eine native Abbildung. Ein kleiner Reaktorraum
belegt diese Sonderform nicht. Keine zusätzliche Editorgrenze aus den
niedrigen IDs der Prüfdaten ableiten. Die [Ressourcen-Verdrängung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/resource.cpp#L1079-L1123)
und der Schutz des aktiven Raums sind Eigenschaften der Laufzeit.

## Nachweis im regulären Studio

[Chrome, Desktop und Handy](https://github.com/nauen/adventure_studio/actions/runs/47883087906/artifacts/16087388474): Im normalen
Interaktionsablauf zuerst **Raum vorladen** und **Raum im Speicher halten**
für den Reaktor wählen. Später **Raum-Speicherschutz aufheben** wählen.
Beim Wiederöffnen bleiben Aktion und Ziel erhalten. Der Handy-Export ist
bytegleich. Im Kontrollprojekt fehlen nur die beiden Schutzaktionen.

[Unverändertes ScummVM mit genau diesen Exporten](https://github.com/nauen/adventure_studio/actions/runs/47888416347/artifacts/16091786580):
Die erste stumme 600.042-Byte-Allokation verdrängt nur den
ungeschützten Reaktor. Das Aufheben des Schutzes entlädt ihn nicht;
erst die zweite gleich große Allokation verdrängt ihn. Der normale
Klick an der Osttür lädt die Ressource in beiden Fassungen genau
einmal neu. Beide bisherigen Endläufe und der unveränderte
Kontrollspielstand sind mit dem geschützten Export bestätigt.

Weitere Aufrufkontexte und native Raumwerte über 0x7f sind nicht
durch den Schutztest abgenommen.

## Reihenfolge bei Speicherdruck

[Chrome, Desktop und Handy](https://github.com/nauen/adventure_studio/actions/runs/47894573138/artifacts/16093102607): Von zwei zuvor
unbesuchten Testnebenräumen nur den zuletzt geladenen Raum mit
**Raum zur Freigabe vormerken** markieren. Die Kontrollfassung enthält
dieselbe Vorbereitung ohne Vormerken; der mobile Export ist bytegleich.

[Unverändertes ScummVM mit genau diesen Exporten](https://github.com/nauen/adventure_studio/actions/runs/47909298656/artifacts/16098179988):
In beiden Fällen lädt dieselbe Interaktion zuerst die Räume 1 und 2,
ohne den Technikgang zu verlassen oder eine Figur zu versetzen.
Beide Räume bleiben bis zur stummen 600.042-Byte-Allokation geladen.
Ohne Vormerken verdrängt der Interpreter 1 vor 2; durch die zusätzliche
Aktion verdrängt er 2 vor 1. Das Vormerken selbst entlädt nicht und
hebt keinen Schutz auf. Beide bisherigen Endläufe und der unveränderte
Kontrollspielstand sind mit derselben markierten Fassung bestätigt.
Weitere Ressourcentypen, Aufrufkontexte und Raumwerte nicht aus dieser
Messung ableiten.
