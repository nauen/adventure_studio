# Eine Spielmarke in einem Hintergrundablauf abfragen

Vorbereitung für 2-V6, kein Produktnachweis. Ein regulärer Raumauslöser
oder spielweiter Ablauf soll auf eine benannte Spielmarke reagieren können,
ohne dafür einen Spielwert zu spiegeln oder eine Objektaktion einzufügen.
Anwendungsfall Station 7: Ein Wartungsablauf wählt abhängig von „Siegel
geprüft“ die passende Warnung. Der Einstieg darf in einem anderen Raum
liegen, und nach Speichern/Laden gilt derselbe Zustand.

Im vorhandenen „Wenn …, sonst …“ bzw. „Ablauf nur fortsetzen, wenn“ die
Spielmarke mit „gesetzt“ oder „nicht gesetzt“ wählen. Es gibt keine Zahl
oder zweite Vergleichsgröße für Spielmarken. Beim Wechsel der Bedingung
bleiben die vorhandenen Zweige unverändert. Normale Vergleiche und
temporäre Werte bleiben erhalten. Nicht „Fälle“ um einen numerischen
Spielmarkenmodus erweitern.

RED: Der normale Editorpfad kennt die Auswahl als Interaktionsbedingung,
aber dieselbe Auswahl erreicht die Ablaufentscheidung nicht. Die kleinen
Vertragstests prüfen die Formauswahl, unveränderte Zweige nach erneutem
Bearbeiten und den nativen Bitvergleich. Danach kleiner echter
Desktop-/430px-Vertrag: Ablauf aus bestehender Aktion starten, bei
gesetzter und gelöschter Marke unterschiedliche Ergebnisse im unveränderten
ScummVM sehen, beide bestehenden Enden und Kontrollspielstand erhalten.
