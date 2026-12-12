# Schattenfarben auf ausgewählte Flächen begrenzen

**Vorbereitung: bestehender Bearbeitungsfehler reproduziert, keine
Produktabnahme.** Der normale Schritt „Schattenfarben im Raum einstellen“
kann derzeit nur den Bereich der Vergleichsfarben bearbeiten. Ein vorhandener
Schritt mit einem begrenzten Quellbereich lässt sich öffnen. Beim Ersetzen
dieses Schritts wird die Begrenzung aber still entfernt, auch wenn kein
einziger sichtbarer Wert geändert wird.

Kleinste vollständige Lösung im selben Schritt: „Betroffene Palettenplätze“
als explizite Wahl zwischen „Alle“ und einem einschließlich ersten und letzten
Platz. Die vorhandenen Vergleichsfarben bleiben getrennt. Beim Öffnen die
gespeicherte Wahl anzeigen; beim Anlegen von alten Autorenabläufen oder
unveränderten Schritten bleibt „Alle“ der bisherige Pfad. Keine zweite
Schattenaktion, kein Expertenmodus, kein Datenformatwechsel.

## Gezielt nachweisen

- Der [kleine Formvertrag](../../tests/test_v6_room_shadow_source_preservation.py)
  öffnet einen gültigen vorhandenen Eintrag mit einem einzigen betroffenen
  Quellplatz, übernimmt dessen normale Formularwerte und prüft, dass der
  Ersatz noch denselben Bereich besitzt. Das ist zunächst ein RED-Test.
- Normalen Station-7-Ablauf in zwei benachbarten Flächen mit unterschiedlichen
  Indizes verwenden. Den vorhandenen Schauspieler über beide Flächen führen.
  Nach identischem Start die Schattentabelle nur für einen der beiden Plätze
  ändern und beide betroffenen Bildpunkte erneut vergleichen. Ein sichtbarer
  Punkt unter dem Schatten wechselt, der Kontrollpunkt unter demselben
  Schatten bleibt im alten Zustand. Gewöhnliche Raumfarbe daneben bleibt
  unverändert. Damit kann ein versehentlicher Aufruf für alle Plätze nicht
  grün werden. Die Grenzen mit einem einzelnen Platz belegen, nicht mit
  einem indirekten Vergleich von zwei ähnlichen Vollpaletten.
- Desktop speichert die Wahl, Handy öffnet sie und ändert testweise
  einen Vergleichsfarbplatz; Wiederöffnen erhält den Quellbereich. Für
  gleiche Projektstände müssen Desktop und Handy bytegleich exportieren.
  Das unveränderte ScummVM spielt die verlinkten Bytes ab.
- Die klassische v6-Quellspanne ist halb offen, der Vergleichsbereich
  einschließlich. Im Studio sind beide einschließlich. Der
  [ScummVM-Quellcode](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/palette.cpp#L952-L997)
  zeigt außerdem, dass Sam & Max die Tabelle vor der gleichen Operation
  vollständig auf Identität zurücksetzt. Der Erhalt vorhandener
  Außeneinträge muss daher zuerst im tatsächlichen DOTT-Ziel nachgewiesen
  und darf nicht profilübergreifend behauptet werden.
