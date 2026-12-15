# Bestehende SCUMM-v6-Raumumgebung in einem Schritt wiederverwenden

**Nachgewiesener Autorenablauf innerhalb der offenen Pflichtabnahme 2-V6.** Im normalen
Spielpaket-Inspektor eine Raumumgebung aus einem eigenen verlinkten Spiel
entnehmen. Im visuellen Raumeditor des Zielprojekts dasselbe Paket prüfen
und gemeinsam übernehmen: indizierter Hintergrund, Tiefenmasken und
angelegte Laufbereiche einschließlich Übergängen zwischen Boxen und
Perspektive. Das importiert keine Skripte oder Objekte. Inventar, Dialoge,
Verbindungen zu anderen Räumen und Rätsel bleiben beim Zielprojekt.

Das Studio verwendet die vorhandenen lesbaren RMIM/PALS/BOXD/BOXM/SCAL
und Validierungsschritte. Bestehende reine Raumgrafikpakete bleiben
nutzbar; ohne Box-Datei bleibt die Geometrie im Ziel bestehen. Eine
Veränderung geschützter Objektfarben oder referenzierter Rätselboxen
wird vor Übernahme abgelehnt. Ziel und Paket müssen dieselben
Raumabmessungen haben; der Vorgang verschiebt keine Zielobjekte oder
Laufmarken stillschweigend. Der bestehende unabhängige Hintergrundimport
kann einen Raum weiterhin nach rechts erweitern.

**Nachweis:** Im regulären Studio wurde die Umgebung aus einem echten
Station-7-Export in die Projektkopie mit Platzhaltergrafik und anderem
Laufbereich übernommen. Nach dem Wiederöffnen am Handy (430 px) blieben
das gespeicherte Projekt, das Umgebungspaket und der Spiel-Export jeweils
bytegleich zum Desktop. Die nativen Blöcke RMIM (inklusive ZP01), PALS,
BOXD, BOXM und SCAL stimmen mit der Quelle überein. Das unveränderte
ScummVM erreichte beide Enden; der Kontrollspielstand blieb unverändert.
[GitHub Actions](https://github.com/nauen/adventure_studio/actions/runs/49655437204/artifacts/16933479029).
Keine Abnahme von dekompilierter Raumlogik, anderen Formatprofilen oder
der gesamten Pflichtabnahme 2-V6.
