# Phase 2: Einen Gegenstand einer Figur anvertrauen und zurückerhalten

**Teilabnahme auf `main` (04.12.2026).**
Der reguläre Interaktionseditor bekommt die passenden Schritte **Gegenstand an Figur geben** und
**Gegenstand von Figur zurückholen**. Beide wählen einen vorhandenen
Inventargegenstand und eine Projektfigur; der jeweils andere Beteiligte
ist die Spielfigur. Autoren müssen keine SCUMM-Besitzerwerte eingeben.
Der Schritt ändert den Besitz nur, wenn der bisherige Besitzer den Gegenstand
tatsächlich hält. Keine stille Übernahme aus dem Raum, kein Löschen, kein
Duplikat und keine nur sichtbare Spiegel-Variable.

## Vorhandenen Ablauf als kleinsten Spielnachweis verwenden

- Leuchtturm: den Draht in der Werkstatt wie bisher aufnehmen und im Hafen
  beim Hafenmeister abgeben. Seine Figur bleibt unverändert. Zwei bisher
  ungebundene Interaktionen am gleichen Hafenmeister verwenden, z. B. Push
  für Abgabe, Pull für Rückgabe; weder TalkTo noch vorhandene Warps ersetzen.
  Im UI wählen, speichern, frisch öffnen und exakt dieses Projekt exportieren.
- Stock ScummVM: Vor Abholung hat Abgabe keine Wirkung. Nach Abholung
  ist ein Draht sichtbar. Abgabe entfernt genau den Draht, lässt die
  anderen Symbole und den bestehenden Dialog unverändert, und kann nicht
  wiederholt werden. Speichern und Laden, während der Hafenmeister ihn hat.
  Rückgabe bringt genau einen Draht wieder; Wiederholung erzeugt kein zweites
  Symbol. Das vorhandene Sicherungsrezept nimmt genau diesen Draht an.
  Beide bisherigen Endläufe und Save/Load bleiben intakt.
- Modell-/Compilerprobe: Raumübergreifende Objekt-ID richtig qualifizieren;
  fremde/veraltete Referenzen und identische Besitzer ablehnen; nur bei
  passendem tatsächlichen Besitzer im nativen Code ändern. Dass ein NPC
  etwas hält, ist von „liegt im Raum“ und „wurde verbraucht“ zu unterscheiden.

[ScummC v6](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_func.h#L215-L220)
definiert getObjectOwner und setObjectOwner. [Stock ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/object.cpp#L77-L96)
filtert sichtbare Inventareinträge nach Besitzer. [Besitzer null](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/object.cpp#L123-L166)
entfernt die Ressource aus dem Inventar; 0 deshalb nicht als Zwischenstation
einer vorübergehenden Übergabe verwenden. Native Kapazität und andere
Besitzer-/Abwurffälle erst nach belegtem Verhalten als abgedeckt einordnen.

## Nachweis im Leuchtturm

[Chrome](https://github.com/nauen/adventure_studio/actions/runs/47431840349/artifacts/15893890159)
hat beide Aktionen über den normalen Editor angelegt, gespeichert, frisch
geöffnet und exportiert. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47436254307/artifacts/15896191567)
hat die beiden identischen Binärdateien gespielt. Der Draht fehlt nach
Übergabe, erneuter Übergabe und Laden; nach Rückgabe und erneuter Rückgabe
belegt er genau einen Platz. Schlüssel und Notiz bleiben; das alte Rezept
nimmt den Draht an, beide ursprünglichen Endläufe erfolgreich.

Weitere Varianten wie Übergabe zwischen Nebenfiguren und tatsächliches
Ablegen im Raum bleiben offen. Die vollständige v6-Abnahme ist offen.
