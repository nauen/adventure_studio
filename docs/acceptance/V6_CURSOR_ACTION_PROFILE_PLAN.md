# Mehrere native Bedienarten für dieselben Spielaktionen (O10)

**Im regulären Studio nutzbar.** Das Studio kann Spielaktionen
mit Text, Bild, Tastenkürzel und vorübergehender Sperre gestalten.
Noch fehlt ein regulärer Weg, dieselben Objekt-, Inventar- und
Rätselaktionen alternativ vom Zeiger aus zu bedienen. Ziel ist eine
nachvollziehbare Projektoption, keine zweite Spiel- oder Rätsel-Logik.

## Gesicherter Ausgangspunkt

[ScummVM v2.9.0, checkExecVerbs](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/verbs.cpp#L566-L669)
unterscheidet im aktuellen DOTT-Ziel Szenen-, Tastatur- und Verbklick.
Der Buttonwert unterscheidet dort ebenfalls links und rechts. `GID_SAMNMAX`
leitet Mausklicks dagegen ausdrücklich ohne die vorgelagerte
Verbtrefferprüfung als Szenenklick weiter. Das ist eine echte Profilgrenze
und kein Ersatz für einen Autoren-Nachweis.
Der von Adventure Studio verwendete [angepasste Road-Handler](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc#L596-L651)
benutzt rechts derzeit für Standardaktion auf Objekten bzw. Abbruch auf
einer freien Fläche; danach laufen die regulären Szenen- und
Inventarsätze über denselben Verbpfad.

## Nächster unabhängiger Prüfaufbau

- Das klassische Projekt bleibt Standard und unverändert. Eine einzelne
  reguläre Projektoption „Verben am Zeiger“ kann rechts durch konfigurierte,
  freigegebene Aktionen schalten und links dieselbe reguläre Zielaktion
  ausführen. Bevor die Reihenfolge festgeschrieben wird, klären, wie die
  aktive Aktion erkennbar ist und wie „Gehen“, „Ansehen“ und „Benutzen“
  wieder erreichbar sind, auch bei nur einer freigegebenen Aktion.
- Im ersten nativen Nachweis dieselbe Tür in einer Kopie des Leuchtturms
  über die beiden sichtbaren Bedienarten öffnen und wieder schließen;
  das darin enthaltene zweistufige Inventar-Rätsel muss weiter funktionieren.
  Keine Reaktion auf ein inaktives Verb oder auf außerhalb gezeichnete
  Kulisse. Bestehende Eingabe- und Zeigersperren, Escape und Enden behalten.
- Keine falsche Behauptung, damit sei ein eigenständiges Sam-&-Max-
  Exportprofil mit eigener Erkennung abgenommen. Der Nachweis einer
  zeigergesteuerten Bedienart im DOTT-Ziel und ein tatsächliches weiteres
  v6-Profil müssen getrennt dokumentiert werden. Kein v7 und keine
  zusätzliche Runtime.

## Bestätigte Eingabewerte im unveränderten Export

Der [Stock-ScummVM-Test](https://github.com/nauen/adventure_studio/actions/runs/48558346300/artifacts/16409879871) öffnet
das **unveränderte** Station-7-Spiel aus der bereits geprüften
Studio-Datei. Der bestehende Eingabe-Handler meldet für rechts in der
Szene `(2, 0, 2)`, links in der Szene `(2, 0, 1)` und rechts
auf dem sichtbaren Schließen-Verb `(1, 7, 2)`, jeweils Bereich,
Kommando, Taste. Damit kann ein optionales System den Rechtsklick in der
Szene getrennt behandeln, ohne die normale Verb-Leiste oder den
Linksklick mit ihm zu verwechseln. Keine neue Oberfläche oder Funktion
wird durch diesen Test bereits abgenommen.

## Vorhandene Steuerung wiederverwenden

Das bestehende [Verfügbarkeits- und Dispatch-Modell](https://github.com/nauen/adventure_studio/blob/c0c2cb93a665f2dc239e32398a249de436427002/src/adventure_studio/scumm_verb_presentation.py)
führt gesperrte/ausgeblendete Aktionen bereits in `ASVerbAvailability`
und prüft vor der Ausführung denselben Wert. Für einen optionalen
Rechtsklick-Wechsel keinen zweiten Status über dieselben Verben einführen.
Der Wechsel gehört vor die normale Rechtsklick-Standardaktion und nur
in den geprüften Szenen-Klickpfad; der Rechtsklick in der Leiste und
Spielskripte zur Eingabe, Inventar-Use-Paare und Figurenbewegung bleiben
die vorhandenen Pfade. Vor Produktintegration auch keine, eine und
mehrere gerade freigegebene Aktionen sowie Rückkehr nach einer
vorübergehenden Änderung prüfen.

## Nachweis: Rechtsklick wechselt eine echte Spielaktion

Der [isolierte, unveränderte ScummVM-Lauf](https://github.com/nauen/adventure_studio/actions/runs/48560748730/artifacts/16413401063) beweist
sowohl die gewöhnliche Auswahl über die Aktionsleiste als auch den
Wechsel zwischen Ansehen und Öffnen auf demselben Objekt. Ein
Rechtsklick für sich löst keine der beiden Aktionen aus. Nach einem
ausgeführten Satz setzt das ursprüngliche Road-Skript seine flüchtige
Verbauswahl zurück; für den optionalen Zeigerwechsel muss nur dessen
Auswahl erhalten bleiben. Der isolierte Nachweis hat keine
Studio-Projektoption hinzugefügt. Das normale Autorenformular und die
verfügbarkeitsgeprüfte Produktintegration bleiben eigene Abnahmen.

## Vorhandene Spielaktionssperre bleibt wirksam

[Ein gezielter Stock-ScummVM-Lauf](https://github.com/nauen/adventure_studio/actions/runs/48561486283/artifacts/16412279894) nutzt jetzt
denselben nativen Generator, der für den regulären Editor vorgesehen
ist. Die bereits vorhandene Spielaktions-Sperre macht Öffnen in
Station 7 nicht anwählbar. Im Zeigerwechsel wird die gesperrte Aktion
übersprungen, und der Linksklick löst weiterhin das nächste verfügbare
Ansehen aus. Die normale Aktionsleiste und ein Rechtsklick ohne
Objektaktion bleiben im Test getrennt. Das belegt den Generator im
Zielprofil, noch nicht seine Auswahl und Speicherung im Studio.

## Nachweis im regulären Studio

[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48563142461/artifacts/16415055858) spielen das gleiche
byteidentisch exportierte Station-7-Projekt. In der Projektübersicht
steht die Auswahl Ansehen → Öffnen auch nach dem Wiederöffnen bei
430 px in derselben Reihenfolge. Die klassische Aktionsleiste bleibt
nutzbar. Rechtsklick allein führt keine Objektaktion aus; Linksklick
führt die danach gewählte Aktion normal aus. Ist Öffnen gesperrt,
wird es übersprungen. Beide bisherigen Enden und der Kontrollspielstand
bleiben erhalten. Das ist eine weitere Bedienart im DOTT-v6-Ziel,
kein eigener Sam-&-Max-Spielexport.
