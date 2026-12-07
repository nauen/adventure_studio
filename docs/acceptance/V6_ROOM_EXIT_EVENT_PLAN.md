# Station 7: Ein Raum startet eine Nachbereitung beim Verlassen

Direkt im normalen Hintergrundwerkzeug kann ein spielweiter Ablauf
„Beim Verlassen“ beginnen. Im Technikgang soll er einen Prüfvermerk
in den Kontrollraum und weitere Räume tragen, statt an eine bestimmte
Tür-Interaktion gebunden zu sein. Bestehende automatische Startarten
und manuelle Start-/Stopp-Verweise bleiben erhalten.

[Der native Raumwechsel führt EXCD vor dem Abbau des Quellraums aus](https://github.com/scummvm/scummvm/blob/v2.8.0/engines/scumm/room.cpp#L75-L82).
Dort einen regulären spielweiten Ablauf aufrufen, nicht das bestehende
Aufräumen der lokalen Abläufe verändern. Ein spielweiter Ablauf kann
nach dem Wechsel weiterlaufen; raumlokale Skripte und Inhalte des
verlassenen Raums sind dafür keine geeigneten Empfänger. Modell und
Studio sollen nur eine automatische Startart je Ablauf zulassen.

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

Vorbereitung, keine Produktabnahme.
