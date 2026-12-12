# Schattenfarben auf ausgewählte Flächen begrenzen

**Im normalen Studio und unveränderten ScummVM nachgewiesen.**
Der normale Schritt „Schattenfarben im Raum einstellen“ verlor beim Ersetzen
eines vorhandenen Schritts dessen Quellbegrenzung, auch ohne sichtbare
Änderung. Das gleiche Formular zeigt jetzt die betroffenen Plätze getrennt
von den Vergleichsfarben. Zwei leere Felder bedeuten alle Plätze;
einschließlich Anfang und Ende gezielt angeben. Kein neues Format und keine
weitere Schattenaktion.

Im normalen Browser-Editor bei 1440 px einen einzelnen Platz gesetzt,
gespeichert und bei 430 px wieder geöffnet. Am Handy nur den
Vergleichsbereich geändert und den Schritt erneut gespeichert; der
Quellbereich blieb erhalten. Der kleine Test prüft auch einen leeren
Bereich, Platz 0, Platz 255 und falsche Grenzen.

## Nachweis

[Station 7 am Desktop, Handy und im unveränderten ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48932534232/artifacts/16598697452):
Beide Ansichten exportierten dasselbe Spielarchiv. Im Spiel änderte der
Schatten die Fläche des ausgewählten Palettenplatzes. Die Kontrollfläche
unter derselben Figur blieb pixelgenau unverändert. Beide Enden und der
Kontrollspielstand wurden erneut geprüft.

## Prüfdesign

- Der [kleine Formvertrag](../../tests/test_v6_room_shadow_source_preservation.py)
  öffnet einen gültigen vorhandenen Eintrag mit einem einzigen betroffenen
  Quellplatz, übernimmt dessen normale Formularwerte und prüft, dass der
  Ersatz noch denselben Bereich besitzt. Das reproduzierte den Fehler vor
  der Änderung und läuft mit der Korrektur grün.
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
