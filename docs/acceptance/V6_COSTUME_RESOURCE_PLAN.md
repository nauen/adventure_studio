# Station 7: Ein Kostüm für einen späteren Auftritt vorbereiten

Der [sichtbare Kostümwechsel](V6_RUNTIME_COSTUME_DISGUISE_PLAN.md) ist
bereits belegt. Hier geht es um die vom Wechsel getrennte Vorbereitung:
Eine Figur behält zunächst ihr aktuelles Aussehen; das Kostüm für den
späteren Auftritt kann schon im Speicher liegen. Das Studio bietet hierfür
in der normalen Kostümaktion vorhandene Kostüme nach Namen an,
keine Ressourcennummern. Das Anziehen bleibt ein eigener Schritt.

## Kleinster aussagekräftiger Nachweis

1. Im bestehenden Station-7-Projekt ein zusätzliches Classic-Kostüm aus
   den bereits vorhandenen Originalbildern als Prüfdaten anlegen.
   Weder Startkostüm noch eine andere Figur darf es vor dem Zeugen
   tragen. Das Roboterkostüm aus der bisherigen Probe ist ungeeignet:
   Es wird bereits vom Roboter benutzt. Kompilierte Kostümressourcen
   liegen in `ResRoom`; die bestehende Auswahl beim Kostümwechsel
   referenziert dort den genauen Namen. Keine separate Cache-Variable.
2. Nach dem Alarm in der deutschen normalen Oberfläche am Alarmfeld
   zuerst **Kostüm vorladen**, später das neue Kostüm durch den bereits
   vorhandenen Kostümwechsel an der Technikerin anziehen. In beiden
   Kontrollfassungen derselbe Wechsel, nur das Vorladen unterscheidet
   sich. Datei am Handy öffnen, dieselben Aktionen sehen und bytegleich
   exportieren; die reguläre gespeicherte Projektdatei bleibt unverändert.
3. In unverändertem ScummVM auf die physische
   `loadResource(Costume,…)`-Zeile achten, nicht nur
   `ensureResourceLoaded`. Vor dem ersten Zug darf die Ressource
   nicht geladen sein. Mit Vorladen geschieht die erste Ladung am
   Alarmfeld bei unverändertem Kostüm und unveränderter zweiter
   Figur. Ohne die Aktion geschieht sie erst beim Wechsel; beide
   erreichen dieselben sichtbaren Kostümpixel. Bestehende Endläufe
   und unveränderten Kontrollspielstand mit demselben Export prüfen.
4. Erst danach Halten/Freigeben und Vormerken prüfen: Trägerlose
   Kostüme verwenden, weil ein aktiver Actor das Kostüm bereits
   vor Verdrängung schützen kann. Zwei getrennte stumme Druckschübe
   für Schutz/Freigabe, zwei unbenutzte geladene Kostüme für
   eine echte Umkehr der Verdrängungsreihenfolge. Kein Vermischen
   mit Costume-Farbpaletten oder vorgerenderten Szenen.

[ScummC-Quellinventur](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L315-L370),
[ScummVM-Ressourcen-Opcodes](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/script_v6.cpp#L1780-L1875)
und [Schutz benutzter Ressourcen / Verdrängung](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/resource.cpp#L995-L1120).

## Nachweis im regulären Studio

[Browser-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47920433906/artifacts/16103814380): Kostüm nach Namen gewählt, gespeichert
und bei 390 px erneut geöffnet. Desktop und Handy liefern dieselbe
Projektdatei und denselben Export. Die Kontrollfassung unterscheidet
sich allein durch das Vorladen.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47926147338/artifacts/16108756998): Der Export lädt das zuvor ungetragene
Kostüm beim Alarmfeld statt beim späteren Wechsel, ohne vorzeitig eine
Figur umzuziehen. Der Wechsel zeigt die im Studio angelegten Farben auch
für ein Kostüm, das keine Figur zu Beginn trägt. Beide ursprünglichen
Endläufe und der Kontrollspielstand bleiben erhalten.

Teilnachweis für `loadCostume`; keine zusätzliche Produktabnahme.

## Speicherschutz und Freigabe

Studio: **Kostüm im Speicher halten** und **Kostüm-Speicherschutz
aufheben**, jeweils mit einem vorhandenen Kostüm. Beide Aktionen sind
vom Vorladen und vom Wechsel getrennt; beim Überspringen gilt der
letzte ausdrücklich gesetzte Schutzstatus.

[Editor und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47937789852/artifacts/16111839377): Desktop und Handy
speichern und exportieren bytegleich. Ohne Schutz verdrängt der erste
stumme Speicherschub das Kostüm. Mit Schutz bleibt es verfügbar; das
Aufheben entlädt es nicht sofort. Erst der zweite Druckschub verdrängt
es, und der sichtbare Wechsel lädt es neu. Während der Vorbereitung
ziehen sich die Figuren nicht um. Beide bisherigen Endläufe und der
Kontrollspielstand bleiben erhalten.

[Reservekostüme ohne Verwendung als Kleidung](https://github.com/nauen/adventure_studio/actions/runs/47937789852/artifacts/16113031131):
Zwei nur vorgeladene Kostüme sind verlinkt, werden physisch geladen
und bei Speicherdruck verdrängt. Der Ablauf enthält keinen
Kostümwechsel. Die Reihenfolge mit Vormerken wurde separat geprüft.

Teilnachweis für `lockCostume` und `unlockCostume`; keine weitere
Pflichtabnahme.

## Reihenfolge bei Speicherdruck

[Regulärer Editor und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47942607034/artifacts/16115889315): In beiden
Fassungen lädt der Alarm dieselben zwei ungetragenen Kostüme. Nur in
der zweiten Fassung ist das später geladene Kostüm **zur Freigabe
vorgemerkt**. Es bleibt zunächst geladen und wird erst bei der
nächsten stummen Belegung von 600.042 Byte vor dem älteren Kostüm
verdrängt. Ohne Vormerkung ist die Reihenfolge umgekehrt. Keine Figur
wechselt das Kostüm. Beide Endläufe und der Kontrollspielstand
bleiben beim bytegleichen Desktop-/Handy-Export erhalten.

Teilnachweis für `nukeCostume`; keine weitere Pflichtabnahme.
