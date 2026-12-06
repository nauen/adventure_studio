# Station 7: Ein bestehendes SCUMM-Kostüm in Bewegung ansehen

**Im normalen Studio teilweise nachgewiesen.** [Originaldaten und Browserbilder](https://github.com/nauen/adventure_studio/actions/runs/47691223570/artifacts/16005126385)
Wer eine vorhandene COST-Ressource öffnet, soll neben einem Einzelbild
eine vorhandene Animation in der passenden Blickrichtung auswählen,
Schritt für Schritt prüfen können. Die schon gewählte
Raumpalette gilt auch hier. Weder das Projekt noch die Kostümdatei
werden geändert; die Vorschau erzeugt keinen neuen Spielstand.

## Referenzfall und Abnahme

- Das originale Piloten-COST aus [Station 7, regulärer Export](https://github.com/nauen/adventure_studio/actions/runs/47684689848/artifacts/16002329283)
  enthält den Lauf als native Animationsslots 32–35. In jeder Richtung
  wechseln Bild 0 und Bild 1 wiederholt. Die Geste in 96–99 zeigt Bild 2
  und ist nicht als Schleife markiert. Nicht vorhandene Slots werden nicht
  als auswählbare Animationen angezeigt.
- Aus der unabhängigen Studio-Quelle abgeleitete SHA-256 der 24×32
  RGBA-Einzelbilder: Pose0 `d7029c2308e169d29bda8233430a3fc3403c89e1f28ecc0072b2be6a91f8f943`,
  Stride `ef0ba8ef877e5d408451c761261ddc95c8d0553aa65a6d0ca64c9cfae1695662`,
  Signal `6c4c17760a2f1c731c43301920577d09a5c785f089f96bac4097403174ca92c6`.
  Der schon vorhandene Einzelbilddecoder reproduziert sie mit der
  Raumpalette bytegenau. Der UI-Test prüft diese Reihenfolge im
  breiten und mobilen Figurenbereich.
- Der [kleine native Compiler-Test](https://github.com/nauen/adventure_studio/actions/runs/47691296776/artifacts/16004694545)
  prüft zwei gleichzeitig gezeichnete Ebenen. Der transparente
  Vordergrund lässt je nach Schritt 49 bzw. 55 Hintergrundpixel frei;
  der gemeinsame Anker bleibt bei (−4, −4). HIDE und SHOW erscheinen
  in der nativen Ressource, sind aber noch nicht als Zustandswechsel
  im Studio abgespielt.
- Offen bleiben mehrstufige Ebenen- und
  Originalzustandswechsel, ein expliziter Browser-Beleg für Spiegelung
  sowie eine Folge aus Bild, COUNT und Ton. Renderzustand und
  Spiellogik sind getrennt.

## Native Entscheidung

[ScummC liest Animationen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_cost.c#L379-L457)
über einen Offset pro Slot, eine Ebenenmaske und je Ebene einen Zeiger
in die Kommandotabelle. Das obere Bit der Länge speichert Nicht-Schleife;
der niedrige Teil ist der relative letzte Schritt. Gleiche
Animationszeiger sind legal. Originale Zustandskommandos bleiben im
Modell erhalten und sind keine Bildnummern. Im Renderer ist die
Zeichenreihenfolge und Spiegelung dem [ScummC-Viewer](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_cost.c#L673-L729)
bzw. der [Classic-COST-Ausführung in ScummVM](https://github.com/scummvm/scummvm/blob/v2.8.1/engines/scumm/costume.cpp#L1012-L1074)
nachzuweisen. Das erste Prüfmaterial baut keine zweite Spiellaufzeit.

## Automatische Bildvorschau: Abnahme

[Chrome-Beleg auf dem Handy und am Desktop](https://github.com/nauen/adventure_studio/actions/runs/47691720388/artifacts/16005900157): **Abspielen** spielt die sichtbare Laufsequenz
mit einem festen Vorschautakt. **Pause** hält Schritt und Bild, beim
Weitermachen bleibt der ausgewählte Einstieg erhalten. Der einmalige
Signal-Clip endet am letzten Bild, ohne von vorn zu beginnen. Der Takt
ist eine Studio-Vorschau, keine Aussage zum Tempo einer Figur im Spiel.
COUNT und Ton werden dabei nicht ausgeführt. Die Prüfschritte laufen
im breiten und mobilen Chrome mit denselben COST- und
PALS-Ressourcen wie der Einzelbildtest. Beide Ansichten hielten
Schritt 3 und setzten bei Schritt 4 fort; das Signal blieb bei Schritt 1.
