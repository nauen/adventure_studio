# Phase 4: KI-Vorschlag überprüfen, verwerfen und im Spiel nachweisen

**Vorbereitung, keine Phase-4-Abnahme.** Der normale Tab „KI-Story-Regie“
kann bereits einen deklarativen Vorschlag erzeugen und prüfen. Das
Projekt ändert sich erst mit „Geprüfte Änderung jetzt übernehmen“.
Es gibt im geprüften Stand aber noch keinen eigenen Knopf zum Verwerfen
der Vorschau und keinen zusammenhängenden Beleg, dass eine KI-Änderung
in das gemeinsam gespeicherte Projekt samt nativen Daten gelangt.

## 4-KI: menschliche Kontrolle

1. Station 7 im normalen Studio öffnen. Im KI-Tab eine konkrete Vorschau
   für einen neuen Hinweis und dessen Platzierung im Technikraum anfordern.
2. Die Browserprüfung injiziert eine deterministische Antwort nur am
   Provider-Eingang. Kein API-Schlüssel, keine Netzübertragung; der echte
   Projekt-/Story-Validator, UI-Report und die Speicherschritte bleiben
   unverändert. Eine echte Provider-Verbindung ist davon getrennt.
3. Der Bericht nennt die konkreten Datensatzänderungen; das vorab
   gespeicherte Projekt enthält noch keine davon. „Vorschlag verwerfen“
   entfernt die ausstehende Änderung, ohne das Projekt zu ändern.
4. Eine neue Vorschau erstellen, einen bestehenden Projektwert parallel
   ändern und die alte Übernahme versuchen. Der vorhandene Basis-Fingerprint
   muss sie ablehnen. Bei ungültiger, unvollständiger oder nicht erreichbarer
   Änderung darf der Editor ebenfalls keine neue Projektdatei übernehmen.
5. Eine frische, gültige Vorschau bewusst übernehmen. Danach sind die
   angewendeten Felder in den normalen Autorenansichten noch editierbar;
   keine direkte Rohskript-Änderung und kein Expertenweg.

## 4-PLAY: das gespeicherte Spiel statt nur Story-JSON

Das gemeinsam gespeicherte Projekt erneut öffnen, einschließlich der
nativen Figuren, Kamera, Tonquellen und vorhandenen Station-Abläufe.
Desktop und Handy exportieren ohne Handarbeit denselben Stand.
Im unveränderten ScummVM am gewünschten Objekt den neuen Hinweis
auslösen. Beide ursprünglichen Enden, der Kontrollspielstand und die
bestehenden nativen Änderungen bleiben. Export von Story-JSON allein
oder eine nur in der Vorschau sichtbare Änderung zählt nicht.

Für eine ganze 4-KI-/4-PLAY-Abnahme zusätzlich eine echte, validierte
Puzzleregel und eine explizit verfügbare Ressourcenreferenz einbeziehen.
Eine Koordinate oder ein Text allein ist nur ein erster End-to-End-Zeuge;
AssetRef bescheinigt Herkunft und Hash, erzeugt selbst keine Datei.
Die Produktreihenfolge bleibt 2-V6, dann Phase 3, dann Phase 4.
