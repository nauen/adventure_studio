# Bearbeitbare klassische Kostüme: Nachweis für Originalgruppen

Der [reproduzierte Baseline-Test](https://github.com/nauen/adventure_studio/actions/runs/48823370964/artifacts/16542289329)
zeigt den Defekt: der gepinnte ScummC-Compiler erzeugt Gruppe 2, Richtung
S, als Slot 10. Das Studio liest die Ressource, lehnt ihre bearbeitbare
Übernahme aber wegen der Nummer ab.

- [ScummC-Originalnamen](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/cost_parse.y#L181-L204)
  und [ScummVM-Standardrollen](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/actor.cpp#L220-L230)
  bestätigen die üblichen Gruppen 1–5. Der [Decoder](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/costume.cpp#L1013-L1031)
  verwendet Gruppe × 4 + Blickrichtung. Das ist nicht die Bedeutung der
  besonderen Skriptbefehlswerte am Ende des Bytebereichs.
- Kandidat: explizite originale Nummer beim Einlesen, Speichern und
  Kompilieren erhalten, bisher gültige Studio-Dateien nicht migrieren.
  Wenn die Ressource klassische Grundgruppen 1–3 enthält, benennt der
  Kandidat die Gruppen 1–5 nach den Standardrollen. Namen und benutzerdefinierte
  Rollenzuweisungen befinden sich nicht im COST; für andere Gruppen nur
  neutrale Namen anbieten. Rückimport aus einem fremden Spiel mit abweichenden
  Aktoreinstellungen ist kein Beleg für die damalige Rollenbelegung.
- Erster kontrollierter Compilerumlauf: klassische Gruppe 2 und unabhängige
  Gruppe 11; nur die Schrittfolge von 11 umdrehen. Bisherige Studio-Gruppen
  8/24 müssen ihre unveränderten Ressourcenslots behalten. Keine Abnahme
  allein aus erfolgreicher Kompilierung.
- Regulärer Nachweis danach: als neue Kopie in Station 7 übernehmen und
  der Pilotin zuweisen. Erst ein echter Studio-Export in Stock ScummVM
  kann zeigen, dass Gehen tatsächlich Gruppe 2 aufruft. Gruppe 11 im
  ersten Schritt als editierbare Spur belegen; eigene Auslöser nur zählen,
  wenn ihr echter Autorweg und die Laufzeit geprüft sind. Desktop/Handy
  erneut öffnen, bytegleicher Export, beide Enden und Kontrollspielstand
  erhalten. Das ist keine neue Pflichtabnahme für die ganze v6-Phase.
- Spielereinsatz über die separate Projektfunktion „als Spielfigur“ und
  dialoggebundene Posen benötigen eigene, bislang feste Rollenvorgaben im
  Projektmodell. Nicht als mit dem reinen Import erledigt melden. Im
  gleichen Zuge weder alte High-Index-Skriptfälle umnummerieren noch
  Spiegelung und Bildvorschub vortäuschen.
