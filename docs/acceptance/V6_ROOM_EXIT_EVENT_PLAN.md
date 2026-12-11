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

## Ein Objekt im Quellraum beim Verlassen ändern

Im normalen Werkzeug **Hintergrundabläufe** den Raum wählen und
**Nur in diesem Raum → Beim Verlassen (sofort im Raum)** setzen.
Objekt und Zustand wählen. Der Ablauf ist nicht an eine bestimmte
Tür gebunden. Was nach dem Wechsel warten soll, bleibt dagegen
spielweit. „Beim Stoppen“ ist davon verschieden: Es gilt nur für
einen bereits laufenden Ablauf.

[Desktop, 430 px und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48880597733/artifacts/16572950537):
Den lokalen Schritt im Technikgang gespeichert, neu geöffnet und
bytegleich exportiert. Vor dem Verlassen waren 1024 sichtbare
Bildschirmpixel der ersten Grafik vorhanden; nach der Rückkehr
waren 1024 Pixel der zweiten Grafik sichtbar. Beide
Station-7-Enden und der Kontrollspielstand bleiben erhalten.
Export: `de9a99fd8a0e99bd6e6ef32a6c972fe7df899e2dd629b9d784f0f78387d90d6a`.

Das native Exit-Skript startet den lokalen Ablauf, bevor ScummVM den
Quellraum freigibt. Verzögernde Schritte bleiben für diesen
sofortigen Ablauf ungeeignet. Andere Aktionskombinationen,
automatische Ladeauslöser und offene Scope-Varianten sind nicht
mitabgenommen. Die spielweite Nachbereitung oben bleibt unverändert.
