# Station 7: Ein Spielverb beschriften und per Taste auslösen

**Nachgewiesener Teilfall für die klassische v6-Verbleiste.** Im normalen
Interaktionseditor eine Aktion anlegen: **Spielverb beschriften oder Taste
ändern**, vorhandenes Verb wählen, Name und/oder Taste eingeben. Ein
leeres Feld lässt die sichtbare Beschriftung bzw. Taste unverändert;
„Keine Taste“ entfernt eine Tastenbelegung im Modell. Die Objektregeln
und ihre Verb-ID bleiben dieselben. Die neun vorhandenen sichtbaren
Verben stehen zur Wahl; das nicht angezeigte Standard-Gehen ist kein
Schaltknopf und wird hier nicht angeboten.

Station 7: Beim Ziehen am Statusfeld ändert sich „Open“ in „Scan“ und
O wird durch X ersetzt. Schließen setzt Namen und O zurück. Im
[normalen Studio gespeichert und wieder geöffnet](https://github.com/nauen/adventure_studio/actions/runs/47680140830/artifacts/16000697352).
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47679155414/artifacts/15999439411) testet denselben Spiel-Export:
O funktioniert zuvor und danach, X nur während der Umstellung.
Beide bisherigen Spielenden und der Kontrollspielstand bleiben erhalten.
Der [kleine separate Quelltest](https://github.com/nauen/adventure_studio/actions/runs/47678520163/artifacts/15999318777) prüft den Verb-Slot zusätzlich.

Dies belegt keine beliebigen Sondertasten, konkurrierende Kürzel,
benutzerdefinierte Eingabeprofile, neue Verb-IDs, Bildverben, Farbmodi
oder Verhalten nach Laden eines in der Umstellung erstellten Spielstands.
Die Nachweise ändern keine Produktabnahme-Grenze.
