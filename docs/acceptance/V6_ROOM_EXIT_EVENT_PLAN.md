# Station 7: Ein Raum startet eine Nachbereitung beim Verlassen

Direkt im normalen Hintergrundwerkzeug kann ein spielweiter Ablauf
„Beim Verlassen“ beginnen. Im Technikgang trägt er einen Prüfvermerk
in den Kontrollraum und weitere Räume, statt an eine bestimmte
Tür-Interaktion gebunden zu sein. Bestehende automatische Startarten
und manuelle Start-/Stopp-Verweise bleiben erhalten.

[Der native Raumwechsel führt EXCD vor dem Abbau des Quellraums aus](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/room.cpp#L75-L82).
Dort einen regulären spielweiten Ablauf aufrufen, nicht das bestehende
Aufräumen der lokalen Abläufe verändern. Ein spielweiter Ablauf kann
nach dem Wechsel weiterlaufen; raumlokale Skripte und Inhalte des
verlassenen Raums sind dafür keine geeigneten Empfänger. Modell und
Studio lassen eine automatische Startart je Ablauf zu.

## Sichtbare Abnahme

1. Im normalen Studio die Nachbereitung im Technikgang anlegen und
   beim Verlassen starten. Als sichtbaren Befund deren Spielwert um 1
   erhöhen. Handy öffnet das Projekt mit derselben Auswahl und demselben
   regulären Export. Keine JSON-Nacharbeit.
2. Im unveränderten ScummVM vor der ersten Türpassage keinen Start
   nachweisen. Beim ersten Verlassen beginnt der Ablauf genau einmal
   und schließt erst nach dem Übergang ab. Ein anderer Raumwechsel ohne
   Verlassen des Technikgangs zählt nicht. Rückkehr allein zählt ebenfalls
   nicht; erneutes Verlassen erhöht bei beendetem Ablauf auf 2.
3. Den tatsächlichen Spielstand laden und Zähler sowie beide bisherigen
   Enden prüfen. Keine Aussagen über Laden eines gerade laufenden Ablaufs
   ohne gesonderten Nachweis.

### Nachweis

- [Desktop- und Handy-Editor](https://github.com/nauen/adventure_studio/actions/runs/47834810451/artifacts/16065388415): Die Nachbereitung im normalen
  Studio angelegt, gespeichert und bei 390 px wieder geöffnet. Die
  Projektdatei und das vollständige Export-ZIP sind bytegleich.
- [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47840627992/artifacts/16068283846): Derselbe Export startet die
  Nachbereitung beim Verlassen des Technikgangs zum Kontrollraum oder
  zum Reaktor. Sie beendet ihre Wartezeit nach dem Wechsel. Die
  Rückwege und die erste Ankunft starten sie nicht. Der Befund steigt
  auf eins und dann auf zwei.
- Nach einer weiteren Auslösung stellt Laden den gespeicherten Befund
  zwei wieder her, ohne einen neuen Start. Beide bisherigen Endläufe
  und der Kontrollspielstand bleiben erhalten.

Das belegt einen spielweiten Ablauf beim Verlassen. Freie lokale
Exit-Aktionen und Wiederherstellung eines gerade wartenden Ablaufs
sind nicht Teil dieses Nachweises.

## Vorbereitung: Etwas im Quellraum beim Verlassen ändern

Zum Beispiel im abgelaufenen Labor eine kleine Anzeige zurücksetzen,
unabhängig davon, welche Tür benutzt oder ob ein Hintergrundablauf
gestartet wurde. Heute kann ein spielweiter Ablauf nach der Abfahrt
weiterlaufen, aber er kann keine lokalen Objekte adressieren. Die Aktion
„Beim Stoppen“ ist kein Ersatz: Sie wird nur ausgeführt, wenn der
entsprechende Ablauf beim Raumwechsel wirklich lief.

Der [Classic-v6-Raumwechsel in ScummVM](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/room.cpp#L75-L82)
führt das native Exit-Skript vor dem Freigeben der lokalen Skripte und
Ressourcen aus. Eine sofortige Objektänderung gehört in dieses Exit-Skript,
bevor der Quellraum verschwindet. Ein Ablauf, der im Zielraum weiter
warten soll, bleibt dagegen spielweit. Die Regeln der bisherigen lokalen
Abbruchaktion und spielweiten Nachbereitung bleiben erhalten.
[Die isolierte native Probe](https://github.com/nauen/adventure_studio/actions/runs/48879153015/artifacts/16570679155)
ändert nur die Prüfanzeige vor dem Abbau des Quellraums: 1.024 sichtbare
Pixel des ersten Zustands vor dem Verlassen, danach 1.024 Pixel des
zweiten Zustands bei der Rückkehr. Das ist noch kein Studio-Nachweis.

Für den Spielnachweis einen separaten zweistufigen sichtbaren Marker im
Technikgang nutzen, nicht das bestehende Alarm- oder Statuspult der
Stationsrätsel. Vor dem Verlassen ist seine erste Grafik sichtbar;
ein anderer Raumwechsel verändert sie nicht, beim Wiederbetreten des
Technikgangs ist der zweite Zustand sichtbar. Prüfen, dass ein regulärer
spielweiter Ablauf weiterläuft und die beiden bisherigen Enden erhalten
bleiben. Erst wenn die native Probe trägt, den Ablauf im normalen
Werkzeug mit „Beim Verlassen“ und raumlokalem Ziel anbieten, speichern,
mobil neu öffnen und den tatsächlichen Studio-Export prüfen.
