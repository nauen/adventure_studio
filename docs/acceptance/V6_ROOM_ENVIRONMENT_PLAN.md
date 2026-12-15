# Bestehende SCUMM-v6-Raumumgebung in einem Schritt wiederverwenden

**Arbeitsumfang für 2-V6, noch nicht abgenommen.** Im normalen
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

**Abnahme:** In Station 7 eine Raumumgebung aus einem normal exportierten
Spiel sichern und in eine Projektkopie mit Platzhaltergrafik und anderem
Laufbereich übernehmen. Nach normalem Speichern Desktop und Handy
bytegleich wieder öffnen und exportieren. Die originalen Raumgrafik-,
Masken-, Walkbox-, Routen- und Perspektivblöcke vergleichen; beide
Station-7-Enden und den Kontrollspielstand in unverändertem ScummVM
prüfen. Das ist ein Rundenpaket für mehrere Ressourcenpfade, kein
Nachweis für dekompilierte Raumlogik oder die gesamte Pflichtabnahme.
