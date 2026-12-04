# Phase 2: Einen Gegenstand einer Figur anvertrauen und zurückerhalten

**Vorbereitung, keine Abnahme.** Nach Besitz- und Anzahlbedingung ergänzen,
wenn der bisherige native Export noch keine Übergabe an eine Figur bietet.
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
