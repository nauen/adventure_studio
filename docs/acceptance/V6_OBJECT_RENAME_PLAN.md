# Leuchtturm: Einen Objektfund im Spiel umbenennen

ScummC stellt `setObjectName` in v6 bereit. Bisher verwendet Studio es
für Namen aus dem Sprachkatalog, nicht für eine vom Autor angelegte
Aktion. Der nächste Nutzen: Eine schon vorhandene Notiz im Leuchtturm
verrät ihren eigentlichen Inhalt erst nach dem Untersuchen.

## Normaler Autorenweg und Abnahme

1. Im vorhandenen Leuchtturm-Projekt die Hafen-Notiz bearbeiten. In ihrem
   normalen Interaktionsablauf eine Aktion „Objekt umbenennen“ anlegen,
   ein vorhandenes Zielobjekt wählen und den neuen sichtbaren Namen
   eingeben. Keine zweite Notiz, kein Skriptfeld, keine Exportreparatur.
2. Speichern und erneut öffnen. Die Auswahl und der Name müssen sich
   bearbeiten lassen. Beim tatsächlichen ScummVM-Export zeigt die
   Aktionszeile vor der Interaktion „Notiz“, danach „Signalplan“; andere
   Gegenstände und verfügbare Rätselwege bleiben unverändert.
3. Über den Wechsel zu einem vorhandenen Nachbarraum und die Rückkehr
   messen, ob der neue Name erhalten bleibt. Einen echten Spielstand
   laden; der Name muss zur Handlung passen. Falls der Engine-Zustand
   allein nicht reicht, denselben Autorenablauf mit dem kleinsten
   nachgewiesenen nativen Zustandsweg vervollständigen.
4. Existierende Übersetzungen nicht verdrängen. Mit dem Beispiel für
   gespeicherte Sprachwahl prüfen, dass ein reiner Sprachwechsel weiter
   funktioniert. Die Kombination aus bewusst umbenanntem Objekt und
   mehreren Sprachen getrennt in demselben Spiel prüfen, bevor dafür
   vollständige Abdeckung gezählt wird.

Referenz: [ScummC v6, setObjectName](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L302).

## Native Quellspur

[ScummVM 2.9.0](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/object.cpp#L1289-L1312)
speichert neue Namen als dynamische Objektressourcen und aktualisiert
das Inventar. [Die Spielstandlogik](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/saveload.cpp#L2337-L2374)
speichert und liest diese Daten. Das ist noch kein Abnahmenachweis für
den Leuchtturm. Den gemeinsamen Speicherplatz mit lokalisierten Namen
berücksichtigen; keine eigene Mengen- oder Formatgrenze aus dieser
Quellspur ableiten. Im mehrsprachigen Export darf die Aktualisierung
der übersetzten Ausgangsnamen einen bereits enthüllten Namen nicht
stillschweigend zurücksetzen.
