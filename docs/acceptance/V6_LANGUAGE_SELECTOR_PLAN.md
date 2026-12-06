# Sprache im nativen Spiel sichtbar auswählen

Im Leuchtturm wurde die deutsche Ausgabe aus einem echten Spielstand
wiederhergestellt. Objektname, Untertitel und deutsche Stimme sind belegt.
Trotzdem fehlen die Sprachkürzel beim Spielstart und nach dem Laden,
und nach dem Klick sind sie am unteren Rand der Spielfläche abgeschnitten.
Der [unveränderte Export](https://github.com/nauen/adventure_studio/actions/runs/47541555873)
liefert getrennte Bildschirm- und Sprachbelege.

## RED und kleinster Lösungsraum

Die Sprachauswahl ist als native Verb-Schaltfläche bei y=141 positioniert.
Bei 2x-Skalierung und Ursprung (192, 184) liegt der Anfang bei y=466,
noch oberhalb des regulären Verb-Streifens ab y=472. Damit stimmt die
Beschneidung in den Rohbildern überein. Ob eine Platzierung im
Verb-Streifen allein die Wiederanzeige behebt, ist noch ungeprüft.

1. Im unveränderten Leuchtturm vor dem ersten Klick beide vollständigen
   Kürzel und das aktuell gewählte Kürzel im selben Raum sichtbar prüfen.
2. Deutsch per tatsächlich sichtbarer Schaltfläche auswählen. Name und
   Untertitel der Notiz müssen lesbar bleiben; keine Kollision mit der
   Aktionszeile. Derselbe Spielstand nach Neustart muss sowohl die
   gespeicherte Ausgabe als auch die Auswahl sichtbar wiederherstellen.
3. Den vorhandenen kleinen Fünf-Sprachen-Lauf für Platz, fünf tatsächliche
   Klicks und Raumwechsel wiederverwenden. Farben nur in den Kürzeln
   vergleichen, nicht in einem gemeinsamen Rechteck über die Welt bei
   unterschiedlichen Räumen. Keine veränderte Engine und keine neuen
   Quoten für Sprachen.

Der strenge Sichttest ist zusätzlich zur bestehenden funktionalen
Speicherprobe auszuführen, nicht an deren Stelle. Erst Platzierung und
echtes Redraw getrennt vergleichen, dann gegebenenfalls den kleinsten
benötigten Umbau der Verb-Anzeige wählen.

## Abnahme

Die Sprachkürzel liegen unter den drei bestehenden Verbreihen (y=193).
Wenn die Maus ein anderes kontextabhängiges Verb aktiviert, werden die
Sprachkürzel mit ihrer bisherigen Auswahl erneut gezeichnet. Ohne diesen
Schritt verschwanden bei „Close“ einzelne Zeilen von DE.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47544522885)
zeigt nach dem Export des exakt im Browser gespeicherten Leuchtturm-Projekts
beide Kürzel vollständig: beim Start, neben „Close Hafennotiz“ und nach
dem Laden. Dieselbe deutsche Auswahl, Objektbeschriftung, Stimme und
Untertitel sind nach dem Neustart erhalten. Das separate Beispiel erlaubt
alle fünf Sprachklicks; die Anzeige bleibt über einen Raumwechsel hinweg
unverändert. Keine zusätzliche Anzahl von Sprachen und kein weiterer
Übersetzungsworkflow werden mit dieser Korrektur abgenommen.

Die separate [Erweiterung für größere Kataloge](V6_LANGUAGE_CAPACITY_PLAN.md) belegt den zusätzlichen Seiten- und Sprachpfad.
