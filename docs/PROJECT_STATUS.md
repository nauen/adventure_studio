# Adventure Studio – aktiver Projektstatus und Chat-Übergabe

**Stand: 02.01.2027.** Einziger aktiver Arbeitsstand. Zuerst
[Roadmap](roadmap.md), [Produktvision](PRODUCT_VISION.md),
[Funktionsmatrix](SCUMM_V6_CAPABILITIES.md) und [AGENTS](../AGENTS.md)
lesen. Live-GitHub-Status auf aktuellem Head prüfen, nicht historische
Paketnummern aus einem alten Chat übernehmen.

**Aktiver Arbeitsstand:** [Spielerfeedback-Paket #1093](#spielerfeedback-paket-1093-konkreter-stand).
Alle vier korrigierten Spiele vollständig abgenommen und [gemeinsam mit installiert geprüftem Studio verteilt](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18477843835).

**Bildtexte verwenden eine wiederverwendbare Vorgabe:** Einmal Position
festlegen, bei einem einzelnen Bildtext abweichen und danach wieder die
Vorgabe nutzen. [Station 7](acceptance/V6_RASTER_TEXT_DEFAULT_PLAN.md#nachweis-im-normalen-studio)
belegt den Ablauf mit bytegleichen Handy- und Desktop-Exporten. Normale
Raummeldungen und beide Spielenden bleiben unverändert.

**Figur aus einem anderen Raum erscheinen lassen:** Im Interaktionseditor
eine Figur und ein Zielobjekt im aktuellen Raum wählen. In
[Station 7](acceptance/V6_PLACE_ACTOR_AT_OBJECT.md#figur-aus-einem-anderen-raum-erscheinen-lassen)
erscheint der Kurier beim Rückweg und folgt bei erneutem Auslösen dessen
versetztem Anlaufpunkt. Desktop/Handy exportieren bytegleich; beide
Endläufe und der Kontrollspielstand bleiben in unverändertem ScummVM erhalten.

**Figur am Raumpunkt prüfen:** Im Interaktionseditor den Treffer einer
benannten Figur als 0 oder 1 speichern. [Station 7](acceptance/V6_ACTOR_AT_ROOM_POINT_PLAN.md#nachweis-im-normalen-studio)
belegt den Treffer vor und nach einer Versetzung.
[Native macOS-Ausgabe](acceptance/CLEAN_WHEEL_START_PLAN.md#native-ausgabedateien-unter-macos):
Der Apple-Silicon-Export von Station 7 war bytegleich mit dem unter
Linux gespielten Paket. Kein eigener Installer oder macOS-Spieltest.

**Laufende Ansagen bei einem Ereignis beenden:** Ein Hintergrundablauf
kann die gerade sichtbare Spielmeldung beenden und ohne feste Wartezeit
fortfahren. [Station 7 im Studio und in ScummVM](acceptance/V6_DISMISS_ACTIVE_DIALOGUE_PLAN.md#nachweis-im-regulären-studio)
vergleicht dieselbe Ansage mit und ohne Abbruch sowie einen Ablauf ohne
aktive Ansage.

**Spielpakete ohne Projekt prüfen:** Der Export-Inspektor bietet einen
[teilbaren Strukturbericht](acceptance/V6_EXPORT_PACKAGE_REPORT_PLAN.md#nachweis-im-normalen-studio)
mit Prüfsummen, Räumen und Ressourcen. Der Bericht ist bei gleichem
ZIP am Desktop und Handy identisch; ein ungültiges Paket entfernt den
alten Bericht. Das ist keine automatische Spielbarkeitsprüfung.

**Wiederverwendbare Berechnungen aus mehreren Eingaben:** Im normalen
Spielwerte-Editor lassen sich zwei oder mehr Eingaben, Zahlen und
Teilrechnungen verbinden. Der
[Station-7-Nachweis](acceptance/V6_VISUAL_FORMULA_COMPOSITION_PLAN.md#nachweis-im-normalen-studio)
bestätigt gleiche Desktop-/Handy-Exporte und die Ergebnisse 41 und 17
für normalen Teiler und ausdrücklich gewähltes Ersatzergebnis in ScummVM.

**Laufzonen:** Hintergrundabläufe beim Betreten oder Verlassen eines
benannten Laufbereichs starten. Der
[Station-7-Nachweis](acceptance/V6_WALK_ZONE_TRIGGER_PLAN.md#nachweis-im-normalen-studio)
zeigt die beiden gespeicherten Auslöser am Desktop und Handy und
genau einen Start je tatsächlichem Wechsel in unverändertem ScummVM.

**Spielpakete lassen sich aus den tatsächlichen Linker-Eingaben nachbauen:**
Der normale Export kann genau die verlinkten Objekte und Einstellungen
als separates Zusatzpaket mitgeben. [Station 7 und Leuchtturm](acceptance/V6_LINK_BUNDLE_PLAN.md#nachweis-im-normalen-studio)
belegen die bytegleiche Reproduktion mit und ohne klassische Sprachdatei.
Die Spieldateien des gewöhnlichen ZIPs ändern sich durch die Option nicht.

**Spielübersetzungen sind direkt im Studio bearbeitbar:** Vorhandene
Kataloge öffnen oder neue beginnen; fehlende oder geänderte Texte werden
angezeigt. Der [Leuchtturm-Nachweis](acceptance/V6_LANGUAGE_CATALOG_EDITOR_PLAN.md#nachweis)
belegt den bytegleichen Desktop-/Handy-Export sowie Sprachwechsel,
Weiterlauf nach Laden und beide Enden. Bei einem unvollständigen Katalog
bleibt der Entwurf speicherbar, der Spieleexport aber gesperrt.

**Live-Statusmeldungen können Zahlen und Texte kombinieren:** Im normalen
Editor mehrere Text- und Wertebausteine zusammenstellen. Deutschsprachige
Texte mit Sonderzeichen sind [am Desktop, Handy und im unveränderten
ScummVM belegt](acceptance/V6_COMPOSED_ROOM_NOTICE_PLAN.md#deutsche-sonderzeichen).
Beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.

**Objekte können eigene benannte Eigenschaften haben:** Im normalen
Objekteditor „Prüfpflichtig“ oder eine andere Starteigenschaft zuweisen.
In den bestehenden Aktionen und Bedingungen dieselbe Eigenschaft
namentlich auswählen. [Station 7 am Desktop, Handy und in ScummVM](acceptance/V6_NAMED_OBJECT_CLASS_PLAN.md#nachweis-im-regulären-studio)
belegt den getrennten Objektzustand und das Wiederherstellen aus dem
Spielstand.

**Hintergrundabläufe können auf bestimmte Inventargegenstände reagieren:**
Im normalen Editor „Bei einer Inventaraktion“ für alle oder für einen
Gegenstand wählen. [Station 7 am Desktop, Handy und in unverändertem
ScummVM](acceptance/V6_INVENTORY_ITEM_REACTION_PLAN.md#nachweis-im-regulären-studio)
belegt den Unterschied zwischen Relais, Raumwechsel und Werkzeug.

**Hintergrundabläufe können Spielmarken prüfen:** Im normalen Editor
„Wenn …, sonst …“ oder „Ablauf nur fortsetzen, wenn“ mit einer
Ja/Nein-Marke verwenden. [Station 7 am Desktop, Handy und in unverändertem
ScummVM](acceptance/V6_CUE_PUZZLE_FLAG_CONDITIONS_PLAN.md#nachweis-im-regulären-studio)
belegt beide Zweige und den gemeinsamen Folgeschritt.

**Benannte Spielmarken für Rätsel:** „Siegel geprüft“ im normalen Editor
setzen, zurücksetzen und direkt als Ja/Nein-Bedingung nutzen. [Station 7
am Desktop, Handy und in unverändertem ScummVM](acceptance/V6_NAMED_PUZZLE_FLAGS_PLAN.md#nachweis-im-regulären-studio)
belegt zwei unabhängige Marken und den erhaltenen Zustand nach Laden.

**Unbelegte Spielaktionen können je Verb anders reagieren:**
Ein spielweiter Hintergrundablauf kann ein vorhandenes klassisches oder
eigenes Spielverb wählen. [Station 7 am Desktop, Handy und in unverändertem
ScummVM](acceptance/V6_ACTION_FALLBACK_BY_VERB_PLAN.md#nachweis-im-regulären-studio)
belegt den Vorrang eigener Objektaktionen und die unveränderte native
Behandlung öffnungsfähiger Objekte.

**Wiederholte Rätselabläufe können einen Durchlauf überspringen oder
regulär früher enden:** [Station 7 am Desktop, Handy und in unverändertem
ScummVM](acceptance/V6_REPEAT_BOUNDARY_ACTIONS_PLAN.md#nachweis-im-regulären-studio)
belegt den nächsten Durchlauf, die einmalige Übergabe und den getrennten
ausdrücklichen Stopp.

**Rätselaktionen nutzen die gerade gewählte Tabellenzelle:** Zeile und
Spalte können aus Spielwerten stammen. [Station 7 am Desktop, Handy und
in unverändertem ScummVM](acceptance/V6_DYNAMIC_GRID_CELLS_PLAN.md#nachweis-im-regulären-studio)
belegt Lesen, Schreiben, Bedingungen und Speichern/Laden.

**Rätselbedingungen unabhängig gruppieren:** Eine Freigabe kann
genügen oder eine Gruppe aus mehreren Notfallvoraussetzungen.
[Station 7 am Desktop, Handy und in unverändertem ScummVM](acceptance/V6_INTERACTION_CONDITION_GROUPS_PLAN.md#nachweis-im-regulären-studio)
belegt beide Erfolgswege und den Rückfall bei unvollständiger Gruppe.

**Eine Interaktion kann zwischen mehreren Rätselwegen wählen:**
Fälle und „Sonst“ im normalen Editor anlegen. Ein leerer passender
Fall löst „Sonst“ nicht aus. [Station 7 am Desktop, Handy und in
unverändertem ScummVM](acceptance/V6_INTERACTION_CASE_SELECTION_PLAN.md#nachweis-im-regulären-studio)
belegt den gemeinsamen Folgeschritt und Escape ohne neue Entscheidung.

**Ein Hintergrundablauf rechnet mit seinen eigenen temporären Werten:**
In der normalen Berechnung können beide Eingaben und das Ziel zum
selben Ablauf gehören. [Station 7 am Desktop, Handy und in unverändertem
ScummVM](acceptance/V6_TEMPORARY_CUE_CALCULATION_PLAN.md#nachweis-im-regulären-studio)
belegt getrennte Ergebnisse für zwei überlappende Aufrufe.

**Ein laufender Hintergrundablauf kann nach Laden fortsetzen:**
[Station 7 am Desktop, Handy und in unverändertem ScummVM](acceptance/V6_RESUME_BACKGROUND_AFTER_LOAD_PLAN.md#nachweis-im-regulären-studio)
belegt den echten Zwischenstand: dasselbe interne Ergebnis, ohne
den wartenden Ablauf erneut zu starten.

**Rätsel im Testspiel vor der Aktion prüfen:** Den vorhandenen Testpunkt
vor oder nach der Aktion setzen. [Station 7 am Desktop, Handy und in
unverändertem ScummVM](acceptance/V6_TEST_PAUSE_BEFORE_ACTION_PLAN.md#nachweis-im-regulären-studio)
zeigt den Halt vor der Zustandsänderung und beide Messwerte nach
Fortsetzen. Das normale Spiel bleibt unverändert.

**Mehrere Laufbereiche gemeinsam entfernen:** Die visuelle Mehrfachauswahl
zeigt vor dem Bestätigen, was verbleibt. Einmal Rückgängig stellt die
Gruppe samt Abfragezuordnungen wieder her. [Station 7 am Desktop,
Handy und in unverändertem ScummVM](acceptance/V6_WALKBOX_GROUP_REMOVAL_PLAN.md#nachweis-im-regulären-studio)
belegt den richtigen verbleibenden Bereich und beide bisherigen Enden.

**Laufbereich-Abfragen bleiben beim Rückgängigmachen richtig zugeordnet:**
[Station 7 am Desktop, Handy und in unverändertem ScummVM](acceptance/V6_WALKBOX_QUERY_HISTORY_PLAN.md#nachweis-im-regulären-studio)
belegt denselben Zielbereich nach Entfernen, Rückgängig und Wiederholen.

**Hintergrundabläufe können bei Szenenbeginn oder -ende starten:** Die
beiden Startauslöser ergänzen vorhandene Zwischenszenen, auch wenn sie mit
Escape übersprungen werden. [Station 7 am Desktop, Handy und in
unverändertem ScummVM](acceptance/V6_SCENE_BOUNDARY_CUE_PLAN.md#nachweis-im-regulären-studio)
belegt den Beginn, das Ende und die danach wieder nutzbaren Spielaktionen.

**Eigene Rückmeldung für unbelegte Spielaktionen:** Ein spielweiter
Hintergrundablauf kann den eingebauten Standardtext ersetzen, ohne
vorhandene Objektaktionen zu übergehen. [Station 7 am Desktop,
Handy und in unverändertem ScummVM](acceptance/V6_GAMEWIDE_ACTION_FEEDBACK_PLAN.md#nachweis-im-regulären-studio)
belegt den Auslöser in zwei Räumen und das normale Aufheben und Laufen.

**Spielabläufe reagieren vor und nach Speichern oder Laden:** Beide
Auslöser stehen unter „Starten“ im spielweiten Hintergrundablauf.
[Station 7 am Desktop, Handy und in unverändertem ScummVM](acceptance/V6_SAVE_LOAD_EVENT_CUE_PLAN.md#nachweis-im-regulären-studio)
belegt den Unterschied zwischen gespeichertem Wert und späterer
Reaktion sowie den unveränderten Zwischenstand beim manuellen Speichern.

**Inventaraktionen starten einen Hintergrundablauf:** Unter „Starten“
eines spielweiten Ablaufs lässt sich auf eine Aufnahme reagieren, auch
wenn sie in einem anderen Raum passiert. [Station 7 am Desktop,
Handy und in unverändertem ScummVM](acceptance/V6_INVENTORY_EVENT_CUE_PLAN.md#nachweis-im-regulären-studio)
belegt zwei Aufnahmen und den unveränderten Zähler bei einem bloßen Raumwechsel.

**Spielfiguren starten mit getrennten Inventaren:** Unter Gegenstände →
Startinventar lässt sich die Figur auswählen. [Desktop, Handy und
unverändertes ScummVM](acceptance/V6_ACTOR_STARTING_INVENTORY_PLAN.md#nachweis-im-regulären-studio)
belegen die Zuteilung, den Figurenwechsel und die bisherigen Referenzenden.
Das Laden des neuen Figurenbesitzes ist noch kein eigener Nachweis.

**Wenn-/Sonst-Zweige können unterschiedlich lange dauern:** Im
gewöhnlichen Interaktionseditor kann ein gewählter Arm warten und
anschließend zur gemeinsamen Aktion zurückkehren. [Station 7](acceptance/V6_TIMED_INTERACTION_BRANCH_PLAN.md#nachweis-im-regulären-studio)
belegt beide Wege und Escape vor, während und nach dem gewählten Arm
im unveränderten ScummVM; das gewählte Ergebnis bleibt verbindlich.

**Spielentscheidungen prüfen den wirklichen Objektzustand und das Inventar:**
Im normalen Editor eine benannte Quelle wählen, statt eine Hilfsvariable
mitzuführen. [Station 7 am Desktop, Handy und in unverändertem ScummVM](acceptance/V6_LIVE_NATIVE_STATE_DECISION_PLAN.md#nachweis-im-regulären-studio)
belegt den Zustandswechsel über Raumgrenzen, Escape und die
Inventarprüfung im unabhängigen Hintergrundablauf.

**Vorhandenes Objektbild als Zeiger verwenden:** Die normale Aktion
wählt das Bild auch aus einem anderen Raum, ohne es in der Szene zu
zeichnen. [Station 7 am Desktop, Handy und in unverändertem ScummVM](acceptance/V6_OBJECT_IMAGE_CURSOR_PLAN.md#nachweis-im-regulären-studio)
belegt den Klickpunkt, die durchsichtige Mitte und die Rückkehr zum
Projektzeiger, auch nachdem der vorherige Ablauf mit Escape übersprungen wurde.

**Aktionsziele bleiben beim Umschalten ausgewählt:** Beschriftung und
verfügbare Ziele werden gemeinsam geladen. Der [reguläre Tonimport in
Station 7](acceptance/RAW_PCM_TO_VOC.md#importierte-töne-im-aktionseditor-zuverlässig-auswählen)
belegt Auswahl und Wiederöffnen, bytegleichen Handy-Export und den hörbaren
Ton im unveränderten ScummVM.

**Ein Objekt in einem anderen Raum direkt schalten:** Die normale
Interaktion wählt das Objekt am Namen und ändert seinen Zustand, ohne
die Spielfigur zu versetzen. [Station 7 am Desktop, Handy und in
unverändertem ScummVM](acceptance/V6_SET_CROSS_ROOM_OBJECT_STATE_PLAN.md#nachweis-im-regulären-studio)
belegt Aus- und Wiedereinblenden sowie Escape vor der laufenden Änderung.

**Raumobjekte je nach Entscheidung ändern:** In der normalen Objektaktion
kann Dann oder Sonst direkt eine Statuslampe setzen. [Station 7 am Desktop,
Handy und in unverändertem ScummVM](acceptance/V6_INTERACTION_BRANCH_OBJECT_STATE_PLAN.md#nachweis-im-regulären-studio)
belegt den sichtbaren Zustand und die gemeinsame Fortsetzung, auch nach Escape.

**Rätselgegenstände nach Namen auswählen:** Im normalen Rätsel-Editor
auswählen, welcher Gegenstand benutzt wird und welche nur mitgeführt
werden. [Desktop, Handy und unverändertes ScummVM](acceptance/V6_STORY_PUZZLE_PICKER_PLAN.md#nachweis-im-regulären-studio)
bestätigen den Wechsel vom Schlüssel zum Siegel und beide Sperrfälle.

**Größere Rätselgeschichten ohne unnötigen Analyseabbruch:** Bei
unabhängigen dauerhaften Fortschritten muss das Studio nicht alle
Reihenfolgen durchspielen. [Rätsel mit 18 Pflichtgegenständen](acceptance/V6_LARGE_STORY_GOAL_PLAN.md#nachweis-im-regulären-studio)
im regulären Editor gespeichert und im unveränderten ScummVM geprüft.
Verbrauchende Rezepte behalten die exakte Prüfung samt Schutzbudget.

**Spielwerte beim Teststart vorbelegen:** Ein separates Testspiel kann
einen vorhandenen Wert vor dem ersten Raum aus einem nativen Startargument
setzen. [Station 7](acceptance/V6_INSPECTION_BOOT_VALUE_PLAN.md#nachweis-im-regulären-studio)
belegt den gewählten Startwert und den Standard beim Start ohne Argument;
normale Projekt- und Spieldaten bleiben unverändert.

**Escape bei größeren Rätselaktionen:** Ausdrücklich gesetzte
Spielwerte verbrauchen keine Plätze für Ausgangswerte. [Station 7](acceptance/V6_RELATIVE_VALUE_SNAPSHOT_BUDGET_PLAN.md#nachweis-im-regulären-studio)
belegt zwölf geänderte Werte und eine einmalige Zählererhöhung im
normalen Ablauf und nach Escape.

**Spielwerte während einer Interaktion neu prüfen:** Die normale
Objektaktion kann nach einer Wartezeit zwischen Dann und Sonst wählen
und danach gemeinsam fortsetzen. [Station 7](acceptance/V6_INTERACTION_LIVE_BRANCH_PLAN.md#nachweis-im-regulären-studio)
belegt auch Escape vor und nach der Entscheidung ohne doppelte Änderung.

**Verbundene Laufbereiche gemeinsam verschieben:** Im visuellen
Raumeditor bleiben gemeinsame Kanten und Routen bei einer Verschiebung
erhalten. Der gesamte Schritt lässt sich rückgängig machen.
[Leuchtturm](acceptance/V6_WALKBOX_GROUP_MOVE_PLAN.md#nachweis-im-regulären-studio)
belegt den verlegten Korridor und den Abschluss mit und ohne Laden.

**Figuren im Hintergrund bewegen:** Im normalen Raumablauf kann eine
Figur loslaufen, auf ihre tatsächliche Ankunft warten oder beim
Abbruch an Ort und Stelle stehen bleiben. [Station 7](acceptance/V6_BACKGROUND_ACTOR_MOVEMENT_PLAN.md#nachweis-im-regulären-studio)
belegt den Stopp ohne Ankunftsmeldung und den erneuten Lauf zum Ziel.

**Paketinstallation ohne Checkout:** Das Studio startet aus dem
installierten Wheel; [Ubuntu-Nachweis](acceptance/CLEAN_WHEEL_START_PLAN.md)
belegt den regulären Station-7-Export an beiden Bildschirmgrößen sowie
beide Enden im unveränderten ScummVM. Distribution und Release bleiben offen.

**Figuren im Testspiel prüfen:** X, Y und laufende Bewegung lassen sich
vor und nach einer Interaktion messen. [Studio und unverändertes ScummVM](acceptance/V6_ACTOR_INSPECTION_PLAN.md)
belegen gleichzeitig die Position der Technikerin und den unveränderten
Roboter; der normale Export enthält keine Messmarken.

**Schattenfarben ohne Datenverlust bearbeiten:** Im normalen
Interaktionseditor lässt sich der betroffene Palettenbereich getrennt von
den Vergleichsfarben einstellen. Er bleibt auch nach dem Ersetzen eines
vorhandenen Schritts erhalten. [Desktop, Handy und unverändertes ScummVM](acceptance/V6_ROOM_SHADOW_SOURCE_EDIT_PLAN.md) belegen den gezielten
Schatten auf einem Palettenplatz und eine unveränderte Kontrollfläche.

**Kostüme weiterbearbeiten:** Unterstützte klassische COST-Ressourcen lassen
sich mit ihrer Palette als neue, bearbeitbare Kopie ins Projekt übernehmen.
[Station 7 im Browser und unveränderten ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48813293535/artifacts/16539825058)
bestätigt die geänderte Ost-Laufanimation, unveränderte West- und Gestenspuren,
beide Enden und den Kontrollspielstand. [Belegter Umfang und offene
Varianten](acceptance/V6_EDITABLE_COSTUME_RECOVERY_PLAN.md).

**Aktuelle Spielfigur als Sprecher:** Der normale Interaktionseditor
speichert „Spielfigur“ auch nach vorheriger Auswahl einer benannten Figur.
[Station 7 im unveränderten ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48817401579/artifacts/16538129740) bestätigt Gedanken vor und
nach dem Figurenwechsel, eine fest zentrierte Zeile und beide Enden.
[Belegter Umfang](acceptance/V6_CURRENT_PLAYER_SPEECH.md).

**Originalnummern bei COST-Kopien:** Die klassischen Animationsgruppen
bleiben beim Übernehmen erhalten. [Station 7 im Browser und unveränderten
ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48829976327/artifacts/16547576169) bestätigt die bearbeitete Laufgruppe 2 und die
Geste in Gruppe 11 ohne Umnummerierung.

**Gemeinsame Textvorgabe:** Meldungen und unvertonte Zeilen nutzen dieselbe
im Ablauf gesetzte Position. Einzelne Meldungen können abweichen.
[Browser und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48845199089/artifacts/16555633575) bestätigen gleichen Export
und beide Station-7-Enden. [Belegter Umfang](acceptance/V6_SHARED_TEXT_LAYOUT.md).

**Texthintergrund einer Spielaktion:** Im normalen Interaktionseditor
kann ein Palettenplatz den bisherigen Textbereich beim Neuzeichnen
färben. [Desktop, Handy und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48857406825/artifacts/16562687026) bestätigen
Textänderung, bestehende Tasten und beide Station-7-Enden.

**Eigene Textaktion ausrichten:** Linke Kante oder Mitte im normalen Editor.
[Desktop, Handy und unverändertes ScummVM](acceptance/V6_CUSTOM_ACTION_ALIGNMENT.md)
belegen zentrierten Text, korrekte Klickfläche beim Bildwechsel und erhaltenes
Tastenkürzel.

**Transparente Spielgrafiken weiterverwenden:** Der Spielpaket-Inspektor
trennt Raumgrafik und transparente Einblendung desselben Objektzustands.
[Leuchtturm am Desktop und Handy](acceptance/V6_TEMPORARY_IMAGE_OVERLAY_PLAN.md#transparente-grafik-aus-einem-spielpaket-wiederverwenden)
belegt den PNG-Download und Wiederimport mit unveränderten Spieldateien.

**Kostümgeometrie weiterverwenden:** Beim Übernehmen klassischer Kostüme
bleiben West-Spiegelung und Versatz folgender Ebenen erhalten. Ein Bildanker
lässt sich im normalen Kostümeditor ändern. [Desktop, Handy und unverändertes
ScummVM](acceptance/V6_EDITABLE_COSTUME_RECOVERY_PLAN.md#west-spiegelung-und-versatz-zwischen-ebenen-erhalten)
belegen die gestapelte Pose und beide Station-7-Enden.

**Startanimation pro Figur:** Im Figurenwerkzeug bleiben Auswahl und
Startanimation beim Speichern zusammen. [Desktop und 430 px](https://github.com/nauen/adventure_studio/actions/runs/48879072423/artifacts/16570549542)
belegen die geänderte Startanimation des Technikers und die unveränderte
Animation der anderen gewählten Figur.

**Palettenplätze mehrerer Grafiken gleichzeitig tauschen:** Der normale
Raumeditor liefert bei mehreren Dateien ein ZIP mit getrennten Bildern.
[Desktop und Handy](acceptance/V6_INDEXED_PALETTE_AUTHORING.md#den-gleichen-tausch-auf-mehrere-grafiken-anwenden)
erzeugen gleiche Bilder wie der gepinnte imgremap. Originale und Projekt
bleiben unverändert.

**Raumobjekt beim Verlassen ändern:** Im normalen Raumablauf kann
ein Objekt sofort umgestellt werden, unabhängig von der benutzten Tür.
[Station 7 am Desktop, Handy und in ScummVM](acceptance/V6_ROOM_EXIT_EVENT_PLAN.md#ein-objekt-im-quellraum-beim-verlassen-ändern)
belegt den neuen Zustand bei der Rückkehr und beide Enden.

**GIF als Quelle für den Palettentausch:** Das erste deckende Bild
bleibt indiziert und farbtreu. [Desktop und Handy](acceptance/V6_INDEXED_PALETTE_AUTHORING.md#ein-gif-als-quelle-für-den-palettentausch-wählen)
erzeugen ein bytegleiches BMP; Spiel und Quelldatei bleiben unverändert.

**Startinventar:** Vor einem neuen Spiel Gegenstände aus mehreren Räumen
für die Spielfigur wählen. [Station 7 am Desktop, Handy und in ScummVM](acceptance/V6_STARTING_INVENTORY.md)
zeigt beide Gegenstände im Inventar statt in ihren Herkunftsräumen.
Ohne Auswahl bleibt der Export bytegleich.

**Eine gemeinsame Reaktion pro Objekt:** Im Interaktionseditor beantwortet
„Andere Objektaktionen“ mehrere nicht einzeln belegte Verben. Eigene
Aktionen haben Vorrang. [Desktop, Handy und unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/48908313314/artifacts/16588736469)
bestätigen die Reaktionen sowie beide Station-7-Enden.

**Laufbereiche aus Spielpaketen übernehmen:** Der Export-Inspektor lädt die
Laufbereiche eines Raums zusammen mit Routen und Perspektive als Boxdatei
herunter. [Desktop, Handy und unverändertes ScummVM](acceptance/V6_LINKED_WALKBOX_REUSE.md)
belegen Wiederimport, bytegleiche Spieldateien und beide Station-7-Enden.

**Einmalige Begrüßung beim Betreten:** Ein normaler Raumablauf mit
Spielwert-Bedingung zeigt die Meldung erst beim ersten Besuch.
[Desktop, Handy und unverändertes ScummVM](acceptance/V6_STATION_ROOM_CUE.md#eine-meldung-nur-beim-ersten-betreten-zeigen)
belegen Wiederbetreten, Spielstände davor und danach sowie beide Enden.

**Mehrsprachige eigene Spielaktionen:** In der normalen Projektübersicht
die Beschriftung je Spielsprache speichern. [Desktop, Handy und unverändertes
ScummVM](acceptance/V6_LOCALIZED_ACTION_LABELS.md) bestätigen denselben Export,
Sprachwechsel, Klick, Tastenkürzel und beide Station-7-Enden.

## Produktphasen – Abnahmestand

Kanonischer Phasenstatus für die Roadmap; konkrete Teilpakete und Nachweise
unten. Nur nach tatsächlich belegter Phasenabnahme auf `abgenommen` setzen.

| Phase | Status | Nachweis bzw. offenes Ziel |
| --- | --- | --- |
| 1 | abgenommen | [LH/PF/Vollregression](https://github.com/nauen/adventure_studio/actions/runs/46968475873), [ST/Core-Recheck](https://github.com/nauen/adventure_studio/actions/runs/46970766153), [Integration](https://github.com/nauen/adventure_studio/commit/7b1f448769056c8244dafe96bb0d2371fc12ddf5). |
| 2 | abgenommen | Grundfunktionen gemäß [ScummC-Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md); Referenzspiele: [Professor](https://github.com/nauen/adventure_studio/actions/runs/50186212960/job/154771493502), [Station 7](https://github.com/nauen/adventure_studio/actions/runs/50191110161/job/154788392039), [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/50192637967/job/154793631599). |
| 3 | abgenommen | [Station-7-Timeline im regulären Studio und in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/50191114197/job/154788406340); [Exporte und Laufzeitbelege](https://github.com/nauen/adventure_studio/actions/runs/50191114197/artifacts/17180372401). |
| 4 | abgenommen | [KI-Vorschlag im normalen Studio prüfen, gezielt übernehmen und spielen](https://github.com/nauen/adventure_studio/actions/runs/50201621815/job/154824130181); [Browser-ZIP und Stock-ScummVM-Belege](https://github.com/nauen/adventure_studio/actions/runs/50201621815/artifacts/17184396580). |
| 5 | abgenommen | [Qualifiziertes Wheel](https://github.com/nauen/adventure_studio/actions/runs/50203049169/artifacts/17185268659); [reproduzierbarer Export und Station 7](https://github.com/nauen/adventure_studio/actions/runs/50206794888/job/154841146195), [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/50205706197/job/154837573591), [Professor](https://github.com/nauen/adventure_studio/actions/runs/50205706266/job/154837573015), [Kompatibilität und Release-Gates](https://github.com/nauen/adventure_studio/actions/runs/50210620865/job/154853924835). |

**5 von 5 Produktphasen und 13 von 13 Pflichtabnahmen abgeschlossen.**
Für die detaillierte Zählung gilt die [Liste der Pflichtabnahmen](PRODUCT_ACCEPTANCE.md).
`python .github/scripts/check_completion.py --progress` zählt die abgenommenen
Abläufe je Phase. Beide Zählungen sind keine Schätzung des verbleibenden Aufwands
oder der Kalenderzeit bis zur Fertigstellung.

Der [ScummC-Abgleich](scumm-v6-reference/SCUMMC_ABGLEICH.md) trennt implementierte und getestete Grundfunktionen von Varianten und Zielgrenzen. Technische Einträge und PRs sind kein Maß für die Produktfertigstellung.

## Jetzt – Gestaltete Referenzadventures

Die historischen CI-Abnahmen und früheren Downloads bleiben technische bzw.
gestalterische Zwischenstände. Die drei aktuellen Originalkapitel sind im
[Download-Index](../README.md) bzw.
den jeweiligen Kapitel-READMEs verlinkt; vollständig spielbar bedeutet
nicht automatisch künstlerische Gesamtqualität oder ungeführten Ersttest.

**Paket LH-KAPITEL, fünfte Fassung.** Auftakt und Schluss verbinden
Mara und Fenna mit der Rettung. Fenna hält Tobias’ Nachricht fest und
reicht Mara den Schlüssel sichtbar. Nach dem eigenen Lichtsignal folgt
ihre Reaktion am selben Kai ohne zusätzlichen Klick zum Beenden.
Die vier Räume, die native Brandung, Bremse, Linse, Signalblende und
fehlertolerante Signalfolge aus der vierten Fassung bleiben erhalten.

[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/50534441337/artifacts/17328357894) · [Szenenbilder und Bewegungsbelege](https://github.com/nauen/adventure_studio/actions/runs/50534441337/artifacts/17328657736).
[Nachweis](https://github.com/nauen/adventure_studio/actions/runs/50534441337/job/155928023634): regulärer Studio-Roundtrip und bytegleiche Exporte,
danach am selben ZIP Zettel, Schlüsselübergabe und Fennas Reaktion nach
der vollständig gespielten Rettung in unverändertem ScummVM beobachtet.

**Leuchtturm nach Spieltest.** Der Farbzyklus bewegt vorhandene gemalte
Schaumkanten. Dialogantworten stehen in einer direkt anklickbaren Textliste
mit Umbruch; die Auswahl lässt Mara stehen. Die Musik setzt nach dem
Clipende fort. Fenna und Mara sind deutsch und synthetisch vertont.
[Spiel und Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/50818222144/artifacts/17445007327) · [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/50818222144/artifacts/17445751258) ·
[Regulärer Studio-Roundtrip und ScummVM-Spieltest](https://github.com/nauen/adventure_studio/actions/runs/50818222144/job/156833670908).

**Textkorrekturen nach erneutem Spieltest.** Story-Texte, Untertitel
und zusätzliche Rückmeldungen nutzen einen festen Bereich im sichtbaren
Bild. Der lange Fährenzettel, Aufheben und ein unpassendes Werkzeug
wurden im gespielten Export geprüft.
[Spiel und Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/50831786757/artifacts/17452031772) · [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/50831786757/artifacts/17450649973) ·
[Regulärer Studio-Roundtrip und ScummVM-Spieltest](https://github.com/nauen/adventure_studio/actions/runs/50831786757/job/156880599547).

### Autorenabnahme am realen Leuchtturm (Nutzerpräzisierung 22.12.2026)

Die Abnahme ist nicht nur ein exportierbares oder editierbares Referenzprojekt.
Die regulären Studio-Werkzeuge sollen sämtliche bisher per Hand/Skript erledigten
Gestaltungsschritte mindestens gleichwertig und mit weniger Aufwand anbieten.
Die vier Räume, eigenen Figuren, Rätsel, Rettung, Animationen, Musik und Stimmen
der Textkorrekturfassung bilden dafür den bestehenden Qualitätsstand. Die
bisherige 13/13 technische Abnahme und Grundfunktionsbelege bleiben gültig;
sie belegen nicht den komfortablen Autorenworkflow dieser Fassung.
Die Skripte und vorhandenen Assets sind Referenz bzw. Eingaben,
nicht erforderliche Schritte eines normalen Autorenprojekts.

| Autorenaufgabe | Bisherige Leuchtturm-Erstellung | Vorhandene Studio-Werkzeuge | Offener Normalweg / Abnahme |
| --- | --- | --- | --- |
| Geschichte, Räume, Gegenstände und Rätsel | Story-JSON, Referenzbuilder, Bedingungen/Sequenzen per API | Neue Projektanlage, Story-Editor, geprüfte KI-Story-Operationen, Rätsel-, Raum- und Interaktionseditor | **Unabhängige Projektanlage praktisch abgenommen:** ohne Vorlagendatei neue Story erzeugt; eigener Prolog mit Originalmedien und Rätsel im Studio aufgebaut und nativ gespielt.  **Zusammenhängende Rätselkette praktisch abgenommen:** Zutaten und vorbereitetes Ergebnisobjekt mit Zielrätsel gemeinsam verknüpft; native Inventarübergabe und gesamte Rettung belegt. **Neue Szene praktisch abgenommen:** Hafenboot mit Hin- und Rückweg, Laufbereich und Fernrohr regulär angelegt und gespielt. |
| Originalgrafik und Objektzustände | Extern gezeichnete/generierte Bilder; gemeinsames Atlas-Quantisieren, Zuschnitt und Zustandsbilder per Python | RGB-/Index-Import, visueller Raum-/Objekteditor, Bildzustände, Masken, gemeinsame Farbaufbereitung | **Gemeinsame Aufbereitung praktisch abgenommen:** vier Originalbilder zugeordnet, geprüft und übernommen. **Neue Raumkulisse praktisch abgenommen:** frei dimensioniertes Originalgemälde passend zum Spielbereich aufbereitet, Klickobjekte pixelgenau ausgeschnitten; verlustfreier Export ohne künstliche Bildkörnung. |
| Figuren und Animation | Eigene Frame-Erzeugung, Ausrichtung, Bewegungs- und Sprechfolgen, Rotor und Optik per Skript | PNG-/Sprite-Sheet-Stapel, Costume- und Timeline-Editor, Palettezyklen | **Praktisch abgenommen:** gemalte Farbzyklen, benannte Figurengesten, zusammenhängende Regieblöcke mit Ton, Gesten und Pausen, sowie Originalbildbögen für die komplette Spielfigur mit nativer Lauf- und Sprechfolge und Neubebilderung vorhandener NPC-Gesten ohne Neuinszenierung. |
| Dialoge und Rückmeldungen | Antwortbilder für klickbare Liste gerendert; Textplatzierung und Aufheben-/Fehlversuchstexte direkt im Modell | Dialogeditor, automatische Antwortliste mit Umbruch, gemeinsame Story-Textlage und Objektreaktionen | **Praktisch abgenommen:** Antworttext, feste Untertitel und Objektreaktionen im regulären Studio geändert; klassische Startbeschriftungen gemeinsam gesetzt; direkt gewählte Antwort ohne interne Objektbezeichnung in der Aktionszeile; Hinweisdialog kehrt zur Frage zurück, Schlüssel wird erst nach gezielter Antwort vergeben; bytegleicher Desktop-/Handy-Export und vollständiger Rettungsablauf in ScummVM. |
| Ton, Musik, Stimmen | Musik/Effekte algorithmisch erzeugt, Sprachclips mit Piper erstellt und auf Dialoge/Sequenzen verteilt | MIDI/VOC/PCM-Import und Vorschau, native Sound-Cues, ganze Rollen lokal vertonen und zuordnen | **Rollenvertonung praktisch abgenommen:** 15 Fenna-Zeilen vorbereitet, Aussprache für die aktuelle Aufnahme korrigiert, übernommen und wieder geöffnet; repräsentative Sprachzeilen nativ gehört. **Raumkulisse praktisch abgenommen:** vorhandenen Originalton anhören und auf neue Szene mit kontinuierlicher Wiederholung und Raumwechsel übertragen, ohne Skripte oder veränderte Tondateien. |
| Inszenierung und Gesamtexport | Bedingungen, Kameras, Overlays, Lichtsignale/Ende über Studio-API; regulärer Studio-Export | Interaktions-/Timeline-, Kameras-, Cue- und Exporteditor | **Praktisch abgenommen:** Fennas Schlussreaktion als Regieblock im regulären Studio rekonstruiert, vollständigen Ablauf geprüft, gespeichert und nativ gespielt. Rettungseinstellung aus Original-PNG im regulären Editor erneut übernommen; Vollbild-Finale ohne Aktionszeile. |

**Autorenpaket Dialoge, Rückmeldungen, Stimmen (PR #1052).** Der
[Nachweis am Commit 298e1f0](https://github.com/nauen/adventure_studio/actions/runs/51843646806/job/160279984170)
verwendet die ausgelieferte Projektdatei, nicht den Python-Builder. Im
regulären Browser-Editor Antworttext mit automatischem Umbruch aktualisiert,
feste Untertitel und Rückmeldungen für die Werkstatt bearbeitet, Fennas
gesamte Rolle mit 15 Zeilen lokal vorbereitet, Audio dekodiert und geprüft,
zugeordnet und gespeichert. Aussprachekorrekturen gelten für den aktuellen
Aufnahmeplan; die zugeordneten Aufnahmen und Bindungen überstehen
das Wiederöffnen. Mara, andere Räume, Grafik, Animationen und Musik
bleiben erhalten. Desktop und Handy erzeugen bytegleiche Exporte; das
identische ZIP wurde bis zur Rettung im unveränderten ScummVM gespielt
(einschließlich direkter Antwortauswahl, hörbarer deutscher Stimmen, Musik
nach Wartezeit, falschem Werkzeug und falschem Signal).
[Spiel und Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/51843646806/artifacts/17870558815)
· [Editor- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/51843646806/artifacts/17871481284).
Die gezielte Abnahme ist für den belegten Autorenweg bestanden; die
gestalterische Gesamtabnahme bleibt offen. Beim Abschlussreview wurde
außerdem ein konkreter Fehler entdeckt: Gespeicherte Rückmeldungen für
unpassende Werkzeuge wurden auf Objekten ohne positive Use-Regel nicht
ausgegeben. Der korrigierte Export ergänzt genau dort den ausdrücklich
konfigurierten Rückmeldungspfad; unveränderte Räume und vorhandene
Kombinationen bleiben erhalten. Die lokale RED/GREEN-Probe, Browser-Bearbeitung
und unabhängiges Wiederöffnen sowie der native Spieltest dieser Ergänzung
sind bestanden. Die eigens eingegebene Rückmeldung „Damit kann ich die
Dienstkarte nicht lesen.“ ist vollständig im ScummVM-Bildbeleg
`scummvm-03-dienstkarte-falsches-werkzeug.png` sichtbar; der Schlüssel bleibt
im Inventar und der anschließende Rettungsablauf ist unverändert erfolgreich.

**Autorenpaket gemalte Bildbereiche als native Farbzyklen (PR #1053).**
[Nachweis am Commit 5d9ad11](https://github.com/nauen/adventure_studio/actions/runs/51965390515/job/160667851689):
In der regulären Oberfläche den Umriss und Farbton des vorhandenen
Hafengemäldes gewählt, 750 tatsächliche Bildpixel (Palettenplätze 245–252)
geprüft und den Farbzyklus übernommen. Im gespeicherten Projekt sind
nur die ausgewählten Pixel neu indiziert; andere Räume, Cutaways,
Figuren, Rätsel und Stimmen sind erhalten. Desktop speichert, Handy
öffnet erneut und exportiert das bytegleiche ZIP. Im unveränderten
ScummVM schimmern die gemalten Schaumkanten ohne rechteckige Effekte;
der vollständige Rettungsablauf, die individuelle Dienstkarten-Reaktion
und hörbare Musik/Stimmen bleiben erhalten.
[Damals abgenommenes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/51965390515/artifacts/17919460134)
· [Studio-Markierung, animierte Brandung und statisches Ausgangsprojekt zum Üben](https://github.com/nauen/adventure_studio/actions/runs/51965390515/artifacts/17917919791).
Das Ausgangsprojekt ist das bestehende Kapitel mit statischer Brandung,
keine Behauptung einer vollständigen Neuerstellung.

**Autorenpaket gemeinsame Farbaufbereitung (PR #1054).**
[Nachweis am Commit 789701b](https://github.com/nauen/adventure_studio/actions/runs/52281953949/job/161684154897):
Ausgehend vom abgenommenen Projekt #1053 wurden vier deckende Original-PNGs
(Hafen, Werkstatt, Schlüssel und Sicherung) im regulären Studio zugeordnet,
mit 199 nutzbaren gemeinsamen Kunstfarbplätzen geprüft, übernommen und
gespeichert. Handy-Wiederöffnung und bytegleicher Export bestanden.
Die 750 gemalten Brandungspixel behalten ihre Position und ihren Index;
der vollständige Rettungsablauf in unverändertem ScummVM einschließlich
Schlüssel, Sicherung, Dialogen, Stimmen und Musik ist bestanden und die
Gegenstandsbilder wurden im Spielbild geprüft.
[Damals abgenommenes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/52281953949/artifacts/18044447337)
· [Editor- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/52281953949/artifacts/18044736897).
SHA256 der gespeicherten Studio-Projektdatei:
`8d16241bc6d09728fc7c76c24571f7373a7076ccd968a4822ae6d6a7e8f063f9`.

**Autorenpaket zusammenhängende Figurengesten (PR #1055).**
[Nachweis am Commit 9c1b63c](https://github.com/nauen/adventure_studio/actions/runs/52284549043/job/161692698186):
Im regulären Figureneditor sechs Originalposen von Fenna gemeinsam
geladen, die benannte Geste KeyTalk in Blickrichtung Ost mit zehn
Schritten geprüft und den drei unterscheidbar beschrifteten Dialogzeilen
zugeordnet. Die gespeicherten Posen, Anker, Bewegungsfolge und
Dialogbindungen stimmen mit dem abgenommenen Ausgangsprojekt überein;
andere Spieldaten sind erhalten. Handy-Wiederöffnung, bytegleicher Export
und vollständiger Rettungsablauf in unverändertem ScummVM einschließlich
sichtbarer Schlüsselübergabe und Schlussreaktion bestanden.
[Damals abgenommenes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/52284549043/artifacts/18044518904)
· [Editor- und Spielbelege mit Übungsprojekt](https://github.com/nauen/adventure_studio/actions/runs/52284549043/artifacts/18046286931).
SHA256 der gespeicherten Studio-Projektdatei:
`6c9dcb8f9b8d610952f6792d22e331e3f8f8682021f3d244e1141aad52120df9`.

**Autorenpaket zusammenhängende Szeneninszenierung (PR #1056).**
[Nachweis am Commit 85042fe](https://github.com/nauen/adventure_studio/actions/runs/52290117649/job/161711345581):
In der regulären Interaktionsoberfläche den vorhandenen guarded Ablauf
geladen, sieben Regieschritte (Tonwechsel, Blickrichtung, zwei Gesten
und zwei Pausen) als Entwurf aufgebaut, die gesamte Vorschau einschließlich
Spielzustand und vorhandener Sprechzeilen geprüft und den Block gemeinsam
eingefügt. Die gespeicherten Story- und nativen Daten stimmen mit dem
abgenommenen Ausgangsprojekt vollständig überein; insbesondere bleiben
Raumtrigger, Bedingungen und Sprachbindungen unverändert. Desktop-
Speicherung, Handy-Wiederöffnung und bytegleiche Exporte bestanden.
Im unveränderten ScummVM ist der gesamte Rettungsablauf einschließlich
Fennas Schlussreaktion ohne zusätzlichen Auslöseklick erfolgreich.
[Damals abgenommenes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/52290117649/artifacts/18047189920)
· [Regievorschau und Spielbelege mit Übungsprojekt](https://github.com/nauen/adventure_studio/actions/runs/52290117649/artifacts/18047239884).
SHA256 der gespeicherten Studio-Projektdatei:
`6c9dcb8f9b8d610952f6792d22e331e3f8f8682021f3d244e1141aad52120df9`.

**Autorenpaket zusammenhängende Werkstatt-Rätselkette (PR #1057).**
[Nachweis am Commit 3f7344f](https://github.com/nauen/adventure_studio/actions/runs/52294481348/job/161725826187):
Im regulären Story-Editor zwei Originalgegenstände (Kupferspule und alte
Sicherung) mit der vorbereiteten neuen Sicherung und dem Zielrätsel
Sicherungskasten in einer Vorschau verbunden und übernommen. Das
bebilderte Ergebnisobjekt wird bei gleicher ID, Beschreibung und Grafik
zum herstellbaren Gegenstand. Andere Anforderungen bleiben erhalten.
Im nativen Editor die Inventarübergabe auf Verbrauch gestellt; Story
gespeichert, mobil geöffnet und bytegleich exportiert. Das native Modell
entspricht vollständig der akzeptierten Ausgangsfassung. In unverändertem
ScummVM wurden die Gegenstände kombiniert, die neue Sicherung im
Inventar sichtbar, eingesetzt und verbraucht; die gesamte Rettung
einschließlich Dialogen, Stimmen und Inszenierung bestanden.
[Damals abgenommenes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/52294481348/artifacts/18048269370)
· [Editor- und Spielbelege mit Übungsprojekt](https://github.com/nauen/adventure_studio/actions/runs/52294481348/artifacts/18048983342).
SHA256 der gespeicherten Studio-Projektdatei:
`89a621c835515306d54713213c90ffb62482fa2ea0c582bd6f590037e8b803f0`.

**Autorenpaket neuer erreichbarer Raum mit Originalgrafik (PR #1058).**
[Nachweis am Commit debad8e](https://github.com/nauen/adventure_studio/actions/runs/52303154340/job/161754774305):
Im regulären Story-Editor Fennas Hafenboot als fünften Raum mit Hin-
und Rückweg, Laufbereich und beobachtbarem Fernrohr eingerichtet.
Das neue Originalgemälde wurde passend zum Spielbereich zugeschnitten,
mit kompatibler Palette vorbereitet und Klickbilder exakt aus der
Kulisse übernommen. Die Ankunft bleibt am gesetzten Punkt; die
Bedienleistenfarben entsprechen der bestehenden Gestaltung. Der Export
kodiert von ScummC vertikal gewählte Hintergrundstreifen verlustfrei
horizontal, ohne das Autorenbild oder andere Ressourcen zu ändern.
Die korrigierte Kulisse wurde im nativen Spielbild visuell geprüft.
Reguläre Speicherung, Handy-Wiederöffnung und bytegleicher Export
bestanden; in unverändertem ScummVM wurde das Hafenboot betreten,
das Fernrohr betrachtet, der Hafen wieder erreicht und die gesamte
Rettung weiterhin erfolgreich gespielt.
[Damals abgenommenes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/52303154340/artifacts/18054870245)
· [Editor- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/52303154340/artifacts/18052314258).
SHA256 der gespeicherten Studio-Projektdatei:
`48ffde5fdd86d4dc5d26b0dd3937fb25548a050ad89f4ba496d0ec33fee6dd37`.
SHA256 des Spiel-ZIPs:
`24161bb9a61ea559a98c0888e6a0ebcf0e58c4811526708738f1d69822fe31f8`.

**Autorenpaket dauerhafte Raum-Audiokulisse (PR #1059).**
[Nachweis am Commit 3696f13](https://github.com/nauen/adventure_studio/actions/runs/52306129234/job/161764815544):
Vorhandenen Originalton im regulären Studio ausgewählt und angehört,
die neue Hafenboot-Szene als Ziel gewählt, Wiederholung und Stopp
beim Verlassen als vollständigen Ablauf geprüft und übernommen.
Die ursprüngliche 11,9-Sekunden-VOC-Datei bleibt bytegenau erhalten.
Nur neuer Raumton und zwei zugehörige Raumabläufe kommen hinzu;
alle bisherigen Räume, Medien und Interaktionen bleiben unverändert.
Handy-Wiederöffnung und bytegleicher Export bestanden. Unverändertes
ScummVM belegt durchgehenden Ton über die Clipdauer hinaus, die passende
Lautstärke des Hafenboots und die Rückkehr zur Hafenmusik ohne Überlagerung.
Die gesamte Rettung mit Stimmen, Dialogen und Animationen ist bestanden.
[Damals abgenommenes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/52306129234/artifacts/18055940250)
· [Editor- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/52306129234/artifacts/18053538830).
SHA256 der gespeicherten Studio-Projektdatei:
`a54e95074d4ded2f78cee584b42ed9945c1534d984f3c04dfd1fee27b72ccf32`.
SHA256 des Spiel-ZIPs:
`4054933babb8844c4ed7784fb4219e7fa2a5d5c27c68a5e22a25165e412418a1`.

**Autorenpaket unabhängige Projektanlage (PR #1060).**
[Nachweis am Commit e4c87c6](https://github.com/nauen/adventure_studio/actions/runs/52312115497/job/161785044816):
Im regulären Studio ohne hochgeladene Vorlagendatei ein neues Kapitel
mit Ausgangsszene, Zielszene, Gegenstand und erstem Rätsel erstellt.
Eine separate Fassung übernahm ausschließlich die eigene Hauptfigur
und die reine Bedienleisten-Farbgestaltung aus der akzeptierten
Leuchtturm-Medienvorlage. Die vorherige Story und das Bildmaterial
wurden nicht als Zielprojekt kopiert. In diesem unabhängigen Entwurf
wurden Gegenstandsposition, verschlossener Bootszugang, Ankunft,
Kamerastart, Laufbereiche, zwei Originalkulissen, Objektbilder und
durchgehender Originalton mit regulären Studio-Werkzeugen authoriert.
Das aktuelle projekteigene Kameraformular lässt sich ausdrücklich
neu laden, bevor der Raumstart übernommen wird. Gespeichert,
mobil geöffnet und bytegleich exportiert. In unverändertem ScummVM
sperrt der Zugang vor dem Schlüssel, der Schlüssel wird aufgenommen,
das Boot erreicht, der Erfolgstext erscheint und die Tonkulisse läuft.
[Nachtwache – separater spielbarer Prolog mit Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/52312115497/artifacts/18058670013)
· [Editor- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/52312115497/artifacts/18056413210).
SHA256 Studio-Projekt:
`e946d5b1fd23bdcd8738f25337ccd056c0c4761d797f9edc6ce78263d805d4ba`;
Spiel-ZIP:
`3b984f982fbcec2efbd30e51a576060efa1db879a09072839c59749eb025a997`.
Dieser kurze Prolog ist ein zusammenhängender Autorenbeleg, kein
vollständiges neues Adventure und kein Ersatz für das Leuchtturm-Kapitel.

**Autorenpaket vollständige Originalspielfigur (PR #1061).**
[Nachweis am Commit b65ea53](https://github.com/nauen/adventure_studio/actions/runs/52316137664/job/161798762794):
Ausgehend vom akzeptierten Leuchtturm wurde Mara aus zwei neuen
Originalbildbögen im normalen Figureneditor vorbereitet. Das Studio
richtet die 24 Posen aus, erstellt eine gemeinsame COST-Palette und
zeigt die nativen Lauf- und Sprechfolgen für vier Blickrichtungen.
Der bisherige globale Exporter-Farbengpass wurde durch die native
COST-Palettenliste mit individuellen gültigen Raumfarben geschlossen;
Raumgrafik, animierte Farben, Inventar und verwendete Bildüberlagerungsfarben
bleiben erhalten. Die geprüfte Figur verwendet 21 deckende Farben im
vorhandenen Raumfarbbudget, nicht eine künstlich auf alle Figuren
gemeinsam begrenzte Palette. Andere Kostüme, Räume, Abläufe und Medien
sind unverändert. Normale Speicherung, mobile Wiederöffnung und
bytegleicher Export bestanden. Unverändertes ScummVM zeigt Mara mit
sichtbarer neuer Laufanimation; die vollständige Rettung mit Stimmen,
Musik, Brandung und Fennas Gesten ist weiterhin bestanden.
[Damals abgenommenes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/52316137664/artifacts/18057833654)
· [Editor- und Spielbelege inklusive Lauf-GIF](https://github.com/nauen/adventure_studio/actions/runs/52316137664/artifacts/18057494117).
SHA256 Studio-Projekt:
`02104d592c006b2b09e1822abfd6bff0bcc716373a46443627609a6f4eefe9f4`;
Spiel-ZIP:
`a6dfc1400d42c4b697bc902066f47bedaa1b81196c12ef1b4e4d8a79e1e80243`.

**Autorenpaket vorhandene NPC-Regie mit neuer Originalgrafik (PR #1062).**
[Nachweis am Commit cdd0dc0](https://github.com/nauen/adventure_studio/actions/runs/52319366848/job/161809839636):
Im normalen Figureneditor Fennas 34 bestehende native Bild-IDs aus
zwei neuen Originalbildbögen (24 gezeichnete Zellen, Wiederverwendung
und Spiegelung) gemeinsam zugeordnet. Die nummerierte Vorschau trennt
Posen anhand der transparenten Zwischenräume; 25 deckende Farben,
davon 11 bereits vorhanden, werden exportierbar gemeinsam genutzt.
Alle Bildanker, Animationstracks, Dialogbindungen, Räume und übrigen
Spieldaten bleiben erhalten. Browser-Speichern, mobile Wiederöffnung
und bytegleicher Export bestanden. Stock ScummVM zeigt Fenna und Mara
im gleichen Stil, Notiz, Schlüsselübergabe und Schlussreaktion;
die gesamte Rettung mit Stimmen, Musik und Brandung ist bestanden.
[Damals abgenommenes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/52319366848/artifacts/18060412012)
· [Editor- und native Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/52319366848/artifacts/18060003467).
SHA256 Studio-Projekt:
`53fcbe0d0a592d29afcc5e06258e5aad030d7caf66b97a41723e3efcf0ea18d6`;
Spiel-ZIP:
`7a02baa3998f092ce81d37e802d76cc40a2a8d5d4ec8f777c808d073a95e107f`.

**Autorenpaket Spielpräsentation und Verständlichkeit (PR #1063).**
[Nachweis am Commit 6f8e9cc](https://github.com/nauen/adventure_studio/actions/runs/53066748230/job/164324497194):
In der normalen Projektübersicht die klassischen Startbeschriftungen
gemeinsam laden, deutsche Kurztexte vorschlagen, prüfen und übernehmen.
Die Beschriftungen sind editierbar, getrennt von der Sprachvertonung;
Tastenkürzel, Symbolbindungen und spätere Spielverbänderungen bleiben
erhalten. Die vorhandene klassische Menüschrift verwendet ASCII-Kurztexte.
Im Interaktionseditor die echte Rettungseinstellung aus
`rote-rinne.png` im richtigen Guard des Signalhebels erneut übernommen.
Alle bisherigen Projektinhalte außer den Startbeschriftungen sind identisch.
Desktop-/Handy-Wiederöffnung und bytegleicher Export bestanden.
Unverändertes ScummVM zeigt die deutsche Aktionsleiste, die
Schlüsselgeste ohne interne Antwortnummer sowie die Schlussreaktion
ohne Aktionszeile mitten im Vollbild. Die Rettung einschließlich
falschem Signal, blockierter Bremse, Brandung, sichtbaren Figurenaktionen
und durchgehendem Ton ist bestanden.
[Damals abgenommenes Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53066748230/artifacts/18372033283)
· [Editor- und native Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53066748230/artifacts/18372795669).
SHA256 Studio-Projekt:
`c62b536c342f22f093dbcc9103b25eb2fe3230a479c8c70de57c9f3c7c45ea6a`;
Spiel-ZIP:
`5a009e2e7086d7c34e2df38a6d54231b3848358647df440c6676ca10ae3b81b8`.

**Autorenpaket Spielerentscheidung und sichtbare Belohnung (PR #1064).**
[Nachweis am Commit 10261e0](https://github.com/nauen/adventure_studio/actions/runs/53069042848/job/164331961714):
Im normalen Story-Dialogeditor den Folgeknoten von Fennas Hinweis
zurück zur Frage setzen; die ausdrücklich gewählte Schlüsselantwort
als Inventarquelle des Schlüssels festlegen. Vor der Änderung nur die
zwei nicht mehr gesprochenen Schlüssel-Audio- und Gestenbindungen im
nativen Editor entfernt, Originalmedien und die echte Schlüsselgeste
erhalten. Story-Solver berücksichtigt Inventarbedingungen auf dem
Weg zur Antwort. Bisherige Gespräche ohne konkrete Antwortbindung
bleiben kompatibel. Desktop-/Handy-Speichern und bytegleicher Export
bestanden. Das native Spiel zeigt vor der Entscheidung leeres Inventar,
den Nebelhorn-Hinweis und die Rückkehr zur Frage ohne Belohnung,
dann die animierte Übergabe und den Schlüssel im Inventar. Die gesamte
Rettung in unverändertem ScummVM bleibt spielbar; ursprüngliche Musik,
Brandung, Kostüme, Stimmen und Schlussreaktion sind erhalten.
[Spielstand dieses Autorenpakets](https://github.com/nauen/adventure_studio/actions/runs/53069042848/artifacts/18374000394)
· [Editor- und native Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53069042848/artifacts/18373117291).
SHA256 Studio-Projekt:
`fb49c789fba08e77adbd7c42a78d4629ad56bd907d887f0375ee689a437ab6e1`;
Spiel-ZIP:
`a59e5e8e0cc905a692db8e03d22530e9aea3ccb552d097c9c351182670b6574c`.

**Autorenpaket begehbare Spielwelt und tragbarer Hinweis (PR #1065).**
[Nachweis am Commit 0f18d5d](https://github.com/nauen/adventure_studio/actions/runs/53075552768/job/164352961500):
Im Story-Editor Schublade und aufnehmbaren Signalzettel angelegt, im
regulären Raumeditor die vollständige Bildfläche und alle Zustände aus
der tatsächlichen Kulisse und eigenen PNGs gemeinsam geprüft und
übernommen. Die native Werkstatttür zeigt eine gemalte 56 × 64 große
Öffnung statt eines rechteckigen Diagnosemarkers. Die 48 × 40 große
Schublade öffnet sich sichtbar und legt Vaters Signalzettel auf dem
Tisch frei; der Spieler kann ihn aufnehmen und im Laternenraum erneut
lesen (Rot: lang, kurz; Weiß: kurz, lang). Der Hinweis ist optional,
der bisherige Weg über die Hafenkarte bleibt erhalten. Der Story-Sync
bewahrt die eigene Bildfläche und die volle bereits authorierte
Raumpalette; neue Platzhalter verwenden vorhandene gemeinsame statische
Farben, sofern kein zusätzlicher Platz verfügbar ist. Desktop und
430-px-Wiederöffnung exportieren bytegleich. Die vollständige Rettung
einschließlich falschem Werkzeug, Reparatur, falschem Signal, Animation,
Stimmen und Musik ist in unverändertem ScummVM bestanden.
[Aktuelles Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53075552768/artifacts/18375667533)
· [Editor- und native Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53075552768/artifacts/18374709615).
SHA256 Studio-Projekt:
`79ec99b0b78a1fcf6b0cdf841d3aed53b34fc37a99b2ad2ecf9a88e9ac279fef`;
Spiel-ZIP:
`bab19a753593f1e5adfcd595bd3f0615e41cea810d54f23ccc49bdf4c17f15ab`.

**Autorenpaket eigenständiger Professor (R2, PR #1066, abgenommen).**
Aus dem exakt früher abgenommenen PF06-Studio-Projekt (50205706266)
entstand im normalen Editor eine eigene illustrierte Ermittlungswelt:
vier Originalkulissen, Ida Falk mit 24 Posen in vier Richtungen, vier
unterscheidbare animierte Kostüme für fünf Nebenfiguren, fünf gemalte
Inventarobjekte, echte Zugänge und zwei sichtbare Entscheidungszustände.
Große Originalbilder gemeinsam an die Raumpalette anpassen, eine
Hauptfigur direkt aus zwei Bildbögen anlegen und vorhandene Nebenfiguren
mit Stand-/Sprechposen aktualisieren, ohne Actor-Identität oder Bindungen
zu verlieren. Story-Positionen und native Hintergrundabläufe behalten
den jeweils geladenen Entwurf; eine neue vollständige Objektbildfläche
prüft die native horizontale 8-Pixel-Streifenposition und zeigt die
erhaltenen Anlaufpunkte. Im tatsächlichen Spiel wurden der
Passierschein und das Aktenpult streifengenau korrigiert sowie die
klassische Verbleiste mit warmhellem Text auf dunklem Grund gestaltet.
Der vollständige Modellvergleich, normale Speicherung und mobile
Wiederöffnung mit bytegleichem Export sind bestanden.
[Editor-Abnahme 53089094956](https://github.com/nauen/adventure_studio/actions/runs/53089094956/job/164396225677)
· [vorherige vollständige Autorenbelege](https://github.com/nauen/adventure_studio/actions/runs/53087598102/artifacts/18380537822).
Foto- und Notizbuchwege erreichten im unveränderten ScummVM unterschiedliche
Enden. Der Archivweg prüft echte Annäherung und erst nach Weggehen der
Figur den unverdeckten abgewiesenen und den erfolgreichen Aktenpultzustand,
beide Laborbriefings und beide Enden aus demselben nativen Kontrollspielstand
am exakt gleichen Spiel-ZIP:
[Archivweg](https://github.com/nauen/adventure_studio/actions/runs/53090429759/job/164400453930),
[Fotoweg](https://github.com/nauen/adventure_studio/actions/runs/53089094956/job/164399163101),
[Notizbuchweg](https://github.com/nauen/adventure_studio/actions/runs/53089094956/job/164399163120).
[Aktuelles Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53089094956/artifacts/18381916190)
· [Archiv-Spielbelege samt Kontrollspielstand](https://github.com/nauen/adventure_studio/actions/runs/53090429759/artifacts/18381927072).
SHA256 Studio-Projekt:
`e202fd5afa03ef8879c1edf4cf0e39880819f1321350ff2e1d5d3828f2ebedb5`;
Spiel-ZIP:
`4e65b5dd6a5cc4b8957d380ae02d350bf643b9e0e51083c24fba7038ed9e0a5b`.
Dies ist die visuelle und spielmechanische Abnahme, kein ungeführter
Ersttest und noch kein Beleg der künstlerischen Gesamtqualität.

**Autorenpaket Professor: Geschichte, Rollenstimmen und Raumklang
(R2, PR #1067, abgenommen).** Ida Falk untersucht das Verschwinden von
Professor Emil Kern und das Leitglas. Aus dem zuvor abgenommenen
visuellen Projekt wurden sechs Story-Dialogzeilen, Antworttext, sieben
Objektbeschreibungen und zwölf native Sprechschritte in den normalen
Oberflächen bearbeitet und gemeinsam gespeichert. Text und Sprecher
werden als zusammengehöriger Entwurf geladen; der Rollenworkflow
erfasst nun auch lineare Gespräche und gesprochene Spielerantworten.
Alle 20 Sprachziele in sechs Rollen wurden mit fünf lokal installierten
Piper-Stimmen aufgenommen, angehört und übernommen; Aussprache und
Untertitel sind getrennt. Vier eigene 41,739-s-Raumtracks wurden ohne
Kopie des jeweiligen Originaltons als wiederkehrende Kulissen zugeordnet,
beim Verlassen gestoppt. [Stimmen- und Story-Autorenbelege](https://github.com/nauen/adventure_studio/actions/runs/53095997033/artifacts/18385090161)
· [vollständiger Autoren-Roundtrip mit vier Raumtracks](https://github.com/nauen/adventure_studio/actions/runs/53097348979/job/164422229374).
Längere native Sprechtexte wurden nach der echten Spielprüfung in den
normalen Interaktionseditoren auf die festen sichtbaren Raumpositionen
gesetzt; alle Stimmen, Raumtracks, Actors, Rätsel und Bilder bleiben
unverändert. Die längste Zeile (106 Zeichen) ist im Spiel in drei
vollständigen Zeilen lesbar. [Korrektur, Speicherung, mobiles Wiederöffnen
und bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/53099157363/job/164427974886).
Alle drei Ermittlungswege liefen mit tatsächlich aufgezeichneter Sprache
im unveränderten ScummVM; im Archivweg beide Enden aus demselben
nativen Spielstand. Die vier Originaltracks wurden gegen die echte
SDL-Aufnahme identifiziert, jeweils ohne Aussetzer während der Messung;
Büromusik auch jenseits der ursprünglichen Clipdauer.
[Archiv mit Audio und beiden Enden](https://github.com/nauen/adventure_studio/actions/runs/53100453474/artifacts/18385943817)
· [Foto](https://github.com/nauen/adventure_studio/actions/runs/53100453474/artifacts/18385807567)
· [Notizbuch](https://github.com/nauen/adventure_studio/actions/runs/53100453474/artifacts/18386371107).
[Aktuelles Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53099157363/artifacts/18386040999).
SHA256 Studio-Projekt:
`c64bcf4f1edfd3dc1a9b52b4f1feafca393b3a1d7fff54d6445551debe244092`;
Spiel-ZIP:
`12d127a3388a18478650509634ae8f7af4974b7027f926453730d2f3a8e1bee9`.
Ungeführter Ersttest und künstlerischer Gesamtvergleich bleiben offen.

**Autorenpaket Station 7: gestaltete Originalwelt, bewegte Nebenfiguren
und native Evakuierung (R3, PR #1068, abgenommen).** Das tatsächliche
[ST06-Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/50191114197/artifacts/17180372401)
war die unveränderte Ausgangsdatei. Vier eigene Kulissen einschließlich
640-Pixel-Luftschleusenpanorama, 17 bemalte Objektflächen/Zustände, auf
die Säule abgestimmte Tiefenmaske, eigene Spielfigur und drei bewegte
Nebenfiguren wurden in den regulären Oberflächen eingesetzt und
gespeichert. Der Lauf-/Sprechbogen-Workflow erstellt jetzt vier
Richtungen auch für gebundene Nebenfiguren, ohne Ego oder die Actor-ID
zu ersetzen; eine ausdrücklich gelieferte Signalspalte erhält die
besondere Geste. 100 Posen (24+24+24+28), 30–31 deckende native Farben,
gemeinsame Bildpalette und echte Anlaufpunkte sind abgenommen.
[Autorenbelege](https://github.com/nauen/adventure_studio/actions/runs/53108699943/artifacts/18389741745).
Eine im echten Spiel halb verdeckte Kühlmittelkartusche wurde durch
Freistellen der benachbarten gemalten Steuerfläche im normalen Studio
korrigiert. Der Export nach Speicherung und Desktop-/Mobilwiederöffnung
ist bytegleich ([Autorenabnahme](https://github.com/nauen/adventure_studio/actions/runs/53113264152/job/164471725451)).
Die tatsächliche Reparatur-/Inventarfolge, Alarm, unabhängige Figuren
hinter der gemalten Säule und 12-Sekunden-Zeitfenster wurden im
unveränderten ScummVM gespielt ([Spielbelege bis zum nativen Speicherstand](https://github.com/nauen/adventure_studio/actions/runs/53113264152/artifacts/18389979785)).
Normal und Escape aus genau diesem nativen Spielstand erreichten mit
tatsächlicher Kamerafahrt, Signalgeste, VOC und getrenntem MIDI,
wiederhergestellter Kamera und identischer Endreaktion beide
Spielabschlüsse ([Spielbelege inklusive Audio](https://github.com/nauen/adventure_studio/actions/runs/53114727872/artifacts/18390524708)).
[Historischer visueller Zwischenstand: Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53113264152/artifacts/18391023512).
SHA256 Studio-Projekt:
`3ab8354a322b209be23c8bc3ca0df70cc74ba86644ffe56d6778300c539545b7`;
Spiel-ZIP:
`81cb28b448c9addef1528896b22bd57f251cc0915c472cc058f44b0608767df1`.
Dies ist die visuelle und spielmechanische Abnahme; die künstlerische
Gesamtwirkung und der ungeführte Ersttest bleiben offen.

**Autorenpaket Station 7: Geschichte, Rollenstimmen und Originalmusik (R3, PR #1069, abgenommen).**
Im regulären Studio wurden Einleitung, drei NPC-Dialoge, zehn Hinweise,
fünf Objektrückmeldungen und vier weitere lesbare Sprechzeilen erstellt.
Alle sieben Sprachzeilen sind lokal in vier Rollen vertont. Vier eigene
48-Sekunden-Raumstücke werden durchgehend wiedergegeben; in der Luftschleuse
startet die zugewiesene MIDI-Partitur nur gezielt durch den Szenenablauf.
Die Raumkulisse pausiert während der Zwischenszene und wird danach
fortgesetzt. Die Pilotin steht frei vom Rückwegportal und lässt sich direkt ansprechen.
[Autorenbelege](https://github.com/nauen/adventure_studio/actions/runs/53128610642/artifacts/18397396684); Speicherung, erneutes Öffnen und bytegleicher
Desktop-/Mobilexport. [Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53128610642/artifacts/18397119679).

[Native Erststrecke](https://github.com/nauen/adventure_studio/actions/runs/53129868220/artifacts/18397099532): Reparatur, beide hinter der gemalten Säule
bewegten Figuren, Einleitung, Zeitfenster, vier eindeutig identifizierte
Raumtracks einschließlich Weiterlauf über 48 Sekunden und sechs tatsächlich
gesprochene Zeilen. [Beide Endläufe](https://github.com/nauen/adventure_studio/actions/runs/53132101303/artifacts/18398459046) aus demselben echten nativen
Kontrollspielstand: Pilotengruß sichtbar/hörbar, Zeitfenster gelöst, echte
Kamerafahrt und Signalgeste, normales sowie übersprungenes Ende mit
identischem Zustandsvektor und pixelidentischem Abschlusstext (997 Pixel),
siebte Stimme hörbar. [Abschließende grüne Auswertung](https://github.com/nauen/adventure_studio/actions/runs/53133268969/artifacts/18399117551) der
tatsächlich in ScummVM aufgezeichneten WAVs: Signal-Quellenübereinstimmung
1,0 vor der getrennten MIDI-Phase (Raumton-Übereinstimmung 0,261/0,274),
danach Original-Raumton wieder 1,0 auf beiden Wegen. Die vorangegangene
Messung erfasste nur das Gehen zum Schalter; die vollständigen echten
Aufnahmen wurden erneut ausgewertet, nicht nachträglich verändert.

Studio-SHA256 `3f93c5443e6940a2c688ff77eb0e33696495cd574fda161a1099db4c4655c4db`;
Spiel-ZIP `57cafb51af204364999903c4e3cfed678af99ce053281863abdd2ae8bdc24c2c`;
gemeinsamer nativer Spielstand `b5156ccfaa12689730acc5eef5c8cc60a2eee8fb2e65e06c5d48884e432ebec7`.
Ungeführter Ersttest und künstlerische Gesamtbewertung bleiben offen.

**Autorenpaket – erste neue Gesprächsfigur aus leerem Studio-Projekt
(PR #1070, abgenommen).** Der normale Dialogeditor legt Figur,
Gespräch und erste Zeile zusammen an; der bestehende geprüfte Story-Pfad
verknüpft die Inventarbelohnung. Ohne vorbereitetes Story-Template entstand
„Die letzte Nachtwache“: zwei begehbare Räume, Mara und Fenna aus den
eigenen bereits abgenommenen Originalmedien, bemalte Hintergründe,
Schlüssel, Laufbereiche, Ankunftspunkt, durchgehender Originalton,
deutsche Nacht-Bedienleiste und lokal vertonte Sprechzeile.
[Leere Story und reguläre Dialoganlage](https://github.com/nauen/adventure_studio/actions/runs/53134143905/artifacts/18399466547),
[Originalmedien im Studio](https://github.com/nauen/adventure_studio/actions/runs/53137935393/artifacts/18401061791),
[Sprachbearbeitung und mobiler Export](https://github.com/nauen/adventure_studio/actions/runs/53138504365/artifacts/18401351771).
Beim Export ist die gebundene Nebenfigur automatisch Sprecher ihrer
NPC-Zeilen, wenn keine explizite Zeilenzuordnung vorliegt; Antworten der
Spielfigur und bestehende explizite Sprecher bleiben unverändert.

[Abschließende echte Studio-/Stock-ScummVM-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53142326221):
identisch gespeichertes Projekt erneut geöffnet, bytegleiche Desktop-
und Handy-Exporte; vor Gespräch gesperrtes Boot und kein Schlüssel,
Fenna direkt angeklickt, vollständig lesbarer zweizeiliger Untertitel
(671 erfasste Pixel), tatsächliche zugehörige Stimme, Schlüssel erst
nach Gespräch, Tür geöffnet und Kajüte erreicht. Gemalte Räume und
lesbare Nachtfarben sind im unveränderten ScummVM sichtbar; Original-
Raummusik läuft über die Quelldauer hinaus (Quellenübereinstimmung 1,0).
[Spiel mit editierbarem Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53142326221/artifacts/18403375683)
· [native Spielbilder und WAV-Belege](https://github.com/nauen/adventure_studio/actions/runs/53142326221/artifacts/18403051417).
Studio-SHA256 `865a8cdb8e0b055aca73324b2a6b17e7801854c69ed8a5fa335a3b039dfcf5cd`;
Spiel-ZIP `cc7b27e9f523b7be4e8ab86e55dc68fb1aafa3f59d86c5a6377c1ffe202c5de6`.
Dies ist die Abnahme des neuen normalen Autorenwegs, noch kein
vollständig gestaltetes längeres Adventure: Die bisherige Passage
beendet das Spiel schon beim Ankommen, das tatsächliche Logbuchziel
fehlte in diesem historischen Zwischenstand noch; siehe #1071. Kein unabhängiger ungeführter Ersttest behauptet.

**Autorenpaket – zusätzliches lokales Rätsel und neues Spielziel
(PR #1071, abgenommen).** Der normale Rätsel-Editor erstellt in einem
vorhandenen Raum ein benanntes Objekt mit eigenem Anschau- und Erfolgstext,
Inventarvoraussetzung und optional neuem Spielziel. Bereits authorierte
Hin- und Rückwege behalten ihre stabilen nativen Namen. Die zuvor echte
„Letzte Nachtwache“ wurde aus ihrem akzeptierten Studio-Projekt erweitert:
das Boot ist eine normale Passage; in der Kajüte die gemalte Truhe und
den Rückweg vorbereiten, den Schlüssel auf die Truhe anwenden. 
[19 gezielte Modell-/Exporttests](https://github.com/nauen/adventure_studio/actions/runs/53144259994/job/164568735632);
[reguläre Studio-Autorierung, Speicherung, mobiles Wiederöffnen und
bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/53144259994/job/164568972493).
[Unverändertes ScummVM am exakt selben Export](https://github.com/nauen/adventure_studio/actions/runs/53146851094/job/164577036113):
Fennas Stimme, Schlüssel und vorher gesperrtes Boot erhalten; Kajüte
bleibt bis zur Lösung spielbar, Schloss-Hinweis zweizeilig (819 Pixel),
gemalte geöffnete Truhe samt sichtbarem Logbuch und Erfolgstext (676 Pixel),
anschließend reguläres Spielende. Originalgrafik und durchgehende Kai-Musik
(Quellenübereinstimmung 1,0) erhalten. Die gemalte Rückwegfläche ist gespeichert;
der Rückweg selbst ist in diesem Endlauf nicht durchgespielt.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53144259994/artifacts/18403233602)
· [Studio-Belege](https://github.com/nauen/adventure_studio/actions/runs/53144259994/artifacts/18403344855)
· [Spielbilder, Audio und Abschlussbericht](https://github.com/nauen/adventure_studio/actions/runs/53146851094/artifacts/18404003509).
Studio-SHA256 `716f097ed461fad8d29303816565998020b71bd21572363d236106acc4f6b172`;
Spiel-ZIP `565f8a271f49ffcd9a951be8f6fb6b0183ac6f6c5661764fbcac071779041077`.
Kein unabhängiger ungeführter Ersttest oder künstlerischer Gesamtvergleich behauptet.

**Autorenpaket – tragbare Rätselbelohnung und zusammenhängende
Rätselkette (#1072, abgenommen).** Der gewöhnliche Rätsel-Editor legt
einen Inventargegenstand als Belohnung nach Lösung des Quellrätsels an;
im Gegenstände-Editor bleibt seine Quelle sichtbar und änderbar.
Der Story-Solver behandelt die Belohnung nicht als frei aufnehmbaren
Gegenstand. Der native Export vergibt sie beim erfolgreichen Use
genau einmal. Unsichtbare Belohnungen sind im Raum nicht anklickbar,
auch wenn ihre Bildfläche über der Truhe liegt. Eine Änderung des
Spielziels verwendet die bereits authorierten Raumgrößen; bisherige
Bilder, Laufbereiche und Weg-IDs bleiben erhalten. Gespeicherte
abweichende Layoutbreiten werden explizit wiederhergestellt, ältere
unmarkierte Projekte behalten ihren bisherigen Ladeweg.

[20 gezielte Modell-/Exporttests](https://github.com/nauen/adventure_studio/actions/runs/53152907731/job/164595910290);
[eigene Logbuchgrafik und bemalte Karte im gewöhnlichen Studio](https://github.com/nauen/adventure_studio/actions/runs/53149938542/artifacts/18405797425).
[Abschließende Studio-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53152907731/job/164596191354):
exakt zuvor authoriertes Projekt wieder geöffnet, die Figur neben
statt über die Karte gestellt, gespeichert, auf 430 px wieder geöffnet
und bytegleich exportiert. [Stock-ScummVM-Endlauf](https://github.com/nauen/adventure_studio/actions/runs/53152907731/job/164597210132):
Fennas tatsächliche Stimme und Schlüssel, Bild/Musik erhalten; Logbuch
vor Öffnung nicht verfügbar, Schlüssel öffnet die sichtbare Truhe,
Logbuch im Inventar, echter Rückweg zum Kai und tatsächlicher Einsatz
an der gemalten Hafenkarte mit geändertem Bild und lesbarem
zweizeiligem Abschluss (812 Pixel); reguläres Spielende.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53152907731/artifacts/18407467150)
· [Spielbilder, Audio und Abschlussbericht](https://github.com/nauen/adventure_studio/actions/runs/53152907731/artifacts/18406952418).
Projekt-SHA256 `225e3199030344620634e8fe46d243a35c1ee16bb091756d93e3e1773812e1da`;
Spiel-ZIP `20975a3747cf7ea35fdfee3784dcba160d249cfb7ddc6682b699937f6ffd1ba1`.
Dies belegt die gekoppelte Autorenfunktion, nicht einen ungeführten
Ersttest oder den künstlerischen Gesamtvergleich.

**Autorenpaket – geschütztes Story-Spielende im normalen Regieeditor
(#1073, abgenommen).** Der Story-Compiler bestimmte zuvor das Ende;
der gewöhnliche Interaktionseditor konnte es nicht bearbeiten. Der Autor
übernimmt nun das lokale Use-Spielziel ausdrücklich als Schlussregie.
Die Rätselvoraussetzung und genau ein terminaler EndGame bleiben geschützt;
normale Schritte werden davor eingefügt. Explizites Zurücksetzen stellt
das Story-Ende wieder her. Ein widersprechendes neues Spielziel wird
nicht stillschweigend mit der alten Regie kombiniert.

### Die letzte Nachtwache: Autorenbeispiel

Dieses kleinere Beispiel wurde vom leeren Studio-Projekt aus in den
normalen Editoren entwickelt (#1070–#1073). Es ist kein viertes
Referenzspiel. [Aktuelles Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53160337962/artifacts/18410600445)
· [Studio-Belege](https://github.com/nauen/adventure_studio/actions/runs/53160337962/artifacts/18409198906)
· [Spielbilder, Audio und Abschlussbericht](https://github.com/nauen/adventure_studio/actions/runs/53160337962/artifacts/18410396373).
[32 gezielte Modell-/Export-/Persistenztests](https://github.com/nauen/adventure_studio/actions/runs/53160337962/job/164619236736)
und [normales Studio, lokale Stimme, Wiederöffnung auf 430 px und bytegleicher Export](https://github.com/nauen/adventure_studio/actions/runs/53160337962/job/164619575520)
bestanden. Die tatsächliche 17-Schritt-Regie wurde mit zwei gemalten
Objektzustandsflächen im Hafen, zwei lokal aufgenommenen Fenna-Zeilen,
vorhandenen Animationen, Pausen und terminalem Spielende authoriert;
die Akzeptanz setzte die originalen gespeicherten Studio-Etappen fort.

[Unverändertes ScummVM am exakt selben Export](https://github.com/nauen/adventure_studio/actions/runs/53160337962/job/164620624192):
Fennas bestehender Dialog und Schlüssel, geschlossene/geöffnete Truhe,
Logbuch im Inventar, Rückweg und Kartenvergleich erhalten; Lampenfolge
1–2–1–2–1, fünf tatsächlich beobachtete Fenna-Gestenbilder, sichtbare
Erwiderung der Fähre und lesbare Schlusszeile (648 Pixel). Beide neuen
Stimmen und bestehende Raummusik im nativen Audiomitschnitt erkannt;
reguläres Spielende. Originalgrafik erhalten. Projekt-SHA256
`550b86b6263db77851b6e09f513115c95b233025244ae3c017259a5f0709b812`;
Spiel-ZIP `a0bc9834020a6b663c0adb21347e8a4161b076ab9470fd70b31c69dba750a5bd`.
Kein unabhängiger ungeführter Ersttest oder künstlerischer Gesamtvergleich.

**Autorenpaket – zusammenhängender KI-Spielentwurf (#1074, abgenommen).**
Die normale KI-Story-Regie kann mit typisierten, separat auswähl- und
bearbeitbaren Operationen die Startszene und das Spielziel gemeinsam mit
neuen Entitäten ändern. Die bestehende Solver- und Vorschauprüfung
verhindert eine unlösbare Teilauswahl; die aktuelle native Komposition
prüft einen Zielwechsel vor der Übernahme und erneut beim Bestätigen.
Ein bereits inszeniertes Ende darf nicht still verschwinden.

[Die Funkwache – Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53168182579/artifacts/18413491127)
· [Autorenschritte und Bildvorschauen](https://github.com/nauen/adventure_studio/actions/runs/53166089150/artifacts/18413440414)
· [ScummVM-Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53168182579/artifacts/18413661013).
Ein konkreter importierter KI-Vorschlag wurde im [normalen Studio](https://github.com/nauen/adventure_studio/actions/runs/53166089150/job/164637594177)
aus dem abgenommenen Logbuch-Projekt geprüft, selektiv geändert, übernommen
und gespeichert: neuer Start, Wachschlüssel, Rückweg und Kurszettel als
Belohnung der Hafenkarte vor dem neuen Funkruf-Spielziel. Originalkulisse,
beide Übergänge, bemalte Tür- und Funkgerätzustände, Inventarbilder,
Laufbereiche, Untertitel und Originalton wurden mit regulären Studio-Werkzeugen
authoriert. Neue unbemalte Story-Räume übernehmen die kompatible vorhandene
Kunstpalette auch nach erweitertem Inventar; die alten Bildpixel, Palettenplätze,
Figuren und Stimmen bleiben erhalten. [Gezielte Modelltests](https://github.com/nauen/adventure_studio/actions/runs/53168182579/job/164643935619).
Im anschließenden visuellen Review zeigte der von ScummC übernommene
V1/V2-Inversiris-Standard nach dem Rückweg die letzten acht Zeilen des
vorherigen Raums. Der gemeinsame Exportstandard verwendet jetzt die bereits
belegte native V6-Pixelblende; individuell gesetzte Übergänge bleiben
unverändert. [Reexport des exakt gleichen gespeicherten Projekts auf
Desktop und 430 px](https://github.com/nauen/adventure_studio/actions/runs/53168182579/job/164644146925) ist bytegleich.
[Stock-ScummVM-Gesamtlauf](https://github.com/nauen/adventure_studio/actions/runs/53168182579/job/164645055259): Wachschlüssel vor Ausgang,
Fenna-Stimme und Schlüsselerhalt, Truhe, Logbuch, Kartenvergleich und neuer
Kurszettel, Rückweg und grünes Funkgerät mit lesbarer Schlusszeile
(906 Pixel), reguläres Ende. Alle acht unteren Bildzeilen zeigen bei
der Schlussreaktion wieder das eigene Gemälde (100 % RGB-Treffer).
Projekt-SHA256 `1e32c73ff08f77fde88543ade23fb188ee2bb91699b4122115b092c3efce7f1c`;
Spiel-ZIP `cd6946168365d6b3fa5de083a863e5b6275ce5fcd608987a4a659d3c20c04d57`.
Kein bezahlter Live-Anbieteraufruf oder unabhängiger ungeführter Ersttest
behauptet. Das Signalfinale #1073 bleibt als getrenntes Beispiel erhalten.

**Autorenpaket – storygetriebener KI-Bildauftrag und geprüfte
Raumressource (#1075, abgenommen).** Der normale Raumeditor erstellt aus
der tatsächlichen Story einen kopierbaren Bildauftrag mit Zielraum,
Beschreibung, Rätsel-/Objektkontext, nativer Rastergröße und sichtbarem
klassischem Spielbereich. Die Vorschau zeigt eine Hilfslinie bei y144
nur für die normale Bedienleiste, nicht im übernommenen Gemälde.
Das tatsächliche Original-PNG wird ausdrücklich geprüft und freigegeben;
die Story speichert seine Herkunft, den SHA256 des Original-PNG und den
Hash der tatsächlich indizierten Raumressource. Fehlende oder abweichende
Bilddaten werden bei Öffnen und Export abgewiesen. Die Freigabe lässt
sich aufheben, ohne die Kulisse zu löschen. Alle nicht unterstützten
Asset-Rollen bleiben fail-closed; keine generativen Netzwerkaufrufe beim Build.

[Reguläre KI-Story-Regie und Bildauftrag](https://github.com/nauen/adventure_studio/actions/runs/53171044225/job/164653288674) erzeugen in der
abgenommenen Funkwache den neuen erreichbaren Funkarchiv-Raum und die
Rufzeichenkarte als zusätzliche Voraussetzung des Funkrufs.
[Tatsächlicher Studio-Auftrag](https://github.com/nauen/adventure_studio/actions/runs/53171044225/artifacts/18413668896) mit 640×200-Raster,
320 Pixel breitem Viewport und sichtbarer Bühne bis y143. Der tatsächliche
Anbieterentwurf wurde daraus als originales 2243×701-PNG erstellt und
im [normalen Studio](https://github.com/nauen/adventure_studio/actions/runs/53173400842/job/164660728170) mit der Stage-Hilfslinie geprüft,
ohne vorherige Datenmutation gemeinsam mit der Herkunft übernommen
und gespeichert. Die bestehende Referenz und Farben bleiben erhalten;
die freigegebene Bildressource bleibt bei der anschließenden Gestaltung
von Laufwegen, Türen, Originalgegenstand und Raumton gebunden.
Wiederöffnung auf 430 px und bytegleicher nativer Export bestanden.
[Gezielte Modell- und Bestandstests](https://github.com/nauen/adventure_studio/actions/runs/53175528421/job/164667143589).
[Exaktes Spiel in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53175528421/job/164667420350):
bisherige Rätselkette, Stimme, Musik, Kurszettel, Funkruf ohne Rufzeichen
verweigert; gemalter Funkarchiv-Raum, sichtbare Karte auf dem Schreibtisch
oberhalb der Verbleiste, tatsächliches fünftes Inventarobjekt, Rückweg und
erfolgreicher Funkruf mit sichtbarem grünen Zustand und 906-Pixel-Schlusszeile;
alle acht unteren Bildzeilen nach Rückweg 100 % original. Reguläres Spielende.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53173400842/artifacts/18415637810)
· [Studio-Belege](https://github.com/nauen/adventure_studio/actions/runs/53173400842/artifacts/18414783885) · [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53175528421/artifacts/18415104447).
Projekt-SHA256 `2d0b1266ba8fc93ed8c30a23852d6d7200104f06bfc9f33a29d9789caa9e759b`;
Spiel-ZIP `715010be414df33b6a28cc29447814c9bd1e3307245ca4b02490f06f4d0d3ea6`.
Keine behauptete direkte ComfyUI-/RunComfy-Verbindung, kein unabhängiger Ersttest.

**Autorenpaket – eigenständiges KI-Neuprojekt aus einer Spielidee (#1076, abgenommen).**
Im normalen Neuprojekt-Editor einen typisierten Vorschlag für eine vollständige,
neue Story ohne manuell gesetztes erstes Rätsel prüfen. Felder ändern,
gezielt auswählen und erst nach vollständiger Lösbarkeitsprüfung ausdrücklich
ein separates editierbares Studio-Projekt erstellen; das bisher geöffnete
Projekt bleibt bytegleich. Die unabhängige Idee „Das letzte Sternzeichen“
mit Fenna, Kurbel, Kuppeltür, Sternscheibe und Komet wurde tatsächlich im
[regulären Studio](https://github.com/nauen/adventure_studio/actions/runs/53180091682/job/164681886411) geprüft und bearbeitet.
Der wiederholte [Quellprojekt- und Bildauftragsnachweis](https://github.com/nauen/adventure_studio/actions/runs/53180091682/artifacts/18418301839)
ist bytegleich. Zwei eigene Original-PNGs wurden auf die tatsächlichen
Bildaufträge erzeugt, im normalen Studio ausdrücklich geprüft und einzeln
gebunden. Eine gemeinsame Palette markiert unbebilderte generierte Räume
zur Speicherung ihrer Farben; die zweite Kulisse darf dadurch nicht
irrtümlich gesperrt werden. Bereits gemalte Räume bleiben geschützt.
[Beide Originalräume, Laufwege, Türzustände, Kurbel, Sternscheibe und
Teleskop im Studio](https://github.com/nauen/adventure_studio/actions/runs/53180091682/job/164681886490) wurden gespeichert und wieder geöffnet.
[Figuren-Zuordnung, Musik und deutsche Aktionsleiste](https://github.com/nauen/adventure_studio/actions/runs/53184540870/job/164695669077) wurden
am realen Projekt bearbeitet und unabhängig wieder geöffnet; die originale
Fenna wurde aus dem vorhandenen Spiel über den regulären Kostümimport
übernommen. Die beiden eigenen 48-Sekunden-Tonvarianten wurden im Studio
als kontinuierliche Raumkulissen eingerichtet.

Der erste native Export zeigte einen konkreten Kapazitätskonflikt:
Mara und Fenna benötigten zusammen 40 verschiedene Kostümfarben, doch in
der ausgefüllten Werkraum-Palette waren nur 39 Plätze frei. Im normalen
Figureneditor lässt sich jetzt der Vorschlag einer gezielten Anpassung
an die tatsächlichen stabilen Projektfarben prüfen und ausdrücklich
übernehmen; der normale Export bleibt strikt. Die [Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53186806613/job/164702833468)
bestätigt genau einen geänderten Fenna-Farbplatz
(RGB 31/29/38 → 28/28/40), unveränderte Raumgrafiken, übrige Kostüme,
Posen, Animationen, Zuordnungen und Töne, lokale Fenna-Stimme und
bytegleichen Desktop-/430px-Export. Fünf gezielte Modelltests bestanden.

[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53186806613/job/164703922596) spielte genau dieses ZIP: gesperrte
Kuppeltür vor dem Gespräch, originale Werkraummusik nach Ende ihrer
48-Sekunden-Quelle, hörbare Fenna-Stimme mit lesbarem 1425-Pixel-Text
im Bild, Kurbel erst nach dem Gespräch im Inventar, sichtbare geöffnete
gemalte Tür, eigene Kuppelmusik, Sternscheibe aufheben und benutzen,
sichtbarer Komet und leuchtender Teleskopzustand, lesbare 618-Pixel-Schlusszeile
und reguläres Spielende. [Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53186806613/artifacts/18420672768)
· [Originalraumgestaltung](https://github.com/nauen/adventure_studio/actions/runs/53180091682/artifacts/18418391074) · [Studio-Figuren- und Tonbelege](https://github.com/nauen/adventure_studio/actions/runs/53184540870/artifacts/18418953652)
· [Paletten- und Stimmbelege](https://github.com/nauen/adventure_studio/actions/runs/53186806613/artifacts/18421030750) · [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53186806613/artifacts/18419958049).
Projekt-SHA256 `13c08da985410061e93f147713bc79453f3132e8eccdcfeebca452a4046e4211`;
Spiel-ZIP `905f0cbd79646a0db4d4b883a847d208d958ee099e95462978d1d49c29d2da80`.
Ein eigenständiges kleines Zweiraum-Autorenbeispiel, keine Behauptung
eines vollständigen vierten Referenzadventures, eines kostenpflichtigen
Live-Anbieteraufrufs oder eines ungeführten Ersttests.

**Autorenpaket – benannte Originalfigur aus einem editierbaren Studio-Projekt (#1077, abgenommen).**
Der normale Figureneditor übernimmt eine gezielt ausgewählte Originalfigur
aus einem anderen editierbaren Studio-Projekt, ohne COST-Ressource und
Einsatzraumpalette identifizieren zu müssen. Vorschau, neuer eindeutiger
Name, optionale Actor-Zuordnung und ausdrückliche Übernahme; Quelle und
Ziel bleiben vor Übernahme unverändert. Posen, Anker, Richtungen,
Bildfolgen und benannte Gruppen werden verlustfrei kopiert. Der reguläre
native Recovery-Weg bleibt für nicht editierbare Spielpakete erhalten.

[Modelltests](https://github.com/nauen/adventure_studio/actions/runs/53190284909/job/164713834383)
und [normales Studio](https://github.com/nauen/adventure_studio/actions/runs/53190284909/job/164714039508):
Fenna aus dem abgenommenen Leuchtturm (#1065) mit allen 34 Frames und zehn
Originalgruppen als FennaLeuchtturm ins unabhängige Sternzeichen kopiert,
bestehende Position und Dialogzuordnung erhalten. Die reale, ausdrücklich
geprüfte Anpassung genau einer Kostümfarbe löste den nativen Palettenkonflikt;
alle übrigen Grafiken und vorhandenen Spielinhalte blieben unverändert.
Im normalen Dialogeditor die Originalgeste KeyTalk zugeordnet, gespeichert,
wieder geöffnet und am Desktop und bei 430 px bytegleich exportiert.
[Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53192450557/job/164720707471)
spielte exakt dieses ZIP bis zum regulären Ende: vier verschiedene
Originalgesten key0, key1, key2, key2M in tatsächlicher Aufnahme,
hörbare Stimme, lesbarer Dialog, Kurbelübergabe danach, gemalte
Türöffnung, zwei kontinuierliche Raumkulissen und sichtbarer Komet.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53190284909/artifacts/18421547951)
· [Studio-Belege](https://github.com/nauen/adventure_studio/actions/runs/53190284909/artifacts/18420894904)
· [Native Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53192450557/artifacts/18422693572).
Projekt-SHA256 `09bd665bbd5452141876645ad9aababc9f9b5c267c71c984e77f9cdff240f365`;
Spiel-ZIP `d65ac8e4e21e648c6b700b329ad5f41a1dd772038b3de7e7fa9ac628fbd8b51b`.
Autorentest am Produktstand b7d2e3576a371518d500f8dd6e8c2f84262c86eb;
nativer Zeuge am Stand 857cb45a5e97411391a6ec250bb1dc9c45cd9389
mit ausschließlich geänderter Testaufzeichnung und exakten Artefakthashes.

**Autorenpaket – Story-geführte Originalobjekte und gemalte Rätselzustände (#1078, abgenommen).**
Der normale Objektbildeditor erzeugt aus dem gewählten Story-Gegenstand
bzw. Rätselziel einen Bildauftrag und eine PNG-Referenz der tatsächlichen
Bildfläche. Hochauflösende transparente Originale können ohne externe
Aufbereitung auf das native Inventarbild angepasst werden. Bei einem
gemalten Rätselzustand wird nur der ausdrücklich gewählte Bearbeitungsbereich
übernommen, außerhalb bleibt die vorhandene Kulisse exakt erhalten.
Vorschau, native Ressource und Herkunfts-/Inhaltshash werden ausdrücklich
als Story-Bildfreigabe übernommen; die Freigabe ist aufhebbar, ohne das Bild
zu löschen. Keine neuen Netzwerkaufrufe und kein Eingriff in native Exportdateien.

[Modelltests und reguläres Studio](https://github.com/nauen/adventure_studio/actions/runs/53194484535/job/164727500330):
die unbearbeitete 1536 × 1024 Original-Sternscheibe aus dem Story-Auftrag
direkt auf die 16 × 16 native Inventarfläche eingepasst und das
Original-Teleskopbild mit Licht und Komet aus der tatsächlichen Raumreferenz
in zwei gezielten Bearbeitungsbereichen übernommen. Vor jeder Freigabe
blieb das Projekt bytegleich; die beiden neuen, geprüften Story-Ressourcen
tragen den tatsächlichen Original-PNG- und nativen Bildhash.
Raumgemälde, Palette, bestehende Objektverknüpfungen, Figuren, Ton und
Spielregeln unverändert. Gespeichert, erneut geöffnet und am Desktop und
bei 430 px bytegleich exportiert. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53194484535/job/164729149272)
spielte exakt dieses ZIP bis zum regulären Ende, einschließlich neuer
Sternscheibe im Inventar, leuchtendem Teleskop und sichtbarem Komet,
vier Originalgesten, Stimme, lesbaren Texten und beiden Raumkulissen.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53194484535/artifacts/18423792384)
· [Studio-Belege](https://github.com/nauen/adventure_studio/actions/runs/53194484535/artifacts/18422734549)
· [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53194484535/artifacts/18422389811).
Stand e8772fc2750f5a4d4ce0f2ce77197f39b3dded59;
Projekt-SHA256 `dde8a6a31945b03497cc44fe594f4e9c88e7e7609f92f79d5d916e6082467c15`;
Spiel-ZIP `95687dbba0d97b2bc096f4c35d2e79c76a5719a1dab3c5cb5f328bbedd43a3bc`.

**Historischer installierbarer Studio-Releasekandidat (#1079, abgenommen).**
Der damalige Studio-Stand ist mit dokumentiertem Compilerprofil und vier
Originalprojekten in einer gemeinsamen, prüfsummengesicherten
Distribution verfügbar: [Studio und Originalspiele herunterladen](https://github.com/nauen/adventure_studio/actions/runs/53198657379/artifacts/18424473548).
Vier unabhängige saubere Ubuntu-24.04-/Python-3.12-Installationen
verwendeten exakt dasselbe Wheel (SHA256
`e4c3e5d1e078b70416a0aa8a7346e1d752c83c1afd00f9a7e85de715eae4aaed`,
Produktstand `c0affa08c0adf33965b7ea63cf9bc5da467db09a`).
Das installierte Studio startete ohne Checkout und ohne PYTHONPATH mit
dem dokumentierten verwalteten ScummC-Profil; alle vier echten
editierbaren Originalprojekte wurden im normalen Studio geöffnet,
gespeichert, erneut geöffnet und am Desktop und bei 430 px bytegleich
exportiert. [Vier Installations- und Autorenabnahmen](https://github.com/nauen/adventure_studio/actions/runs/53196814382).
Eine alte Leuchtturm-Datei hatte beim Speichern die Position eines
bereits bemalten Gegenstands von X=200 auf X=355 verschoben.
Der korrigierte normale Autorenweg erhält die Position und lässt eine
bewusste neue Story-Positionierung weiterhin zu. Keine Datei des
ursprünglichen Projekts wurde verändert.
Die nativen Daten von Leuchtturm, Professor und Station 7 änderten
gegenüber der früheren Spielabnahme genau ein Byte im Anfangs-
Raumübergang (5 → 128); die Modell- und Sprachdaten blieben erhalten.
Die betroffenen Spiele wurden deshalb regulär in unverändertem ScummVM
erneut vollständig gespielt, nicht allein aus dem früheren Beleg übernommen:

| Originalprojekt | Spiel und editierbares Studio-Projekt | Native Abnahme |
| --- | --- | --- |
| Das Geheimnis des Leuchtturms | [Download](https://github.com/nauen/adventure_studio/actions/runs/53198657379/artifacts/18425023184) | [Vollständige Rettung, originale Posen, Wasser, Stimmen, Musik und Rätsel](https://github.com/nauen/adventure_studio/actions/runs/53198657379/artifacts/18424843600) |
| Der verschwundene Professor | [Download](https://github.com/nauen/adventure_studio/actions/runs/53196814382/artifacts/18425395531) | [Alle drei Ermittlungswege, beide Enden, gemeinsamer nativer Spielstand](https://github.com/nauen/adventure_studio/actions/runs/53196814382/artifacts/18424617113) |
| Notfall auf Station 7 | [Download](https://github.com/nauen/adventure_studio/actions/runs/53196814382/artifacts/18424043619) | [Normaler und übersprungener Ablauf, derselbe tatsächliche Kontrollspielstand, Audio und Ende](https://github.com/nauen/adventure_studio/actions/runs/53196814382/artifacts/18424347762) |
| Das letzte Sternzeichen (Autorenbeispiel) | [Download](https://github.com/nauen/adventure_studio/actions/runs/53196814382/artifacts/18424815905) | [Bytegleicher Export erneut vollständig gespielt](https://github.com/nauen/adventure_studio/actions/runs/53196814382/artifacts/18424945798) |

[Installationsanleitung und Plattformgrenzen](acceptance/CLEAN_WHEEL_START_PLAN.md):
Die archivierte Distribution enthält Wheel, Compiler-Bootstrap samt Patches,
vier Spiel-ZIPs, vier editierbare Projekte und Manifeste. Spielen erfordert
nur ScummVM; lokales Studio-Setup auf Ubuntu braucht Python 3.12 mit venv,
Git, Internet und für Compiler-Abhängigkeiten sudo. Kein Offline- oder
universeller Installer. Aktuelle technische Qualifikation und kreativer
Gesamtvergleich bleiben getrennt.

**Abgenommen: Professor – unterscheidbare Ermittlungen, menschliche
Entscheidungsfolgen und native Vollbildeinstellungen (#1080).**
Drei verschiedene Hinweise und die zwei Positionen im Labor sind im normalen
Studio als sieben Regieblöcke inszeniert und um zehn gesprochene Zeilen
erweitert. Die 30 tatsächlichen lokalen Sprachaufnahmen, ursprünglichen
Räume, Figuren, Musikstücke, Inventarregeln und beiden Enden bleiben erhalten.
Zwei Original-PNGs wurden im Studio als deckende 320×200-Einstellungen
geprüft, jeweils in den 199 stabilen, bereits gemalten Raumfarben; dadurch
bleiben die nativen COST-Farbplätze frei. Der Export schaltet für eine
deckende Vollbildeinstellung den gesamten nativen Bildschirm ein und stellt
anschließend das bisherige Spielfeld und seine Verben wieder her.
[Normaler Regie-/Rollenworkflow](https://github.com/nauen/adventure_studio/actions/runs/53202482774/artifacts/18426494152),
[geprüfter Bildimport](https://github.com/nauen/adventure_studio/actions/runs/53205877726/artifacts/18427773599),
[exakter Studio-Reexport](https://github.com/nauen/adventure_studio/actions/runs/53208683996/job/164772411731)
und [vollständiger nativer Abnahmelauf](https://github.com/nauen/adventure_studio/actions/runs/53208683996)
für `bb8cce41181159d04dbe98e74ce7e0116960791a`. In unverändertem ScummVM:
[Archivweg, beide Enden aus demselben Spielstand](https://github.com/nauen/adventure_studio/actions/runs/53208683996/artifacts/18428613339),
[Fotoweg](https://github.com/nauen/adventure_studio/actions/runs/53208683996/artifacts/18430095038),
[Notizbuchweg](https://github.com/nauen/adventure_studio/actions/runs/53208683996/artifacts/18428914306).
Alle zehn neuen Stimmen über die drei Wege im tatsächlichen Spiel
nachgewiesen; beide Schlussbilder stimmen in allen gemessenen Bildpunkten
einschließlich der unteren 56 Zeilen mit der gewählten Originaleinstellung
überein. [Aktuelles Professor-Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53208683996/artifacts/18429541721),
Projekt-SHA256 `d8d67c885bdee7385c8b108c3db4b36dd52c62ac95a52cbba0720b6e0147904c`,
Spiel-ZIP-SHA256 `2d13e586a78f00594a5d83c8998a9a37e6773d03ede9889c499310506016deae`.
Diese individuelle Autorenfassung ist in #1082 gemeinsam neu qualifiziert;
kein künstlerischer Gesamtvergleich.

**Abgenommen: Sternzeichen als eigenständiges, zusammenhängendes
vier Räume umfassendes Originaladventure (#1081).**
Das aus einer neuen Story angelegte Zweiraumprojekt wurde im regulären
Studio um Kartenarchiv und Wettersteg mit Originalgemälden (320×200 und
640×200), vier Hin-/Rückwegen, eigener Nebenfigur Jonas mit 28
Originalposen, zwei tragbaren Hinweisen und einem gemalten
Registriergerät mit tatsächlichem Zustandswechsel erweitert. Der normale
Story-Sync erhält bestehende Actors/Costumes und ergänzt neue nur dort,
wo sie fehlen. Eine neue vollständige Richtungsgarderobe lässt sich dem
gewählten Actor zuordnen, ohne Ego zu ersetzen; unbemalte neue
Raumvorlagen teilen den vorhandenen gemeinsamen Farbraum, ohne gemalte
Originale zu verändern. Eine separate importierte Geste wird im
Dialogeditor bei Bedarf in einem freien zusätzlichen nativen COST-Slot
gebunden, normale Sprechframes und ursprüngliche Gesten bleiben erhalten.
[Story-Freigabe](https://github.com/nauen/adventure_studio/actions/runs/53212282543/artifacts/18430462302),
[reguläre Weltgestaltung](https://github.com/nauen/adventure_studio/actions/runs/53214758240/artifacts/18431478842),
[Figur und Dialogbindung](https://github.com/nauen/adventure_studio/actions/runs/53217472961/artifacts/18432473795),
[Regie und sechs lokale Sprachaufnahmen](https://github.com/nauen/adventure_studio/actions/runs/53221332514/artifacts/18433373356),
[Auftritt aus der gemalten Tür](https://github.com/nauen/adventure_studio/actions/runs/53225932941/job/164827827355)
und [einheitliche Bedienleiste, normaler Save/Reopen und bytegleicher
Desktop-/Mobil-Export](https://github.com/nauen/adventure_studio/actions/runs/53227889041/job/164834094979).
Der [vollständige Spielweg in unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53229915923/job/164840736515)
prüft genau den exportierten ZIP aus diesem Studio-Durchlauf: 4 Fenna-Gesten,
11 Jonas-Positionen und 3 Laufbilder plus Stand (je 1,0 Bildübereinstimmung),
Hinweis ohne vorzeitiges Inventargeschenk, alle sechs tatsächlichen
Sprachzeilen, gemaltes Wetterrätsel und Messstreifen, hörbarer Originalsturm
nach der Quellschleife (1,0 gegen Originalaufnahme, andere Raumstücke
0,038–0,041), Rückwege, sichtbare Übergabegeste, Korrekturblatt und
Sternscheibe als gemeinsam notwendige Hinweise und Kometenfinale mit
lesbarem Abschluss und regulärem Ende. [Spiel- und
Editorprojekt](https://github.com/nauen/adventure_studio/actions/runs/53227889041/artifacts/18437261624)
· [native Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53229915923/artifacts/18437438270).
Projekt-SHA256 `361610fe475f186c62218a537974ad78b785b2bc7ecd655bd9247bdaab32f08e`,
Spiel-ZIP-SHA256 `ae78f15e186f883163f8fac30a3bc330d56ee3e8cdbef24026cf7a9574009f65`.
Produkt-Autorenabnahme auf `fea5045cc7aed8e7a1258bccda33e18b2cf4cacb`;
native Spiel-/Audioabnahme auf `fc996993cf1c0cc261421031fa1dea2663b9dbbf`
mit unverändertem Produktcode. Ein geführter vollständiger Spieltest ist
kein ungeführter Ersttest und keine künstlerische Vergleichsabnahme.

**Historische gemeinsame Releasekandidaten-Distribution (#1082, abgenommen).**
[Studio, Compiler-Setup und vier aktuelle Originalspiele herunterladen](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18438134887).
Vier unabhängige saubere Ubuntu-24.04-/Python-3.12-Installationen
verwendeten exakt dasselbe Wheel (SHA256 `361dc0982ce26e5a44672182587c3884ba4e2340ef14ba460c32425db250992b`),
Source-Snapshot `119bbbc3299bf989426cdf3ac99cd3a79ddd8ccb`.
Das Studio startete außerhalb des Checkouts ohne PYTHONPATH. Die echten
editierbaren Projekte wurden normal geöffnet, gespeichert, erneut
geöffnet und Desktop/Mobil bytegleich exportiert. Gegenüber den letzten
abgenommenen Einzelpaketen sind alle vier Projektdateien, Spiel-ZIPs
und sämtliche inneren nativen Dateien ebenfalls bytegleich. Die vollständigen
Spielwege wurden trotzdem erneut in unverändertem ScummVM ausgeführt.
[Alle Installationen und native Spielprüfungen](https://github.com/nauen/adventure_studio/actions/runs/53231301875).
Beide Distributionsmanifeste, alle vier Projekt-/Spiel-Manifeste,
tatsächlichen nativen JSON-Abnahmeberichte und Hashes der inneren
Spieldateien wurden separat geprüft. Äußeres Downloadarchiv-SHA256
`253c36cb04e61a9471e2d97905458d6b3d9c3fe8a76bdf10918ccbefab6c00b8`.

| Originalprojekt | Spiel und editierbares Studio-Projekt | Vollständige Spielabnahme |
| --- | --- | --- |
| Das Geheimnis des Leuchtturms | [Download](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18439355445) | [Rettung, Dialog, Stimmen, Brandung und Rätsel](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18439046481) |
| Der verschwundene Professor | [Download](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18439525187) | [Drei Ermittlungswege, beide Schlussbilder und Enden](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18439011038) |
| Notfall auf Station 7 | [Download](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18439515357) | [Normal und Escape aus demselben Kontrollspielstand](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18437829736) |
| Das letzte Sternzeichen | [Download](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18439510535) | [Vier Räume, Wetterrätsel, Figuren, Ton und Kometenfinale](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18437529982) |

[Installationsanleitung und Plattformgrenzen](acceptance/CLEAN_WHEEL_START_PLAN.md).
Die bereits qualifizierte #1079-Distribution bleibt historisch nachgewiesen.
Spielen nur mit ScummVM; lokales Studio-Setup auf Ubuntu mit Python 3.12,
venv, Git, Internet und sudo für Compiler-Abhängigkeiten. Kein
universeller oder Offline-Installer.

### Endliche Prüfung der acht normalen Autorenaufgaben

Die technische Pflichtabnahme bleibt **13/13, fünf Produktphasen**. An
den vier tatsächlich gestalteten, spielbaren Kapiteln sind nun auch die
acht zusammenhängenden Autorenaufgaben einzeln nachgewiesen. Ja bedeutet
hier ein implementierter regulärer Studio-Weg mit einem tatsächlich
bestandenen repräsentativen Praxistest; keine Behauptung über jede
Parameterkombination oder die künstlerische Gesamtqualität.

| Autorenaufgabe | Implementiert | Praktisch getestet | Konkreter Autoren- und Spielnachweis |
| --- | --- | --- | --- |
| Idee und neues Projekt | Ja | Ja | [Sternzeichen aus geprüfter neuer Story, ohne vorbereitete Projektvorlage](https://github.com/nauen/adventure_studio/actions/runs/53180091682/job/164681886411); Story-Erweiterung #1081 |
| Räume, Grafik, Laufwege | Ja | Ja | [Originale Räume, gemeinsame Palette, gemalte Hin-/Rückwege und Anlaufpunkte](https://github.com/nauen/adventure_studio/actions/runs/53214758240/artifacts/18431478842); fünf Leuchtturmräume |
| Figuren und Animation | Ja | Ja | [Eigenständige Nebenfigur und Dialoggeste im normalen Studio](https://github.com/nauen/adventure_studio/actions/runs/53217472961/artifacts/18432473795); [tatsächlicher Auftritt und mehrere Laufbilder](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18437529982) |
| Inventar und Rätsel | Ja | Ja | [Gemalte Zustände, tragbarer Hinweis und vollständige Rettung](https://github.com/nauen/adventure_studio/actions/runs/53075552768); [drei Ermittlungswege und zwei Entscheidungen](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18439011038) |
| Dialog und Sprachrollen | Ja | Ja | [Normale Rollenvertonung, Texte und direkt wählbare Antworten](https://github.com/nauen/adventure_studio/actions/runs/51843646806); [30 Professor-Sprachaufnahmen und Regie](https://github.com/nauen/adventure_studio/actions/runs/53208683996) |
| Ton, Effekte und Regie | Ja | Ja | [Gemalte Brandung](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18439046481), [Kamera, Actors, Musik, Skip und Kontrollspielstand](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18437829736), [Sturm über Quellschleife](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18437529982) |
| Speichern, Wiederöffnen, Export | Ja | Ja | [Vier saubere aktuelle Installationen, exakt gleiche Projekte, Desktop-/Mobil-ZIPs](https://github.com/nauen/adventure_studio/actions/runs/53231301875) |
| Vollständiges natives Spielen und Verteilen | Ja | Ja | [Gemeinsame Distribution](https://github.com/nauen/adventure_studio/actions/runs/53231301875/artifacts/18438134887) und die vier vollständigen Stock-ScummVM-Spielbelege oben |

Kein fehlender **Grundablauf** festgestellt, keine neue Variantenliste.
Die Prüfung belegt den normalen Weg zur verwendeten Qualität, nicht
dass ein unabhängiger Autor ohne Anleitung gleich schnell arbeitet.
Vier gestaltete Kapitel sind nicht bereits vier kommerzielle Vollspiele.

**Abgenommen: gemeinsame Spielpräsentation im normalen Studio (#1083).**
Im tatsächlichen Sternzeichen werden die fünf nativen Bedienleistenfarben einmal
aus einer gewählten vorhandenen Farbvorlage übernommen und beim Betreten
jedes Raums angewendet, auch bei einer neuen Story-Szene. Die vier
identischen reinen lokalen Farbabläufe wurden mit ausdrücklicher Auswahl
durch die gemeinsame Vorgabe ersetzt. Abweichende lokale Abläufe können
die Vorgabe weiterhin ändern. Die deutschen Wörter der Aktionszeile
und automatisch erzeugte Rückwegtexte sind im selben Projekt editierbar;
Objektnamen und Beschreibungen von Vorwärtspassagen sind im regulären
Rätsel-Editor von ihrer Erfolgsmeldung getrennt. Damit steht tatsächlich
„Nutze Kurbel mit Kuppeltuer“ statt der Erfolgsmeldung in der Aktionszeile.
Alle übrigen Raumgrafiken, Klickziele, Rätsel, Actors, Stimmen, Musik und
Abläufe blieben unverändert. Vier ältere Originalprojekte ohne diese
ausdrücklich gewählte neue Vorgabe lassen sich ohne Änderung bytegleich
speichern. [Modell-, Browser- und komplette native Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53236865753)
auf `b3d0c9613ab2a217187870fa5a809010053ce9b1`: drei echte Portalnamen bearbeitet,
die vier redundanten Farbcues entfernt, normal gespeichert und mobil
wieder geöffnet; Desktop-/Mobil-ZIPs bytegleich. Vollständiger Spielweg
in unverändertem ScummVM, originale Figuren und Töne und gemaltes
Wetterrätsel, sichtbare deutsche Aktionszeilen und Rückwege.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53236865753/artifacts/18441216391)
· [Studio- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53236865753/artifacts/18440388775).
Projekt-SHA256 `5306bad5577e15bac85a308a4ad15e0bf862f5b9837b062571472c90beeb2287`;
Spiel-ZIP-SHA256 `4acc9f7d570d237b52a0f4682f1b99c888bbbf6503cc339d90f235c3d9fa12ba`.
Diese jüngere individuelle Sternzeichen-Fassung ist nicht bereits Teil
der abgenommenen gemeinsamen #1082-Distribution.

**Abgenommen: direkter Bildauftrag im normalen Studio und
Meridiankammer (#1084).** Der vorherige manuelle Umweg über kopierte
Aufträge und separate Uploads entfällt: ein ausgewählter Story-Raum,
Inventargegenstand oder gemalter Rätselzustand kann mit ausdrücklicher
Freigabe als Original-PNG angefragt werden. Bei Rätselzuständen wird
zusätzlich die sichtbare tatsächliche Raumreferenz übermittelt.
Nur eine angeforderte Ausgabe, keine automatischen Aufrufe beim
Speichern oder Export und keine automatische Wiederholung einer
gegebenenfalls kostenpflichtigen Anfrage. Das Ergebnis ist ein
ungeprüfter Entwurf; bestehende native Vorschau und Bildfreigabe
übernehmen erst nach bewusster Überprüfung. Original-, Auftrags- und
ggf. Referenzhash sichern die Herkunft. Manuelle Original-PNG-Importe
bleiben verfügbar. Der optionale OpenAI-Images-Anbieter verwendet
`OPENAI_API_KEY` und das separat installierbare `[ai]`-Paket;
`ADVENTURE_STUDIO_IMAGE_MODEL` erlaubt die Auswahl eines zugänglichen
Bildmodells. API-Kosten/Übertragung werden vor dem Klick ausdrücklich
angezeigt. Kein API-Schlüssel im Projekt. [Images-API-Dokumentation](https://developers.openai.com/api/docs/guides/image-generation).

Der SDK-Vertrag wurde ohne Netz über eine lokale Transportantwort
geprüft. Drei tatsächlich mit ImageGen erzeugte Original-PNGs
(Meridiankammer, Polaris-Okular, gemalte Schranköffnung) wurden über
einen lokalen Anbieter-Prüfadapter im normalen Studio angefragt und
unverändert zur echten Vorschau/Freigabe übernommen; das Generieren
allein änderte die gespeicherte Story nicht. **Kein Live-API-Aufruf
oder kostenpflichtiger Anbieter-Nachweis.**
[Reguläre ursprüngliche Autorenbelege](https://github.com/nauen/adventure_studio/actions/runs/53239603510/artifacts/18442107438) auf
`0c63c90363ce3b90e6b8b6e3ab8d7c1b138b5d78`,
aus dem exakt akzeptierten #1083-Sternzeichen. Die Studio-Erweiterung
war gespeichert; der erste native Export zeigte einen realen
COST-Farbkonflikt durch ein zusätzliches tragbares Objekt. Neue
Objektgrafiken schützen deshalb die vom tatsächlichen nativen
Kostümexport benötigten RGB-Plätze und die gemeinsamen dynamischen
Bedienleistenfarben. Dieselbe Originalgrafik wurde im normalen
Studio erneut geprüft und übernommen, ohne übrige Raumgrafiken,
Figuren, Ton oder Abläufe zu ändern. Keine künstliche Palettegrenze,
vorhandene Farben bei tatsächlicher Übereinstimmung bleiben verwendbar.
[Abschließende Studio-/Native-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53242422537) auf
`ff015f85989a171c6861e06cc3ede6a2f1b4b580`, normales Speichern/Wiederöffnen und
bytegleicher Desktop-/Mobil-ZIP. In unverändertem ScummVM: fünf
begehbare Originalräume, sichtbare gemalte Treppe hinter dem Schrank,
wiederholte Raumkulisse, gesperrtes Teleskop trotz zweier Hinweise
ohne Okular, sichtbarer Besitz des Okulars, Rückweg mit offener Treppe,
vollständiges Kometenfinale; bisherige Dialogstimmen, Figurenbewegung,
Wettereffekt und Rätsel erhalten.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53242422537/artifacts/18443322193)
· [Studio- und Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53242422537/artifacts/18442808638).
Projekt-SHA256 `b1ba101fa30607ea197511f22a1d93acc38b845cdb4471a305aefc93618b6000`;
Spiel-ZIP-SHA256 `9963005c268b5407244f494725a2954efe6931ef051b110c7b72dd04ce0fdfb6`.
Diese frühere fünf Räume umfassende individuelle Sternzeichen-Fassung
ist noch nicht Teil der gemeinsamen #1082-Distribution.

**Abgenommen: direkte Originalfiguren im normalen Figureneditor (#1085).**
Aus gewählter Story-Rolle und Gestaltungsbeschreibung entstehen sichtbare
Aufträge für ein konsistentes Lauf- und Sprech-/Gestenraster. Jeder
Anbieteraufruf braucht eine eigene ausdrückliche Freigabe. Der zweite
Auftrag zeigt und verwendet genau den ersten Original-Laufbogen als
Referenz; kein automatischer Aufruf oder Übernahme. Der reguläre
Figureneditor prüft beide Bögen und die tatsächlichen nativen Posen vor
Übernahme. Die Herkunft der Originalbögen bleibt gespeichert; manuelle
PNG-Importe und bestehende Bindungen bleiben erhalten. Zwei originale
ImageGen-PNGs wurden als lokale Anbieterantwort im normalen Browser
angefragt; die gespeicherte Story blieb vor Übernahme bytegleich.
[Erster Autorenlauf](https://github.com/nauen/adventure_studio/actions/runs/53245154448/artifacts/18445220114).
Die tatsächlich gesicherte Dialogbindung wurde im nächsten
[Autorenlauf](https://github.com/nauen/adventure_studio/actions/runs/53246185157/artifacts/18443569523)
abgenommen. Der Hintergrundablauf-Editor zeigt nun ausdrücklich an, wann
ein neuer Entwurf bereit ist. Kein kostenpflichtiger Live-Aufruf behauptet.

Aus dem exakt akzeptierten #1084-Projekt wurde Ruth als neue Figur in
der Meridiankammer autoriert: 28 native Originalposen, eigenständiger
Lauf und sichtbare Geste, passend gebundener Dialog, neue fünf lokal
synthetisierte Sprachzeilen (Ruth drei, Ego zwei). In unverändertem
ScummVM wurden vier Bewegungsbilder und elf Positionen wahrgenommen,
der Hinweis gibt kein Okular, die Antwort mit Jonas' Korrekturblatt
löst die sichtbare, hörbare Übergabe aus; das Okular wird fürs Finale
benötigt. Alle bisherigen fünf Raumgrafiken, Figuren, Töne, Dialoge,
Rückwege und das vollständige Kometenfinale bleiben erhalten.
[Normale Studio-/Native-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53247238757) auf `dc24b5b5f7efe751d5f2395353183f1e91758073`,
Speichern/Wiederöffnen und bytegleiche Desktop-/Mobil-ZIPs.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53247238757/artifacts/18445671350)
· [Studio-/Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53247238757/artifacts/18445706283).
Projekt-SHA256 `9bd6580b023ca6b68cb58e226c1bdd4c8d44e2f32210aa0de9c4560363b2eea4`;
Spiel-ZIP-SHA256 `fd26fdd5abe651d12cc7d3b0d54a5ee46f9ef20a494a8cb276e8b4a3582072c7`.
Diese aktuelle individuelle Sternzeichen-Fassung ist nicht bereits Teil
der gemeinsamen #1082-Distribution.

**Abgenommen: Originalton unmittelbar im Studio vorbereiten (#1086).**
Ein Original-PCM-WAV lässt sich im normalen Toneditor gezielt in einem Raum
prüfen und lokal durch FFmpeg in native 20-kHz-/8-Bit-Mono-PCM-VOC-Daten
umwandeln. Die Vorschau enthält die tatsächliche 15-Sekunden-Tonfassung;
bewusstes Ersetzen einer vorhandenen Sound-ID erhält sämtliche Bindungen.
Keine externe Übertragung, keine automatische Übernahme, keine neue
Projekt-Schemaanforderung. Der neue originale Meridianton (44,1 kHz, Stereo)
wurde im normalen Studio aus dem exakt akzeptierten #1085-Projekt geprüft,
übernommen, gespeichert und mobil erneut geöffnet. Alle übrigen Projektdaten
blieben unverändert; die Desktop-/Mobil-ZIPs sind bytegleich.
[Normaler Autoren- und vollständiger nativer Spieltest](https://github.com/nauen/adventure_studio/actions/runs/53249344844)
auf `76067af387f04f58a1df60fce71948cda9d0d309`: ScummVM erkannte den
eigenständigen Meridianton nach Ablauf des Originalclips (0,966 Übereinstimmung),
den Archivton beim Rückweg (1,0; Meridianton 0,158), alle bisherigen
Spielschritte sowie das vollständige Kometenfinale.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53249344844/artifacts/18446750882)
· [Studio- und native Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53249344844/artifacts/18445469441).
Projekt-SHA256 `7f39a40fcb3a0d4b4de126e77d5f2373a0b7200fde0f5d30fd84772f38fff8f5`;
Spiel-ZIP-SHA256 `88d122c7c61cf8489e343a41593645507f223ad590888b743995479c9c414d2c`.

**Abgenommen: gemeinsame aktuelle Distribution mit vier Originalkapiteln (#1087).**
[Vier unabhängige saubere installierte Studio-Roundtrips und vollständige
Stock-ScummVM-Spielwege](https://github.com/nauen/adventure_studio/actions/runs/53250912819) aus dem exakt gleichen
Wheel/Compilerprofil: Leuchtturm, Professor (alle drei Ermittlungswege
und beide Enden), Station 7 (Normal-/Escape-Schluss), Sternzeichen in
der aktuellen fünf Räume umfassenden Fassung mit Ruth und eigenständigem
Meridianton. Alle vier Projektdateien, Spiel-ZIPs und inneren nativen Dateien
stimmen mit den akzeptierten Vorgängerfassungen bytegleich überein;
Desktop-/Mobil-ZIPs ebenfalls bytegleich. Lokaler WAV-Grundtest im
installierten Wheel bestanden. [Ein gemeinsamer Download mit Studio und
allen vier Spielen](https://github.com/nauen/adventure_studio/actions/runs/53250912819/artifacts/18446369015)
enthält auch die editierbaren Projekte, beide geprüften Manifeste und
spoilerfreie Start-/Spieltest-Hinweise. [Installation und Einzelbelege](acceptance/CLEAN_WHEEL_START_PLAN.md).
Wheel-SHA256 `38070ba79fcfce963c2d76d4bf3cfa1a3c33478407b31dd3808b836cb5e20bf1`;
Archiv-SHA256 `370c2ac6aad46d2ae54c68bc138c9082c81cd3fb6455494a89fd847042395a3d`.
Technische Requalifikation, kein unabhängiger ungeführter Ersttest.

**Abgenommen: echte mehrkapitelige Handlung im normalen Studio (#1088).**
Ein bestehendes Inventar-Spielziel lässt sich unter Szenen mit einem neuen
Handlungskapitel, eigener Belohnung, Zugang und neuem Ziel gemeinsam prüfen
und übernehmen. Aus dem exakt akzeptierten fünf Räume umfassenden
Sternzeichen (#1086) entstand „Das Licht im Tal“: zwei neue originale Räume
(Funkzentrale und 640-Pixel-Maschinenraum), Sternplatte, sichtbar öffnende
Funkluke, sichtbare Sicherung und Funkgerät-Zustand. Der Kometenmoment
bleibt als erstes erreichtes Ziel bestehen, die Sternplatte öffnet erst
danach die Luke. Das Funkgerät verlangt zusätzlich die Sicherung aus dem
Maschinenraum. Bestehende Bilder, Figuren, Dialoge und Töne erhalten.
Die [früheren normalen Autoren-Checkpoints](https://github.com/nauen/adventure_studio/actions/runs/53253943311/artifacts/18446929558)
und [Originalraum-/Objektübernahmen](https://github.com/nauen/adventure_studio/actions/runs/53255378336/artifacts/18449331928)
wurden im [abschließenden Browser-/Native-Lauf](https://github.com/nauen/adventure_studio/actions/runs/53257685535)
auf `2e4319219d09a0f011c4de893253295af6f7be51` aus dem exakt geprüften
Speicherstand fortgeführt. Save/Reopen und Desktop-/Mobil-ZIP bytegleich,
unverändertes ScummVM durch beide Kapitel bis zur Rettungsbestätigung;
Sperre vor dem Kometen, Inventarübernahme, fehlende Sicherung, begehbares
Panorama, Raumklangwechsel und beide Erfolgszustände nachgewiesen.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53257685535/artifacts/18450350672)
· [Studio-/Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53257685535/artifacts/18450630649).
Projekt-SHA256 `a33e4f0c21124965223f843a01df779d5ab478ee1c4d19c2b4a22f78431c2ed4`;
Spiel-ZIP-SHA256 `961447699fb28df2b8368fa8b18b80d8dab5b4832a04d549d816a08ee59e8074`.
Die gemeinsame #1087-Distribution bleibt der Stand vor Kapitel 2.

**Abgenommen: Kapitelbelohnung und Rettung als ursprüngliche Regie im Studio (#1089).**
Der normale Interaktionseditor bietet „Story-Rätselbelohnung inszenieren“:
das tatsächliche Rätsel, Inventarvoraussetzungen und erhaltene Belohnung
werden angezeigt; eine neue Regie beginnt mit einer Sprechzeile oder die
vorhandene wird geöffnet, ohne die Story-Regel zu ersetzen. Die vorhandenen
Regieblock-, Originalbild- und Rollenstimmwerkzeuge wurden weiterverwendet.
In Sternzeichen aus dem exakt abgenommenen #1088-Projekt wurde der
Kometenfund mit einer gemalten Notsignal-Einstellung und Maras vertonter
Wegweisung, die Funkrettung mit Maras vertonter Reaktion und einer
Originaleinstellung der sicher ausgestiegenen Passagiere inszeniert.
[Normale Studio-/ScummVM-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53260473109)
auf `a6c385a54eceba6b9e1ba8f3c3566e1342092422`:
beide Vollbildeinstellungen in exakt der gespeicherten nativen Palette
(je 1,0 Bildübereinstimmung), beide tatsächlichen neuen lokalen Sprachaufnahmen,
unveränderte Rätselbedingungen, Belohnung, Räume, Figuren, Töne sowie
vollständiges zweites Kapitel bis zum Spielende. Projekt und Desktop-/Mobil-ZIPs
bytegleich; beide Artefakte und tatsächlich gespielte innere Dateien geprüft.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53260473109/artifacts/18450233541)
· [Studio-/Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53260473109/artifacts/18450996929).
Projekt-SHA256 `e9d2420ef91e0967c683fa1a89844ceb94c568055be320847ddb4cd60334c257`;
Spiel-ZIP-SHA256 `65a0dba09394c0332c83a627203e9f2a79bb45e3aab1285686b4e975837c58be`.
Keine behauptete unabhängige Erstabnahme, kein kostenpflichtiger Live-Aufruf.

**Historische gemeinsame Distribution mit Apple-Silicon-Start (#1090).**
[Ein gemeinsamer Download mit Studio, vier Originalspielen und editierbaren
Projekten](https://github.com/nauen/adventure_studio/actions/runs/53265316547/artifacts/18453260534).
Normaler Start aus dem entpackten Archiv mit `bash Start-Studio.sh` unter
Ubuntu 24.04 und macOS 15 Apple Silicon; Wheel und Start-/Compilerdateien
werden geprüft, lokal isoliert installiert und das verwaltete ABI-Profil
wiederverwendet. Kein fremdes Compilerprofil wird ersetzt. Gleiche
Wheel-/Compiler-/Quellfassung auf beiden Plattformen
(`027d81e496e762e071769ceb6662ad0b5f52305c`).
[Vier reguläre Linux-Installationen und vollständige Spielwege in
unverändertem ScummVM](https://github.com/nauen/adventure_studio/actions/runs/53263273795)
inklusive aktuellem Sternzeichen mit beiden Kapiteln, sieben Räumen, zwei
originalen Vollbildeinstellungen und Stimmen: alle Projektdateien,
Desktop-/Mobil-ZIPs und inneren nativen Dateien bytegleich mit den
akzeptierten Vorlagen. Mac startete dieselbe Distribution, alle drei
Compilerprogramme scc/sld/cost sind native ARM64-Programme. Die tatsächlichen
Desktop-/Mobil-ZIPs und Projektdateien stimmen exakt mit dem Linux-Spiel
überein. Nach einem Testimport-Fehler ohne Produktänderung wurden diese
geprüften Checkpoints erhalten: [gezielte Mac-Autorenbearbeitung und
gemeinsame Paketprüfung](https://github.com/nauen/adventure_studio/actions/runs/53265316547)
auf `bd1f7197e45dd082a70daefbea3ffb44671fe5bf` belegen echten geänderten
Rätseltitel, Speichern, mobiles Wiederöffnen, Export der gesonderten Kopie
und erneute Prüfung des bereits installierten Compilers.
[Mac-Belege](https://github.com/nauen/adventure_studio/actions/runs/53265316547/artifacts/18451479144)
· [Startanleitung](acceptance/CLEAN_WHEEL_START_PLAN.md).
Beide Distributionsmanifeste, alle acht tatsächlich gespielten
End-/Wegbelege, vier Projekt-/Spiel-/native Dateisätze und Mac-Kopie
unabhängig geprüft. Wheel-SHA256 `f3097289734b4d3d239236ea4f6daa75db839e62918113ad049656cbe12e0f58`;
Archiv-SHA256 `b9e82b26828fbfbffd9e5821584f126f89599efca3f0d4fc008ae6c90d30c5a8`.
Mac-Exportvergleich, kein Mac-ScummVM-Spieltest, kein universeller
oder Offline-Installer. Ungeführter Ersttest bleibt getrennt.

**Abgenommen: inszeniertes Spielende ohne Regieverlust weiterführen (#1091).**
Der normale Story-Kapitelanschluss erhält die bisherige lokale
Inventar-Schlussregie als geschützte Zwischenhandlung mit ursprünglicher
Use-Regel; nur das bisherige terminale Spielende wird an das neue Ziel
verlagert. Ein andersartiger Zielwechsel bleibt gesperrt, statt Regie zu
verwerfen. Aus dem exakt abgenommenen #1089/#1090-Projekt entstand
„Vaters Vermächtnis“: nach der hör- und sichtbaren Gondelrettung übergibt
das Funkpult den Archivschlüssel, damit der gemalte Archivgang hinter dem
Maschinenraum geöffnet und Vaters Sternbuch im originalen Morgenarchiv
gefunden werden kann. Acht Räume, drei Handlungskapitel, neue gemalte
Objektzustände, lokaler Raumton und zwei neue lokale Sprachaufnahmen.
[Normale Kapitel-, Raum-, Objekt-, Ton- und Regieautorierung](https://github.com/nauen/adventure_studio/actions/runs/53268194191/artifacts/18454211699)
bis zum gespeicherten Checkpoint `c523673e6f6e245fd367a49aa324a44a96c7dc74a5cf92bb2499872d3145c802`.
Nach einer sichtbaren Rücksetzung des Sprechtextfeldes bei der
Aussprachekorrektur zeigt das Speichern den tatsächlich übernommenen
Sprechtext an. [Abschließende Studio-/ScummVM-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/53270951630)
auf `bb7f85a44b2b919ff7f1826f86ac146a8ae18e71`: genau diesen
Browser-Speicherstand weiterbearbeitet, beide Stimmen zugeordnet,
Desktop-/Mobilprojekt und ZIP bytegleich. In unverändertem ScummVM
sind alle drei Kapitel einschließlich beider früheren Kinoeinstellungen
(je 1,0 Bildübereinstimmung), alter und neuer Stimmen, gesperrtem
Archivgang vor Rettung, sichtbarer Belohnung, gemalter Türöffnung,
Morgenarchiv-Raumton, Rückweg und sichtbarem Sternbuch-Ende bestanden.
Beide Artefakte, beide Projekt-/ZIP-Fassungen und die tatsächlich
gespielten nativen Dateien einschließlich Sprachbank geprüft.
[Spiel und editierbares Studio-Projekt](https://github.com/nauen/adventure_studio/actions/runs/53270951630/artifacts/18454254043)
· [Studio-/Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53270951630/artifacts/18455371260).
Projekt-SHA256 `460db86983ef8e1190c851b0d8196658ecba3071e9aa404be76de5f221ca3d52`;
Spiel-ZIP-SHA256 `355c9febe4ce3c46e1ce844ed7bb45cb3c56738f840fe06475782375aa7ac00c`.
Die historische #1090-Distribution enthält den früheren zweikapiteligen
Stand; #1092 enthält diese aktuelle Fassung. Kein neuer Opcode-Umfang, kein ungeführter Ersttest behauptet.

**Historisch abgenommen: Gesamtpaket und Spieler-Save/Load (#1092).**
[Gemeinsamer Download mit Studio, Compiler-Setup, vier Originalspielen
und editierbaren Projekten](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456965947).
[Alle sieben Jobs der aktuellen Distribution](https://github.com/nauen/adventure_studio/actions/runs/53273398603)
auf `2143c17671cdef0b78c3e2d6757748411492b08b` grün: Wheel,
vier unabhängige saubere Ubuntu-Starts mit tatsächlichem normalen
Projekt-/Desktop-/Mobil-Export, vollständige Spielpfade in unverändertem
ScummVM 2.8.0, Apple-Silicon-Start und echte separate Autorenkopie,
gemeinsame Verpackung. Alle vier Projektdateien, Spiel-ZIPs und inneren
nativen Dateien einschließlich Sprachbank entsprechen bytegleich den
akzeptierten Originalen und tatsächlich gespielten Dateien.
Auf Apple Silicon native ARM64-Compilerprogramme, identische ursprüngliche
Desktop-/Mobil-/Linux-Exporte und bearbeiteter Sternbuch-Rätseltitel
in gesonderter Kopie, erneut geöffnet und exportiert.
[Mac-Belege](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18455698820)
· [Mac-Bericht](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456341537).
In Sternzeichen nach der hör- und sichtbaren Rettung über das echte
ScummVM-Menü gespeichert, Prozess vollständig beendet und neu gestartet,
Slot 1 geladen: gelöster Funkzustand und acht Inventargegenstände erhalten,
Archivschlüssel erneut angesehen, vollständiger sichtbarer Hinweis in
drei Zeilen innerhalb des Bildes, Archivgang geöffnet, Morgenarchiv,
Rückweg, Sternbuch-Ende und Stimme erreicht. Tatsächlicher Spielstand
`8fab2974007fa935861403ad75879fd828fde53b41fc81fa9faac5318f640959`
und [Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53273398603/artifacts/18456481741) unabhängig geprüft.
Beide Manifeste, alle acht tatsächlichen End-/Wegbelege, vier genaue
Dateisätze, Mac-Kopie und nativer Spielstand verifiziert.
Wheel-SHA256 `641e27858c3318d27ef3bf522e519d873002ade93f6ee84bf41ca4206def4b85`;
Archiv-SHA256 `5095f16bfe6cb8a7c7244f83826ab9a401d88c05aa7ebf5860ce56728abf0857`.
[Installation und Einzelbelege](acceptance/CLEAN_WHEEL_START_PLAN.md).
Mac-Exportvergleich, kein Mac-ScummVM-Spieltest, kein universeller
oder Offline-Installer. Kein neu implementierter Opcode und kein
ungeführter kreativer Ersttest behauptet.

**Gesamtstand des vereinbarten technischen Produktscopes:** fünf
Produktphasen mit 13/13 Pflichtabnahmen und acht von acht grundlegenden
normalen Autorenaufgaben repräsentativ belegt. Die zusammenhängenden
aktuellen vier Originalspiele und deren editierbare Projekte sind
verteilt und technisch spielbar. Beim abschließenden begrenzten
Autoren-/Spieler-/Distributionsdurchlauf wurde kein weiterer blockierender
Grundablauf festgestellt. Arbeitsstand technisch abgenommen; keine
künstliche nächste PR-Nummer, Kapitelanzahl oder Variantenmatrix.
**Danach:** echte Rückmeldung aus einem ungeführten Erstdurchlauf;
konkret beobachtete Fehler oder Creative-Workflow-Lücken gezielt beheben,
nicht die bereits bestandenen Pflichtabnahmen pauschal wieder öffnen.
Die gestalterischen Referenzspiele sind keine vier kommerziellen
Vollspiele und ein technischer Lauf belegt nicht das Übertreffen der
Klassiker.

**Nutzer-Ersttest vom 02.01.2027, 13:43 UTC – konkrete offene Abnahme.**
Der Nutzer hat alle vier ausgelieferten #1092-Spiele selbst ausprobiert
und die Grafiken ausdrücklich gelobt. Die technischen Pflichtabnahmen
bleiben als Regressionsbasis erhalten; der echte Spieltest zeigt
folgende zusammenhängende Qualitäts-/Bedienblocker. Diese sind endlich
zu schließen, nicht als neue Variantenmatrix zu behandeln:

| Spiel | Konkrete Nutzerbeobachtung | Abnahmeziel |
| --- | --- | --- |
| Station 7 | Schweben vom Roboter zur erhöhten Türebene, Figurengröße/Fußpunkt am Tisch, nach Ersatzmodul unklarer nächster Schritt | Gemalte Treppen und physisch passende verbundene Laufbereiche, stimmige Figurengröße, hör- und lesbarer Hinweis auf den tatsächlichen Einsatz des Kühlmoduls, vollständige Rettung |
| Sternzeichen | Unpassender Maßstab/Anlaufpunkt, gemischte Sprache, fehlende Stimmen und Hintergrundanimation, unlogische Sternplatte als Türschlüssel, Kurbel am Archivgang ohne Reaktion, Sicherung unklar | Gemalte Szenen und glaubwürdige Laufpunkte, gemeinsamer Ausgangspunkt aller Bildzustände, sichtbare gezielte Animation, verständliche deutsche Rückmeldungen/Vertonung, Kurbel öffnet physische Funkluke und Ersatzsicherung wird tatsächlich am Funkgerät eingesetzt, vorhandene Regie/Ende erhalten |
| Professor | Dissonantes Geklimper, Tür „Labor erreicht“, Figur geht hin ohne einzutreten | Zusammenhängende originale Musik, verständliche Türnamen, hör-/lesbare gesperrte Türreaktion mit tatsächlicher Voraussetzung; alle drei Wege und beide Enden erhalten |
| Leuchtturm | Brandung nur links, Dialog links abgeschnitten, Inventarbilder mit Raumhintergrund, Laufwege und Größen | Bereits gemalte Brandung rechts mit gleichem Zyklus animieren, Dialoge im sichtbaren Kamerabereich direkt auswählbar, transparente originale Inventarsymbole, glaubwürdige Wege und Perspektive; Rettung erhalten |

## Spielerfeedback-Paket (#1093): konkreter Stand

Die vier tatsächlichen
#1092-Projekte sind die Ausgangspunkte der regulären Studio-Bearbeitung.
Gemeinsame Werkzeuge: gemalte Palettenzyklen an Bildpixeln prüfen/übernehmen,
freigestellte native Bildflächen und alle Objektbild-Anlaufpunkte gemeinsam
bearbeiten, proportionale Kostümgröße mit erhaltenen Animationen, explizite
verbundene Laufbereiche, kameraunabhängige direkt auswählbare Dialoge,
deutsche Aktions-/Objektrückmeldungen optional in der vorhandenen Rollenstimme
vertonen, echte Inventar-/Rätselquellen ändern, bei verweigertem Zugang
eine gezielte Rückmeldung statt schweigender Blockade. Kein zusätzlicher
Opcode-Scope, keine Exportdateien nachträglich repariert.

| Spiel | Tatsächlicher Korrektur- und Abnahmestand | Nachweis |
| --- | --- | --- |
| Station 7 | Abgenommen: zwei gemalte Treppen und vier verbundene Laufbereiche, tatsächlich auf der Treppe laufende Figur, Tischzone/Fußpunkte und Perspektive, 52-Pixel-Hauptfigur; hör- und lesbarer konkreter Kühlschritt nach eingesetztem Ersatzmodul. Reparatur, Inventar, identischer Kontrollspielstand, Normal- und Escape-Evakuierung erhalten (zwei Abläufe desselben Endes). | [Projekt und Spiel](https://github.com/nauen/adventure_studio/actions/runs/53316296562/artifacts/18473667370) · [echte Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53316296562/artifacts/18473288391) |
| Sternzeichen | Abgenommen: acht gemeinsame Anlaufpunkte und SCAL-Perspektiven, vier proportional vergrößerte Figuren, 45 neue Sprechzeilen bei 15 erhaltenen Aufnahmen; Kurbel statt Sternplatte öffnet Funkluke, tatsächliche Ersatzsicherung im Funkgerät eingesetzt und verbraucht, falsches Werkzeug hör- und lesbar beantwortet. Gemalte Animation sichtbar am Wettersteg links/rechts (2390/2299 Pixel), Funkfenster (978), Morgenlicht (1110); alle drei Kapitel, beide Kinoeinstellungen und echter Save/Neustart erhalten. | [Projekt und Spiel](https://github.com/nauen/adventure_studio/actions/runs/53316295800/artifacts/18473579022) · [echte Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53316295800/artifacts/18473269921) |
| Professor | Abgenommen: richtige Türnamen und verständliche gesprochene Voraussetzung bei gesperrtem Laborzugang; vier neue zusammenhängende Originalmusikstücke, fünf zusätzliche Sprechzeilen und 30 erhaltene Aufnahmen. Archiv-, Foto- und Notizbuchweg und beide unterschiedlichen Enden im echten Spiel erreicht; Archivweg aus demselben nativen Kontrollspielstand in beiden Enden abgeschlossen. | [Projekt und Spiel](https://github.com/nauen/adventure_studio/actions/runs/53309161940/artifacts/18471835525) · [echte Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53309161940/artifacts/18471213454) |
| Leuchtturm | Abgenommen: beidseitige gemalte Brandung, transparente Originalinventarbilder, direkt anklickbare Dialoge im horizontal verschobenen Hafen, verbundene Bodenbereiche, gemeinsame Anlaufpunkte, Perspektive. Exakt gespeichertes Projekt und Desktop-/Mobil-ZIP; beiderseits bewegte gemalte Brandung im echten Spiel (740/938 Pixel), direkt ausgewählte Dialogzeilen bei Kameraursprung 104, transparentes Schlüsselbild und komplette Rettung mit altem falschem Signal, Ton und Stimmen bestanden. | [Projekt und Spiel](https://github.com/nauen/adventure_studio/actions/runs/53323603694/artifacts/18477100219) · [echte Spielbelege](https://github.com/nauen/adventure_studio/actions/runs/53323603694/artifacts/18476293443) |

Projekt-/Spiel-ZIP-SHA256 der tatsächlichen Autorenexporte:
Station 7 `563f5d96468a998198542c7240426a592325fa063520e6106a0a26a956199640` /
`345abf212fa0a761600b828a56efaedf967d0de3752cffb7f3f7da12abb65a00`;
Sternzeichen `e3a66a7f3a3a903fd117d7f01278c3d9502ed3ce975dc0daa4498fd81dc6ce6b` /
`a5ea55b1a978745476e3a44563ac70947cf8a4ef8c988fac033159b7b34441d4`;
Professor `52319086d2e8c00170110bf78a01434335cc6d608a1879b565dd033ef1222d98` /
`b0a6695e5216c2d7db0340cef97adeaae0f6bf8cdab5e47c27029b6d4c5d6c4f`;
Leuchtturm `112732a5f654f9ebfc6684cfeac43bc45fd6983fcd33ee7a294693f9995d0914` /
`d15d2f3b9b38946e5c93719ccd80435094b2d0d0a8c02eccf0544f53e555242c`.

**Abgenommen: gemeinsame #1093-Distribution.** [Download](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18477843835) ·
[abschließender Recovery-Lauf](https://github.com/nauen/adventure_studio/actions/runs/53329152439) · [Mac-Bericht](https://github.com/nauen/adventure_studio/actions/runs/53329152439/artifacts/18478062464).
Auf Ubuntu vier unabhängige installierte normale Studio-Exportprüfungen
mit demselben Wheel und identischen Projekt-/Spielbytes: [Leuchtturm](https://github.com/nauen/adventure_studio/actions/runs/53325612496/job/165144357739) · [Professor](https://github.com/nauen/adventure_studio/actions/runs/53325612496/job/165144357744) · [Station 7](https://github.com/nauen/adventure_studio/actions/runs/53325612496/job/165144357686) · [Sternzeichen](https://github.com/nauen/adventure_studio/actions/runs/53325612496/job/165144357712).
Die zugehörigen vollständigen nativen Spielbelege sind an die tatsächlich
extrahierten Dateien gebunden; wegen Bytegleichheit kein erneuter Spieltest.
Beim Mac-Start scheiterte zunächst die lokale Gradio-Erreichbarkeitsprüfung;
der private Launcher setzt nun beide Proxy-Ausnahmelisten für Loopback
und erhält die externen Ausnahmen. In der Recovery wurden nur der
Launcher, dessen Eingangsmanifest und Herkunftsnachweis aktualisiert, das
bereits qualifizierte Wheel und alle vier Spiel-/Projekt-/Belegbytes unverändert
übernommen. Reales Apple-Silicon-Setup mit nativen ARM64-Compilerprogrammen,
identischer Sternzeichen-Ausgabe, normalem Desktop-/Mobil-Speichern und
separater Autorenänderung nach erneutem Öffnen/exportieren abgenommen.
Wheel-SHA256 `c4a3ac71a5a54b3e5aa8aefc2f4e0dcaa479861e33bfbb113467083de12e9e81`, Wheel-Quellstand
`498e750cdfc357db155097675e3ece492a161465`; korrigierter Launcher
`302403704706aba3a05aa6a40143521a7ffc1fb0`, Launcher-SHA256
`cffbb7c574f51d2d533a016e5d63cc48ffa853f3c14e28510c2f4f48c736a29b`.
Downloadarchiv-SHA256 `1c9472af06caf9f074a591413a17603d46db6d7aae314e37cdc481ab1cc9c1cd`.

**Nächstes Paket:** erneuter Nutzer-Spieltest der vier korrigierten Spiele
und verbliebene konkrete Creative-Workflow-Lücken. Keine neue Detail-
oder Variantenmatrix; die technische Abnahme bleibt Regressionsbasis.

### Offen

- Kreatives Ziel: die Adventure-Klassiker Monkey Island und Indiana Jones 4
  an Spielgestaltung, Grafik, Animation und Inszenierung übertreffen.
  Ein technischer Lauf und ein geprobter Lösungsweg belegen das nicht.
- Ohne Hilfestellung spielen lassen und beobachten, ob Gefahr, Hinweis,
  Bewegungsrückmeldung und Konsequenz aus dem Spiel heraus verständlich sind.
  Die technischen Pflichtabnahmen werden dafür nicht erneut geöffnet.

## Historische 5-BUILD-Abnahme

[Unabhängiger zweiter Lauf](https://github.com/nauen/adventure_studio/actions/runs/50206794888/job/154841146195): Dasselbe Wheel und
Compilerprofil erzeugten dasselbe ZIP wie der erste saubere Runner.
Ein nicht installierter Compilerpfad lieferte eine verständliche Meldung
und keinen Download. Nach Korrektur entstand erneut das bytegleiche ZIP;
[unverändertes ScummVM bestätigte das Spiel](https://github.com/nauen/adventure_studio/actions/runs/50206794888/artifacts/17187337496).

## Historische 5-SETUP-Abnahme

[Vollständiger Durchlauf](https://github.com/nauen/adventure_studio/actions/runs/50203049169/job/154828790665) auf Ubuntu 24.04 mit Python 3.12:
aktuelles Wheel in leerer Umgebung, dokumentierter managed ScummC-Compiler,
Studio außerhalb des Checkouts ohne PYTHONPATH. Station 7 ließ sich im
regulären Studio öffnen und bei 1440/430 Pixeln bytegleich exportieren.
[Beide Enden und Kontrollspielstand](https://github.com/nauen/adventure_studio/actions/runs/50203049169/artifacts/17185982552) sind in unverändertem ScummVM belegt.

## Historische Phase-4-Abnahme

[Vorschau, Auswahl, Feldkorrektur, Speichern und Wiederöffnen](https://github.com/nauen/adventure_studio/actions/runs/50201621815/job/154824130181) ließen
die nicht gewählte Szenenänderung aus. Ein vorhandener Inventargegenstand wurde
versetzt und die Bedingungen für beide Türen wurden getauscht. Genau der
[Browser-Download](https://github.com/nauen/adventure_studio/actions/runs/50201621815/artifacts/17184396580) erreichte in unverändertem ScummVM das Archiv.
Der reproduzierbare Nachweis verwendet den normalen Vorschlagsimport,
keinen kostenpflichtigen Liveanbieter.

## Historische Phase-3-Abnahme

Die Station-7-Evakuierung wurde im normalen Timeline-Editor bearbeitet und erneut geöffnet. Desktop und Handy exportierten bytegleich. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/50191114197/job/154788406340) erreichte den notwendigen Endzustand auf Normalweg und mit Escape; die [Messung](https://github.com/nauen/adventure_studio/actions/runs/50191114197/artifacts/17180372401) unterscheidet den bearbeiteten Schnitt von der unveränderten Kontrolle.

## Historische Phase-2-Teilpakete

### Erledigt: NPC-Sprechfolgen gezielt nachgeprüft

- [Chrome-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/49842455712/artifacts/17022456096) für
  `77e6339e5a4ee4c2e800f31374a37b239d229609`: Der unveränderte Editor bestand den vollständigen
  Dialog-Browsertest. Der Entwurf ließ sich getrennt nach Zeile und Richtung
  ändern, anwenden und nach Projekt-Wiederöffnen prüfen. Der [frühere rote
  Lauf](https://github.com/nauen/adventure_studio/actions/runs/49807654231/job/153455965970)
  meldete nach einem Richtungswechsel einen fälschlich sauberen Entwurf;
  im gezielten Nachlauf trat dies nicht erneut auf. Keine Produktänderung,
  keine Behauptung, dass ein Timingfehler dauerhaft beseitigt ist.

### Erledigt: Objektbilder und Tiefenmasken zuverlässig übernehmen

- [PR #1020](https://github.com/nauen/adventure_studio/pull/1020):
  Die PNG-Übernahme wartet auf die bereitgestellte Datei; weitere
  Objektbilder benötigen auch den gewählten Bildzustand. Chrome belegt
  IM01–03 und ZP01–04 sowie Speichern, Wiederöffnen, gezieltes Malen und
  Entfernen ohne Änderungen benachbarter Ebenen.
  [Browsernachweis](https://github.com/nauen/adventure_studio/actions/runs/49840270753/artifacts/17020397207) für
  `5904d40bde044f9fd1096079f2bee88286a538b8`; der Diagnosecommit ergänzt
  nur den isolierten Testauslöser. Kein verändertes Spiel-Exportformat,
  keine erneute native Vollabnahme und keine Phase-2-Gesamtabnahme.

### Erledigt: Werkstatt-Laufbereiche im Leuchtturm nachabgenommen

- [PR #1019](https://github.com/nauen/adventure_studio/pull/1019):
  Chrome übernimmt das aus dem Link extrahierte Original-BOXD der Werkstatt,
  speichert und öffnet es erneut und lädt unveränderte Ressourcendaten
  herunter. Der [Kandidatenlauf](https://github.com/nauen/adventure_studio/actions/runs/49829788951/artifacts/17016705459)
  für `3f710f70df15e536723708cd5d2c61aa7ce51deb` belegt im unveränderten
  ScummVM beide Endläufe, Laufgrenze, Skalierung und den reservierten
  BOXD-Eintrag desselben Chrome-Exports. Der [unveränderte Vergleichslauf](https://github.com/nauen/adventure_studio/actions/runs/49829522416)
  war diesmal ebenfalls grün. Die früheren roten Läufe bleiben als
  Timing-Befund sichtbar; der Test wartet jetzt auf den geladenen Ausgangsraum
  und prüft beim Wechsel Auswahl und Ladezustand separat. Keine Produktänderung
  und keine Phase-2-Gesamtabnahme.

### Erledigt: Core-Korrektur nach Vertragsänderungen

- [PR #1018](https://github.com/nauen/adventure_studio/pull/1018):
  [Gezielte Core-Abnahme](https://github.com/nauen/adventure_studio/actions/runs/49828511250) für Kandidat
  `4eda29790f15ff65fd2a4a34c07f38553731a026`. Die acht betroffenen Tests prüfen Ablaufübergaben
  am realen Modell und den 17-Sprachen-Katalog nach Wiederöffnen. Zehn
  Prüfer-Selbsttests und die strikte Mengenprüfung sind grün; die Baseline ist
  unverändert. Der Diagnosecommit ergänzt nur den isolierten Testauslöser.
  Keine vollständige Core-/Browser-Regression oder Phase-2-Abnahme.

### Erledigt: Begrenzter Wartepunkt für den nativen Zeichenstatus

- [PR #1023](https://github.com/nauen/adventure_studio/pull/1023):
  Normale Interaktion mit Figur, Frist und Ergebnis-Spielwert. Ein
  interner Raumablauf beendet den nativen Wartehelfer bei Fristablauf.
  [Desktop und 430 px](https://github.com/nauen/adventure_studio/actions/runs/49867237469/artifacts/17032957063) öffnen und exportieren bytegleich.
  [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49872213431/artifacts/17036061834) spielt exakt dieses Browser-ZIP
  aus `0d0367e68c272f68a125e2e7a9ef1028c80a103b`. Station 7 beobachtet zweimal die endliche Folge mit
  Ergebnis 1 und zweimal die weiter animierende Schleife mit Ergebnis 0.
  Beide Endläufe und der Kontrollspielstand bleiben erhalten; 12 gezielte
  Tests waren grün. Nicht als Animationsende, bei Escape oder mit
  Hintergrundpause verwenden. Die nächste Zeichnung und Marker sind
  weiterhin getrennte Wartepunkte.

### Erledigt: Mehrfarbige Spielhinweise mit der Raumpalette verbunden

- [PR #1022](https://github.com/nauen/adventure_studio/pull/1022):
  Eine vorhandene mehrfarbige Spielschrift und die Palette zusammen
  verwenden. Die 16 Farbplätze sind ein normaler Interaktionsschritt.
  Der [Nachweis in Station 7](https://github.com/nauen/adventure_studio/actions/runs/49857585781/artifacts/17029162951) für
  `e6b4b518a36a155746cdd46d622bbd52f1127c09` zeigt: gleicher Schriftzug, nur der gewählte Farbplatz
  wechselt. Wiederholungen haben pixelgleiche Farbflächen. Desktop
  und 430-Pixel-Ansicht speichern und exportieren bytegleich; das
  exakt so verlinkte Paket bewahrt in unverändertem ScummVM beide
  Enden und den Kontrollspielstand. 15 gezielte Tests sind grün.
  Der Nachweis gilt für die Raummeldung der aktiv gewählten Schrift,
  nicht für andere Textkanäle oder die Gesamtphase.

### Erledigt: Spielübersetzungen über Sprachgruppen hinweg bearbeiten

- [PR #1005](https://github.com/nauen/adventure_studio/pull/1005):
  Im normalen Leuchtturm-Editor mit 17 Sprachen bleiben tschechische und
  türkische Änderungen beim Blättern erhalten. Beide Übersetzungen sind
  nach dem Speichern am Desktop und bei 430 px wieder editierbar, Projekt
  und Export sind bytegleich. Das [Abnahmeartefakt](https://github.com/nauen/adventure_studio/actions/runs/49849770059/artifacts/17025570989)
  für `e6acf9635bdb81e8fff1707248791545f453bd7a` belegt im unveränderten
  ScummVM die Auswahl von Türkisch auf Spielmenüseite fünf, Laden in der
  gewählten Sprache und beide bisherigen Endläufe. 14 gezielte Core-Tests
  waren grün. Der Diagnosecommit ändert nur Testdateien und den Testauslöser.

### Erledigt: Einen vorhandenen Spielkatalog um eine Sprache erweitern

- [PR #1024](https://github.com/nauen/adventure_studio/pull/1024): Eine weitere Sprache getrennt vom vollständigen
  Katalog als Entwurf speichern und wieder öffnen. Die drei spielbaren
  Exportwege bleiben bis zur Aktivierung gesperrt. Der [Abnahmelauf](https://github.com/nauen/adventure_studio/actions/runs/49883381797/artifacts/17040990827)
  speichert die erste französische Zeile am Desktop, ergänzt alle 36 Zeilen
  im normalen Leuchtturm-Editor bei 430 px und erhält jede vorhandene
  deutsche und englische Übersetzung. Projekt und Spiel-ZIP sind bei beiden
  Breiten bytegleich. Unverändertes ScummVM spielt genau dieses ZIP,
  wechselt zwischen Englisch, Deutsch und Französisch, stellt Französisch
  nach nativem Laden wieder her und erreicht beide bisherigen Endläufe.
  22 gezielte Kern- und Callback-Tests sind grün. Keine Aussage über neue
  Sprachaufnahmen oder die vollständige Phase 2.

### Erledigt: Geänderte Ausgangstexte im offenen Sprachentwurf nachführen

- [PR #1025](https://github.com/nauen/adventure_studio/pull/1025): Im Leuchtturm eine native Use-Antwort ändern und
  die betroffene Zeile im vorhandenen Sprachkatalog und im französischen
  Entwurf korrigieren. Unberührte Alt- und Entwurfszeilen bleiben unverändert.
  Das Projekt lässt sich bei 430 px wieder öffnen; der Spieleexport bleibt
  bis zur Aktivierung gesperrt. Fertiges Projekt und [Browser-ZIP](https://github.com/nauen/adventure_studio/actions/runs/49894691749/artifacts/17042224877)
  sind am Desktop und Handy bytegleich. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49899191123/artifacts/17046077443)
  zeigt im exakt so verlinkten Spiel den neuen englischen Hinweis beim
  Einsatz des Werkstattschlüssels am Lichtschalter. Französisch bleibt
  nach nativem Laden ausgewählt; beide Endläufe sind grün.
  [22 gezielte Tests](https://github.com/nauen/adventure_studio/actions/runs/49895726802/job/153768348751) belegen auch den kontrollierten Katalogwechsel
  und den Schutz vor erneutem Überschreiben derselben offenen Zeile.

- **Spielaktion während eines Rätsels versetzen und zurückstellen.**
  In Station 7 verschiebt „Ziehen“ die sichtbare Aktion „Scannen“;
  „Schließen“ stellt ihren gespeicherten Startplatz wieder her.
  [Chrome am Desktop und Handy](https://github.com/nauen/adventure_studio/actions/runs/49913123347/artifacts/17051728887) exportiert bytegleich.
  [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/49915840762/artifacts/17054606034) bestätigt beide richtigen und beide
  falschen Klickbereiche, die unveränderte Nachbaraktion und beide Endläufe.
  [Abnahme und Grenzen](acceptance/V6_MOVE_VISIBLE_ACTION_PLAN.md).

- **Laufende Rätselmusik an einer eingebetteten Marke verzweigen.**
  Im normalen Interaktionseditor das laufende Stück und eine Marke wählen.
  Station 7 spielt in unverändertem ScummVM zwei hörbare Fortsetzungen;
  eine unpassende Marke lässt das Stück normal weiterlaufen. Alle drei
  Aufnahmen wechseln am selben Zeitpunkt, ohne das Intro zu wiederholen.
  [Desktop- und Handy-Export, Audio und beide Endläufe](https://github.com/nauen/adventure_studio/actions/runs/50155896857/artifacts/17165480216).
  [15 gezielte Tests](https://github.com/nauen/adventure_studio/actions/runs/50157794304/job/154672250624) prüfen unter anderem zwei Zustandsvarianten
  derselben Interaktion. [Umfang und Abnahme](acceptance/V6_MUSIC_BRANCH_HOOK_PLAN.md).

- **Alternative Spielschrift vorladen, ohne die sichtbare Schrift zu wechseln.**
  Station 7 lädt die alternative Ressource beim Vorladeschritt, zeigt
  aber weiter die bisherige Schrift. Erst die spätere Auswahl macht
  die anderen Zeichen sichtbar und löst kein zweites Laden aus.
  [Desktop- und Handy-Export, Ressourcen-Log und beide Endläufe](https://github.com/nauen/adventure_studio/actions/runs/50162989959/artifacts/17167183739).
  [Umfang und Abnahme](acceptance/V6_CHARSET_PRELOAD_PLAN.md).

- **Eine nicht mehr benötigte Dialogschrift gezielt freigeben.**
  Nach einer festen Meldung in der wieder gewählten Standardschrift
  gibt Station 7 die alternative Ressource frei, ohne den Standardtext
  zu verändern. Die nächste Auswahl lädt die Alternative sichtbar neu.
  [Bytegleicher Desktop-/Handy-Export, Ressourcen-Log und beide Endläufe](https://github.com/nauen/adventure_studio/actions/runs/50171531738/artifacts/17171749214).
  [Umfang und Abnahme](acceptance/V6_CHARSET_RELEASE_PLAN.md).


**Bisherige Teilnachweise:**
- **Spielpaket:** [Objektzustände als indizierte PNGs wiederverwenden](acceptance/V6_EXPORT_OBJECT_FRAMES_PLAN.md#nachweis-im-regulären-studio). Zwei Zustände des Fensterpults am Desktop und Handy; Wiederimport erhält beide nativen Spieldateien exakt.
- **Abläufe:** [Nach einem temporären Wert der eigenen Instanz verzweigen](acceptance/V6_TEMPORARY_CUE_DECISIONS_PLAN.md#nachweis-im-regulären-studio). Zwei gleichzeitige Wartungsprüfungen nehmen trotz gleichnamigem Spielwert unterschiedliche Zweige.
- **Testspiel:** [Laufende Hintergrundabläufe vor und nach einer Aktion prüfen](acceptance/V6_INSPECT_RUNNING_CUES_PLAN.md#nachweis-im-regulären-studio). Station 7 misst den lokalen Start und Stopp; beim Stopp bleibt ein spielweiter Ablauf aktiv. Der normale Export bleibt frei von Testmarken.
- **Abläufe:** [Eine Warnung aus einem Hintergrundablauf zeigen](acceptance/V6_ROOM_CUE_NOTICE_PLAN.md#nachweis-im-regulären-studio). Station 7 zeigt sie ohne neuen Klick, unterdrückt sie bei vorzeitigem Stopp und lässt den Raumausgang benutzbar.
- **Figurensprache:** [Eine versetzte Figur im Zielraum sprechen lassen](acceptance/V6_ARRIVING_ACTOR_SPEECH.md#nachweis-im-regulären-studio). Station 7 zeigt den Untertitel nur nach dem Transfer; der normale Desktop-/Handy-Export ist bytegleich.
- **Export:** [Tatsächlich benutzte Dateien je Raum ansehen](acceptance/V6_EXPORT_BUILD_DEPENDENCIES_PLAN.md#nachweis-im-regulären-studio). Station 7 liefert denselben Bericht am Desktop und Handy, ohne ein vorhandenes Spielpaket-Mitglied zu verändern.
- **Raummeldungen:** [Gespeicherten Text zur Laufzeit anzeigen](acceptance/V6_ROOM_NOTICE_CAPTION_SOURCE_PLAN.md#nachweis-im-regulären-studio). Station 7 zeigt denselben Meldeschritt ohne Textquelle und mit zwei unterschiedlichen gespeicherten Inhalten.
- **Spielpaket:** [Raumhintergründe als indizierte PNGs wiederverwenden](acceptance/V6_EXPORT_ROOM_BACKGROUND_PLAN.md#nachweis-im-regulären-studio). Station 7 belegt zwei extrahierte Bilder und den Wiederimport der Schleuse; beide nativen Spieldateien bleiben bytegleich.
- **Rätselwerte:** [Mit aktuellen Spielwerten rechnen](acceptance/V6_GAME_VALUE_CALCULATION_PLAN.md#nachweis-im-regulären-studio). Station 7 belegt vier Rechenarten und unveränderte Zielwerte bei Teiler null oder ungültigem Listenplatz.
- **Testspiel:** [Zusammengehörige Spielwerte am selben Testpunkt beobachten](acceptance/V6_RUNTIME_WATCH_GROUP_PLAN.md#nachweis-im-regulären-studio). Station 7 zeigt Relaiszustand und Roboterinventar vor und nach derselben Aktion gemeinsam im Studio-Protokoll. Der normale Export bleibt unverändert.
- **Abläufe:** [Nach einem Spielwert verzweigen](acceptance/V6_CUE_CASES_PLAN.md#nachweis-im-regulären-studio). Station 7 belegt zwei gefüllte Fälle, den leeren Treffer, den Sonst-Weg und die gemeinsame Fortsetzung.
- **Abläufe:** [Wenn/Sonst im selben Hintergrundablauf](acceptance/V6_LIVE_CUE_BRANCHES_PLAN.md#nachweis-im-regulären-studio). Station 7 belegt beide Zweige, ihre gemeinsame Fortsetzung und den Stopp vor der Fortsetzung.
- **Spielpaket:** [Kompletten Gerätesound wiederverwenden](acceptance/V6_WHOLE_DEVICE_SOUND_REUSE_PLAN.md#nachweis-im-regulären-studio). Station 7 spielt AdLib und General MIDI aus einem ungeteilten, wieder importierten Block; beide Spielenden und Kontrollspielstand bleiben erhalten.
- **Figuren und Rätsel:** [Auf die gerade gesteuerte Figur reagieren](acceptance/V6_ACTIVE_PLAYER_CONDITION_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt: Der anwesende Roboter allein reicht nicht; erst die tatsächlich übernommene Steuerung aktiviert dieselbe Relaisinteraktion.
- **Figuren:** [Spielfigur mitten im Spiel wechseln](acceptance/V6_PLAYER_SWITCH_PLAN.md#nachweis-im-regulären-studio). Station 7 übernimmt die Pilotin in einem anderen Raum und verwendet ihr eigenes Inventar; beim Rückwechsel bleibt das Relais erhalten. Der normale Desktop-/Handy-Export ist bytegleich. [Beim Laden](acceptance/V6_PLAYER_CHECKPOINT_PLAN.md#nachweis-im-regulären-studio) kehren die gewählte Figur, ihre Position und ihr Inventar zurück; beide Enden und der Kontrollspielstand bleiben erhalten.
- **Abläufe:** [Bis zur Spielbedingung oder zum Stopp wiederholen](acceptance/V6_CONTINUOUS_CUE_PLAN.md#nachweis-im-regulären-studio). Station 7 belegt beide Endarten ohne zugewiesene Durchlaufzahl und ohne blockierte Eingaben.
- **Figuren und Rätsel:** [Auf einen benannten Aufenthaltsraum einer Figur reagieren](acceptance/V6_NAMED_ACTOR_ROOM_PLAN.md#nachweis-im-regulären-studio). Station 7 aktiviert das Statuspult erst nach dem tatsächlichen Wechsel des Roboters in den Kontrollraum.
- **Rätsel:** [Objektzustände aus anderen Räumen als Spielwert speichern](acceptance/V6_CROSS_ROOM_OBJECT_STATE_PLAN.md#nachweis-im-regulären-studio). Station 7 liest im Technikgang den echten Zustand des Werkzeugs im Kontrollraum.
- **Rätsel:** [Tatsächliche Spielzustände für den weiteren Ablauf speichern](acceptance/V6_SAVED_NATIVE_GAME_STATE_PLAN.md#nachweis-im-regulären-studio). Station 7 übernimmt nach der Übergabe Objektzustand 0 und Inventaranzahl 1 in gewöhnliche Spielwerte.
- **Räume:** [Native Objektbildmaske wiederverwenden](acceptance/V6_NATIVE_OBJECT_MASK_EXCHANGE_PLAN.md#bestehenden-originalblock-erfolgreich-wieder-verwendet). Ohne externen Bildeditor; Desktop und Handy liefern den ursprünglichen Maskenblock im neuen Export.
- **Spiel testen:** [Echten Objektzustand und Inventaranzahl messen](acceptance/V6_ROOM_STATE_INSPECTION_PLAN.md#nachweis-im-regulären-studio). Station 7 belegt zwei tatsächliche Werte vor und nach der Übergabe, ohne Hilfsvariablen und getrennt vom Standardexport.
- **Rätsel:** [Inventar einer Figur als Bedingung verwenden](acceptance/V6_INVENTORY_CUSTODY_CONDITIONS_PLAN.md#nachweis). Station 7 prüft den wirklichen Besitzer und die Anzahl. Beide Bedingungen reagieren auf Übergabe und Rückgabe ohne zusätzliche Spielvariable.
- **Wertelisten und Tabellen:** [Große Rätselprojekte ohne vererbten 100-Plätze-Abbruch exportieren](acceptance/V6_LINKER_ARRAY_CAPACITY_PLAN.md). Das normale Studio öffnet und exportiert das Projekt am Handy und Desktop identisch. ScummVM liest die Werte und erreicht beide Station-7-Enden.
- **Inventar:** [Mehr als 20 Gegenstände ohne Sonderoption exportieren](acceptance/V6_LINKER_INVENTORY_CAPACITY_PLAN.md#nachweise). 21 in einem regulären Station-7-Export, auch nach nativem Laden. Die Story-Prüfung lässt optionale Aufnahmen im Spiel bestehen.
- **Export:** [Ganzen Raumblock unverändert herunterladen](acceptance/V6_LINKER_SPLIT_ROOM_BLOCKS_PLAN.md#nachweis-im-regulären-studio). Desktop und Handy geben die originalen Linkerblöcke aus; der bisherige spielbare Standardexport bleibt unverändert.
- **Abläufe:** [Temporäre Werte pro Aufruf berechnen](acceptance/V6_TEMPORARY_CUE_VALUES_PLAN.md#nachweis-im-regulären-studio). Station 7 belegt 8 und 42 aus überlappenden Aufrufen; gestoppte Instanzen verändern das Ergebnis nicht.
- **Kostüme:** [Vorhandene Einblendepose beim sichtbaren Kostümwechsel](acceptance/V6_ACTOR_COSTUME_INITIALIZATION_PLAN.md#nachweis-im-regulären-studio). Die normale Animation `init` steuert nachweislich beide Wechsel in Station 7.
- **Dialog und Raummeldung:** [Text an einem rechten Rand umbrechen](acceptance/V6_TEXT_CHANNEL_COVERAGE_PLAN.md#nachweis-im-regulären-studio). Professor behält Aufnahme und Mundmarken. Station 7 belegt dieselbe Zeile mit und ohne Grenze. Beide Browserbreiten und Stock ScummVM geprüft.
- **Export:** [Räume im eingebauten Export-Inspektor am Namen finden](acceptance/V6_LINKER_ROOM_NAMES_PLAN.md#nachweis-im-regulären-studio). Die normale Namensoption ändert nur den Index; der identische Desktop-/Handy-Export startet in ScummVM.
- **Figuren:** [Sichtbaren Namen in einer Szene ändern](acceptance/V6_ACTOR_RUNTIME_IDENTITY_PLAN.md#nachweis-im-regulären-studio). Derselbe Desktop-/Handy-Export belegt in ScummVM normalen Ablauf, Escape, Speichern/Laden und beide Station-7-Enden.
- **Export:** [Compilerursache im normalen Studio sehen](acceptance/V6_EXPORT_TOOL_DIAGNOSTICS_PLAN.md#nachweis-im-regulären-studio). Desktop und Handy zeigen den echten Fehler mit Datei und Zeile; derselbe korrigiert gebaute Export ist in ScummVM spielbar.
- **Spielpaket:** [Musik und Tonquelle aus einem fertigen Export zurückholen](acceptance/V6_EXPORT_AUDIO_RECOVERY_PLAN.md#nachweis-im-regulären-studio). Desktop und Handy liefern fünf unveränderte Originaldateien; MIDI und VOC lassen sich wieder übernehmen.
- **Spielablauf:** [Denselben Hintergrundablauf mit unterschiedlichen Startwerten starten](acceptance/V6_ROOM_CUE_CALL_ARGUMENTS_PLAN.md#nachweis-im-regulären-studio). Station 7 belegt eine feste Zahl, einen am Aufruf gelesenen Spielwert und den unveränderten bisherigen Standard.
- **Spieloberfläche:** [Aktionen direkt am Mauszeiger auswählen](acceptance/V6_CURSOR_ACTION_PROFILE_PLAN.md#nachweis-im-regulären-studio). Station 7 prüft den Wechsel per Rechtsklick, die Ausführung per Linksklick und das Überspringen einer gesperrten Aktion.
- **Figuren und Rätsel:** [Aktive Kostümanimation als Bedingung verwenden](acceptance/V6_ACTOR_CURRENT_ANIMATION_PLAN.md#nachweis-im-regulären-studio). Station 7 beobachtet zwei Bilder derselben Animation und den Wechsel in einen anderen Rätselzweig erst beim Animationswechsel.
- **Spielentscheidungen:** [Die Taste einer Bestätigung als Spielwert speichern](acceptance/V6_MODAL_RESPONSE_PLAN.md#nachweis-im-regulären-studio). Station 7 unterscheidet Eingabe, Escape und eine andere Taste im selben regulären Desktop-/Handy-Export.
- **Figurensprache:** [Gesprochenen Text an einer festen Bildposition platzieren](acceptance/V6_POSITIONED_SPEECH_PLAN.md#nachweis-im-regulären-studio). Professor behält Aufnahme und Mundmarken. Desktop und Handy liefern dasselbe Spielpaket; die beiden Endläufe und Escape bestehen in unverändertem ScummVM.
- **Audiowerkzeuge:** [Rohes PCM bytegleich als eigenständige VOC-Datei herunterladen](acceptance/V6_STANDALONE_RAW_VOC_PLAN.md#nachweis-im-regulären-studio). Kein Projekt nötig; beide normalen Browserwege sind gegen den gepinnten ScummC-Konverter geprüft.
- **Abläufe:** [Nach einem Wartepunkt nur bei weiterhin erfüllter Bedingung fortsetzen](acceptance/V6_CUE_CONDITION_PLAN.md#nachweis-im-regulären-studio). Station 7 prüft den tatsächlichen Spielwert zur Laufzeit; ein anderer Ablauf bleibt unabhängig.
- **Spieltexte:** [Raummeldung und Bildtext sichtbar platzieren und einfärben](acceptance/V6_TEXT_PRESENTATION_WORKFLOW_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt Links-/Zentrierung, bewusst gewählte Palettenfarben und die unveränderte Standardmeldung.
- **Abläufe:** [Benannten Hintergrundablauf mehrfach ausführen, ohne Schritte zu kopieren](acceptance/V6_CUE_REPETITION_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt drei Durchläufe, vorzeitigen Stopp mit einmaligem Aufräumen und erneuten vollständigen Start.
- **Musik und Spieltöne:** [Gemeinsamen Musikpegel speichern, ändern und zurücksetzen](acceptance/V6_IMUSE_MASTER_MIX_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt zwei gemeinsam stummgeschaltete MIDI-Spuren, einen weiterhin hörbaren Spielton und die Rückkehr der Musik aus dem zuvor gelesenen Pegel.
- **Figuren:** [Wendung starten, Blickrichtung sperren und wieder freigeben](acceptance/V6_QUEUED_ACTOR_TURN_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt Westen, gesperrte Rückwendung und Osten nach Freigabe im gleichen Export.
- **Steuerung:** [Spieleingabe und Mauszeiger getrennt verbindlich setzen](acceptance/V6_ABSOLUTE_GAMEPLAY_CONTROLS_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt, dass alte Sperren nach Escape nicht erneut freigeben und neue Sperren weiterhin funktionieren.
- **Rätseltexte:** [Gespeicherte Codes aus Liste oder Tabellenzeile anzeigen](acceptance/V6_GLYPH_CODE_AUTHORING_PLAN.md#nachweis-im-regulären-studio). Station 7 zeigt AB14, AB und nach Änderung AB54; ein ungültiger Code ersetzt die vorherige Beschriftung nicht.
- **Figuren:** [Figurzustand nach einer Szene zurücksetzen](acceptance/V6_ACTOR_RESET_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt eine erhaltene oder nach Süden gesetzte Blickrichtung und den getrennten Animationsrollen-Reset.
- **Rätselzustände:** [Zeichencodes in Listen und Wertetabellen](acceptance/V6_CHARACTER_STORAGE_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt echte Byte-Werte für beide Formen und stellt beide Werte nach dem Laden wieder her.
- **Bildtext:** [Vorübergehend anzeigen oder im Raumbild behalten](acceptance/V6_RASTER_TEXT_LIFETIME_PLAN.md#nachweis-im-regulären-studio). Station 7 zeigt im unveränderten ScummVM, dass beim Neuzeichnen nur der vorübergehende Text verschwindet.
- **Figuren:** [Automatischen Annäherungsabstand festlegen und als Spielwert lesen](acceptance/V6_ACTOR_APPROACH_WIDTH_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt 36 und danach 72 bzw. den ausdrücklich gewählten Abstand 24; Kostüm und Zielfigur bleiben gleich.
- **Spielablauf:** [Alle anderen laufenden Abläufe stoppen und den aktuellen fortsetzen](acceptance/V6_STOP_OTHER_RUNNING_SCRIPTS.md). Station 7 bricht zwei gleichzeitig gestartete Hintergrundabläufe ab; der nächste Schritt des aktuellen Ablaufs und spätere Neustarts funktionieren.
- **Raumpalette:** [Zu einer Farbe den passenden Platz im laufenden Spiel finden](acceptance/V6_LIVE_PALETTE_COLOR_MATCH_PLAN.md#nachweis-im-regulären-studio). Station 7 fragt dieselbe Farbe ab und erkennt den wechselnden Palettenplatz als Spielwert; beide bisherigen Enden bleiben erhalten.
- **Spielaktionen:** [Einen gespeicherten Spieltext als wechselnde Beschriftung nutzen](acceptance/V6_LIVE_NAMED_TEXT_VALUES_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt zwei nacheinander übernommene Texte, bewusst getrennte Speicherung und Anzeige, eine leere Beschriftung mit weiter funktionierender Taste und beide bisherigen Endläufe.
- **Musik und Spieltöne:** [Alle Musikstücke stoppen, Spielton behalten](acceptance/V6_STOP_ALL_MUSIC_WITH_EFFECTS.md#nachweis-im-regulären-studio). Station 7 misst zwei gestoppte Spuren und einen bewusst weiterlaufenden dritten Ton.
- **Animationstöne:** [Töne direkt an die Figurenanimation binden](acceptance/V6_COSTUME_CUE_SOUNDS_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt zwei hörbar verschiedene Marken und die stumme Vergleichsfolge.
- **Spiel testen:** [Einen benannten Rätselwert vor und nach einer Interaktion messen](acceptance/V6_NAMED_RUNTIME_INSPECTION_WITNESS.md#tatsächlicher-erstnachweis-in-station-7). Separater Testexport; unverändertes ScummVM hält am gewählten Punkt und das Studio zeigt die realen Werte.
- **Figurenwerte:** [Außerhalb des aktuellen Raums schreiben und lesen](acceptance/V6_ACTOR_LOCAL_OFFROOM_PLAN.md#nachweis-im-regulären-studio). Station 7 prüft den Wert ohne Raumwechsel und unabhängig vom globalen Lesewert.
- **Spielaktionen:** [Laufende Position einer Spielaktion abfragen](acceptance/V6_ACTION_POSITION_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt Koordinaten vor, während und nach dem Entfernen eines Platzes.
- **Figurenwerte:** [Getrennte Werte pro Figur setzen und lesen](acceptance/V6_ACTOR_LOCAL_VALUES_PLAN.md#nachweis-im-regulären-studio). Station 7 prüft zwei Plätze, zwei Figuren und den nativen Spielstand.
- **Spieleingabe:** [Eine gehaltene Taste als Rätselwert abfragen](acceptance/V6_HELD_KEY_PLAN.md#nachweis-im-regulären-studio). Station 7 prüft Halten und Loslassen beim selben Mausklick und beide bisherigen Enden.
- **Laufbereiche:** [Raumpunkt prüfen, Bereichsnummer und Eigenschaften abfragen](acceptance/V6_ROOM_POINT_QUERIES_PLAN.md#nachweis-im-regulären-studio). Station 7 prüft innen, Kante, außen, Flags und beide bisherigen Enden.
- **Figuren und Grafik:** [Eine Figur als Schatten inszenieren und wieder normal zeichnen](acceptance/V6_ROOM_SHADOW_PLAN.md#nachweis-im-regulären-studio). Station 7 prüft den wandernden Schatten, unveränderte Umgebung und beide bisherigen Enden.
- **Rätselwerte:** [Wertetabellen mit getrennten Zeilen und Spalten](acceptance/V6_GRID_VALUES_PLAN.md#nachweis-im-regulären-studio). Professor prüft getrennte Zellen, Wert 513, Speichern/Laden und die bisherigen Enden.
- **Spielaktionen:** [Raumgrafik in der Aktionsleiste und Rückkehr zum Projekttext](acceptance/V6_ACTION_IMAGE_FROM_ROOM_PLAN.md#nachweis-im-regulären-studio). Station 7 prüft Symbol und Text, Mausklick, Tastenkürzel und beide bisherigen Enden.
- **Spielablauf:** [Palettenindex eines sichtbaren Pixels als Spielwert merken](acceptance/V6_PLAYFIELD_PIXEL_VALUE_PLAN.md#nachweis-im-regulären-studio). Station 7 erkennt zuerst den Hintergrund und nach dem Zeichnen die neue Farbe am selben Punkt. Beide Enden bleiben erhalten.
- **Raumobjekte:** [Ein Objekt platzieren und sofort im gewünschten Bildzustand zeichnen](acceptance/V6_STAMP_ROOM_OBJECT_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt neuen statt alten Klickpunkt und den wiederhergestellten Bildzustand im nativen Zwischenstand. Beide Enden bleiben erhalten.
- **Spielaktionen:** [Aus der laufenden Leiste entfernen und wieder einsetzen](acceptance/V6_LIVE_ACTION_BAR_PLAN.md#nachweis-eine-eigene-spielaktion-entfernen-und-zurückholen). Station 7 bestätigt den freien Slot, Maus und Taste, Raumwechsel und Rückkehr. Beide Enden bleiben erhalten.
- **Spieleingabe:** [Einen Ausschnitt aus dem laufenden Spiel zum Zeiger machen](acceptance/V6_CURSOR_FROM_PLAYFIELD_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt pixelgenaue Übernahme, versetzten Klickpunkt und Rückkehr zum Projektzeiger; beide Enden bleiben erhalten.
- **Spielablauf:** [Auf eine feste Zahl Spielbilder warten](acceptance/V6_WAIT_SCRIPT_UPDATES_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt den Unterschied von zwölf Durchläufen sowie Escape, eine neue Warteaktion und beide Enden im bytegleichen Studio-Export.
- **Raumverbindungen:** [Mehrere Türen auf ein gemeinsames Ziel umschalten](acceptance/V6_SHARED_ROOM_DESTINATION_PLAN.md#nachweis-im-regulären-studio). Leuchtturm bestätigt zwei echte Ausgänge, Umschalten und Rückwege im selben gespeicherten Studio-Export. Beide Enden bleiben erhalten.
- **Raumpalette:** [Laufende Farben kopieren oder tauschen](acceptance/V6_LIVE_ROOM_PALETTE_TRANSFERS_PLAN.md#nachweis-im-regulären-studio). Leuchtturm bestätigt die geänderte Quellfarbe, den Tausch genau einmal, Escape und beide Enden.
- **Spielaktionen:** [Auch eigene Aktionen im Rätsel sperren oder freigeben](acceptance/V6_CUSTOM_ACTION_AVAILABILITY_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt ausgeblendet, sichtbar gesperrt und wieder freigegeben, jeweils mit Maus und Taste. Beide Enden und der Kontrollspielstand bleiben erhalten.
- **Spielablauf:** [Lange Wartezeiten ohne stillen Überlauf exportieren](acceptance/V6_EXACT_LONG_WAIT_PLAN.md#nachweis-im-regulären-studio). Drei Eingaben blieben nach mobilem Wiederöffnen erhalten; die kompilierten Operanden sind geprüft. Unverändertes ScummVM bestätigt die Fortsetzung nach einer Minute und beide Station-7-Enden.
- **Raumobjekte:** [Ausrichtung festlegen und im Spiel abfragen](acceptance/V6_OBJECT_APPROACH_DIRECTION_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt West und Nord in unverändertem ScummVM; beide Enden bleiben erhalten.
- **Raummeldungen:** [Aktuellen Spielwert anzeigen](acceptance/V6_LIVE_STATE_IN_ROOM_NOTICE_PLAN.md#nachweis-im-regulären-studio). Station 7 zeigt dieselbe Meldung mit 37 und -2 in unverändertem ScummVM; das Prozentzeichen im Autorentext bleibt erhalten. Beide Enden bleiben erhalten.
- **Spielaktionen:** [Aktive Spielaktion unter dem Mauszeiger als Spielwert speichern](acceptance/V6_ACTIVE_SCREEN_ACTION_QUERY_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt Treffer, gesperrte Aktion und freie Fläche ohne Klick auf die geprüfte Stelle. Beide Enden bleiben erhalten.
- **Requisiten:** [Eine eingesetzte Requisite wieder entfernen](acceptance/V6_REMOVE_PLACED_ROOM_PROP_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt: Bild, Klickziel und Raumeintrag verschwinden im selben Raum. Die Requisite kann wieder eingesetzt werden; das Original und beide Enden bleiben erhalten.
- **Spielaktionen:** [Eine Spieleraktion automatisch einplanen](acceptance/V6_AUTHORED_PLAYER_COMMAND_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt: Die Figur läuft zur entfernten Tür und sieht sie an, ohne einen zusätzlichen Klick auf die Tür. Beide Enden und der Kontrollspielstand bleiben erhalten.
- **Raumgestaltung:** [Die Raumpalette im laufenden Spiel überblenden](acceptance/V6_PALETTE_TRANSITION_PLAN.md#nachweis-im-regulären-studio). Leuchtturm zeigt im unveränderten ScummVM den tatsächlichen Farbübergang, eine unveränderte Nachbarfarbe und den korrekten Endzustand bei Escape. Beide Enden bleiben erhalten.
- **Spielaktionen:** [Geplante Spielaktionen in einem Hintergrundablauf abwarten oder abbrechen](acceptance/V6_QUEUED_GAME_ACTIONS_PLAN.md#nachweis-im-regulären-studio). Station 7 bestätigt in unverändertem ScummVM, dass ein angefangener Klick vor dem Fortsetzen abgeschlossen wird oder beim Abbruch nicht mehr ausgeführt wird. Ein neuer Klick, beide Enden und der Kontrollspielstand bleiben erhalten.
- **Requisiten:** [Prüfen, ob eine Requisite im aktuellen Raum geladen ist](acceptance/V6_LIVE_ROOM_OBJECT_MEMBERSHIP_PLAN.md#nachweis-im-regulären-studio). Station 7 unterscheidet im unveränderten ScummVM vor Platzierung, nach Platzierung und nach Rückkehr. Beide Enden und der Kontrollspielstand bleiben erhalten.
- **Spielablauf:** [Einen Hintergrundablauf an einen anderen übergeben](acceptance/V6_CUE_HANDOFF_PLAN.md#nachweis-im-regulären-studio). Im normalen Ablaufeditor gespeichert und bei 430 px wieder geöffnet. Unverändertes ScummVM übergibt in Station 7 den aktuellen Spielwert beim Wechsel; ein vorheriger Abbruch lässt die nachfolgende Auswertung unberührt. Beide Enden und der Kontrollspielstand bleiben erhalten.
- **Spielbild:** [Ein transparentes Bild vorübergehend einblenden](acceptance/V6_TEMPORARY_IMAGE_OVERLAY_PLAN.md#nachweis-im-regulären-studio). Im normalen Editor als Interaktionsaktion gespeichert und bei 430 px wieder geöffnet. Unverändertes ScummVM zeigt die Grafik über dem Spiel, entfernt sie bei Ende oder Escape und bestätigt beide Leuchtturm-Enden.
- **Figurenverhalten:** [Beim Laufen einer Figur einen spielweiten Ablauf auslösen](acceptance/V6_ACTOR_BEHAVIOR_SCRIPT_BASELINE_PLAN.md#nachweis-im-regulären-studio). Die Laufbindung bleibt bei 430 px erhalten und lässt sich getrennt vom Sprechverhalten entfernen. Unverändertes ScummVM bestätigt den Rundlauf vor und nach einem Raumwechsel und die fehlende Zusatzreaktion ohne Bindung. Beide Station-7-Enden und der Kontrollspielstand bestehen.
- **Station 7:** [Spieleingabe und Mauszeiger getrennt über eine Szene hinaus steuern](acceptance/V6_GAMEPLAY_CONTROL_POLICY_PLAN.md#nachweis-im-regulären-studio). Im Interaktionseditor gespeichert und bei 430 px wieder geöffnet. Unverändertes ScummVM bestätigt gesperrte Eingaben bei sichtbarem Zeiger, wirksame Klicks mit unsichtbarem Zeiger und die getrennte temporäre Szenensperre; beide Enden und der Kontrollspielstand bleiben erhalten. Als nächster Grundpfad folgt ein benannter Ablauf beim Laufen einer Figur.
- **Leuchtturm:** [Spielbild einer Szene vorübergehend begrenzen](acceptance/V6_PLAYFIELD_BOUNDS_PLAN.md#nachweis-im-regulären-studio). Im normalen Interaktionseditor gespeichert und mobil wieder geöffnet. Unverändertes ScummVM zeigt die neue Bildschirmaufteilung; Ende und Escape stellen die normale Ansicht zurück, ohne eine zuvor ausgeblendete Aktion einzublenden. Beide Leuchtturm-Endläufe bestehen.
- **Professor:** [Gedanken über einer Figur anzeigen](acceptance/V6_ACTOR_THOUGHT_PLAN.md#nachweis-im-regulären-studio). Im Interaktionseditor gespeichert und bei 430 px wieder geöffnet. Der identische Export zeigt den Gedanken über der Assistentin, ohne ihren Mund zu bewegen. Die nächste gesprochene Zeile zeigt die normale Sprechbewegung; beide Professor-Enden bestehen.
- **Station 7:** [Spielweite Abläufe vorladen, im Speicher halten und freigeben](acceptance/V6_SCRIPT_CACHE_PLAN.md#nachweis-im-regulären-studio). Im normalen Interaktionseditor gespeichert und bei 430 px geöffnet. Unverändertes ScummVM bestätigt Vorladen ohne Start, Schutz beim ersten Speicherschub und erst nach Freigabe die Verdrängung beim zweiten. Der explizite spätere Start, beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Datum und Uhrzeit:** [Lokale Spieluhr als Rätselwert verwenden](https://github.com/nauen/adventure_studio/actions/runs/48300002862/artifacts/16284805435). Im normalen Interaktionseditor angelegt und bei 430 px wieder geöffnet. Im gleichen Export zeigt unverändertes ScummVM den Hinweis erst nach dem Speichern des tatsächlichen Kalendermonats. Beide bisherigen Leuchtturm-Endläufe bestehen.
- **Spielaktionen:** [Ausgewählte Aktionen vorübergehend aus der Spielleiste nehmen, zurückholen oder den gespeicherten Satz verwerfen](https://github.com/nauen/adventure_studio/actions/runs/48294443164/artifacts/16281005133). Im normalen Editor am Desktop angelegt und bei 430 px wieder geöffnet. Unverändertes ScummVM bestätigt die Auswahl, die Wiederherstellung mit Tastenkürzel und beide Leuchtturm-Endläufe.
- **Direkte Spielgrafik:** [Farbfläche im laufenden Spiel zeichnen](https://github.com/nauen/adventure_studio/actions/runs/48284193839/artifacts/16274480968), regulär gespeichert, bei 430 px wieder geöffnet und nativ exportiert. Unverändertes ScummVM zeigt die inklusive Fläche mit 1.972 Bildpunkten, unverändertem Rand und beiden bisherigen Leuchtturm-Endläufen.
- **Spielgesteuertes Sichern/Laden:** [Zwischenstände im normalen Interaktionseditor](https://github.com/nauen/adventure_studio/actions/runs/48274285359/artifacts/16269159754) bei 430 px wieder geöffnet. Unverändertes ScummVM stellt den älteren Rätselzustand wieder her; der gleich nummerierte manuelle Spielstand bleibt bytegleich und lädt weiterhin den späteren Zustand. Beide Leuchtturm-Endläufe bestätigt.
- **Figurenverhalten:** [Einen Hintergrundablauf an die Sprechanimation einer Figur binden](https://github.com/nauen/adventure_studio/actions/runs/48270281216/artifacts/16267903787). Im normalen Figurenformular gespeichert, bei 430 px wieder geöffnet und wieder entfernt. Unverändertes ScummVM bestätigt die ausgelöste Spielreaktion, beide normalen Sprechbilder und beide bestehenden Professor-Endläufe.
- **Spielmenü:** [Pause und „Neues Spiel“ im normalen Interaktionseditor](https://github.com/nauen/adventure_studio/actions/runs/48263876225/artifacts/16265620570). Beide Aktionen bei 430 px erneut geöffnet. Unverändertes ScummVM zeigt die Pause und setzt mit erhaltenem Schlüssel fort. Ein neues Spiel beginnt ohne Schlüssel; er kann erneut erworben werden. Beide bisherigen Leuchtturm-Endläufe bestanden.
- **Leuchtturm:** [Eintrittsobjekt einer normalen Tür wählen](https://github.com/nauen/adventure_studio/actions/runs/48259142237/artifacts/16261739022). Im Raumeditor gespeichert und bei 430 px wieder geöffnet. Derselbe Export setzt die Spielfigur in unverändertem ScummVM am gewählten Werkstattobjekt ab (X120 oder X280). Verschlossener Zweig, Rückweg und beide bisherigen Endläufe bleiben intakt.
- **Leuchtturm:** [Kameragrenzen setzen und freigeben](https://github.com/nauen/adventure_studio/actions/runs/48246174356/artifacts/16257385701). Im bei 430 px wieder geöffneten Leuchtturm-Export bleibt die Kamera bei X224 und X384, während die Spielfigur über beide Grenzen hinausläuft. Nach der Freigabe fährt die Kamera wieder bis X160 und X480. Escape gibt die Bedienung nach 0,189 s statt 3,266 s zurück; beide bisherigen Endläufe bestanden.
- **Station 7:** [Zwei wartende Musikeinsätze nach einem Spiel-Neustart erhalten](https://github.com/nauen/adventure_studio/actions/runs/48234564888/artifacts/16252425659). Im regulären Speichermenü von ScummVM gespeichert und in einem neuen Prozess mit demselben unveränderten Editor-Export geladen. Beide Einsätze warten wieder, der erste wird hörbar ausgelöst und der zweite bleibt einzeln vorgemerkt. Verwerfen leert den Rest, ohne den gespeicherten Slot zu verändern.
- **Station 7:** [Anzahl, auslösendes Stück oder Marke der ersten Musikvormerkung als Spielwert speichern](https://github.com/nauen/adventure_studio/actions/runs/48230763409/artifacts/16249714237). Drei Felder im normalen Studio authoriert und bei 430 px wieder geöffnet. Unverändertes ScummVM zeigt im gleichen Export zuerst zwei wartende Einträge, nach der ersten Marke nur den zweiten und nach Verwerfen die drei Leerwerte. Beide Enden und der Kontrollspielstand bleiben erhalten. Der getrennte Kaltladetest steht oben.
- **Station 7:** [Vorgemerkte Musikeinsätze verwerfen, ohne das laufende Stück zu stoppen](https://github.com/nauen/adventure_studio/actions/runs/48223489268/artifacts/16247057283). Die Aktion ist im normalen Interaktionseditor gespeichert und bei 430 px wieder geöffnet. Unverändertes ScummVM verwirft nach Escape beide Vormerkungen; an ihren alten Marken startet nichts. Nur das neu vorgemerkte Stück startet an der neuen Marke. Grundthema, beide Enden und Kontrollspielstand bleiben erhalten. Queue-Abfragen und Speichern/Laden einer wartenden Queue bleiben offen.
- **Station 7:** [Ein zweites Stück für einen Schlag vormerken](https://github.com/nauen/adventure_studio/actions/runs/48220796837/artifacts/16245906586). Der bei 430 px wieder geöffnete Studio-Export speichert Quelle, Schlag und Ziel. In unverändertem ScummVM bleibt das Stück nach Escape vorgemerkt (2); ein MIDI-Textmarker und die gleich nummerierte Marke eines anderen Stücks werden ignoriert. Erst am ausgewählten Schlag startet die Zusatzmusik (1), während das Grundthema weiterspielt. Beide Spielenden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Status eines ausgewählten Musikstücks als Rätselwert speichern](https://github.com/nauen/adventure_studio/actions/runs/48216561847/artifacts/16243419282). Die Zusatzspur liefert in unverändertem ScummVM vor Start 0, beim Abspielen 1 und nach eigenem Stopp wieder 0. Das Grundthema bleibt hörbar. Der bei 430 px wieder geöffnete Export bestätigt Escape, beide bisherigen Spielenden und den Kontrollspielstand. Der wartende Start (2) bleibt separat offen.
- **Station 7:** [Eine Szene auf den Takt eines ausgewählten Musikstücks abstimmen](https://github.com/nauen/adventure_studio/actions/runs/48212827934/artifacts/16242508137). Warten, Springen und Fortsetzen im normalen Interaktionseditor eingestellt, bei 430 px wieder geöffnet und exportiert. In unverändertem ScummVM löst nur der gewählte Musikschlag die Szene aus; eine bereits gestoppte Spur blockiert nicht. Escape erreicht denselben sichtbaren Endzustand. Beide bisherigen Spielenden und der Kontrollspielstand bleiben erhalten. Echte MIDI-Marker sind separat offen.
- **Station 7:** [Ein zweites Musikstück getrennt steuern](https://github.com/nauen/adventure_studio/actions/runs/48209562115/artifacts/16240019007). Im normalen Editor importiert, Start, Pegel und Stopp eingestellt und bei 430 px wieder geöffnet. Im bytegleichen ScummVM-Export bleibt das erste Thema beim Absenken und Stoppen der Zusatzspur unverändert und setzt seine Melodie zum ursprünglichen Zeitpunkt fort. Escape, beide bisherigen Endläufe und Kontrollspielstand bestätigt.
- **Station 7:** [Bildkanten und Maße von Raumobjekten als Rätselwerte speichern](https://github.com/nauen/adventure_studio/actions/runs/48204205742/artifacts/16238330903). Im normalen Interaktionseditor angelegt, bei 430 px wieder geöffnet und exportiert. Unverändertes ScummVM misst die Tür vor und nach dem Versetzen; die Werte eines aufgenommenen Relais ändern sich nicht mehr. Ein [ergänzender nativer Kurztest](https://github.com/nauen/adventure_studio/actions/runs/48204287494/artifacts/16237294636) unterscheidet Breite 24 von Höhe 16. Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Abstand eines gemerkten Raumpunkts als Spielwert speichern](https://github.com/nauen/adventure_studio/actions/runs/48198760406/artifacts/16236910074). Im normalen Interaktionseditor angelegt und bei 430 px wieder geöffnet. Unverändertes ScummVM bestätigt die Rätselwerte 40 und 55, behält bei einem ungültigen Punkt 55 und misst bei Escape 40. Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Leuchtturm:** [Kamera zu einer gemerkten Position schwenken](https://github.com/nauen/adventure_studio/actions/runs/48190882492/artifacts/16230808118). Zwei Schwenks im normalen Editor auf einen Spielwert umgestellt und bei 430 px erneut geöffnet. Unverändertes ScummVM zeigt 39 Zwischenpositionen, verwirft das ungültige zweite Ziel und erreicht nach Escape denselben Endausschnitt. Vordergrundverdeckung und beide bisherigen Endläufe bleiben erhalten.
- **Leuchtturm:** [Kamera auf eine gemerkte Position schneiden](https://github.com/nauen/adventure_studio/actions/runs/48189681020/artifacts/16231941971). Vier feste Schnitte im normalen Interaktionseditor auf einen Spielwert umgestellt, bei 430 px erneut geöffnet und exportiert. Unverändertes ScummVM bestätigt die Bildwechsel, einen unveränderten Ausschnitt bei ungültigem X und denselben Endausschnitt nach Escape. Vordergrundverdeckung und beide bisherigen Endläufe bleiben erhalten.
- **Station 7:** [Eine Figur sichtbar zu einer gemerkten Position laufen lassen](https://github.com/nauen/adventure_studio/actions/runs/48168838469/artifacts/16221839240). Im normalen Interaktionseditor Lauf und Wartepunkt ergänzt, bei 430 px frisch geöffnet und exportiert. Unverändertes ScummVM zeigt sichtbare Zwischenpositionen auf dem Weg zu zwei verschiedenen Zielpunkten, auch nach Escape. Negatives X startet keinen Lauf; beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Eine Figur an eine gemerkte Position zurücksetzen](https://github.com/nauen/adventure_studio/actions/runs/48157760147/artifacts/16213179172). Im normalen Interaktionseditor angelegt und bei 430 px frisch geöffnet. Derselbe Export setzt die Figur in unverändertem ScummVM normal an den ersten und nach Escape an den zweiten gespeicherten Punkt. Ein ungültiges Ziel lässt sie stehen; beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Aktuelle Raumkoordinaten als Rätselwerte speichern](https://github.com/nauen/adventure_studio/actions/runs/48152071826/artifacts/16210964009). X der Figur und Y des Raumobjekts bleiben beim Verschieben unverändert gespeichert. Erst die nächste Messung lässt in ScummVM beide getrennten Rätselzweige wechseln. Bei 430 px erneut geöffnet; beide bisherigen Endläufe und der Kontrollspielstand sind unverändert.
- **Station 7:** [Wartungsanforderungen unabhängig voneinander starten](https://github.com/nauen/adventure_studio/actions/runs/48146334528/artifacts/16210425750). Dieselbe Abfrage merkt sich bei parallelen Starts je einen Wert und liefert in ScummVM nacheinander 7 und 41. Ein einziger Stopp beendet beide erneuten Aufrufe. Im normalen Studio gespeichert und bei 430 px erneut geöffnet; beide bisherigen Endläufe und der Kontrollspielstand sind unverändert.
- **Station 7:** [Eine laufende Objektaktion vom Statuspult aus abbrechen](https://github.com/nauen/adventure_studio/actions/runs/48140214745/artifacts/16208685163). Nach mobilem Wiederöffnen bestätigt unverändertes ScummVM: Die zweite Anzeige läuft weiter, die abgebrochene Prüfung kann neu starten. Auch später definierte Zielobjekte werden korrekt exportiert. Beide bisherigen Endläufe und der Kontrollspielstand sind unverändert.
- **Station 7:** [Eine Wartungsanzeige während einer Szenenpause weiterlaufen lassen](https://github.com/nauen/adventure_studio/actions/runs/48128645254/artifacts/16200466050). Die normale Einstellung bleibt nach mobilem Wiederöffnen erhalten. In unverändertem ScummVM endet die Wartungsanzeige mitten in der Einspielung; die getrennte Schaltfrist läuft erst mit der Restzeit weiter. Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Laufende Rätselzeit während einer Einspielung anhalten](https://github.com/nauen/adventure_studio/actions/runs/48123225418/artifacts/16198005876). Im normalen Szeneneditor eingestellt und bei 430 px erneut geöffnet. In unverändertem ScummVM läuft der Timer nach normalem Ende und Escape mit seiner übrigen Zeit weiter. Bedienung und Rückweg funktionieren wieder; beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Eine Requisite aus einem anderen Raum einsetzen](https://github.com/nauen/adventure_studio/actions/runs/48117161330/artifacts/16193797308). Die normale Objektplatzierung lädt die Prüflampe samt Klickziel am Statuspult. Der Ursprungsplatz bleibt erhalten; erneutes Betreten braucht erneutes Auslösen. Im Studio gespeichert, bei 430 px wieder geöffnet und bytegleich in unverändertem ScummVM samt beiden Endläufen und Kontrollspielstand geprüft.
- **Spieloberfläche:** [Eigene Aktion zusätzlich zu den klassischen Spielaktionen anlegen](https://github.com/nauen/adventure_studio/actions/runs/48105439476/artifacts/16187633528). In Station 7 löst „Scannen“ am Statuspult dieselbe Aktion per Klick und Z aus; „Schließen“ bleibt getrennt. Im normalen Studio gespeichert, bei 430 px wieder geöffnet und im bytegleichen ScummVM-Export mit beiden bisherigen Endläufen und Kontrollspielstand geprüft.
- **Station 7:** [Beim Start gemerkten Spielwert später verwenden](https://github.com/nauen/adventure_studio/actions/runs/48100156366/artifacts/16187705037). Normal bearbeitet und bei 430 px wieder geöffnet. Unverändertes ScummVM zeigt zuerst 7 trotz Wechsel auf 41; erst der nächste Aufruf übernimmt 41. Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Bildtext ausrichten und rechts begrenzen](https://github.com/nauen/adventure_studio/actions/runs/48091981678/artifacts/16183281086). Im normalen Editor bearbeitet, bei 430 px geöffnet und mit demselben Export in unverändertem ScummVM geprüft. Die getrennte Raummeldung, beide Endläufe und der Kontrollspielstand bleiben erhalten.
- **Leuchtturm:** [Browser- und Spielprüfung der raumübergreifenden Bedingungen](https://github.com/nauen/adventure_studio/actions/runs/48081410257/artifacts/16177774332) bestanden. Der Browsertest wartet auf die tatsächlich abgeschlossene Story-Übernahme; die Prüfungen bleiben unverändert. Derselbe Export erreicht beide Endläufe.
- **Raumeditor:** [Raumverbindungen anlegen, umleiten und löschen](https://github.com/nauen/adventure_studio/actions/runs/48074871247/artifacts/16175320190) funktioniert auch nach der verzögerten Formularaktualisierung. Chrome prüft die gespeicherten Projektdateien für alle drei Fälle.
- **Station 7:** [Eine laufende Figur an ihrer aktuellen Position anhalten](https://github.com/nauen/adventure_studio/actions/runs/48068168850/artifacts/16171188021). Im normalen Interaktionsablauf bearbeitet und mobil wieder geöffnet. Unverändertes ScummVM hält den Roboter ohne Versetzen an; ein neuer Lauf bleibt möglich. Beide bisherigen Enden, der Kontrollspielstand und die separat geprüften Lauf- und Ruheanimationen bleiben erhalten.
- **Station 7:** [Lauf- und Ruheanimationen einer Figur wechseln](https://github.com/nauen/adventure_studio/actions/runs/48063268300/artifacts/16170550200). Der reguläre Editor wählt zwei vorhandene Kostümanimationen; im selben wieder geöffneten Export verwendet der Pilot sie beim Gehen und am Ziel. Kein Kostümwechsel erforderlich. Beide bisherigen Enden und der Kontrollspielstand sind in unverändertem ScummVM bestätigt.
- **Station 7:** [Rätsel auf die aktuelle Figurengröße reagieren lassen](https://github.com/nauen/adventure_studio/actions/runs/48058350051/artifacts/16168086823). Der reguläre Bedingungseditor speichert zwei Zweige ohne zusätzliche Spielvariable. Im unveränderten Export wechselt die Anzeige passend zur tatsächlichen Größe, obwohl der Roboter am selben Platz bleibt. Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Andere Objektaktionen vom Bedienpult auslösen](https://github.com/nauen/adventure_studio/actions/runs/48052844313/artifacts/16164308968). Der mobil wieder geöffnete Export startet die Zielaktion in unverändertem ScummVM, ohne sie bei erneutem Auslösen neu zu starten. Beide bisherigen Enden und der Kontrollspielstand sind für diesen Export bestätigt. Der zusätzliche Warteexport blieb bytegleich zum bereits vollständig abgenommenen #758; seine gezielte Warteprobe war erneut grün, die doppelte Enden-Prüfung wurde vom CI-Zeitlimit beendet.
- **Station 7:** [Auf eine andere Objektaktion warten](https://github.com/nauen/adventure_studio/actions/runs/48048461869/artifacts/16163226959). Der reguläre Editor speichert Ziel und Höchstdauer. Derselbe mobil geöffnete Export setzt in unverändertem ScummVM sofort, nach natürlichem Abschluss oder bei Fristablauf fort; das Ziel wird nicht gestoppt. Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Rätsel auf laufende Objektaktionen reagieren lassen](https://github.com/nauen/adventure_studio/actions/runs/48038483886/artifacts/16156804169). Die Bedingung wird im regulären Interaktionseditor gespeichert und mobil wieder geöffnet. Dasselbe Statuspult zeigt in unverändertem ScummVM vor, während und nach einem fremden Objektablauf die jeweils passende Meldung. Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
- **Spieloberfläche:** [Bilder statt Text für klassische Spielaktionen](acceptance/V6_VERB_ICONS_PLAN.md#nachweis-im-regulären-studio). Zwei Zuordnungen lassen sich unabhängig ändern und auf Handy und Desktop bytegleich exportieren. ScummVM bestätigt Klick, Taste, Beschriftung sowie gesperrte, ausgeblendete und wieder freigegebene Aktionen. Beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.
- **Spieloberfläche:** [Eigenen Mauszeiger gestalten](acceptance/V6_PROJECT_POINTER_PLAN.md#nachweis-im-regulären-studio). PNG importieren, Klickpunkt in der Vorschau setzen und auf dem Handy wieder öffnen. Der bytegleiche Export zeigt die Grafik mit Transparenz in unverändertem ScummVM; beide Station-7-Enden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Eingabe und Mauszeiger während einer Szene getrennt steuern](acceptance/V6_STATION_SCENE_INPUT_PLAN.md#nachweis-im-regulären-studio). Der reguläre Editor speichert beide Optionen getrennt. Unverändertes ScummVM bestätigt gesperrte Klicks bei sichtbarem Zeiger, getrenntes Ausblenden und freigegebene Bedienung nach normalem Ende, Escape und Raumwechsel. Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Im Testprotokoll sehen, ob eine Verzweigung erreicht wurde](acceptance/V6_STATION_DEBUG_CHECKPOINT.md#nachweis-im-regulären-studio). Die normale Interaktionsaktion speichert eine Testmarke ohne Spielfenstertext; ScummVM protokolliert sie nur bei aktiver Diagnose. Beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Abweichung zweier veränderlicher Relaiswerte](acceptance/V6_STATION_RELAY_OFFSET_PLAN.md#nachweis-im-regulären-studio). Die normale Aktion speichert den Abstand unabhängig vom führenden Signal. ScummVM bestätigt die Freigabe für gleiche Werte und Abstand 3 in beiden Richtungen, keine Freigabe bei Abstand 4. Desktop und Handy exportieren bytegleich; beide bisherigen Endläufe bleiben.
- **Export:** [Ressourcen im Spielpaket prüfen](acceptance/V6_EXPORT_RESOURCE_INSPECTION.md#nachweis-im-regulären-studio). Ein bestehendes SCUMM-ZIP öffnet sich ohne neuen Build; Desktop und Handy zeigen 144 Professor-Ressourcen. Fünf Kostüme können einzeln oder gesammelt in ihren Originalbytes entnommen werden. Ein fehlender Dateiindex wird klar gemeldet.
- **Professor:** [Aktuelle Spielwerte in Archivlisten](acceptance/V6_LIVE_SELECTION_OPERANDS_PLAN.md#nachweis-im-regulären-studio). Wenn der Archivcode von 41 auf 7 wechselt, passt 41 nicht mehr. Die nummerierte Auswahl übernimmt aktuelle Werte oder den festgelegten Ersatz; ein ungültiger Registerplatz zählt nie als 0. Desktop und Handy exportieren bytegleich; beide bisherigen Endläufe bestanden.
- **Professor:** [Mehrere erlaubte Archivcodes in einer Bedingung](acceptance/V6_PROFESSOR_CHOICE_CODES.md#mehrere-erlaubte-archivcodes). Der normale Vergleich akzeptiert 41, 7 oder 83, während 12 einen getrennten Zweig nimmt. Ungültige Registerplätze lösen die Bedingung nicht aus; eine leere Auswahl folgt dem ausdrücklich gewählten Ersatzwert oder ändert nichts. Am Desktop und Handy bytegleich und mit beiden bisherigen Endläufen bestätigt.
- **Professor:** [Archivwerte per Platznummer zuordnen](acceptance/V6_PROFESSOR_CHOICE_CODES.md). Desktop und Handy exportieren bytegleich. In unverändertem ScummVM bleibt ohne Ersatzwert der vorige Code erhalten; mit Ersatzwert wird dieser auch nach dem Laden nachgewiesen. Beide Enden bleiben erhalten.
- **Station 7:** [Kostüm für die nächste Speicherfreigabe vormerken](acceptance/V6_COSTUME_RESOURCE_PLAN.md#reihenfolge-bei-speicherdruck). Im bytegleichen Desktop-/Handy-Export kehrt ScummVM die Verdrängungsreihenfolge zweier ungetragener Kostüme um. Keines wird sofort entladen. Beide Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Vorgeladenes Kostüm schützen und wieder freigeben](acceptance/V6_COSTUME_RESOURCE_PLAN.md#speicherschutz-und-freigabe). Im bytegleichen Desktop-/Handy-Export bleibt das geschützte Kostüm beim ersten Speicherschub erhalten; nach der Freigabe verdrängt es erst der zweite Schub. Reservekostüme werden auch ohne vorhandenen Wechsel exportiert. Beide ursprünglichen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Kostüm vor einem sichtbaren Wechsel vorbereiten](acceptance/V6_COSTUME_RESOURCE_PLAN.md#nachweis-im-regulären-studio). Desktop und Handy exportieren bytegleich. In unverändertem ScummVM lädt das Kostüm beim Alarmfeld, ohne das Aussehen zu ändern; der Wechsel am Statusfeld übernimmt die Studiofarben. Beide ursprünglichen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Vorgeladenen Raum für die nächste Speicherfreigabe vormerken](acceptance/V6_ROOM_RETENTION_WITNESSES.md#reihenfolge-bei-speicherdruck). In unverändertem ScummVM ändert der bytegleiche Desktop-/Handy-Export die Verdrängungsreihenfolge zweier unbesuchter Räume, ohne einen sofort zu entladen. Beide Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Vorgeladenen Raum vor Verdrängung schützen und wieder freigeben](acceptance/V6_ROOM_RETENTION_WITNESSES.md#nachweis-im-regulären-studio). Der bytegleiche Desktop-/Handy-Export hält den Reaktor beim ersten Speicherschub. Aufheben führt erst unter erneutem Speicherdruck zur Verdrängung. Der normale Durchgang lädt ihn wieder; beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Einen Zielraum vor dem Betreten laden](acceptance/V6_ROOM_PRELOAD_PLAN.md#nachweis-im-regulären-studio). Derselbe Desktop-/Handy-Export lädt den Reaktor beim Statusfeld, ohne ihn zu betreten. Im Kontrollprojekt lädt er erst an der Osttür; beide bisherigen Endläufe und der Kontrollspielstand bleiben erhalten. Expliziter Raumschutz bleibt offen.
- **Station 7:** [Einen vorbereiteten Ton vor Verdrängung schützen und wieder freigeben](acceptance/V6_SOUND_RETENTION_PLAN.md#nachweis-im-regulären-studio). Derselbe Desktop-/Handy-Export hält den Ton beim ersten Speicherschub und lädt ihn nach Freigabe und zweitem Schub erst beim Abspielen neu. Beide bisherigen Endläufe bestanden. Vormerken ändert nachweislich die Verdrängungsreihenfolge, ohne den Ton sofort zu entladen.
- **Station 7:** [Einen eigenen Ton vor dem ersten Abspielen laden](acceptance/V6_RESOURCE_LIFETIME_PLAN.md#nachweis-voc-vorladen). Desktop und Handy exportieren bytegleich. In unverändertem ScummVM bleibt die Vorbereitung stumm; ohne Vorladen wird der Ton erst beim Start geladen. Beide bisherigen Endläufe bestanden. Speicherhalteaktionen bleiben separat offen.
- **Station 7:** [Einen spielweiten Ablauf beim Verlassen des Raums starten](acceptance/V6_ROOM_EXIT_EVENT_PLAN.md). Der bytegleiche Desktop-/Handy-Export löst die Nachbereitung an beiden Ausgängen aus. Rückwege starten sie nicht; Laden stellt ihren Prüfvermerk ohne neuen Start wieder her. Beide bisherigen Endläufe bleiben erhalten.
- **Station 7:** [Einen spielweiten Ablauf beim Spielstart auslösen](acceptance/V6_GAME_START_EVENT_PLAN.md). Im normalen Studio angelegt, auf dem Telefon wieder geöffnet und bytegleich exportiert. Die Systembereitschaft läuft in unverändertem ScummVM einmal vor der ersten Eingabe; Rückkehr und Laden starten sie nicht erneut. Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Eine Wartungsdiagnose aus zwei Räumen steuern](acceptance/V6_STATION_GAME_WIDE_DIAGNOSIS.md). Der reguläre Editor verknüpft denselben spielweiten Ablauf mit beiden Räumen. Im identischen ScummVM-Export läuft er über den Raumwechsel weiter, startet nicht doppelt und lässt sich im anderen Raum abbrechen. Beide bisherigen Endläufe bleiben erhalten.
- **Leuchtturm:** [Raumkamera länger als zehn Sekunden halten](acceptance/V6_ROOM_CAMERA_HOLD_RANGE_PLAN.md). Die künstliche 600-Tick-Grenze ist entfernt; der Browser speichert 660 und öffnet die Karte mobil. ScummVM misst 2,08 gegen 11,20 Sekunden bis zum gleichen Schnitt und bestätigt beide bisherigen Endläufe.
- **Station 7:** [Rätselzustände aus dem Hintergrundablauf setzen](acceptance/V6_ROOM_CUE_PUZZLE_STATE_PLAN.md). Derselbe Studio-Export zeigt den Befund nur nach natürlichem Abschluss; nach Quittieren und nach Rückkehr in den Raum bleibt der Abbruch sichtbar. Beide bisherigen Endläufe bestehen.
- **Professor:** [Zwei veränderliche Spielwerte im normalen Editor vergleichen](acceptance/V6_COMPARE_LIVE_GAME_VALUES_PLAN.md). Derselbe Hinweis reagiert auf passende und falsche Zahlencodes; ungültige Auswahl löst keinen Vergleich aus. Der reguläre mobile Studio-Export ist bytegleich zum in ScummVM gespielten Export.
- **Professor:** [Spielwert aus einem gewählten Archivfach für spätere Rätsel merken](acceptance/V6_GAME_VALUE_TRANSFER_PLAN.md). Die Auswahl allein verändert den gemerkten Wert nicht. Ungültige Auswahl und Laden erhalten den zuletzt gültigen Wert im unveränderten ScummVM.
- **Professor:** [Spielzustand wählt den Listenplatz](acceptance/V6_STATE_LIST_DYNAMIC_INDEX_PLAN.md). Das Foto schreibt in das ausgewählte Archivfach statt in einen fest verdrahteten Platz. Der normale Editor speichert und öffnet den Ablauf mobil; Stock ScummVM bestätigt beide Fächer, Auswahl 0 ohne Änderung, Speichern/Laden und die bisherigen Enden.
- **Professor:** [Einen gewählten Bereich einer Rätselwerteliste mischen](acceptance/V6_STATE_LIST_SHUFFLE_PLAN.md). Im normalen Studio gespeichert und mobil geöffnet; Stock ScummVM zeigt eine gültige neue Reihenfolge, unveränderte Randplätze und denselben Code nach Laden. Beide bisherigen Enden blieben erhalten.
- **Professor:** [Zusammengehörige Rätselwerte in einer Werteliste verwalten](acceptance/V6_STATE_LISTS_PLAN.md). Drei Plätze im normalen Studio gespeichert und mobil wieder geöffnet; derselbe Export zeigt den neuen Hinweis nur mit dem richtigen mittleren Wert und nach Laden erneut. Beide bisherigen Enden bleiben erhalten.
- **Station 7:** [Licht, Ton oder einen anderen Hintergrundablauf beim Betreten starten](acceptance/V6_STATION_ROOM_CUE.md#nachweis-beim-betreten-eines-raums-starten). Der im Studio gespeicherte Export startet über zwei echte Türen. Beim Verlassen verstummt der laufende Ton, bei Rückkehr startet der Ablauf erneut. Beide bisherigen Enden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Rätsel im normalen Interaktionseditor an drei oder mehr Bedingungen knüpfen](acceptance/V6_INTERACTION_CONDITION_ROWS.md). Der mobil wieder geöffnete Export unterscheidet ursprüngliche Beschreibung, geschlossene und geöffnete Schleuse am selben Statusfeld. Beide bisherigen Endläufe und der native Kontrollspielstand bleiben erhalten.
- **Station 7:** [Am selben Objekt mehrere Hinweise aus verknüpften Zuständen erstellen](acceptance/V6_COMPOUND_LOOK_AT_VARIANTS.md). Vor dem Alarm bleibt die ursprüngliche Beschreibung; während und nach der Quittierung erscheinen zwei verschiedene Hinweise. Überlappende Varianten bleiben unzulässig.
- **Station 7:** [Ein Spielverb ausblenden, sichtbar sperren und freigeben](acceptance/V6_VERB_AVAILABILITY_PLAN.md). Im normalen Studio gespeichert und wieder geöffnet; unverändertes ScummVM prüft Sichtbarkeit, Mausklicks und Taste. Beide bisherigen Endläufe bleiben erhalten.
- **Leuchtturm:** [Inventarraster im normalen Studio ändern](acceptance/V6_INVENTORY_LAYOUT_PLAN.md). Standard und kompaktes Raster bestehen Rätsel, Speichern/Laden und den bisherigen Endlauf. Neun Gegenstände lassen sich im kompakten Raster korrekt auf drei Seiten anwählen.
- **Station 7:** [Rätsel auf den Abstand eines bewegten Raumobjekts reagieren lassen](acceptance/V6_DISTANCE_ROOM_OBJECT.md). Im normalen Studio gespeichert und neu geöffnet; derselbe Export wählt nach Verschieben und Rückkehr die passende Reaktion. Beide Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Abstand zweier Figuren bei unveränderter Position](acceptance/V6_DISTANCE_ACTOR_SCALING.md). Derselbe Vergleich reagiert auf die tatsächliche Größe des Wartungsroboters; Hin- und Rückwechsel sowie beide Endläufe sind nativ nachgewiesen.
- **Station 7:** [Rätsel auf einen festen Raumpunkt reagieren lassen](acceptance/V6_DISTANCE_ROOM_POINT.md). Im normalen Editor X/Y eingeben, außerhalb des Raums liegende Koordinaten abweisen, beide Varianten speichern und nativ bei unveränderter X-Position prüfen. Eine spätere Voreinstellung überschreibt eingegebene Raumfarben nicht mehr.
- **Station 7:** [Rätsel auf tatsächlichen Abstand reagieren lassen](acceptance/V6_RELATIVE_DISTANCE.md). Dasselbe Statusfeld kann knapp unter, genau an und über einem Grenzwert verschieden reagieren. Das aufgenommene Relais zählt nicht mehr als Raumziel; beide ursprünglichen Enden bleiben erhalten.
- **Station 7:** [Eine Figur am aktuellen Anlaufpunkt eines Raumobjekts einsetzen](acceptance/V6_PLACE_ACTOR_AT_OBJECT.md). Derselbe Schritt folgt dem verschobenen Ausgang; ein aufgenommenes Ziel versetzt die Figur nicht. Das Türziel ist auch nach Escape belegt. Beide ursprünglichen Enden bleiben erhalten.
- **Station 7:** [Richtung nach Figur oder Raumobjekt wählen](acceptance/V6_FACE_NAMED_TARGET.md). Derselbe Ablauf richtet den Roboter je nach Standort der Technikerin nach Westen oder Osten aus. Die Drehung vor der Folgeaktion ist auch nach Escape belegt; beide bisherigen Enden bleiben erhalten.
- **Studio-Start:** Der verwaltete Compiler lässt sich auch in einem frischen Debian-Dev-Container installieren, wenn das vorinstallierte, für Studio nicht benötigte Yarn-Archiv einen fehlenden Signaturschlüssel meldet. Der Installer verwendet dafür ausschließlich die signierte Debian-Basisquelle und verändert die systemweiten Paketquellen nicht. [Der unveränderte Startablauf](https://github.com/nauen/adventure_studio/actions/runs/47707062309/artifacts/16011797272) öffnet anschließend Leuchtturm ohne manuelle Compilerangabe und exportiert exakt die in [Stock ScummVM geprüften Spieldateien](https://github.com/nauen/adventure_studio/actions/runs/47676980069/artifacts/15999605940). Keine Freigabe der Distributionsphase.
- **Station 7:** [Zu einer Figur oder zu einem benannten Raumobjekt laufen](acceptance/V6_WALK_TO_TARGET.md). Der im Studio gespeicherte und wieder geöffnete Export findet den Roboter auf beiden Seiten, läuft zum Anlaufpunkt der Tür und beendet dieselbe Bewegungsfolge auch nach frühem und mittlerem Escape. Beide Originalenden bleiben erhalten.
- **Figuren und Kostüme:** [Bilder einzelner Kostümebenen visuell sortieren](acceptance/V6_COSTUME_LAYER_TIMELINE.md). Am Desktop bearbeiten, mobil wieder öffnen und denselben Station-7-Export in ScummVM spielen. Beide bisherigen Endläufe blieben erhalten.
- **Figuren und Kostüme:** [Zwei Kostümebenen unabhängig animieren](acceptance/V6_AUTHOR_COSTUME_LAYERS.md). Der Pilot behält seine Körperbewegung; sein Signalarm läuft auf einer eigenen Ebene und verschwindet beim Stehen. Am Desktop erstellt, mobil erneut geöffnet und im identischen ScummVM-Export mit beiden bisherigen Endläufen bestätigt.
- **Figuren und Kostüme:** [Kostüm mit Originalpalette herunterladen](acceptance/V6_STANDALONE_COSTUME_DOWNLOAD.md). Am Desktop und Handy dasselbe klassische COST, die passende Palette und optional Animationsnamen mit Präfix. Das Studio-Projekt bleibt bytegleich.
- **Figuren und Kostüme:** [Kostümebenen beim Animationswechsel erhalten](acceptance/V6_COSTUME_LAYER_CONTEXT.md). Am Handy und am Desktop verschwindet die vordere Ebene beim Gehen und erscheint mit dem richtigen Bild wieder. Der Körper bleibt stehen; die Vorschau verändert weder Dateien noch Projekt.
- **Figuren und Kostüme:** [Vorhandene SCUMM-Kostümanimation abspielen, pausieren oder bildweise ansehen](acceptance/V6_COSTUME_ANIMATION_VIEW.md). In zwei Browsergrößen läuft der Pilot im Kreis, hält Schritt 3 beim Pausieren und setzt bei Schritt 4 fort. Die einzelne Geste endet auf ihrem letzten Bild. Projekt und Quelldateien bleiben unverändert. Mehrschichtige Zustandswechsel und weitere native Formate bleiben offen.
- **Figuren und Kostüme:** [Vorhandenes klassisches SCUMM-Kostüm mit externer Palette ansehen](acceptance/V6_COSTUME_VIEW_PLAN.md). Das originale Station-7-Bild blieb einschließlich Deckkraft pixelgleich; Größe und Anker werden angezeigt. Der Vorgang ändert das Projekt nicht. Animationswiedergabe bleibt offen.
- **Station 7:** [Ein Objekt erst hinter einer geöffneten Abdeckung finden](acceptance/V6_OBJECT_VISIBILITY.md). Im normalen Raumeditor gespeichert und wieder geöffnet. Unverändertes ScummVM zeigt und akzeptiert den Schalter nur bei geöffneter Abdeckung, einschließlich Verbergen nach Schließen. Beide Ausgangsläufe bleiben erhalten.
- **Station 7:** [Eine Figur anheben oder absenken und auf ihre Höhe reagieren](acceptance/V6_ACTOR_ELEVATION.md). Normal im Interaktionseditor gespeichert und wieder geöffnet; derselbe Export bewegt den Wartungsroboter nach oben, unter Bodenhöhe und zurück, ohne seine Laufposition zu ändern. Zwei Hinweise, beide ursprünglichen Enden und der Kontrollspielstand wurden in unverändertem ScummVM bestätigt.
- **Professor:** [Eigenes Gesprächsthema derselben Figur anlegen](acceptance/V6_PROFESSOR_MULTIPLE_TOPICS_PLAN.md). Im normalen Dialogeditor angelegt, umbenannt, gespeichert und wieder geöffnet; Assistentin und Archivar schalten ihre zusätzlichen Themen mit Gegenständen frei. ScummVM erhält alte Auskünfte und beide bisherigen Endläufe.
- **Station 7:** [Objekt-Zeitfenster länger als zehn Minuten einstellen](acceptance/V6_LONG_OBJECT_WINDOW.md). 601 Sekunden im normalen Studio gespeichert und wieder geöffnet; exakt derselbe Export läuft in ScummVM ab und weist die verspätete Schleusenöffnung ab.
- **Station 7:** [Eine 129. globale Variable im normalen Studio anlegen](acceptance/V6_GLOBAL_VARIABLE_CAPACITY.md). Sie ist nach Wiederöffnen vorhanden und entscheidet im selben ScummVM-Export auch nach Laden über das Schleusen-Zeitfenster; beide Endläufe bleiben erhalten.
- **Station 7:** [Beim Ansehen eines Objekts einen bedingten Hinweis zeigen](acceptance/V6_LOOK_AT_CLUE.md). Derselbe im normalen Editor angelegte, gespeicherte und wieder geöffnete Export zeigt in ScummVM erst die gewohnte Beschreibung und nach Zustandswechsel den Rätselhinweis. Beide Endläufe und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Ein Spielverb umbenennen und per neuer Taste auslösen](acceptance/V6_VERB_LABEL_AND_KEY_PLAN.md). Normal im Studio gespeichert, wieder geöffnet und bytegleich in ScummVM geprüft. Aus Open/O wird Scan/X, Rückstellung aktiviert O wieder; beide alten Enden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Rätsel auf einen Zufallswert reagieren lassen](acceptance/V6_RANDOM_VALUE_PLAN.md). Im normalen Studio einen Bereich speichern, wieder öffnen und denselben Export spielen. Die Variable liefert im Normalweg und nach Escape nur −2, −1 oder 0; beide alten Enden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Eine Meldung bestätigen lassen](acceptance/V6_MODAL_MESSAGE_PLAN.md). Im normalen Studio erstellt, bearbeitet und wieder geöffnet. Unverändertes ScummVM prüft denselben Export: lesbarer Text wartet auf Enter, erst dann erscheint die Folgemeldung. Beide alten Enden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Bildtext getrennt von Raummeldungen zeichnen](acceptance/V6_RASTER_TEXT_PLAN.md). Im normalen Studio bearbeitet, gespeichert, neu geöffnet und derselbe Export in ScummVM geprüft. Beide Textkanäle sind sichtbar, die NPC-Bilder und beide bisherigen Enden bleiben erhalten.
- **Station 7:** [Rätsel auf die tatsächliche Zeichenebene einer Figur reagieren lassen](acceptance/V6_ACTOR_LAYER_CONDITION_PLAN.md). Drei Varianten im normalen Editor gespeichert und wieder geöffnet. Unverändertes ScummVM unterscheidet im selben Export 0, +1 und −1. Beide alten Enden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Raummeldung ohne sprechende Figur](acceptance/V6_ROOM_NOTICE_PLAN.md). Im normalen Editor anlegen, bearbeiten, speichern, erneut öffnen und denselben Export in ScummVM prüfen. Der Text erscheint an eigener und an Standardposition, ohne die NPC-Bilder zu ändern; beide Enden und Kontrollspielstand bleiben erhalten.
- **Station 7:** [Zeichenreihenfolge überlappender Figuren ändern](acceptance/V6_ACTOR_DRAW_ORDER_PLAN.md). Im regulären Editor anlegen, speichern, wieder öffnen und denselben Export in ScummVM spielen. Ohne Positionswechsel wechselt der Vordergrund; Ebene 0 stellt ihn pixelgleich wieder her. Wand, beide Enden und Kontrollspielstand bleiben erhalten.
- **Interaktionseditor:** Die Raumauswahl reagiert wieder im normalen Browser. [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47670178287/artifacts/15996975217) wechselte nach Service, zeigte die richtigen Objekte, öffnete die Interaktion und zeigte anschließend die passende Raumvorschau. Das [Chrome-Profil](https://github.com/nauen/adventure_studio/actions/runs/47666386970/artifacts/15994632925) fand Wiederholungen unveränderter Ladeanzeigen im Gradio-Frontend. Die auf das geprüfte Bündel begrenzte Korrektur berührt weder Projekte noch Spiel-Exporte. Beim Wechsel auf einen offiziellen Gradio-Stand ohne diesen Engpass anhand derselben Browserprüfung wieder entfernen.
- **Station 7:** [Auf einen benannten Hintergrundablauf warten](acceptance/V6_WAIT_ROOM_CUE.md). Zwei normale Interaktionen speichern, in frischem Chrome wieder öffnen und denselben Export in ScummVM spielen. Die Szene folgt dem Ende des Warnsignals statt einer festen Pause; Frist und Escape lassen beide Hintergrundabläufe weiterlaufen. Beide ursprünglichen Enden und der Kontrollspielstand bleiben erhalten.
- **Station 7:** [Szenenschritte an den tatsächlichen Animationsmarker binden](acceptance/V6_WAIT_ANIMATION_MARKER.md). Im normalen Studio ist ein Wartepunkt mit Figur, Marker und Höchstdauer speicherbar. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47640317839/artifacts/15984716003) bestätigt dieselbe Folgereaktion bei zwei Tempi, bei unerreichbarem Marker die eingestellte Frist und bei Escape denselben Endzustand. Beide bisherigen Endläufe und der Speicherprüfpunkt bleiben.
- **Station 7:** [Interaktionen an Animationsmarker binden](acceptance/V6_ACTOR_ANIMATION_CONDITION_PLAN.md). Im normalen Editor zwei Reaktionen am Statusfeld angelegt, gespeichert und erneut geöffnet. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47627192009/artifacts/15978522256) wählt vor und ab dem zweiten Marker bei zwei Tempi die passende Reaktion, auch nach erneutem Start der Animation. Beide Endläufe und der bisherige Speicherprüfpunkt bleiben.
- **Leuchtturm:** [Mehr als fünf Sprachen sichtbar auswählen](acceptance/V6_LANGUAGE_CAPACITY_PLAN.md). Einen zehnsprachigen Katalog normal importieren, speichern, neu öffnen und exportieren. Im gleichen Export in ScummVM wechseln Name, Untertitel und Stimme beim Blättern; Laden stellt die niederländische Auswahl sichtbar wieder her.
- **Station 7:** [Ein Warnsignal parallel laufen lassen](acceptance/V6_STATION_ROOM_CUE.md). Eigene Hintergrundabläufe im normalen Interaktionseditor anlegen und starten; am Statusfeld stoppen oder beim Raumwechsel beenden. Derselbe in Chrome gespeicherte, neu geöffnete und exportierte Spielstand hat alle drei Wege sowie beide bisherigen Enden in unverändertem ScummVM bestanden. S02 bleibt teilweise belegt; vollständige v6-Abdeckung und Timeline-Abnahme bleiben offen.
- **Inventareditor:** [Zwei Regeln für dasselbe Ziel](acceptance/V6_INVENTORY_RULE_FORM.md) laden mit ihren eigenen Antworten. Chrome bestätigt getrennte Bedienung per Maus und Tastatur, gezielten Verbrauch und gezieltes Entfernen. Gebundene Erfolgsabläufe bleiben dabei unverändert.
- **Leuchtturm:** [Objekte während eines Rätsels umbenennen](acceptance/V6_OBJECT_RENAME_PLAN.md). Die Notiz und der feste Ausgang werden im normalen Interaktionsformular geändert. ScummVM zeigt die neuen Namen nach Rückkehr; ein separates übersetztes Spiel behält den enthüllten Namen bei Sprachwechsel und nach Laden. Ein anderer Objektname folgt weiterhin der Sprache.
- **Dialogeditor:** Nach dem Import mehrerer PNGs wird die Duplikatwarnung sofort mit dem gespeicherten Stand angezeigt. [Echter Chrome-Test](https://github.com/nauen/adventure_studio/actions/runs/47516052730) prüft den gesperrten zweiten Import vor und nach dem Download; beide Frames sind im Projekt exakt einmal enthalten und der Gesamtdatei-Hash bleibt gleich.
- **Station 7:** [Licht oder eine andere Szenenaktion an einen Musikschlag binden](acceptance/V6_MUSIC_SYNC_ACCEPTANCE.md). Beide im Studio gespeicherten und wieder geöffneten Exporte treffen Schlag 15 trotz unabhängigem Tempo; Escape springt zum Zielzustand, beide Spielenden bleiben erreichbar. Der [normale mehrsprachige Export](acceptance/V6_SAVED_LANGUAGE_CATALOG.md) stellt Sprache, Stimme und Objektname nach nativem Laden wieder her. Die Erweiterung größerer Sprachauswahlen ist oben separat belegt.
- **Station 7:** [Laufende Musik zu einem Schlag springen oder mit gehaltenen Noten fortsetzen](acceptance/V6_INTERACTIVE_MUSIC_POSITION_PLAN.md). Im normalen Editor gespeichert und neu geöffnet. [Unverändertes ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47524100034/artifacts/15935985130) unterscheidet hörbar beide Modi und bestätigt frühen und späten Escape sowie beide bisherigen Endläufe.
- **Station 7:** [Laufende Musikphrase wiederholen und freigeben](acceptance/V6_INTERACTIVE_MUSIC_LOOP_PLAN.md). Im normalen Editor ganze Schläge samt Wiederholungszahl speichern und wieder öffnen. [Der exakt verlinkte Export](https://github.com/nauen/adventure_studio/actions/runs/47511408202/artifacts/15929428591) spielt zwei zusätzliche Wiederholungen; Escape beendet sie ohne Neustart. Beide bisherigen Endläufe bestanden.
- **Station 7:** [Laufende Musik für Funk absenken und wieder anheben](acceptance/V6_INTERACTIVE_MUSIC_PLAN.md). Im normalen Editor speichern und wieder öffnen. [Der exakt verlinkte Export](https://github.com/nauen/adventure_studio/actions/runs/47508500054/artifacts/15928595073) spielt den späteren Ton ohne Neustart, stellt den Pegel auch nach Escape wieder her und erhält beide bisherigen Endläufe. Nächster Teilfall: Musikphrase wiederholen und freigeben.
- **Leuchtturm:** [Rätsel reagieren auf tatsächlichen Inventarbesitz](acceptance/V6_INVENTORY_POSSESSION.md). Regulär angelegt, gespeichert, wieder geöffnet und exportiert; unverändertes ScummVM bestätigt die Reaktion vor Aufnahme, mit Draht und nach Verbrauch. [Inventaranzahl als Bedingung](acceptance/V6_INVENTORY_COUNT_PLAN.md) ist ebenfalls abgenommen: dieselbe Aktion reagiert in unverändertem ScummVM auf 2 → 4 → 3 Gegenstände. [Übergabe und Rückgabe durch eine Figur](acceptance/V6_INVENTORY_HANDOFF_PLAN.md) sind jetzt ebenfalls abgenommen, einschließlich nativem Laden, ausbleibendem Duplikat und ursprünglichem Rezept.
- **Station 7:** [Kostüm wechseln und Verkleidung als Rätselbedingung](acceptance/V6_RUNTIME_COSTUME_DISGUISE_PLAN.md) im regulären Editor abgenommen; Original → Verkleidung → stabil → Original in Stock ScummVM, beide Endläufe unverändert. [Bewegung als native Rätselbedingung](acceptance/V6_ACTOR_MOVEMENT_CONDITION_PLAN.md) ist ebenfalls nachgewiesen: Das Statuspanel reagiert auf denselben Roboter am Start, mitten auf dem Weg und am Ziel. Beide Endläufe bestanden. [Rätselbedingungen anhand tatsächlicher X/Y-Raumpositionen](acceptance/V6_ACTOR_POSITION_CONDITION_PLAN.md) sind jetzt im regulären Editor und in Stock ScummVM nachgewiesen, auch genau an beiden Grenzen. Beide Endläufe bestanden. [Rätselbedingungen anhand der tatsächlichen Blickrichtung](acceptance/V6_ACTOR_FACING_CONDITION_PLAN.md) sind ebenfalls abgenommen: West und Ost lösen getrennte Reaktionen aus, Nord keine. Die Position und die beiden ursprünglichen Endläufe bleiben unverändert. [Tatsächliche Anlaufposition verschobener Raumobjekte](acceptance/V6_OBJECT_POSITION_CONDITION_PLAN.md) im regulären Editor ergänzt und in Leuchtturm nativ geprüft.
- **Leuchtturm:** [Rätselbedingungen anhand tatsächlicher Objektklassen](acceptance/V6_OBJECT_CLASS_CONDITION_PLAN.md) sind für die Anklickbarkeit nativ abgenommen. Vor der Sperre und nach Freigabe bewegt der Lichtschalter die Lampe, während der Sperre nicht; die passende Variante ist jeweils sichtbar. Beide Endläufe bestanden.
- **Leuchtturm:** [Kameraschnitt und Schwenk im laufenden Spiel](acceptance/V6_CAMERA_CUT_PLAN.md) sind im regulären Editor abgenommen. Unverändertes ScummVM bestätigt direkte Bildwechsel, 29 unterscheidbare Zwischenpositionen beim Schwenk und denselben Endausschnitt nach Escape. Beide Endläufe bestanden. Weiter: Kamera und Figurenführung für zusammenhängende Szenen belegen; vollständige ScummC-v6-Abdeckung bleibt offen.
- **Leuchtturm:** [Kamera folgt nach einem Zwischenshot wieder der Spielfigur](acceptance/V6_CAMERA_EGO_PLAN.md). Im normalen Editor gespeichert und erneut geöffnet; unverändertes ScummVM zeigt echtes Nachführen beim Laufen nach rechts und links, auch nach Escape. Beide Endläufe bestanden.
- **Leuchtturm:** Die [Perspektivvorschau](https://github.com/nauen/adventure_studio/pull/596) behält den Entwurf beim Bearbeiten eines anderen Objekts. Der [Chrome-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47265417869/artifacts/15808606902) zeigt nach frischem Öffnen und erneutem Laden im selben Tab denselben gespeicherten Wert (167/255).
- **Dialogeditor:** [Sprechpose und Kostümkopie](https://github.com/nauen/adventure_studio/pull/597) sind wieder zuverlässig speicherbar. [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47266305191/artifacts/15809342940) bestätigt das eigene Kostüm der Zeugin im Download; das Kostüm der anderen Figur, die Frames und die Dialogbindungen bleiben erhalten.
- **Station 7:** [Kostümfarbe setzen und zurücksetzen](https://github.com/nauen/adventure_studio/actions/runs/47266273158/artifacts/15809497978) ist im Studio und im exakt verlinkten ScummVM-Spiel belegt. Der Schutzanzug färbt sich Orange → Magenta → Orange, auch nach Escape. Beide Endläufe funktionieren. [Abnahme und Restumfang](acceptance/V6_ACTOR_PALETTE_REMAP.md).
- **Leuchtturm:** [Feste Figurengröße und Rückkehr zur Walkbox-Perspektive](https://github.com/nauen/adventure_studio/actions/runs/47269816878/artifacts/15811316386) im unveränderten Referenzprojekt nachgewiesen. Die rote Kostümfläche ist kurz kleiner und wird auch nach Escape vollständig wiederhergestellt. Beide Endläufe bestanden. [Abnahme und Restumfang](acceptance/V6_ACTOR_SCALE.md).
- **Leuchtturm:** [Native Z-Maske wieder als Bild öffnen und übernehmen](https://github.com/nauen/adventure_studio/actions/runs/47273600690/artifacts/15811923751). Original-ZP01 der Maschinenkammer pixelgenau als BMP/PNG laden, prüfen und im Raumeditor wiederherstellen. Der Export enthält denselben nativen Maskenblock und beide bisherigen Endläufe bestehen. [Abnahme und Restumfang](acceptance/V6_ZPLANE_ARTWORK_EXCHANGE.md).
- **Station 7:** [Lauftempo und Schrittanimation getrennt einstellen](https://github.com/nauen/adventure_studio/actions/runs/47277848842/artifacts/15813384887). Im unveränderten ScummVM läuft der Pilot dieselbe Strecke in 0,372 statt 1,355 Sekunden. Bei gleicher Geschwindigkeit sind 10 statt 1 Posenwechsel sichtbar. Escape stellt den Startpunkt wieder her; beide bisherigen Endläufe bestanden. [Abnahme und Restumfang](acceptance/V6_ACTOR_CADENCE_PLAN.md).
- **Professor:** [Native Sprachausgabe mit eigenen Mundmarken](https://github.com/nauen/adventure_studio/actions/runs/47280428806/artifacts/15815536646) im bestehenden Büro. Bei derselben Aufnahme verschieben geänderte Marken [die sichtbaren Mundwechsel](https://github.com/nauen/adventure_studio/actions/runs/47282618324/artifacts/15816014625). Escape stoppt die Sprache und führt zur geschlossenen Pose; beide früheren Endläufe bestanden. [Abnahme und Restumfang](acceptance/V6_NATIVE_LIP_SYNC_PLAN.md).
- **Leuchtturm:** [Objektbild mit statischem Raumhintergrund füllen](https://github.com/nauen/adventure_studio/actions/runs/47285083194/artifacts/15817347891). Der Palettenplatz wird vor dem Anwenden geprüft und gespeichert. ScummVM zeigt den unveränderten Notizrahmen und 196 Pixel aus dem Hintergrund; beide bisherigen Endläufe bestanden. [Abnahme und Restumfang](acceptance/V6_OBJECT_BACKGROUND_KEY.md).
- **Leuchtturm:** [Indizierte Objektbilder als BMP oder PNG ohne Verlust der Plätze übernehmen](https://github.com/nauen/adventure_studio/actions/runs/47287135318/artifacts/15819841967). Zwei gleichfarbige Notizbilder behalten unterschiedliche Innenpixel. Der Hintergrundschlüssel ersetzt je die anderen 98, der Rahmen bleibt erhalten. Beide bisherigen Endläufe im BMP-Export bestanden. [Abnahme und Restumfang](acceptance/V6_EXACT_INDEXED_OBJECT_IMAGE_PLAN.md).
- **Leuchtturm:** [Nativer Raum-TRNS-Index aus dem Studio](https://github.com/nauen/adventure_studio/actions/runs/47289633911/artifacts/15819048503). Der explizite Index bleibt nach Speichern und Wiederöffnen erhalten; die verlinkte Ausgabe ändert nur das Metadatenbyte. Die bisherige Grafik und beide Endläufe bleiben intakt. [Abnahme und Restumfang](acceptance/V6_ROOM_TRNS_AUTHORING_PLAN.md).
- **Station 7:** [Native Soundstatus-Bedingung](https://github.com/nauen/adventure_studio/actions/runs/47294978512/artifacts/15822600191) aus dem regulären Studio gespeichert, wieder geöffnet und exportiert. Dieselbe Interaktion reagiert vor, während und nach dem Ton unterschiedlich; beide bisherigen Endläufe bleiben. [Abnahme und Restumfang](acceptance/V6_NATIVE_LIVE_CONDITIONS_PLAN.md).
- **Station 7:** [Native Figurenanwesenheit](https://github.com/nauen/adventure_studio/actions/runs/47305212795/artifacts/15827440169) aus dem regulären Studio gespeichert, wieder geöffnet und exportiert. Dieselbe Figur wird im Service-Raum als anwesend und in der Luftschleuse als abwesend geprüft. Soundbedingungen und beide bisherigen Endläufe bleiben erhalten. [Abnahme und Restumfang](acceptance/V6_NATIVE_LIVE_CONDITIONS_PLAN.md).
- **Leuchtturm:** [Bewegtes Objekt ohne Restbild](https://github.com/nauen/adventure_studio/actions/runs/47309887800/artifacts/15829165945): Das Bild der Lampe und das Klickziel wechseln zusammen an den neuen Ort. Am alten Ort bleibt kein Restbild; er ist nicht mehr anklickbar. Ein Klick am neuen Ort stellt den Ausgangszustand wieder her. Beide bisherigen Endläufe bleiben erhalten.
- **Station 7:** [Zugewiesene Laufbox als Bedingung](https://github.com/nauen/adventure_studio/actions/runs/47315222918/artifacts/15831971024). Der Roboter wechselt beim Alarm zwischen zwei verbundenen Boxen. Dieselbe Interaktion schaltet ohne Spiegelvariable um; Sound, Figurenanwesenheit und beide bisherigen Endläufe bleiben erhalten.
- **Station 7:** [Geometrische Laufbox-Bedingung](https://github.com/nauen/adventure_studio/actions/runs/47379403974/artifacts/15862339216). Der Roboter ist Box 2 zugewiesen und liegt gleichzeitig in der unsichtbaren Box 3. Beide Varianten wurden im Studio angelegt, gespeichert und wieder geöffnet; der reguläre Export und beide bisherigen Enden liefen in unverändertem ScummVM.
- **Tägliche CI:** Die [Inventar-Regression](https://github.com/nauen/adventure_studio/pull/601) erreichte den nativen Endraum; nur der Abschluss lief ins Zeitlimit. Der [Paket-Cache](https://github.com/nauen/adventure_studio/pull/602) funktioniert wieder auf einem frischen Runner. Prüfungen, Takt und Produktgrenzen bleiben unverändert.

**Abgenommen: benannte Raumpaletten als Spielaktion (R13).** [Im Studio](https://github.com/nauen/adventure_studio/actions/runs/47255545475/artifacts/15805190452) zwei Werkstattpaletten mit eigener Vorschau gespeichert und an einen Hotspot gebunden. [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47255545475/artifacts/15804426727) bestätigt Nacht, Morgen und Rückkehr zur Grundpalette, denselben Escape-Endzustand und beide ursprünglichen Endläufe. [Abnahme und Restumfang](acceptance/V6_ROOM_PALETTE_SETS.md).

**Abgenommen: Lichtwechsel im laufenden Spiel (R13).** [Im Studio](https://github.com/nauen/adventure_studio/actions/runs/47248935169/artifacts/15798206258) eine Werkstattfarbe setzen, färben und dimmen, anschließend die Ausgangsfarbe wiederherstellen. [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47249980051/artifacts/15800050630) zeigt vier Farbzustände, einen unveränderten Kontrollpixel, dieselbe Endfarbe nach Escape und beide bisherigen Endläufe. [Abnahme und Restumfang](acceptance/V6_ROOM_LIGHT_ACTIONS.md).

**Abgenommen: laufende Farbzyklen per Hotspot steuern (R12).** [Im Studio](https://github.com/nauen/adventure_studio/actions/runs/47251394987/artifacts/15802086820) Wasser am Hafentor anhalten, drei Sekunden warten und im gewünschten Tempo fortsetzen. [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47251394987/artifacts/15801403350) bestätigt die sichtbare Pause, den Neustart auch nach Escape, den statischen Himmel und beide Endläufe. [Abnahme und Restumfang](acceptance/V6_ROOM_CYCLE_SPEED.md).

**Abgenommen: animierte Hintergrundfarben (R12).** [Im Studio](https://github.com/nauen/adventure_studio/actions/runs/47247720526/artifacts/15793868966) den Wasserzyklus in der Hafenpalette mit Vorschau, Speicherung und Wiederöffnung erstellt. [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47248845837/artifacts/15798770630) zeigt die wechselnden Farben an drei festen Wasserpixeln, einen unveränderten Himmel und beide Endläufe. [Abnahme und Restumfang](acceptance/V6_ROOM_PALETTE_CYCLES.md).

**Abgenommen: Raumhintergründe mit festen Palettenplätzen.** Ein indiziertes BMP oder PNG im visuellen Raumeditor prüfen und ohne Neuzuordnung der Pixel übernehmen. [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47245640455/artifacts/15793171923) bestätigt Speicherung, Wiederöffnung und Schutz belegter Farben; [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47245640455/artifacts/15793644857) das neue Hafenpixel und beide alten Endläufe mit exakt demselben Spiel. [Abnahme und Restumfang](acceptance/V6_EXACT_INDEXED_ROOM_BACKGROUND.md).

**Abgenommen: gezeichnete und native Schriften als Dateien bearbeiten.** [BMP→CHAR #578](https://github.com/nauen/adventure_studio/pull/578) und [CHAR→BMP #579](https://github.com/nauen/adventure_studio/pull/579): indizierte Glyphen adäquat positionieren und als native CHAR herunterladen; umgekehrt ein editierbares, indiziertes BMP mit erhaltenen Slotpositionen laden. Die Operationen ändern das laufende Projekt nicht. Der Rückweg stellt nicht alle ursprünglichen Fontmetriken aus einem einzelnen BMP wieder her.

**Abgenommen: indizierte Bildpaletten im Raumeditor.** [PR #581](https://github.com/nauen/adventure_studio/pull/581): Plätze bei unveränderten sichtbaren Farben tauschen, mehrere Bildpaletten verbinden und die Bildquelle auswählen. Beide [Chrome-Downloads](https://github.com/nauen/adventure_studio/actions/runs/47235854392/artifacts/15788607453) stimmen in Pixelindizes und Palettenplätzen mit den originalen ScummC-Tools überein. Das Leuchtturm-Projekt und die Eingaben bleiben unverändert.

Der [Werkzeugabgleich nach Autorenaufgabe](scumm-v6-reference/SCUMMC_WERKZEUGE.md) und sein optionsgenauer Quellenindex ergänzen die technische Matrix. Das ist keine zusätzliche Phase oder Abnahme ungeprüfter Funktionen.

**Abgenommen: MIDI-Spuren für Raummusik bearbeiten.** [PR #583](https://github.com/nauen/adventure_studio/pull/583): Spuren und Ereignisse prüfen, Spuren zusammenführen oder entfernen, Variante herunterladen oder direkt als Raummusik übernehmen. [Station 7 in Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47239209267/artifacts/15791266451) spielte aus dem exakten Browser-Export die beiden gewünschten Tonmerkmale im Abstand von 0,75 s, ohne die entfernte Kontrollspur. Beide ursprünglichen Endläufe bleiben. [Nachweis und Restumfang](acceptance/V6_MIDI_TRACK_PREPARATION.md).

**Abgenommen: Raumsound mit Gerätevarianten.** [PR #576](https://github.com/nauen/adventure_studio/pull/576): Allgemeine MIDI- und AdLib-Quellen derselben Raumsound-ID im regulären Studio prüfen und zuweisen. [Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47242210937/artifacts/15793230675) spielte aus demselben [exakten Browser-Export](https://github.com/nauen/adventure_studio/actions/runs/47237621226/artifacts/15789872259) je nach Treiber 659 oder 217 Hz; beide bestehenden Station-Endläufe bestanden. Roland, PC Speaker, Einzel-MIDI und gemeinsame VOC-Varianten bleiben getrennte Nachweise. Der ST06-Prüfvertrag bleibt vorbereitet und nicht abgenommen.

**Abgenommen: Walkboxen am Leuchtturm entfernen.** [PR #563](https://github.com/nauen/adventure_studio/pull/563): Eine zusätzliche, verbundene Seitenbox im visuellen Raumeditor entfernt, das Projekt gespeichert und erneut geöffnet. Der [exakte Chrome-Export in ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47143342918/artifacts/15748037406) bestätigt neue Laufgrenze, erhaltene Ankunft, Sicherungsrätsel, Rückweg und beide Endläufe. [Modelltests](https://github.com/nauen/adventure_studio/actions/runs/47137180211) prüfen auch Verbindungen und Rätselbindungen. [Abnahme und Restumfang](acceptance/BOXEDIT_WALKBOX_LIFECYCLE.md).

**Abgenommen: Eigenschaften von Walkboxen bearbeiten.** [PR #565](https://github.com/nauen/adventure_studio/pull/565) bietet alle fünf Originalbits an der gespeicherten Boxauswahl an. Der [Chrome-/ScummVM-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47173286197/artifacts/15759522913) bestätigt Projekt-Roundtrip, identischen Export, unsichtbare Seitenbox als ausgeschlossenes Ziel und einen begehbaren Hauptweg. Das Originalbit „Gesperrt“ bleibt editierbar, ersetzt aber im DOTT-Profil keine Rätselsperre. [Abnahme und Restumfang](acceptance/BOXEDIT_WALKBOX_FLAGS.md).

**Abgenommen: benannte ScummC-Laufzonen und separates SCAL im Raumeditor austauschen.** [PR #566](https://github.com/nauen/adventure_studio/pull/566): [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47190147021) prüft vor der Übernahme, speichert, öffnet erneut und lädt Box- und SCAL-Dateien bytegleich herunter. Der [exakt verlinkte Leuchtturm in ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47189143414/artifacts/15768525500) bestätigt die Werkstattkante X=55 bei Sollkante X=56, Perspektive (164 gegenüber 468 dunklen Figurenpixeln) und beide bestehenden Endläufe. Bei Konflikten bleibt die vorhandene Rätselsperre geschützt. [Abnahme und Restumfang](acceptance/BOXEDIT_RESOURCE_EXCHANGE.md).

**Abgenommen: originale BOXD-Extrakte mit Routen und Perspektive im Raumeditor übernehmen.** [PR #567](https://github.com/nauen/adventure_studio/pull/567): [Der Leuchtturm-Durchlauf](https://github.com/nauen/adventure_studio/actions/runs/47195071395) prüft den bytegleichen Projekt-/Datei-Roundtrip und den exakt verlinkten ScummVM-Export, inklusive reservierter Box 0 und beider Endläufe. [Abnahme und Restumfang](acceptance/BOXEDIT_UPPERCASE_NATIVE.md).

**Abgenommen: fester Maßstab oder Perspektiv-Slot je Laufzone.** [PR #568](https://github.com/nauen/adventure_studio/pull/568): In [Chrome](https://github.com/nauen/adventure_studio/actions/runs/47195371800/artifacts/15769747295) wurden beide Varianten gespeichert und erneut geöffnet. Der [Stock-ScummVM-Vergleich](https://github.com/nauen/adventure_studio/actions/runs/47196304851/artifacts/15771891036) ergibt bei Y=95/Y=135 einen konstanten Figurenumfang mit Wert 132 (208/208 dunkle Pixel) und Tiefenskalierung mit Slot 1 (164/468). Routen und SCAL sind bytegleich; bei beiden Varianten bestanden die ursprünglichen Endläufe normal und nach Laden. [Abnahme](acceptance/BOXEDIT_FIXED_OR_SLOT.md).

**Abgenommen: gespeicherte Laufzonen-Änderungen raumbezogen rückgängig machen und wiederholen.** [PR #569](https://github.com/nauen/adventure_studio/pull/569): Im [Leuchtturm-Lauf](https://github.com/nauen/adventure_studio/actions/runs/47201430540) stellt der visuelle Raumeditor die gelöschte Seitenbox samt Unsichtbarkeitsbit und Routen wieder her. Wiederholen entfernt sie erneut; beim Öffnen einer anderen Projektdatei bleibt kein alter Verlauf aktiv. ScummVM bestätigt die endgültige Laufkante und beide bisherigen Endläufe. [Abnahme](acceptance/BOXEDIT_UNDO.md).

**Abgenommen: benannte Walkboxen im Raumeditor authorieren.** [PR #570](https://github.com/nauen/adventure_studio/pull/570): [Chrome und Compiler](https://github.com/nauen/adventure_studio/actions/runs/47202434045/artifacts/15772218376) bestätigen „Südgang“ nach Speichern, Wiederöffnen, Download sowie Rückgängig nach der Namenslöschung. Original-BOXD bleibt ohne Namensfeld und wird nicht still konvertiert. Die beiden verlinkten Spieldateien sind bytegleich zum bereits in Stock ScummVM abgenommenen Leuchtturm.

**Abgenommen: getrennte BOXD-, BOXM- und SCAL-Dateien im Raumeditor übernehmen.** [PR #571](https://github.com/nauen/adventure_studio/pull/571): [Chrome und ScummC](https://github.com/nauen/adventure_studio/actions/runs/47205114742/artifacts/15772689821) weisen beide Fehlhinweise vor der Übernahme, bytegleichen Download der drei Blöcke nach Projekt-Roundtrip und identische Spieldateien zum bereits abgenommenen Original-BOXD-Leuchtturm nach. [Abnahme](acceptance/BOXEDIT_COMPANION_FILES.md).

**Abgenommen: getrennte Ein- und Ausblendeffekte für Raumwechsel.** [PR #572](https://github.com/nauen/adventure_studio/pull/572): Ein-/Ausblenden als eigenen nativen Schritt authorieren, speichern und öffnen. [Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47217103841/artifacts/15779124062) zeigt Werkstatt → Hafen mit Spalten-Ausblende (135), Pixel-Einblende (128) und beiden bestehenden Endläufen. Beginn der Ausblende normal nach 4,38 s, mit Escape nach 1,85 s. Die Einstellung gilt bis zur nächsten Änderung. Ausblende 2 löst im geprüften ScummVM-Profil einen nativen Abbruch aus und wird mit verständlichem Fehler abgelehnt. [Abnahme und Restumfang](acceptance/R14_ROOM_TRANSITIONS.md).

**Abgenommen: rohes PCM als nativen Raumsound importieren.** [PR #573](https://github.com/nauen/adventure_studio/pull/573): 8-Bit-Mono-PCM hochladen, Quell- und kodierte Rate sehen, als VOC übernehmen und einem Interaktionsschritt zuweisen. [ScummC-Original](https://github.com/nauen/adventure_studio/actions/runs/47207178489/artifacts/15776455707) ergibt identische Dateien für vier Raten. [Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47208726033/artifacts/15775519488) bestätigen den exakt verlinkten Ton am Evakuierungspanel, beide bisherigen Endläufe und unveränderte andere Projektfelder. [Abnahme und Restumfang](acceptance/RAW_PCM_TO_VOC.md).

**Abgenommen: eigene native CHAR-Spielschrift zuweisen.** [PR #575](https://github.com/nauen/adventure_studio/pull/575): Glyphen ansehen, Zuordnungen prüfen und die bearbeitbare Spielschrift übernehmen oder die Standardschrift wiederherstellen. [Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47222137886/artifacts/15781208404) bestätigen Speicherung im ursprünglichen Leuchtturm-Projekt, exakt verlinkte Bytes der anders gezeichneten Schrift, einen sichtbar anderen Dialog (Maskenüberlappung 5,4 %) und beide vorhandenen Endläufe. [Ohne eigene Schrift](https://github.com/nauen/adventure_studio/actions/runs/47220497827/artifacts/15782825093) entstehen bytegleich die abgenommenen Standarddateien. [Grenzen der aktuellen Abnahme](acceptance/V6_CUSTOM_CHARSET_ASSIGNMENT.md).

**Abgenommen: ausgewählte TTF direkt als native Spielschrift verwenden.** [PR #577](https://github.com/nauen/adventure_studio/pull/577): skalierbare Schrift auswählen, Glyphen ansehen, ohne externen Zwischenschritt zuweisen und das gemeinsame Projekt erneut öffnen. [Chrome und Stock ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47225746636/artifacts/15783798189) bestätigen den exakt verlinkten Leuchtturm-Dialog mit sichtbar anderer Schrift (Maskenüberlappung 4,4 %) und beide vorhandenen Endläufe. [ScummC-Konvertierung](https://github.com/nauen/adventure_studio/actions/runs/47224580734/artifacts/15783645811) belegt Ä, Ö, ß und ö im geprüften Katalog. Zusätzliche OTF-/Sprachprofilkombinationen bleiben offen. [Abnahme und Restumfang](acceptance/V6_SCALABLE_FONT_AUTHORING.md).

### R14: Ein-/Ausblenden im Spiel teilweise abgenommen

[PR #564](https://github.com/nauen/adventure_studio/pull/564): Ausblenden in Raumfarbe 0 (Effekt 129), vier Sekunden warten, Lampenabdeckung versetzen und mit Pixelblende (128) einblenden. Der [exakte Chrome-Export in ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47166737242/artifacts/15759486595) zeigt Zwischenframes, den gleichen Endzustand nach Escape und beide unbeschädigten ursprünglichen Endläufe. Der vorhandene Leuchtturm-Regressionslauf prüft den Pfad weiterhin. Für Raumwechsel gilt der getrennte Nachweis oben; weitere Effektvarianten bleiben offen.

### R14: Bildschirmwackeln abgenommen

[PR #561](https://github.com/nauen/adventure_studio/pull/561) bietet Start und Stopp in nativen Interaktionen und hält beim wiederholten Bearbeiten das richtige Objekt ausgewählt. [Der Chrome-Export lief unverändert in ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47136806487/artifacts/15743220728): Die Kulissenkante bewegte sich von Y=214 bis Y=208 und kehrte nach normalem Stopp sowie nach Escape zu Y=214 zurück. Beide ursprünglichen Endläufe bestanden. Die tägliche Station-Regression prüft weiter denselben Browser- und nativen Spielpfad. Übrige Übergangseffekte bleiben als separate R14-Fälle offen.

### LH06 – abgenommen

[PR #556](https://github.com/nauen/adventure_studio/pull/556): In Chrome die Werkstattgrafik, den Sicherungskasten, die begehbare Fläche und die Ankunft vom Hafen auf der gemeinsamen Vorschau bearbeitet, gespeichert, erneut geöffnet und exportiert. [Der durchgehende Browser-/ScummVM-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47120175207/artifacts/15731214635) verifiziert genau die heruntergeladenen Spieldateien und bestätigt den Kulissenmarker, den verschobenen Sicherungskasten, die neue Ankunft und Laufgrenze sowie beide Endläufe (durchgehend und mit Speichern/Laden). Der bestehende tägliche Workflow führt die Prüfungen weiter. Keine Phase-2-Gesamtabnahme.

### PF06 – abgenommen

[PR #555](https://github.com/nauen/adventure_studio/pull/555): Chrome hat im bestehenden Professor-Projekt den neuen Notizbuch-Dialog und den passgeschützten Laborzugang erstellt, gespeichert und erneut geöffnet. Browser-Download, Wiederöffnen und das in unverändertem ScummVM gespielte Projekt sind bytegleich (SHA-256 `4e12a2831e05d35e85225f65fc23b05a448048ed44dc681b7f9c84c40fb56ee2`). [Chrome-Nachweis](https://github.com/nauen/adventure_studio/actions/runs/47106427441/artifacts/15721057498), [Notizbuch-ScummVM](https://github.com/nauen/adventure_studio/actions/runs/47086010195/artifacts/15709256052), [Foto/Archiv und alte Enden](https://github.com/nauen/adventure_studio/actions/runs/47087311962), [gezielter Core](https://github.com/nauen/adventure_studio/actions/runs/47085554970/job/144180526559). Die täglichen Browser- und nativen Jobs übernehmen die gezielten Prüfungen. Kein Diagnose-Trigger auf `main`, keine Gesamtphasenfreigabe. #552 ist durch #555 ersetzt.

### Technischer Vorlauf L10.2

**03.12.2026 – L02–L06 integriert:** [PR #538](https://github.com/nauen/adventure_studio/pull/538) per Squash-Merge [95a4029](https://github.com/nauen/adventure_studio/commit/95a4029d42cde4efc8e3a5ccfff5b0fa68fca03f). Vergleich aller 294 Blob-Pfade des Merge-Baums mit f36eaff: exakt identisch. [Main-Snapshot 46989505579](https://github.com/nauen/adventure_studio/actions/runs/46989505579) 20/20 GREEN (8d2f50e + isolierter Trigger). [Vollregression 46987790713](https://github.com/nauen/adventure_studio/actions/runs/46987790713) 19/20 GREEN einschließlich Core und nativer Inventory-Abnahme; einziges RED Chrome-Dialog. [Gezielter Nachtest 46990993876](https://github.com/nauen/adventure_studio/actions/runs/46990993876/job/143857614687) GREEN auf 264c4aa + isoliertem studio.yml-Trigger: Service, Blocks, HTTP, echter Chrome-Dialog und Artefakt-Upload bestanden. [Browserartefakt 15665048531](https://github.com/nauen/adventure_studio/actions/runs/46990993876/artifacts/15665048531) vorhanden. Vergleich dfe0a2f → f36eaff nur Studio-Callback, Browserregression und Status; 264c4aa → f36eaff nur Status. Kumulativ alle 20 Gates abgedeckt, keine neue Vollregression auf Merge-SHA behauptet. Keine Diagnose-Trigger integriert. Die bisherige Freigabebedingung des Teilpakets ist erfüllt. Konfliktfreies allgemeines Auto-Layout, Menü-Pagination und L07–L19 bleiben offen.

**L07 – erste vertikale Abnahme:** Hub mit zwei unabhängig erreichbaren Nebenräumen, Rückkehr mit beiden Gegenständen und erst dann finaler gesperrter Ausgang. Story → Studio-Vorschau → persistiertes natives Projekt → Stock-ScummVM; stabile Legacy-Raum-/Objekt-IDs und bisherige lineare Exporte erhalten. Mehrfache Eingänge/Zyklen dürfen durch automatisch erzeugte Rückwege keine unerfüllten Sperren umgehen; die Endbedingung muss am finalen Rätsel hängen. Keine künstliche Ersatzquote, keine Zusatzruntime.

**L07.1 – integriert am 03.12.2026:** [PR #539](https://github.com/nauen/adventure_studio/pull/539), Squash [0d9bb74](https://github.com/nauen/adventure_studio/commit/0d9bb7461badf7d49532afdc4d3bd76c32b27482), letzter PR-Head 52834ef. Baumvergleich: alle Produkt-/Testdateien identisch zum PR; nur die zwischenzeitlich auf main fortgeschriebenen Status-/Auditdokumente unterscheiden sich. Test zuerst aa844a1, erster Compiler a842e84. Hub-Autorenbeispiel [room_graph_hub_story.json](../examples/room_graph_hub_story.json), Layouttest 8f51f9e/Fix d4ee94c, nativer Replay ca3abf6, freie Passagen und Erhalt ehemaliger Schlüssel/Platzierungen 2aa611e/18a814b, zusätzliche Passagen reservieren vorhandene Item-/Actor-/Dialog-/lokale Gate-/Rückweg-Footprints 95dd74f/52834ef. Vorschau und Export nutzen dieselbe Inventarreihenfolge und Passagepositionen; unveränderte lineare Hauptpfade behalten Legacy-IDs. Native Abnahme im vorhandenen täglichen Inventory-Workflow: beide Besuchsreihenfolgen, beobachtete Annäherung bei verweigertem Eintritt und Use, null/ein/zwei Schlüssel, Rückbesuche und offene Sperre/Zielraum. Kein neuer Trigger. **Implementiert, integriert und gezielt nativ nachgewiesen (Nachabnahme unten)**; ursprünglich kein RED/GREEN- oder Runtimebeleg. Lokale Umgebung ohne ScummVM/ScummC und ohne direkten GitHub-Netzzugriff; normale Teilintegration nach Diff-/Vertragsreview gemäß täglicher CI-Regel. L07 insgesamt weiterhin offen.

**03.12.2026 – explizit angeforderte Nachabnahme:** Nutzer verlangt reale Actions-Läufe für die letzten Integrationen, fehlende/rote native Abnahmen auslösen und ursächlich bis GREEN korrigieren, erst danach weiterentwickeln. GitHub-API `actions/runs?head_sha=...`: 95a4029 (#538), 0d9bb74 (#539), 2da960c (main) jeweils 0 Läufe vor Auslösung. `gh` lokal nicht installiert und GitHub-DNS nicht verfügbar; autorisierte GitHub-Verbindung hat keinen Dispatch-Aufruf. Isolierter Diagnosebranch [manual-full-20261203-2da960c](https://github.com/nauen/adventure_studio/tree/diagnostics/manual-full-20261203-2da960c), [Run 47000204736](https://github.com/nauen/adventure_studio/actions/runs/47000204736) gestartet (7ae008e); Vergleich zu 2da960c: nur eng auf diesen Branch beschränkter Push-Trigger in native-validation.yml, Produktcode und Tests identisch. 20 Jobs einschließlich L07.1 Hub-Abnahme; tatsächliches Gesamtergebnis noch offen. Keine Triggeränderung auf main. Die ausdrückliche Nachabnahme ist vor L07.2 zu erfüllen.

**Nachabnahme – erster tatsächlicher Fehler:** Vollregression [47000204736](https://github.com/nauen/adventure_studio/actions/runs/47000204736), Core [143890436244](https://github.com/nauen/adventure_studio/actions/runs/47000204736/job/143890436244) GREEN: 764 Unit-Tests, 2 skips, keine Fehler, inklusive Hub/Layout/freie Passagen und Kontinuitäts-/Limit-Prüfung. Inventory-Installationsschritt dauert an, daher gezielter Hub-Lauf [47001247411](https://github.com/nauen/adventure_studio/actions/runs/47001247411) (ccf97fe, nur Diagnoseworkflow variiert): Core-Teiltests und ScummC-Export GREEN, native Replay RED bei no-keys-approached. [Artefakt 15668828394](https://github.com/nauen/adventure_studio/actions/runs/47001247411/artifacts/15668828394) heruntergeladen und ausgewertet: Ego vor Tür, Cursor beeinflusst schwarze Silhouette; Y 114,5 inklusive Fadenkreuz vs ca. 104 ohne dessen Bereich. [Draft #540](https://github.com/nauen/adventure_studio/pull/540) (fbc57b1) parkt Cursor außerhalb Messbereich nach realem Klick; keine Abschwächung der Sperrprüfung, kein Produktcode geändert. [Gezielter Nachlauf 47001684932](https://github.com/nauen/adventure_studio/actions/runs/47001684932) läuft auf ea94c67 (fbc57b1 + isolierter Diagnoseworkflow), Build/Export abgeschlossen, Replay noch offen. L07.2 bis zum Abschluss der angeforderten Nachabnahme gesperrt.

**Nachabnahme L07.1 GREEN:** [Run 47001684932](https://github.com/nauen/adventure_studio/actions/runs/47001684932/job/143895756787) erfolgreich; alle Steps einschließlich Compiler, Studio-Roundtrip, ScummC-Link und beide nativen Besuchsreihenfolgen GREEN. [Artefakt 15669597848](https://github.com/nauen/adventure_studio/actions/runs/47001684932/artifacts/15669597848) heruntergeladen, beide `hub-report.json` zeigen `passed:true`, je 35 Checks inkl. blockiert ohne/mit einem Schlüssel, beide Schlüssel, persistierte Tür, Rückbesuche und Zielraum. #540 per [7a465e0](https://github.com/nauen/adventure_studio/commit/7a465e0bd0bd98b9d518466316e95bb0e9e85d78) gemergt; nur Test-Mauspositionierung, Produktcode identisch. Vollregression [47000204736](https://github.com/nauen/adventure_studio/actions/runs/47000204736) noch in Arbeit (ursprünglicher Teststand ohne Cursorfix); Core und gezielte native L07.1-Abnahme nachgewiesen. Ausstehende Vollregressionsjobs weiterhin prüfen; keine vollständige GREEN-Behauptung.

**03.12.2026 – gezielte Wiederholung der drei stockenden Infrastruktur-Jobs:** [Vollregression 47000204736](https://github.com/nauen/adventure_studio/actions/runs/47000204736) zuletzt 15/20 GREEN, fünf Jobs laufend (Inventory, Language, Station 7 seit Start im APT-Schritt; Chrome Objects und Geometry Masks in echter Abnahme). Kein abgeschlossener roter Job. Weil drei Installationsschritte bereits über 20 Minuten laufen, auf aktuellem Main-Snapshot 8d54be0 gezielt [Run 47003186264](https://github.com/nauen/adventure_studio/actions/runs/47003186264) gestartet: Diagnosecommit ee73a13 unterscheidet sich im vollständigen Blob-Baum ausschließlich in native-validation.yml und dialogue-smoke.yml (Trigger, Auswahl ausschließlich Inventory/Language/Station-Matrix; deren Abnahmeschritte unverändert). Keine Änderung am Main-Workflow. Alle drei neuen Runner haben Installation und Build bestanden und führen reale Gameplay-Prüfungen aus. Der ursprüngliche Lauf bleibt erhalten. Baumvergleich 7ae008e → 8d54be0: nur ursprünglicher Diagnose-Trigger, drei Dokumente und bereits grün nachgewiesener Hub-Cursor-Messfix; übriger Code/Tests identisch. Kumulative Vollabnahme erst bei tatsächlichem Abschluss aller 20 Pflichtjobs (ggf. gezielt nachgewiesene Ersatzläufe) melden.

**Nachabnahme vollständig (03.12.):** [47000204736](https://github.com/nauen/adventure_studio/actions/runs/47000204736) abgeschlossen 17/20 GREEN; drei RED ausschließlich 35-Minuten-Timeout der APT-Installation (Logs geprüft). [47003186264](https://github.com/nauen/adventure_studio/actions/runs/47003186264) abgeschlossen 3/3 GREEN, identischer aktueller Produkt-/Testbaum, nur zwei isolierte Workflow-Diagnosediffs. [Inventory inkl. Hub](https://github.com/nauen/adventure_studio/actions/runs/47003186264/artifacts/15671183236), [Language/Save-Load](https://github.com/nauen/adventure_studio/actions/runs/47003186264/artifacts/15671790664), [Station 7](https://github.com/nauen/adventure_studio/actions/runs/47003186264/artifacts/15672055061). Kumulativ alle 20 Pflichtjobs nachgewiesen; keine einzelne grüne Vollregression behauptet. Nutzerfreigabebedingung erfüllt. Tatsächlicher Schedule-Lauf [47003317248](https://github.com/nauen/adventure_studio/actions/runs/47003317248) auf 8d54be0 zusätzlich laufend.

**L07.2 – integriert am 03.12.2026:** [#541](https://github.com/nauen/adventure_studio/pull/541), Squash [d75196a](https://github.com/nauen/adventure_studio/commit/d75196a587abd19368c1dc0791f81a1ee7057e7d), finaler Head 9c3c097. Test zuerst 80d49a4/a093ac3, tatsächliches RED [47005060691](https://github.com/nauen/adventure_studio/actions/runs/47005060691/job/143907834447). Native reziproke Passage-Guards, Traversierungszustand erst unmittelbar vor erfolgreichem startRoom, deterministische allgemeine Graph-IDs und gemeinsame Layoutlogik. [Core 47005769315](https://github.com/nauen/adventure_studio/actions/runs/47005769315) GREEN, 765 Tests, 2 skips, Limit/Kontinuität GREEN; [Hub/Zyklus 47005902720](https://github.com/nauen/adventure_studio/actions/runs/47005902720) GREEN, 35+35+56+56 Prüfungen. [Save/Load 47007118887](https://github.com/nauen/adventure_studio/actions/runs/47007118887) GREEN, beide Zyklusreihenfolgen mit echtem native tentacle.s01, frischem Interpreter, korrekter weiterhin gesperrter und freigegebener Passage, Inventar und Zielraum, je 61/61 Prüfungen. [Artefakt 15672537727](https://github.com/nauen/adventure_studio/actions/runs/47007118887/artifacts/15672537727) heruntergeladen, beide Berichte passed:true und SHA256 der tatsächlichen Slots stimmen. Vollständiger Baumvergleich: Save-Kandidat unterscheidet sich nur im Diagnoseworkflow; Core/Native nur zusätzliche Testschritte, Replay-Erweiterung, Diagnose-Trigger. Keine Diagnose-Trigger integriert. Mehrdeutiges finales Ziel, lokales Endrätsel und Ein-Raum-Adventures bleiben L07.3; unveränderte Altbäume behalten Legacy-IDs, Topologiewechsel kann explizite Anpassung authorierter nativer Referenzen erfordern.

**Zusätzlicher regulärer Schedule-Lauf – neuer RED-Befund:** [Chrome-Dialog 143901592603](https://github.com/nauen/adventure_studio/actions/runs/47003317248/job/143901592603) auf 8d54be0 scheitert in `select_option` Zeile 35, Playwright klickt sichtbares und stabiles Eingabefeld erfolgreich, wartet danach 30s auf scheduled navigations. [Artefakt 15670548306](https://github.com/nauen/adventure_studio/actions/runs/47003317248/artifacts/15670548306) heruntergeladen: Dropdown offen, drei korrekte Optionen sichtbar, kein Server-Traceback. [Draft #542](https://github.com/nauen/adventure_studio/pull/542), fe0c994: lokale Dropdown-/Optionsklicks ohne Navigationswartezeit analog Objekt-Tests; exakte Option und nachfolgende fachliche Assertions bleiben. Gezielter echter Chrome-Nachlauf [47006266944](https://github.com/nauen/adventure_studio/actions/runs/47006266944) gestartet (3aa646a, ausschließlich zusätzlicher isolierter Workflow-Trigger/Shard-Auswahl). Kein Produktcode geändert. [Nachlauf 47006266944](https://github.com/nauen/adventure_studio/actions/runs/47006266944/job/143912107082) vollständig GREEN, echter Chromium-Roundtrip, [Artefakt 15673722548](https://github.com/nauen/adventure_studio/actions/runs/47006266944/artifacts/15673722548). #542 per [f0280df](https://github.com/nauen/adventure_studio/commit/f0280dfbadfa3f01d53ec53b502d3e8f9ba3444a) integriert. Schedule 47003317248 abgeschlossen 19/20, einziges RED genau dieser Browserfehler; kumulativ 20/20 für vorherigen Main-Produktstand plus neue L07.2 Core/Native/Save-Load-GREEN. Keine Vollregression auf aktuellem Merge-SHA behauptet.

**03.12.2026 – erneuter ausdrücklicher Nutzerauftrag:** Direkte API-Abfragen `actions/runs?head_sha=` für Merge-SHAs 95a4029, 0d9bb74, 7a465e0 und aktuellen Status-Head 7635fa5: jeweils 0 direkte Runs. Vorhandene kumulative Main-Snapshot-Evidenz 20/20 und zusätzlicher Schedule 47003317248 (gleiches Produkt/Tests wie 7635fa5, nur Dokumentation geändert) nicht mit direkten Merge-SHA-Läufen verwechseln. Lokale gh/Netz/ScummVM fehlen; Connector erlaubt GET und gezielte Wiederholung, keinen Workflow-Dispatch. Bereits gestartete Abnahmen nicht doppelt starten. [Core 47005769315](https://github.com/nauen/adventure_studio/actions/runs/47005769315/job/143910378370) GREEN, 765 Unit-Tests, 2 skips, inklusive zyklischem Graph und Kontinuitäts-/Limit-Prüfung. [Native 47005902720](https://github.com/nauen/adventure_studio/actions/runs/47005902720/job/143910828012) GREEN: beide bisherigen Hub-Pfade und beide neuen Zyklusreihenfolgen, ScummC-Link und native Interaktionen. [Artefakt 15672067473](https://github.com/nauen/adventure_studio/actions/runs/47005902720/artifacts/15672067473) heruntergeladen, alle vier JSON-Berichte passed:true, 35+35+56+56 Prüfungen. #541 Head 9c3c097 ergänzt Save/Load in beiden Zyklusreplays (Mischzustand: ein autorisierter und ein gesperrter Rückweg, echter ScummVM-Slot, frischer Interpreter, Sperre und Freigabe nach Load, Inventar und Save-Digest), Produktcode seit Core/Native-GREEN unverändert. [Gezielter Save/Load-Lauf 47007118887](https://github.com/nauen/adventure_studio/actions/runs/47007118887) tatsächlich gestartet auf 59ea570 (nur isolierter Workflow-Trigger/Schrittauswahl zum Kandidaten abweichend), Gameplay und Save/Load anschließend GREEN (siehe integrierter Nachweis oben). #542 Chrome-Nachlauf 47006266944 GREEN und integriert. Unveränderte Altbäume behalten Legacy-IDs; bei Topologiewechsel können bisherige native Autor-Referenzen eine explizite Anpassung erfordern (entfernte authorierte Ziele fail-closed), kein allgemeiner Migrationsnachweis. Ein-Raum-/lokale Endrätsel erst nach diesen Gates.

**L10.2a – [#549](https://github.com/nauen/adventure_studio/pull/549) integriert:** Squash-Merge [9d70c08](https://github.com/nauen/adventure_studio/commit/9d70c08b82937adbfa85ce2b73eb70602a06ef44); alle 307 Blob-Pfade entsprechen dem erwarteten Baum aus geprüftem PR plus aktuellem Main. Erfolgssequenzen sind explizit pro Use-Operand bindbar, bleiben beim Story-Sync und beim erneuten Speichern erhalten, und ein Zustandsguard greift vor Antwort, Verbrauch und Belohnung seiner Quelle. Eindeutige Altprojekte behalten ihre v1-Form. [Erwartetes RED](https://github.com/nauen/adventure_studio/actions/runs/47023065336), [Core GREEN](https://github.com/nauen/adventure_studio/actions/runs/47023612606/job/143971075209) (781 Tests, 2 Skips), [stock ScummVM GREEN](https://github.com/nauen/adventure_studio/actions/runs/47023576748/artifacts/15678884543) (14 Checks, Exit 0, A zunächst blockiert, B schaltet frei, getrennte Belohnungen und selektiver Verbrauch), [reales Chrome GREEN](https://github.com/nauen/adventure_studio/actions/runs/47023588883/artifacts/15680851893) (zwei Quellen gebunden und Save/Reopen/Resave bestätigt). Beide Originalberichte direkt geöffnet. Die drei Diagnose-SHAs unterschieden sich gegenüber dem Produkt-/Testbaum 6867ea1 nur jeweils in der zugehörigen Workflow-Datei; keine Diagnose-Trigger gemergt. Keine neue Vollregression auf Merge-SHA und kein Release.

**L10.2b Use – [#551](https://github.com/nauen/adventure_studio/pull/551) integriert:** [d9ec9ac](https://github.com/nauen/adventure_studio/commit/d9ec9ac5a38042aeb439f1df0e5633ab003fc283); alle 308 Blob-Pfade stimmen mit dem freigegebenen PR überein. Je Inventarquelle sind mehrere disjunkte Zustandsvarianten möglich. [ScummVM-Originalberichte](https://github.com/nauen/adventure_studio/actions/runs/47082385379/artifacts/15705579223) mit je 14 Prüfungen und Exit 0: kein Verbrauch ohne Treffer, jede passende Variante mit genau ihrer Belohnung, zweiter Operand unabhängig. Core 784 Tests/2 Skips mit einer veralteten Station-7-Quotenassertion; auf eine Prüfung tatsächlich mehrdeutiger Regeln korrigiert, [22 Station- und 3 Use-Tests plus Kontinuität/Limitprüfung GREEN](https://github.com/nauen/adventure_studio/actions/runs/47083327685/job/144172699119). Keine zweite Vollregression auf exakt dem Merge-SHA; kein Release.

**L10.2b WalkTo – [Draft #552](https://github.com/nauen/adventure_studio/pull/552):** Eindeutige Zustandsvarianten vor gemeinsamem Raumwechsel; ursprüngliche Rückwegsperre und Story-Abschluss erhalten. [RED](https://github.com/nauen/adventure_studio/actions/runs/47082762377/job/144170715929) an Ein-Varianten-Quote, [gezieltes GREEN](https://github.com/nauen/adventure_studio/actions/runs/47083435903/job/144173079037) einschließlich bestehender Story-Exporttests. Native Spielabnahme steht aus. Danach gemeinsame Walkbox-Gates.

**L10.1 – integriert [#548](https://github.com/nauen/adventure_studio/pull/548):** Mehrere eindeutige Inventarquellen pro nativem Use-Ziel. Test zuerst b6054ad, [RED 47020798102](https://github.com/nauen/adventure_studio/actions/runs/47020798102) bestätigt fehlende Quellenauswahl; 5a1a490/f9ee57e implementieren gruppierten nativen Use-Dispatch, eindeutige Operandpaare, selektive Anlage/Änderung/Entfernung/Verbrauch im Studio. Einzelfall-API kompatibel, keine Formatmigration. cb74c59 ergänzt ScummVM-Replay in beiden Reihenfolgen inklusive falschem Objekt und Chrome-Anlage/Verbrauch/Entfernung nach Save/Load. [Core 47021082871](https://github.com/nauen/adventure_studio/actions/runs/47021082871/job/143962645844) GREEN, 779 Tests, 2 skips, 3 gezielte Tests sowie Kontinuität/Limit-Gate GREEN, [Native 47021299045](https://github.com/nauen/adventure_studio/actions/runs/47021299045/job/143963381208) GREEN, [Originalartefakt 15679321282](https://github.com/nauen/adventure_studio/actions/runs/47021299045/artifacts/15679321282) heruntergeladen: forward/reverse je 12 Checks, Exit-Code 0, falscher Gegenstand erhalten und beide richtigen verbraucht. [Chrome 47021308356](https://github.com/nauen/adventure_studio/actions/runs/47021308356/job/143963412638) GREEN, [Originalartefakt 15679498326](https://github.com/nauen/adventure_studio/actions/runs/47021308356/artifacts/15679498326) heruntergeladen: `passed:true`, selektiver Verbrauch B, Wiederöffnung und Entfernen B mit unveränderter Regel A. Squash [b29395b](https://github.com/nauen/adventure_studio/commit/b29395b6a4dcc891a79b9aa9caecabfa44d4c8eb). Keine Diagnose-Trigger in main. Mehrere Quellen mit ungebundener bestehender Use-Erfolgssequenz werden ausdrücklich abgelehnt; gemeinsame Walkbox-Gate-Alternativen und explizite Erfolgssequenzbindung/zusammengesetzte disjunkte Guards bleiben L10.2. Kein Release.

**L09 – abgeschlossen:** Alternative Inventarrezepte statt exklusiver Zutat-/Ergebnisbindung. Abnahme: eine Zutat kann in unterschiedlichen eindeutigen binären Operand-Paaren verwendet werden; alternative Rezepte für dasselbe Ergebnis, Verbrauch, Zustandswechsel und Erreichbarkeit bleiben konsistent. Vor Implementierung Story-/Native-Validatoren, Use-Dispatch und Erreichbarkeitsprüfung gemeinsam untersuchen. Nicht pauschal Zyklen erlauben oder verbieten; fachlich mehrdeutige oder tatsächlich unspielbare Fälle bleiben gesperrt.

**L09 – [#547](https://github.com/nauen/adventure_studio/pull/547):** Test zuerst 8bc6638, tatsächliches [RED 47017465374](https://github.com/nauen/adventure_studio/actions/runs/47017465374) (4 erwartete Fehler: exklusive Rezept-/Ergebnisbindung). Implementierung 2c89417: eindeutige ungeordnete Zutatenpaare, gemeinsamer Input/Resultat, native Ownership-Guards, ein Use-Block pro Objekt, Story-Zustandsanalyse ohne künstliches Einmal-Flag, zyklische aber spielbare Rezeptpfade, tatsächliche Softlocks weiterhin abgelehnt. Studio-Rezeptanlage mit vorhandenem Ergebnis ohne Metadatenmutation, kein Schemawechsel. 7b3a547/66a592f: nativer Replay drei Alternativen/Seed-Zyklus und Fixture-Planer mit Verbrauch und Legacy-Reihenfolge. [Core 47017767036](https://github.com/nauen/adventure_studio/actions/runs/47017767036) 775 Tests, 2 skips, einziger Fehler im Negativ-Fixture (vorzeitig unbenutztes Produkt); [47018216301](https://github.com/nauen/adventure_studio/actions/runs/47018216301) derselbe Fixturefehler. Korrigiert aa5e023, [Core-Nachlauf 47018368485](https://github.com/nauen/adventure_studio/actions/runs/47018368485/job/143953517175) GREEN, 776 Tests, 2 skips, zusätzliche Kontinuitäts-/Limitprüfungen GREEN. [Native 47018076066](https://github.com/nauen/adventure_studio/actions/runs/47018076066/job/143952536151) GREEN: Studio-Roundtrip, ScummC-Link und alle vier realen Replays; [Artefakt 15678037131](https://github.com/nauen/adventure_studio/actions/runs/47018076066/artifacts/15678037131) heruntergeladen, alle vier Berichte `passed:true`, je 12 Checks, Exit-Code 0, falsches Paar/erneute Herstellung ohne Verbrauch, zyklische Wiederherstellung. Zusätzliche [Cross-Room-Regression 47018809076](https://github.com/nauen/adventure_studio/actions/runs/47018809076/job/143955018837) GREEN, beide nativen Operandenreihenfolgen, [Artefakt 15678117696](https://github.com/nauen/adventure_studio/actions/runs/47018809076/artifacts/15678117696). Nutzer fordert am 03.12. die fehlende Browser-Abnahme ausdrücklich nach: Commit 5ce276f ergänzt reale Chrome-Rezeptanlage, Bestätigen, Story-Sync, Speichern, Wiederöffnen und stabile Selektoren (keine Änderung der Fachlogik); [Browser 47019719349](https://github.com/nauen/adventure_studio/actions/runs/47019719349) auf isoliertem Diagnosecommit 50a83e9 gestartet. [Browser 47019719349](https://github.com/nauen/adventure_studio/actions/runs/47019719349/job/143958074208) GREEN, [Artefakt 15678885624](https://github.com/nauen/adventure_studio/actions/runs/47019719349/artifacts/15678885624) heruntergeladen, `passed:true`, gespeichertes und wiedergeöffnetes Projekt identisch, keine Änderung des Ergebnisobjekts. #547 Squash [25dc340](https://github.com/nauen/adventure_studio/commit/25dc3409aaa214f0a22df62a9bdea074bd21c13f), Vergleich zum PR-Head nur Statusdokument; keine Diagnose-Trigger auf main. Allgemeiner Use-Dispatch außerhalb der Kombinationen bleibt L10. Kein vollständiger Beweis beliebiger nativer Script-Erreichbarkeit; Story-Softlockanalyse bleibt maßgeblich.

**03.12.2026 – ausdrücklicher Nutzerauftrag:** GitHub-Actions-API für cc78afe (#544), 3be6fea (#545) und 4012f49 (main) jeweils 0 Runs. `gh` lokal fehlt, GitHub-DNS nicht verfügbar, Connector kein Dispatch. Auf 4012f49 isolierter Diagnosecommit 08f7b73 (nur zwei branchgebundene Push-Trigger) mit [Core 47014574498](https://github.com/nauen/adventure_studio/actions/runs/47014574498) und [Inventory 47014574512](https://github.com/nauen/adventure_studio/actions/runs/47014574512), beide gestartet. Zusätzlich [gezielter Passagen-/Grenzlauf 47015205242](https://github.com/nauen/adventure_studio/actions/runs/47015205242) auf 370a6fa (Basis 12a5335, isolierter Workflow). L09 erst nach angeforderter Nachabnahme. Keine Diagnose-Trigger in main.

**L07.3/L08 – gezielte native Nachabnahme GREEN:** [47015205242](https://github.com/nauen/adventure_studio/actions/runs/47015205242/job/143942844200) abgeschlossen erfolgreich auf 370a6fa (Basis 12a5335; nur isolierter Workflow abweichend). [Originalartefakt 15674524947](https://github.com/nauen/adventure_studio/actions/runs/47015205242/artifacts/15674524947) heruntergeladen und ausgewertet: `passage-locked` 24 Checks, `passage-return` 13 Checks, beide `passed:true`, `native_exit_code:0`; alternative Eingänge, falsches/unvollständiges Inventar, freigeschaltete Tür ohne Ende, authorierter Guard und Push-Schalter. `room-limit-report.json`: `passed:true`, 126 Autorenräume, alle 127 direkten LOFF-IDs 1..127, 4 Checks einschließlich tatsächlicher Ankunft im letzten Autorenraum. Keine zusätzliche Runtime. [Core 47014574498](https://github.com/nauen/adventure_studio/actions/runs/47014574498/job/143940714200) GREEN auf 08f7b73 (4012f49 + nur zwei Trigger), 770 Tests, 2 skips, Kontinuität/Limit-Gate GREEN; neue Passagen-/Vorschautests und 65/126/127-Raumgrenze laut Log bestanden. [Breiter Inventory-Lauf 47014574512](https://github.com/nauen/adventure_studio/actions/runs/47014574512/job/143940714542) abgeschlossen GREEN, [Originalartefakt 15678326158](https://github.com/nauen/adventure_studio/actions/runs/47014574512/artifacts/15678326158) vorhanden. Alle vier ausdrücklich angeforderten Nachabnahmen GREEN; L09 freigegeben.

**Nativer Mehrraum-Replay der lokalen Endbedingung:** [#546](https://github.com/nauen/adventure_studio/pull/546) integriert, Squash [12a5335](https://github.com/nauen/adventure_studio/commit/12a533570ad0fcd3a66ddad5532288b7bc89c79c). [47014884811](https://github.com/nauen/adventure_studio/actions/runs/47014884811/job/143941755784) GREEN auf 8738596 (Testcommit 461e65d plus isolierter Workflow), [Originalartefakt 15674464541](https://github.com/nauen/adventure_studio/actions/runs/47014884811/artifacts/15674464541) heruntergeladen, Bericht `passed:true`, 13 Checks, tatsächlicher `native_exit_code:0`: unberechtigter Abschluss verweigert, Rückweg zum Schlüssel, erneute Ankunft mit fremdem Inventar, natives Ende. Nur Test/Workflow-Variantenliste geändert, keine Produktänderung.

**L08 – integriert in [#545](https://github.com/nauen/adventure_studio/pull/545), Squash [3be6fea](https://github.com/nauen/adventure_studio/commit/3be6fea43b24a39783adc602fa762a14c7121038):** Quellcodegrenze im [Native-Primitives-Vertrag](scumm-v6-reference/NATIVE_PRIMITIVES.md): klassische v6-Direkt-IDs 1..127, davon eine für geladenen/gesperrten Road-Bootstrap ResRoom. 126 Autorenräume statt künstlicher 64; zentrale Zielgrenze für Story-Compiler, Preflight, JSON/Modell und Ressourcenwriter. Tests zuerst 5bc2d78, Implementierung 723830e, nativer Replay 0e97033, Quellen b3d10f1. Abnahme vorbereitet: 65/126 Räume, Ablehnung 127, Studio-Roundtrip, Link aller 127 direkten IDs (LOFF) und reale Autorenverbindung zum vorletzten/finalen Raum. Keine unabhängige Room-Name/ID-Zuordnung behauptet. **Implementiert und integriert, neue Tests noch nicht ausgeführt.** Kein zusätzlicher CI-Trigger; native Abnahme im täglichen Gate offen.

**L07.3 – finale Passagen integriert in [#544](https://github.com/nauen/adventure_studio/pull/544), Squash [cc78afe](https://github.com/nauen/adventure_studio/commit/cc78afed3f1a192b09584a894d9f2b2095ba85eb):** Test zuerst 2752d0e, Implementierung 692f36d; Vorschau-/Guard-Regression 02d5af0 und Fix 90c07e8. Story-Ende über tatsächliche erfolgreiche Passage, vorhandenes Traversierungsflag vor `startRoom` und `shutdown()` im Zielraum-Entry; eindeutiger Legacy-Zielraum bleibt unverändert. Story-generierter Abschluss konkurriert nicht mit authoriertem WalkTo-Guard. Sechs Compilerfälle (0/1/2 Bedingungen, gemeinsames Ziel/Start-Rückkehr), Studio-Roundtrip, Guard-/Vorschau-Regressionsspezifikation und native Replays für inventargesperrte Passage und bewachte Rückkehr (echter Push-Schalter) auf finalem Head 8f2d55c; bestehende Ein-Raum-Replays bleiben. **Implementiert und integriert, Tests noch nicht ausgeführt**, keine RED/GREEN- oder native Abnahme auf diesem Stand behauptet. Keine neue Runtime, kein manueller CI-Trigger. Reguläre tägliche Abnahme offen; kein Release.

**L07.3 – lokale Endrätsel integriert in [#543](https://github.com/nauen/adventure_studio/pull/543), Squash [5d7ef1d](https://github.com/nauen/adventure_studio/commit/5d7ef1da23abb025993b5395c228ee93de32931f):** Test zuerst b2ab038; tatsächliches [RED 47009118128](https://github.com/nauen/adventure_studio/actions/runs/47009118128) bei allen drei lokalen Endvarianten. Compiler 7ac20e5 erzeugt aus der Story native EndGame-Sequenzen, ohne diese als zweite authorierbare Quelle in Studio-Projekten zu persistieren; ohne Inventar Open, mit Inventar erfolgreiche Use-Regel, Abschluss nicht bei unberechtigter Handlung. [Core 47009365871](https://github.com/nauen/adventure_studio/actions/runs/47009365871): 766 Unit-Tests GREEN (2 skips), Kontinuität und Limit-Checker GREEN auf 7ac20e5 plus isoliertem Diagnose-Trigger. Nativer Test 94a1ffa; [47009598067](https://github.com/nauen/adventure_studio/actions/runs/47009598067) GREEN auf isoliertem Diagnosecommit e21f2f9; [Originalartefakt 15673029324](https://github.com/nauen/adventure_studio/actions/runs/47009598067/artifacts/15673029324) heruntergeladen, drei Berichte passed:true, 3/7/14 Checks, jeweils tatsächlicher nativer Shutdown mit Exit-Code 0; unberechtigtes Open, unvollständiges Inventar und falscher Operand verweigert. Review entdeckte fehlenden Rückweg bei lokalem Endrätsel im zweiten gesperrten Raum: Test bee9840, Fix f238151 (Rückweg und Vorschau), [47010045346](https://github.com/nauen/adventure_studio/actions/runs/47010045346) GREEN inklusive raumübergreifendem Use und unverändertem authoriertem Ablauf. Separater nativer Mehrraum-Replay fehlt. Keine Diagnose-Trigger integriert. Finaler PR-Head f238151 nach gezielter Rückweg-Regression integriert; vollständige Core-Suite nicht erneut auf diesem Head ausgeführt. Mehrdeutige finale Zielräume nachfolgend in #544 implementiert; keine vollständige L07-Abnahme behauptet.

**L07.2 – Abnahmeziel:** Allgemeine gerichtete Raumgraphen mit mehreren Eingängen und Zyklen. Rückkehr nur in einen bereits tatsächlich erreichten Ursprungsraum bzw. über eine freigegebene Passage, kein Umgehen einer gesperrten Route durch alternative Eingänge. Vorhandene native globale Objekt-/Variablenzustände und bewachte WalkTo-Verträge wiederverwenden, kanonische IDs und Story-Sync erhalten. Abnahme: verzweigter Graph mit einem mehrfach erreichbaren Raum; vor Erstfreigabe bleibt ein gesperrter Rückweg unbenutzbar, nach regulärer Freigabe funktionieren Zyklus und Rückweg bei beiden Besuchsreihenfolgen. Danach lokale Endrätsel und Ein-Raum-Adventures über bestehende explizite EndGame-Semantik; L08 erst nach L07. Keine zusätzliche CI-Wartephase.

### Historische Abnahmebefunde zu L02–L06 (vor Integration)


**03.12., 00:01 MEZ – neuer konkreter Browserfehler:** [Chrome-Dialog 143846178221](https://github.com/nauen/adventure_studio/actions/runs/46987790713/job/143846178221) RED, `FreshSpeaking` fehlt nach direktem PNG-Import erneut. [Originalartefakt 15665380357](https://github.com/nauen/adventure_studio/actions/runs/46987790713/artifacts/15665380357) heruntergeladen, Fehlerbild zeigt vorhandene PNG-Datei und korrekte Frame-ID; Serverlog ohne Import-Traceback. Bisher nur native_state aktualisiert, asynchroner Refresh kann alten Session-Entwurf anzeigen; im Unterschied zu atomaren grafischen Timeline-Edits. [Test bc6a964](https://github.com/nauen/adventure_studio/commit/bc6a964d2350a8584a6206bad603203f9115585d) ergänzt Status- und Zeilenwechselprüfung sowie unveränderte Sprechfolge beim Abschlussimport. [Fix 264c4aa](https://github.com/nauen/adventure_studio/commit/264c4aa52c32248d970105769a727b31cf2b840c) nutzt bei Einzel-/Stapelimport gemeinsame atomare Aktualisierung der gespeicherten Folge, ihres Session-Entwurfs und der Anzeige; Abschlussimport aktualisiert die Abschlussgalerie und erhält Sprechentwürfe. Ursache plausibel aus Code und Fehlerbild, GREEN noch nicht belegt. Gezielter [Chrome-Recheck 46990993876](https://github.com/nauen/adventure_studio/actions/runs/46990993876), Job 143857614687, tatsächlich gestartet auf 264c4aa + isoliertem Diagnosecommit 0015396a14fd43b7d57ac11a100d10c965409b3f (nur studio.yml Trigger und Matrix auf Dialog-Shard reduziert). Volltest 46987790713 abgeschlossen mit 19/20 grün, ausschließlich Chrome-Dialog rot; sämtliche nativen Gates und übrigen Chrome-Gates GREEN. [Objekt-/Hintergrund-Chrome 143846178018](https://github.com/nauen/adventure_studio/actions/runs/46987790713/job/143846178018) GREEN, Artefakte [Objekt-Z-Mask 15664462812](https://github.com/nauen/adventure_studio/actions/runs/46987790713/artifacts/15664462812) und [Hintergrund 15666550835](https://github.com/nauen/adventure_studio/actions/runs/46987790713/artifacts/15666550835) laut Upload-Log vorhanden. Alle drei Referenzadventures GREEN (Originalartefakte 15662589240, 15662379673, 15662408090). Main-Snapshot 46989505579 zuletzt 18/20 grün, 2 laufend, 0 rot. Zielgerichteter Chrome-Recheck 46990993876: Service-Tests, Gradio-Initialisierung und HTTP-Probe GREEN, eigentliche Browserabnahme läuft (Stand 03.12., 00:20 MEZ); kein weiterer bekannter Fehler, keine redundanten Starts. Main 8d2f50e weiterhin ohne direkten SHA-Run; Diagnose-Snapshot läuft bereits. #538 erst nach belegtem Abschluss der relevanten Gates einschließlich korrigiertem Chrome-Recheck freigeben. L07 erst danach, keine Trigger-Änderungen mergen.

**Aktuelle manuelle Abnahme (02.12., Nutzerauftrag):** GitHub-API-Abfrage über /actions/runs?head_sha= für die letzten neun main-Commits (alle Events): acht jüngere Commits ohne direkte Runs; neuntältester e95debf hat den alten roten Schedule-Run 46724011474. Diagnose-Läufe auf separaten Trigger-Branches. O07 Native/Core und Kontinuitätsgate 46981680685 GREEN. Vorherige Vollregression 46977239077 zuletzt 17/20 grün, zwei rot und Geometry-Masks laufend: Chrome-Dialog 143808051585 FreshSpeaking-Upload nicht in der Sprechfolge; Station 143808052036 Launch-denied-Bild zeigt beide geschlossenen Kontrollen, Ego verdeckt Timer-Anzeige. #538-Lauf 46978489239: Core 760 Tests, zwei alte Quota-Assertions rot (9 zusätzliche Pickups, fünfte Dekoration); Native-Inventory erreicht alle fünf Anforderungen, fünf Antwortobjekte und Auswahlversuch, aber Abschluss rot. Originalartefakte 15658736149, 15658249412, 15659686101 geprüft. Das Dialogbild zeigte tatsächlich eine falsche Stage-Erkennung: der Zusatzroot bei y96 überlappt den Stage-Marker y100 um 12px. Fix 725782ae1c6a533e48fd237624d1b9eda094716c: zusätzliche Root-Zeile y72, unabhängiger Stage-Nachweis (alle Root-Antworten aus), neue Regression, Quota-Tests auf neue Verträge, sichtbarer Upload als Chrome-Voraussetzung, verweigerte Station-Interaktion mit geschlossenen Kontrollen und vollständiger ursprünglicher Bereitschaftsprüfung nach Wegbewegung Egos. Browser-Race noch nicht abschließend bewiesen; keine Produktfreigabe. Vollregression [46983806875](https://github.com/nauen/adventure_studio/actions/runs/46983806875) auf 725782a mit ausschließlich zusätzlichem Diagnose-Trigger e5821f9 gestartet. Keine redundanten historischen Runs. #538 nicht vor belegtem Abschluss freigeben. Nächste konkrete native Lücke nach Abnahme: allgemeiner Raumgraph L07, bestehende freie Raumübergänge und EndGame-Verträge wiederverwenden; nicht neue Demo-Topologie.

- **Ausdrücklicher Nutzerauftrag 02.12., 23:42 MEZ:** fehlende/rote CI aktiv nachholen, Ursachen beheben, bis grün, anschließend L07. API-Abfrage `/actions/runs?head_sha=` ohne Eventfilter: acht jüngste main-Commits 8d2f50e, 46552f3, 10c9182, 7f3bd76, 0d7f02b, 32c554d, 7b1f448, 3011b30 und PR-Head dfe0a2f ohne direkte Runs; e95debf nur roter Schedule 46724011474. Kumulativer neuer [Volltest 46987790713](https://github.com/nauen/adventure_studio/actions/runs/46987790713) tatsächlich gestartet auf dfe0a2f + ausschließlich Workflow-Trigger [fda9ac7](https://github.com/nauen/adventure_studio/commit/fda9ac73ab70d21290c5410b760e37762d7c9c47), enthält neuen Limit-Checker und Vorschau-Regression, main vollständig in der Historie. Kein separater direkter main-Lauf behauptet. [Core 143846177832](https://github.com/nauen/adventure_studio/actions/runs/46987790713/job/143846177832) GREEN: 761 Unit-Tests, 2 Skips; Vorschau-Regression `test_many_dialogue_lines_and_choices_are_not_dropped` bestanden; 3 Phasenprüfer-Selbsttests, 5 Limit-Prüfer-Selbsttests und vollständiger strikter Scan gegen unveränderte Baseline 10c9182a GREEN (0 neue unklassifizierte Mengenbegrenzungen). Zwischenstand 8/20 grün; aktueller Befund siehe oben. [Aktueller nativer Inventory-Job 143846178040](https://github.com/nauen/adventure_studio/actions/runs/46987790713/job/143846178040) GREEN; [Originalartefakt 15663382379](https://github.com/nauen/adventure_studio/actions/runs/46987790713/artifacts/15663382379) heruntergeladen und JSON-Berichte ausgewertet: alle vier unvollständigen Inventarzustände blockiert, alle fünf Items erworben, Zielraum erreicht; 18 Dialogzeilen, fünf Root-Antworten, fifth_branch=true, dismissed=true, passed=true; O07 beide Reihenfolgen passed=true, wrong_preserved=true, consumed_once=true, origins_revisited=true, goal_reached=true. Station 143846177952 GREEN. Erneuter Nutzerauftrag 02.12. 23:52 MEZ zur separaten Abnahme der bereits integrierten main-Commits: API-Abfrage für unverändertes main 8d2f50e weiterhin 0 direkte Runs; zusätzlicher [Main-Snapshot-Volltest 46989505579](https://github.com/nauen/adventure_studio/actions/runs/46989505579) ausgelöst, Parent 8d2f50e, Diagnosecommit 307231e3e0fadcc66a9dd455fe7cc8da6db3bc0e unterscheidet sich ausschließlich im Workflow-Trigger (Compare geprüft). Startzustand 8 laufend, 12 queued; aktueller Befund siehe oben. Kein Trigger nach main. Alte Main-Befunde gegen korrigierten PR prüfen, nicht bereits behobene Ursachen doppelt implementieren. Vorgänger 46983806875 vollständig abgeschlossen: 19/20 grün, ausschließlich alter Checker rot; alle nativen/Chrome-Gates GREEN. Originalartefakte [Inventar/erweiterter Dialog 15662170434](https://github.com/nauen/adventure_studio/actions/runs/46983806875/artifacts/15662170434), [Lighthouse 15662386702](https://github.com/nauen/adventure_studio/actions/runs/46983806875/artifacts/15662386702), [Professor 15663260283](https://github.com/nauen/adventure_studio/actions/runs/46983806875/artifacts/15663260283), [Station 15661334446](https://github.com/nauen/adventure_studio/actions/runs/46983806875/artifacts/15661334446) vorhanden. Vergleich von fda9ac7 und edc639a: gemeinsamer Parent dfe0a2f; ausschließlich isolierter Workflow-Trigger bzw. PROJECT_STATUS.md abweichend. Neue Ergebnisse anhand tatsächlicher Logs prüfen; keine redundanten Starts, keine Trigger-Änderung mergen. Explizite Abnahmesperre bleibt bis zum belegten Abschluss des kumulativen Kandidaten bestehen.

- **Kumulativer Recheck 46983806875 (02.12., auf 725782a + Diagnose-Trigger):** [Inventory 143831908378](https://github.com/nauen/adventure_studio/actions/runs/46983806875/job/143831908378) GREEN inklusive fünf notwendiger Inventarobjekte und Auswahl der fünften Antwort nach 18 Zeilen mit unabhängiger Folgestufe und Dialogende. [Core 143831908507](https://github.com/nauen/adventure_studio/actions/runs/46983806875/job/143831908507): 761 Unit-Tests, OK (2 Skips); Core-Job RED ausschließlich wegen Limit-Checker-Fehlalarm in story_to_scumm.py:214. Das Entfernen der Ein-Kapitel-Ablehnung verändert den gesamten OR-AST, die alte 64-Raum-Quota (L08) aber nicht. Zentraler Checker-Fix [Guidelines #6](https://github.com/nauen/ai-development-guidelines/pull/6) integriert (f3b2700); exakte Blob-SHA 9efbab5 (Testcommit) lokal RED, c4c3c402 (Fix) alle fünf Selbsttests GREEN. Prüfer vergleicht unabhängige OR-Zweige; neue/verschärfte Limits und entfernte AND-Voraussetzungen werden weiter erkannt. Identischer Blob im Projekt ([da17cf5](https://github.com/nauen/adventure_studio/commit/da17cf5c3732ae4921c61be4743036b72f7cfd48)), keine Baseline-Verschiebung oder falsche native Klassifikation. Vollständiger Scan mit korrigiertem Prüfer im Nachfolger 46987790713 Core GREEN (siehe oben). [Station 143831908645](https://github.com/nauen/adventure_studio/actions/runs/46983806875/job/143831908645), [Professor 143831908359](https://github.com/nauen/adventure_studio/actions/runs/46983806875/job/143831908359) und [Chrome-Dialog 143831908220](https://github.com/nauen/adventure_studio/actions/runs/46983806875/job/143831908220) GREEN; abschließend 19/20 grün, 1 rot (alter Checker). Vorgänger-Vollregression 46977239077 abgeschlossen 18/20 grün, die beiden roten Station/Chrome-Dialog-Gates auf Nachfolger grün. Explizite Freigabesperre des laufenden Pakets bleibt bis zu belegtem Abschluss bestehen.

- **Autoren-Vorschau L06:** Beim Diff-Review festgestellt, dass zusätzliche Dialogantworten trotz erweitertem nativen Layout in der Story-Vorschau noch einzeilig angeordnet und teilweise am Rand abgeschnitten wurden. [Abnahmetest 4455434](https://github.com/nauen/adventure_studio/commit/4455434cab68fa5f821f62c049d236bdef5f2067) vergleicht die fünf sichtbaren Antwortmarker des regulären Studio-Service mit den exportierten Hotspots; [Fix 4e89639](https://github.com/nauen/adventure_studio/commit/4e896390aa58f96f1b2100ae1900a5c08daa3916) verwendet dieselbe Layoutfunktion. Die Vorschau bleibt eine flache Annotation aller Optionen, keine native Stufen-/Menüsicht; übergroße Entwürfe bleiben editierbar, Pagination ist weiterhin offen. Test im Recheck 46987790713 Core GREEN; früherer Recheck 46983806875 enthält diese spätere Vorschaukorrektur nicht.

**Gesamtauftrag (Nutzerpräzisierung 02.12.):** Adventure Studio vollständig
fertigstellen gemäß [Produktvision](PRODUCT_VISION.md) und sämtlichen fünf
[Roadmap-Phasen](roadmap.md#verbindliche-produktphasen-und-abnahme). Die
Referenzabnahme ist ein erreichter Meilenstein; die Limit-Bereinigung ist
das aktuelle Teilpaket der Phase 2 und nicht der Abschluss des Produkts.
Nach dessen Abschluss folgen die übrigen nativen und visuellen Lücken,
danach cineastischer Editor, KI-Entwicklung und Produktreife/Distribution.

Nutzerentscheidung 30.11.2026, 22:09 MEZ: keine CI-Wartepflicht für normale
Entwicklung/Merges. Automatische Vollregression täglich 02:15 UTC auf main,
einschließlich Core. Referenzanforderungen in [REFERENCE_ADVENTURES.md](REFERENCE_ADVENTURES.md).

**Nutzerentscheidung 02.12.: alle künstlichen Entwicklungsgrenzen entfernen.** Verbindliche Fundstellen und Klassifikation L01–L20 im [Architekturaudit](architecture-audit.md). Native Grenzen, fachliche Invarianten und Ressourcenschutz bleiben erhalten. O07 [#537](https://github.com/nauen/adventure_studio/pull/537) integriert (0d7f02b): [Native 143801287271](https://github.com/nauen/adventure_studio/actions/runs/46975400835/job/143801287271) und [Core 46977334129](https://github.com/nauen/adventure_studio/actions/runs/46977334129) GREEN, 757 Tests, 2 Skips. [Originalberichte 15656093590](https://github.com/nauen/adventure_studio/actions/runs/46975400835/artifacts/15656093590): beide Reihenfolgen im vierten Raum, falscher Gegenstand bleibt, Zutaten verbraucht, Ursprünge erneut besucht, Zielraum erreicht. Expliziter Ergebnis-Ursprungsraum bei pickupObject; vier alte Quelltextassertions korrigiert, keine Produktänderung nach Native-GREEN. Merge-Dateibaum identisch mit 873c7fd. 
- Erstes Limit-Paket auf `feature/remove-artificial-authoring-limits` Head e8065f4: Test bfc5867, Implementierung f9dacc8, Layout 2ff0b48/4ad76c5, Native-Replay 505c4e5; Kapitelzahl, neun Fixture-Inventarfarben, vier Dekorationen, drei Anforderungen, drei Antwortplätze, 16 Dialogzeilen, 16 Rezept-/TalkRule-/Use-Anforderungsquoten, erste Layoutzeile bei Actors/lokalen Türen. Vorhandene explizite Positionen bleiben maßgeblich; Menü-Pagination und allgemeine Layout-/Raumgraphen bleiben offen. [Core/Inventory 46978489239](https://github.com/nauen/adventure_studio/actions/runs/46978489239) abgeschlossen rot; korrigierter kumulativer Recheck 46983806875 abgeschlossen 19/20 grün; Nachfolger 46987790713 Core GREEN, weitere Jobs noch laufend. Neue Native-Abnahme verlangt u. a. vier unvollständige Inventarzustände vor fünf erfüllten Bedingungen und die fünfte von fünf Dialogantworten nach 18 Zeilen. L07–L19 im Audit weitere konkrete Folgepakete, noch nicht entfernt.
- [Manuell ausgelöste Main-Vollregression 46977239077](https://github.com/nauen/adventure_studio/actions/runs/46977239077) prüft den integrierten Referenzmeilenstein 32c554d, ohne Diagnose-Trigger auf main.

**Abgeschlossene Referenzadventure-Abnahme (02.12.):**
- **LH01–LH05:** vollständig native Abnahme auf kombiniertem Kandidaten,
  [Run 46966241233](https://github.com/nauen/adventure_studio/actions/runs/46966241233),
  [Originalreports 15653209969](https://github.com/nauen/adventure_studio/actions/runs/46966241233/artifacts/15653209969)
  geprüft: Browser/Gameplay/Referenzbericht erfolgreich, beide nativen
  Enden Exit 0, Vorlicht- und Abschlussdialog-Overlap 1,0,
  unveränderte Projekt- und Ressourcen-SHA256, beide Rezeptreihenfolgen.
  Auch die [LH-Abnahme 143776066360](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066360) der jüngeren Vollregression ist GREEN.
- **PF01–PF05:** [Job 143776066825](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776066825)
  erfolgreich auf cccbf36, [Originalreports 15654768553](https://github.com/nauen/adventure_studio/actions/runs/46968475873/artifacts/15654768553)
  geprüft: archive-first und witness-first jeweils passed=true und beide
  Enden vom selben nativen Save, Konsequenz-Overlap 0,049236;
  Referenzbericht bestätigt beide Replays und verknüpfte Ressourcen.
- **ST01–ST05:** letzter fehlgeschlagener Enddialog-Messfehler korrigiert
  (b8a95c5); [gezielter ST/Core-Recheck 46970766153](https://github.com/nauen/adventure_studio/actions/runs/46970766153)
  auf 5725b0c vollständig GREEN (2/2). Originalaufnahmen 15654547766 erneut isoliert
  ausgewertet: alle 11 Frames -013 bis -023 akzeptiert, 13 Frames davor
  (geschlossene Anzeige/Anmarsch) und zwei schwarze Schlussbilder
  abgelehnt. Sichtbare Anzeige 544, belegte Überdeckung 452, insgesamt
  996, unabhängiger Text 2060 Pixel; übrige Runtime-Gates nicht dadurch
  ersetzt. Core des gezielten Rechecks [143784443581](https://github.com/nauen/adventure_studio/actions/runs/46970766153/job/143784443581) GREEN: 756 Tests, 2 Skips, inklusive neuem Launch-Regressionstest. [Originalbericht 15656745101](https://github.com/nauen/adventure_studio/actions/runs/46970766153/artifacts/15656745101) geprüft: passed=true, beide Exit-Codes 0, je 2060 neue Textpixel, je 544 zusammenhängende Launch-Pixel + 452 nachgewiesene Caption-Überdeckung, keine geschlossene Anzeige. Unveränderter Pre-Window-Slot (SHA256 59db122f53f919d52c26676114503e82ed6f8205a10490814ae54e190d70e7cd), Zeitfenster 12,28s, erfolgreicher Hatch-Retry 4,094s, normale und geladene Escape-Evakuierung gleicher Endzustand inkl. Inventar Tool 240, Relay/Coolant 0, Kamera 160, Pilot X216. ST01–ST05 damit nativ nachgewiesen.
- [Kombinierte Vollregression 46968475873](https://github.com/nauen/adventure_studio/actions/runs/46968475873)
  abgeschlossen 19/20 grün, 1 rot (Station-Gate auf Vorgängerstand, gezielter neuer ST/Core-Recheck GREEN).
  Damit alle 20 Gates über Vollregression + gezielten Nachfolger abgedeckt.
  Chrome routing/dialogue/objects und alle R06/R09-Gruppen GREEN. Main [Attempt 3, 46724011474](https://github.com/nauen/adventure_studio/actions/runs/46724011474)
  14/20 grün, 6 rot (alte Revision ohne beide PRs); vier Vorgänger
  ohne eigenen Run. Kumulativer Abnahmestand statt redundanter historischer
  Replays. Native Korrekturen via [#533](https://github.com/nauen/adventure_studio/pull/533) (3011b306) und [#536](https://github.com/nauen/adventure_studio/pull/536) (7b1f4487) auf main integriert.
- Dateibaumprüfung aller 286 Blob-Pfade: kombinierter Kandidat
  8ddfd1189bafbd294bb33e80444c7797e8d44502 enthält unverändert sämtliche
  Änderungen beider aktuellen PR-Heads (533: 21143590, 536: 2a51d412),
  einzige Überschneidung PROJECT_STATUS.md; Diagnose-Trigger 5725b0c
  unterscheidet sich ausschließlich in native-validation.yml.
  Der Integrationsbaum ad515ed4 und der tatsächliche Merge 7b1f4487
  stimmen für sämtliche Blob-Pfade exakt überein. Kein Diagnose-Trigger
  integriert. Main-Recheck ausdrücklich beauftragt.

### Historische Teilpakete (L02–L10)

- L07.1 #539 und Messfix #540 integriert, Hub-Abnahme GREEN; L07.2 #541 integriert, beide Zyklus-/Save-Load-Replays GREEN.
- Lokale Endrätsel und Ein-Raum-Story #543 integriert (5d7ef1d), Core/Ein-Raum-Native und gezielte Rückweg-Regression GREEN; Nachweise im Jetzt-Abschnitt.
- Finale Passagen #544 integriert (cc78afe), gezielte native Abnahme GREEN (24/13 Checks, Exit-Code 0); Mehrraum-Ende #546 GREEN (13 Checks, Exit-Code 0); Core-Vollsuite GREEN (770 Tests, 2 skips).
- Native Raumgrenze #545 integriert (3be6fea): 126 statt 64 Autorenräume im aktuellen Adapter, gezielter LOFF-/ScummVM-Grenztest und Core-Grenztests GREEN.
- L02–L06 #538 integriert, kumulative Abnahme abgeschlossen.

### Historische Erledigt-Befunde

- O05/O06 [#400](https://github.com/nauen/adventure_studio/pull/400) integriert und nativ nachgewiesen; frühere [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46504930222) grün.
- CI-/Dokumentationspaket [#402](https://github.com/nauen/adventure_studio/pull/402) enthält sechs Geometry- und drei Chrome-Gruppen, tägliche Vollprüfung ohne Push-/PR-Trigger, drei Referenzspiele und aktualisierte Arbeitsregeln. Scope-Selector entfällt; alle Gameplay-Prüfungen bleiben enthalten.
- Frühere ZP01-Messung fehlgeschlagen: [Artefakt](https://github.com/nauen/adventure_studio/actions/runs/46509308875/artifacts/15422132084), Korrektur [e77ecb0](https://github.com/nauen/adventure_studio/commit/e77ecb0475bb7cf903712f102feeff26bbcae17d) richtet unabhängige Aufnahmen am sichtbaren Raumeintritt aus. Native Bestätigung noch offen; keine Behauptung grüner Gesamt-CI. Historische Befunde bleiben erhalten.

### Historischer Restumfang (L10)

- L09 #547, L10.1 #548 und L10.2a #549 sind integriert und gezielt nachabgenommen. L10.2b–L19, allgemeines konfliktfreies Layout und Pagination bleiben offen.

### Historische offene Befunde (keine aktiven Aufträge)

- Erste tägliche Vollregression und native Bestätigung des Messfixes. Keine Wartebedingung.
- LH01: [#404](https://github.com/nauen/adventure_studio/pull/404) allgemeine NPC-Inventarquelle implementiert: optionales Story-Item
  `given_by`, Studio-Auswahl/Reset, Solver-Talk-Aktion, native JSON-v1-Talk-Rewards,
  versteckter Pickup bis TalkTo, einmalige Ausgabe über bestehenden Pickup-/State-Pfad.
  [Leuchtturm-Story](../examples/lighthouse_story.json) ist ein erster Abschnitt,
  kein fertiges Spiel. Akzeptanztest `test_lighthouse_story.py` und native
  Dialog-CI für Erhalt/Wiederholung ergänzt; RED/GREEN und Native-Evidenz
  nicht ausgeführt, tägliche Prüfung ausstehend.
- LH01 Tür-/Rückweg und eigene einfache Pixelgrafik authoriert (#405).
  [Projektgenerator](../examples/build_lighthouse.py) verwendet bestehende
  PNG-Import-, Kamera-, Exit-/Ankunfts- und freie Verbindungs-Operationen.
  Erzeugt ein gemeinsames `lighthouse.studio.json`, lädt es erneut und
  exportiert denselben Stand. Bestehende LH01-Dialogprobe prüft nun
  verschlossene Tür, Schlüssel, Öffnung, Werkstatt und Rückkehr mit Schlüssel
  und offener Tür in derselben Sitzung. Neue Prüfungen nicht ausgeführt.
- LH01 [#407](https://github.com/nauen/adventure_studio/issues/407): optionale
  Pickups durch ausdrückliche Autorenabsicht `keep_unreferenced` erhalten,
  bisherige Bereinigung unbeabsichtigter Restobjekte unverändert.
  Studio kann Dekoration oder Inventargegenstand anlegen; Story/JSON/AI-Operation,
  Solver und nativer Export verwenden bestehende Pickup-Semantik.
  Die Leuchtturm-Notiz ist aufnehmbar, aber kein Türschlüssel.
  Bestehende LH01-Tests um falschen Use und Inventarerhalt erweitert.
  Noch keine ausgeführte CI oder native Evidenz für diese Änderung.
- LH01 [#409](https://github.com/nauen/adventure_studio/issues/409): eigene
  Hafenmeisterin-PNG über vorhandenen Costume-Import, Story-Sprecher mit
  Blickrichtung, Actor-Position und native Talk-Zuordnung eingebunden.
  Story-/Projekt-Roundtrip und Export-Bindung im bestehenden Test ergänzt.
  Derselbe LH01-Replay klickt den echten Actor, prüft keinen Schlüssel am
  alten Hotspot und erhaltene Actor-Bindung nach der Rückkehr. Antwortfarben
  werden nicht mehr mit der optionalen Notiz verwechselt.
- LH01-Umsetzung im Referenzprojekt fortgeschrieben; vollständige native
  Abnahme aller Schritte weiterhin offen. Keine fertige Capability behauptet.
- LH02 [#411](https://github.com/nauen/adventure_studio/issues/411): den
  separaten Rezept-Demo-Adapter entfernt; vorhandene CombineRule wird im
  regulären Raumexport neben NPCs und Raumübergängen erzeugt.
  Studio-Rezepterstellung legt Ergebnis und Rezept atomar an; bewusst
  erhaltenes crafted-Ergebnis darf vor Anschluss an ein Rätsel bestehen.
  Draht und defekte Sicherung in der Werkstatt, reparierte Sicherung als
  verborgenes Ergebnis; bestehende Leuchtturm-Abnahme um falsche
  Kombination, umgekehrte Reihenfolge, Verbrauch und Rückkehr erweitert.
  Akzeptanztests vorbereitet; keine ausgeführte CI oder native Evidenz.
  Rezepte derzeit mit Zutaten/Ergebnis im selben Raum, bestehende
  Exportgrenzen für Raumkette und Palette bleiben.
- LH03 (O05/O06/O08/P01), [#413](https://github.com/nauen/adventure_studio/pull/413):
  lokale Use-Ziele auch im letzten Raum, vorhandene Studio-Consumption
  für die reparierte Sicherung, nativer Objektzustand 2 als Stromanzeige.
  Akzeptanztest und erweiterter bestehender LH01–LH03-Replay vorbereitet:
  falscher Gegenstand, Verbrauch nur der Sicherung, Rückkehr mit erhaltenem
  Stromzustand. RED/GREEN und native Evidenz noch nicht ausgeführt.
  Story-Solver modelliert den Rätselzustand, Verbrauch bleibt wie bei #400
  im nativen Projekt; kein Save/Load oder globaler Stromschalter nachgewiesen.

- LH04/R04 [#414](https://github.com/nauen/adventure_studio/issues/414):
  lineare Story-Routen mit freien Passagen (leere Inventaranforderungen)
  und bis zu 64 Räumen gemäß bestehender Projektgrenze; Preview, Preflight
  und Export nutzen dieselbe Raumgeometrie. Leuchtturm um Maschinen- und
  Laternenraum erweitert, bestehende native Rückwege wiederverwendet.
  Akzeptanztest und derselbe ScummVM-Replay erweitert; noch nicht ausgeführt.
  Betreten des Laternenraums ist ausdrücklich noch kein Spielende.

- LH04/O08/P01 [#414](https://github.com/nauen/adventure_studio/issues/414):
  bestehende native Objektzustandsbedingungen (auch zweite Bedingung)
  können andere Räume als `Room::Object` referenzieren. Studio-Auswahl,
  JSON-v1, Story-Sync, ScummC-Forward-Deklarationen und bestehende
  getObjectState-Guards nutzen denselben nativen Zustand. Im Laternenraum
  authorierter Push-Schalter blendet die dunkle Lampenabdeckung nur bei
  Zustand 2 des Sicherungskastens aus. Native Abnahme vor/nach Strom
  und nach Raumwechsel vorbereitet, nicht ausgeführt. Kein Duplikat
  des Stromzustands; der folgende D01-/P03-Schritt ergänzt den Abschluss.

- LH04/D01 [#414](https://github.com/nauen/adventure_studio/issues/414):
  bewachte Alternativen im vorhandenen linearen TalkTo-Verbscript;
  generierter Dialog und einmalige Inventarausgabe bleiben Rückfallpfad.
  Studio erzeugt die Alternative atomar mit Bedingung, vorhandene
  Sprachzeile erlaubt fehlende VOC (native Actor-/Ego-Sprechzeile).
  Hafenmeisterin bestätigt das Licht nur bei ausgeblendeter Lampenabdeckung.
  Akzeptanztest und derselbe Replay um Rückkehr/abweichende Sprechzeile
  ergänzt, Ausführung ausstehend.

- LH04/P03 [#414](https://github.com/nauen/adventure_studio/issues/414):
  expliziter terminaler Interaktionsschritt `end_game` (Studio: Spiel beenden),
  ScummC `shutdown()` (v6 0xAEA0) nach vollständigem Dialog bzw. nach
  Cutscene-Override. Manifest unterscheidet echtes Ende von altem
  Demo-Raumeintritt und listet Abschlussvarianten samt Guard.
  Leuchtturm beendet sich erst nach bewachtem NPC-Erfolgsdialog;
  Replay verlangt sichtbare Zeile und reguläres Prozessende ohne Host-Quit.
  Implementierung LH04 integriert, RED/GREEN und native Evidenz offen.

- LH05/P02 [#414](https://github.com/nauen/adventure_studio/issues/414):
  bestehender nativer Save/Load-Pfad auf dasselbe Leuchtturmprojekt
  übertragen. Echter Slot nach Reparatur in isoliertem Saveverzeichnis;
  Licht einschalten, zuerst reguläres Ende erreichen, frischer ScummVM-
  Prozess lädt den unveränderten Slot. Werkstatt, Strom, Inventar,
  offene Tür und zurückgesetztes Licht prüfen; Licht erneut einschalten,
  zweites reguläres Ende mit gleicher sichtbarer Erfolgszeile vergleichen.
  Bestehendes tägliches Dialog-Gate/Artefakt auf LH01–LH05 erweitert.
  Kein eigenes Save-Format oder neuer Produktcode; Test nicht ausgeführt.
  Alle fünf LH-Implementierungsanforderungen im Projekt/Replay integriert,
  keine vollständige native Abnahme oder Release-Freigabe behauptet.

- PF01/D02 [#414](https://github.com/nauen/adventure_studio/issues/414):
  optionale Inventarbedingungen an vorhandenen Dialogantworten (Story-v4
  und Native-v1), Studio-Auswahl, AI-Operationen, Referenzerhalt und
  raumqualifizierte native Eigentümerprüfung. Jede Stufe zeigt nur
  erfüllte Antworten, Auswahl prüft Sichtbarkeit und Besitz erneut.
  Erster Professor-Abschnitt mit eigenen PNGs und gebundenem Actor.
  Regulärer Studio-Roundtrip und täglicher Dialog-Replay vor/nach
  Notizbuchfund, verborgenem Klick und erhaltener Notiz vorbereitet.
  RED/GREEN und Native-Evidenz offen; noch kein vollständiges Professor-Spiel.

- PF02/O05/O06 [#414](https://github.com/nauen/adventure_studio/issues/414):
  bestehende Use-Regeln akzeptieren Inventar aus anderen Räumen als
  `Room::Object`, primäre und zusätzliche Anforderungen prüfen nativen
  Besitz. Ein Gegenstand bleibt einmalig im Ursprungsraum und kann mehrere
  Rätsel bedienen. Ursprungs-Preposition, lokalisierter Compiler,
  Manifest-Farbauflösung, Preflight und Story-Sync berücksichtigt.
  Professor-Archivabgleich mit Büro-Notizbuch und Aktenfragment authoriert;
  gleicher Replay prüft fehlenden Gegenstand, erfolgreichen Use ohne
  Verbrauch und Persistenz über Raumrückkehr. RED/GREEN und Native-Evidenz
  nicht ausgeführt. PF02 bleibt aktiv: unabhängiger Café-Hinweis und
  gemeinsame Zugangsvoraussetzung fehlen.

- PF02/O06: Studio-authorierte Use-Regel am vorhandenen Objekt/NPC,
  optionaler Marker `authored` in Native-v1, Erstellen/Ändern/Entfernen und
  Story-Sync mit Konflikt-/Referenzprüfung. Gebundene Actors erlauben Use
  ohne Mutation ihres unsichtbaren Dialogobjekts. Café, Foto und sichtbare
  Zeugin im regulären Professor-Projekt; bestehender Replay prüft falschen
  Gegenstand, Fotozeigen ohne Verbrauch und erhaltenes TalkTo.
  RED/GREEN und Native-Evidenz offen.
- PF02/P01: bestehende native Interaktionssequenz als Use-Folgeaktion
  im erfolgreichen Inventarzweig, nach Abwarten der ursprünglichen Antwort.
  Keine zusätzliche Bedingung oder zweiter Use-Case; fehlende Regel,
  Raumwechsel in der Grundregel und Mutation gebundener Talk-Proxys
  abgelehnt. Story-Sync schützt abhängige Inventaranforderungen.
  Fotozeigen setzt `WitnessHint`, NPC erwidert und TalkTo liest dieselbe
  Variable. Replay prüft Besitz allein, falschen Gegenstand, erfolgreiche
  Reaktion und neues Gespräch nach Raumrückkehr. RED/GREEN und native
  Evidenz offen.
- PF02/O05: gemeinsamer vorhandener Inventar-Palettenpfad für bis zu neun
  Story-Inventarobjekte auch ohne Rezepte, alte drei Farben und
  Raum-PNG-/Story-Sync erhalten. Alle Räume reservieren die benötigten
  gemeinsamen Inventarfarben für native Verb-Icons; nachträglich erweiterte
  PNG-Projekte behalten vorhandene Palettenindizes und erhalten nur im
  Export gemeinsame zusätzliche Icon-Farben. Preflight verwendet dasselbe Limit.
  Professor-Archivkarte wird einmalig vom sichtbaren Archivar erteilt;
  Aktenabgleich benötigt Notizbuch, Fragment und Karte, erfolgreiche
  Use-Folgeaktion setzt `ArchiveHint`. Replay prüft fehlende Karte,
  verborgenen Pickup, einmalige Belohnung, Inventarerhalt, neue Dialogzeile
  und Raumrückkehr. RED/GREEN und Native-Evidenz offen. Alternativer Zugang
  und unabhängige Reihenfolgen sind noch nicht nachgewiesen.

- PF02/R04 [#425](https://github.com/nauen/adventure_studio/pull/425):
  freie native WalkTo-Passage mit genau einer expliziten Zustandsbedingung
  und geordneten Erfolgsschritten vor dem bestehenden Raumwechsel samt
  Ankunftsposition. Studio/JSON-v1/Story-Sync und ScummC verwenden dieselben
  vorhandenen Bedingungen (auch UND/ODER); keine unbewachten oder konkurrierenden
  WalkTo-Varianten, kein terminaler Raumwechsel/EndGame in Folgeaktionen.
  Reguläres Professor-Projekt um Labor-PNG und Rückweg erweitert. Das Labor
  ist per Archiv- **oder** Zeuginwissen erreichbar, ohne Hinweis gesperrt.
  RED-Spezifikation [d052e64](https://github.com/nauen/adventure_studio/commit/d052e64005c1d2da6976e963ca83ded0cde4c166),
  Authoring-/Roundtrip-Test und bestehender nativer Replay mit zwei Starts
  desselben Spiels (Archiv zuerst / Café zuerst) vorbereitet; Inventar,
  je einen unabhängigen Hinweis, beide Hinweise und Rückwege prüfen.
  PF02-Implementierung damit abgeschlossen, RED/GREEN und Native-Evidenz
  noch offen. Der Story-Solver bleibt Puzzle-Subset; Laboreintritt ist kein
  Spielende. Gesperrte Sprite-Türen behalten ihren bisherigen Use-/WalkTo-Pfad.

- PF03/O05/R04 [#426](https://github.com/nauen/adventure_studio/pull/426):
  bestehende native PickupObjectStep akzeptiert validierte `Room::Object`-
  Inventarreferenzen; ScummC erhält den tatsächlichen Ursprungsraum statt
  `VAR_ROOM`. Vorhandene Owner-Prüfung verhindert doppelte Aufnahme; der
  ursprüngliche Objektzustand wird ausgeblendet. Freie bewachte WalkTo-Folgen
  können zusätzlich beliebig viele eindeutige Inventar-IDs verlangen (alle
  in Besitz UND bestehender Zustands-Guard). Native-v1/Studio/Story-Sync und
  ScummC verwenden dieselbe Besitzlogik. Professor: ein Pass im Archiv,
  alternativ durch Gespräch nach dem Foto-Hinweis erhältlich; beide Wege
  verwenden dieselbe Objekt-ID. Der Laborzugang benötigt einen der beiden
  Hinweise UND den Pass. RED-Spezifikation [202ad20](https://github.com/nauen/adventure_studio/commit/202ad20783074a0e29f1e5066146a3983fa59599),
  Roundtrip/Validierung und beide bestehenden nativen Replays erweitert:
  Pass allein und Hinweis allein sperren, beide Erhaltswege und wiederholtes
  Gespräch erzeugen kein Duplikat, Rückwege und Inventar erhalten. ScummVM-
  Quellcodebefund zum Raumoperand dokumentiert, RED/GREEN und Native-Evidenz
  nicht ausgeführt. PF03 implementiert; UI-/Browserprüfung offen, kein
  Release. Story-Solver bleibt Puzzle-Subset.

- PF04/A02/D01/O06/P01 [#427](https://github.com/nauen/adventure_studio/pull/427):
  reguläres Professor-Projekt um zwei getrennt sichtbare Labor-NPCs
  (Professor mit eigener PNG/Costume, Assistentin mit wiederverwendeter
  Büro-Costume) erweitert. Bestehende Studio-APIs für Actor-Platzierung,
  Talk-Bindung, raumübergreifenden nicht verbrauchenden Use, SetGameVariable
  und bedingtes TalkTo unverändert wiederverwendet. Notizbuch kann beiden
  gezeigt werden; jeweils nur die eigene Wissensvariable wird gesetzt,
  beide Dialoge ändern sich unabhängig. Story-Figuren sind raumgebunden;
  die Labor-Assistentin ist eine separate Szeneninstanz, kein Transfer
  derselben Büro-Actor-ID. Die Büroinstanz bleibt in ihrem Raum; eine
  durchgängige Mehrraum-Charakteridentität ist nicht nachgewiesen.
  RED-Spezifikation [745a630](https://github.com/nauen/adventure_studio/commit/745a630daacf4f81212ff15a44a28afc72dd3286)
  und bestehende zwei Replays erweitert: sichtbare Figuren, falsches Foto,
  unterschiedliche Gesprächsreihenfolgen, jeweils anderer NPC unverändert,
  Inventarerhalt, Wiederbesuch. Keine neuen Compiler-Sonderfälle.
  PF04 authoriert; RED/GREEN und Native-Evidenz nicht ausgeführt.

- PF05/P01/P02/P03 [#428](https://github.com/nauen/adventure_studio/pull/428):
  reguläres Professor-Projekt um zwei bedienbare Forschungsterminals
  erweitert. Bewachter nativer Push benötigt beide Labor-Wissensvariablen;
  setzt PublicationDecision auf 1 (Veröffentlichung) oder 2 (Schutz),
  enthüllt die eigene farbige Anzeige, spricht die eigene Konsequenz und
  beendet das Spiel per vorhandenem EndGameStep. Keine neue Exportlogik.
  RED-Spezifikation [b6ee93d](https://github.com/nauen/adventure_studio/commit/b6ee93d9878ec803bc535f52d95cd186c0bf16e3)
  prüft Roundtrip, Guards, Ablauf und Manifest mit zwei expliziten Enden.
  Beide regulären Replays erweitert: beide Entscheidungen ohne/eine
  Unterrichtung gesperrt; native ScummVM-Save-Oberfläche, isolierter
  Speicherstand vor Entscheidung, erstes natives Ende, Laden desselben
  unveränderten Slots in frischem Prozess, beide Labor- und Hinweisdialoge,
  Inventar und Rückweg prüfen, alternatives Ende mit anderer Anzeige und
  Konsequenztext. Zweites Replay in umgekehrter Reihenfolge. PF01–PF05
  damit authoriert, RED/GREEN und Native-Evidenz weiterhin nicht ausgeführt.
  Story-Solver bleibt Puzzle-Subset; kein Release und keine vollständige
  Spiel-/Engine-Kompatibilität behauptet.

- ST01/A03/A05/A07/A08/S02 [#429](https://github.com/nauen/adventure_studio/pull/429):
  drittes reguläres Referenzprojekt [Station 7](../examples/station_story.json)
  mit [Projektgenerator](../examples/build_station.py), vier eigenen Raum-PNGs,
  zwei Story-NPCs mit getrennten PNG-/COST-Ressourcen, ZP01-PNG/BOXD und
  eigenem 5-s-VOC-Ton. Spieler löst den Alarm per Push am Bedienfeld aus;
  bewachte Aktion setzt Alarm, enthüllt die rote Anzeige, startet Sound
  und erteilt beide gegenläufigen native WalkActorTo-Befehle ohne Wait/Delay.
  Zweites Bedienfeld quittiert den Alarm nur nach Auslösung. Technikerin und
  Roboter gehen hinter gemaltem Vordergrund durch die native gemeinsame
  Verdeckungsmaske. Kein automatischer Eintrittstrigger oder allgemeiner
  Multi-Script-Scheduler implementiert. Regulärer Studio-/Story-/Exportpfad
  unverändert. RED-Spezifikation [b3d1e4f](https://github.com/nauen/adventure_studio/commit/b3d1e4f6b25459bb74a7b45b6a3b649a30bfcdef).
  Neuer ScummVM-Replay verlangt aus echten Frames überlappende Wege,
  Verdeckung/Wiederauftauchen ohne Actor-ink in der Maske, Quittierung
  während mindestens eines laufenden Wegs, Audio-PCM über Baseline und
  benutzbaren Reaktordurchgang; Negativkontrollen des Auswerters.
  Täglicher Dialogue-Workflow um Station erweitert, läuft auch nach
  früherem Gameplay-Fehler, sofern Toolchain vorbereitet ist.
  ST01 authoriert, RED/GREEN und Native-Evidenz nicht ausgeführt.

- ST02/O05/O06/P01 [#430](https://github.com/nauen/adventure_studio/pull/430):
  Werkzeug (Control), Ersatzrelais (Service) und Kühlmittel (Reactor)
  im regulären Station-Story-/Studio-Projekt ergänzt. Story-Lokalpuzzle
  verlangt Relais und Werkzeug, nur das Relais wird verbraucht;
  MainPower wird gesetzt. Kühlmittel erst bei MainPower=1 verwendbar,
  danach Verbrauch und Cooling-Zustand/sichtbare Anzeige. Konkrete
  allgemeine Lücke geschlossen: genau eine nicht raumwechselnde
  Use-Folge kann die vorhandene einfache/kombinierte Zustandsbedingung
  nutzen; der native Guard läuft vor Inventarprüfung, Antwort, Verbrauch
  und jeder Zustandsmutation. Keine neuen JSON-Felder. Ohne Guard
  unveränderter Use-Export, Editor und Story-Roundtrip bleiben erhalten.
  RED-Spezifikation [825e9f0](https://github.com/nauen/adventure_studio/commit/825e9f04b1a7b0bcb081ed51af137dc58d41ef6c)
  plus kombinierte Bedingung, ungültige Referenz und doppelte Folge.
  Regulärer Station-Replay prüft Relais ohne Werkzeug, Kühlmittel vor
  Hauptstrom, falsches Item am Sockel, selektiven Verbrauch und
  Raumrückkehr ohne Duplikate. Beim Vertragsreview PF05-Aufbaufehler
  korrigiert: Push-Folge vor Setzen ihrer Bedingung per unbewachter
  Identität auswählen. ST02 authoriert; RED/GREEN und Native-Evidenz
  nicht ausgeführt.

- ST03/S02/O02 [#431](https://github.com/nauen/adventure_studio/pull/431):
  typisierter TimedObjectStateStep (1–600 s) im nativen Modell,
  JSON-v1, Studio-Aktionseditor und ScummC-Exporter. Ein einziger
  nicht überspringbarer Verb-Schritt startet ein lokales Script mit
  delaySeconds; Ablauf ändert nur noch aktiven Objektzustand. Wiederholter
  Start während Aktivität ohne Änderung; Raumrückkehr setzt aufgegebenes
  Fenster auf abgelaufen. Separater IM02-PNG-Import für Dekorationsobjekte
  mit Story-Sync-Erhalt. ST03: Zutritt zur Luftschleuse nur nach Hauptstrom
  und Kühlung, 12-s-Fenster orange/roter Ablaufalarm, rechtzeitiger Push
  öffnet unabhängige Schleusenanzeige dauerhaft. Nach Erfolg kein Neustart.
  RED-Spezifikation [2e9c306](https://github.com/nauen/adventure_studio/commit/2e9c306d67300e963c69ef935bcc6e6508c83c1c)
  vor Implementierung. Regulärer Replay ergänzt: fehlende Reparatur,
  zu früh/zu spät, kein Verlängern, Raumabbruch, erneuter Versuch,
  Erfolg bleibt über Deadline und Raumwechsel erhalten. Native
  ScummC-/ScummVM-Quellcode-Verträge geprüft. Kein numerischer HUD,
  kein raumübergreifender Timer, keine Aussage zum Laden während eines
  aktiven Fensters. ST03 authoriert, RED/GREEN und Native-/Browser-Evidenz
  nicht ausgeführt.

- ST04/A04/S04/S06/S07 [#432](https://github.com/nauen/adventure_studio/pull/432):
  Luftschleuse per PNG-Import auf 640 Pixel erweitert, Bedienfelder links
  unverändert. Szene-lokale Pilotin mit drei eigenen COST-Frames, animiertem
  Gang und Signalgeste. Bewachte Push-Folge erst nach Schleusenöffnung:
  VOC-Signal, Kamera folgt Pilotin, Walk/Wait, Pan zur Rettungskapsel,
  Geste und MIDI, Rückweg/Stand, Pan zurück, Audio aus und Freigabe.
  Explizit letzter Stand eines Actors wird im Skip-Commit nach finaler
  Position/Richtung ebenfalls gesetzt; spätere Bewegung/Animation hebt
  ihn auf, andere transiente Cues werden nicht replayt. RED-Spezifikation
  [edbb3b3](https://github.com/nauen/adventure_studio/commit/edbb3b3d1c9af281338fe021d5e9ab3882d1b227).
  Regulärer Replay ergänzt: echte gemessene Kamera-/Actor-Positionen,
  Signalgeste, getrennte PCM-Phasen per FluidSynth/SoundFont, normaler
  Ablauf und messbar wirksames Escape während Geste aus demselben
  nativen Speicherstand **nach** ST03, gleiche notwendige Endzustände
  und Reparatur/Alarm/Inventar/Schleuse nach Rückkehr. Keine Behauptung
  eines byteidentischen Gesamtspeichers. Daily-Dialogue um SoundFont
  und Artefakte erweitert. ST04 authoriert; RED/GREEN und Native-
  Evidenz nicht ausgeführt. Tatsächlicher Spielabschluss und Save/Load
  vor dem Zeitfenster sind ST05.

- ST05/P02/P03 [#433](https://github.com/nauen/adventure_studio/pull/433):
  separates LaunchPanel im regulären Station-Projekt; Push erst nach
  AirlockOpened und EvacuationReady, Evacuated=1, violette Anzeige,
  native Pilotinnen-Zeile und EndGameStep. RED-Spezifikation
  [ffedabb](https://github.com/nauen/adventure_studio/commit/ffedabbbd1551a6b88dc6c5a9a2729e7904c7548).
  Station-Replay speichert im reparierten Spiel vor dem ersten Zeitfenster;
  normaler Ablauf bis Ende und frischer Interpreter mit unverändertem
  Save-Slot. Nach Laden Originalräume auf Werkzeug, verbrauchte Bauteile,
  Alarmquittierung, Hauptstrom, Kühlung und inaktives Zeitfenster prüfen.
  Erneut Timeout/Retry, Schleuse, Escape-Ablauf und reguläres Ende.
  Beide Pfade verlangen abgewiesenen Frühstart, sichtbare Endkonsequenz,
  Caption, nativen Exitcode 0, gleiche notwendige Endzustände und
  unveränderten Slot. Keine byteidentische VM-Snapshot-Behauptung.
  Daily-Artefakt für ST01–ST05. Alle 15 Referenzanforderungen authoriert,
  keine vollständige Abnahme: RED/GREEN und Native-/Browser-Evidenz offen.

- LH01–LH05 [#434](https://github.com/nauen/adventure_studio/pull/434):
  gemeinsame Browser-/Gameplay-Abnahmekette statt getrennter Fixture.
  Chrome öffnet das vollständige Leuchtturm-Studio-Projekt, synchronisiert,
  bearbeitet die Werkstatt-Ankunft (X=60 → 64), speichert, lädt neu und
  exportiert über den regulären nativen ZIP-Button. Das ZIP enthält nun
  zusätzlich das unveränderte game-goal.json des Compilers, alter Story-ZIP
  bleibt unverändert. RED-Spezifikation
  [abe5b1f](https://github.com/nauen/adventure_studio/commit/abe5b1f6eac3bd62e6cd30f19164ef065f76a73c).
  Bestehender nativer LH01–LH05-Replay verwendet ausschließlich beide
  heruntergeladenen Ressourcen, einschließlich Save/Load und Ende.
  Nachprüfung per SHA256, unabhängiger Lighthouse-Job im bestehenden
  Daily-Dialogue-Aufruf statt vorherigem direktem CLI-Replay.
  Browser-/Gameplay-Evidenz und RED/GREEN noch nicht ausgeführt.

- Gemeinsame Persistenz / ST01–ST04 [#435](https://github.com/nauen/adventure_studio/pull/435):
  fehlende Studio-v1-Felder music_assets, sound_assets, room.music_id,
  default_voice_language, dialogue_voice_cues und speaking_sequence_templates
  ergänzt; Vorlagen auch beim Story-Sync erhalten. Entfernen eines Raums
  mit Musikbindung wird abgewiesen. RED-Spezifikation
  [ff734c6](https://github.com/nauen/adventure_studio/commit/ff734c618d7079839d0b775a31b6eb5e609cb16a):
  Feldabdeckung gegen native Dataclasses, kombinierter Save/Load/Sync,
  MIDI/VOC-Originalbytes, Sprachvarianten, Vorlagen und Negativfälle.
  Studio-Daily ergänzt, ST01-Audioerwartung an zwei VOC-Assets angepasst.
  Keine Formatversionserhöhung; bereits verlorene Bytes nicht rekonstruierbar.
  Statisches Review; RED/GREEN sowie Browser-/Native-Evidenz offen.
  LH bleibt das aktive Referenz-Abnahmepaket.

- Native Compiler-Ausgabefrische [#436](https://github.com/nauen/adventure_studio/pull/436):
  veraltete SOUN/COST/ROOBJ-Zielartefakte vor jeweiligem Toolaufruf
  entfernen; Linker in leerem temporären Verzeichnis, Veröffentlichung
  erst nach beiden nichtleeren Ressourcendateien und Zielmanifest.
  Ein fehlender Compiler-/Linker-Output ersetzt kein vorheriges Spiel.
  RED-Spezifikation [c9b04b8](https://github.com/nauen/adventure_studio/commit/c9b04b808673ab04f1a7bc46b3d224de1b404688),
  Negativfälle alte Room-/Bootstrap-/VOC-Artefakte, unvollständiges Linken,
  vollständiger Rebuild. Direkter CLI-Build verwendet weiterhin mutierbares
  Road-Arbeitsverzeichnis, Studio-ZIP private Kopie. Veröffentlichung
  nicht als atomare Mehrdatei-Transaktion garantiert. Statisches Review;
  RED/GREEN und Native-Evidenz offen. LH-Abnahme weiterhin aktiv.

- Unabhängige Referenz-Abnahmejobs [#437](https://github.com/nauen/adventure_studio/pull/437):
  PF und ST je eigener Matrix-Runner mit frischem ScummC-Arbeitsverzeichnis,
  fail-fast deaktiviert. Kein Legacy-Dialogfehler unterdrückt PF/ST;
  nach erfolgreichem PF-Build werden Archiv- und Zeugin-zuerst-Pfad
  unabhängig versucht. SHA256 beider verlinkten Ressourcen und des
  Zielmanifests vor/nach den Replays, verpflichtende Abschlussberichte
  für beide PF-Reihenfolgen mit Enden und geladenem Wissen bzw. ST mit
  geladenem Alarm/Inventar/Versorgung, Timeout/Retry und beiden Endpfaden.
  RED-Spezifikation [b5d522f](https://github.com/nauen/adventure_studio/commit/b5d522f78f00254e8e326d9307a9ce5b5157df05).
  Artefakte enthalten vollständige Projekte, Spiel, Quellen und auch
  bei Fehlern verfügbare Evidenz. Zwei zusätzliche Runner-Jobs im selben
  täglichen Workflow, kein zusätzlicher Trigger. PF/ST weiterhin
  CLI-Build, durchgängiger Browser-Nachweis noch offen. Statisches Review;
  RED/GREEN und Native-Evidenz offen. LH-Abnahme weiterhin aktiv.

- LH vollständiger ZIP-Nachweis und CI-Kontext [#438](https://github.com/nauen/adventure_studio/pull/438):
  gemeinsamer reference_acceptance-Verifier auch für LH. Keine leeren
  Hash-Listen mehr akzeptiert; beide Ressourcendateien und Zielmanifest
  vor/nach Spiel, vollständiges heruntergeladenes ZIP und alle sechs
  extrahierten Einträge bytegleich; gespeichertes/erneut geöffnetes
  Studio-Projekt identisch. Native Save/Load- und Abschlussflags,
  Caption-Überlappung und Exitcode erforderlich. Alle drei Referenzjobs
  erfassen CI-Commit, Run-ID, Attempt, Job und ScummC-Revision im
  Build-Kontext; anderer Kontext wird abgewiesen. RED-Spezifikationen
  [efd8707](https://github.com/nauen/adventure_studio/commit/efd8707f31126d077e4e95d4e117805a4479e519)
  und [c6603b0](https://github.com/nauen/adventure_studio/commit/c6603b0be4bab46f3da6de84c0796609be303208).
  Kein kryptographischer Herkunftsnachweis außerhalb des CI-Kontexts.
  Statisches Review; RED/GREEN und Native-/Browser-Evidenz offen.

- ST03 Timerzielvalidierung [#439](https://github.com/nauen/adventure_studio/pull/439):
  statisches Review: Timer dürfen keine ungebundenen linearen oder
  verzweigten Gesprächspartner, Gesprächsbelohnungsgeber oder
  Antwortobjekte einschließlich Folgestufen steuern. Native Validierung
  entsprechend erweitert; RED-Spezifikation
  [649db65](https://github.com/nauen/adventure_studio/commit/649db65ee94200001c091af2c1d4641a4f209d7c)
  prüft Editor und JSON-Lader. ST03-Pixeltest verwendet tatsächliche
  Raumzeilenbreite statt 320 (Luftschleuse seit ST04 640 Pixel).
  Dekorationszeitfenster unverändert. Keine Testausführung;
  bei Abfrage am Solltermin war der neue Daily-Lauf noch nicht sichtbar.
  LH-Abnahme weiterhin aktiv.

- LH01/R04, Browser-zu-Native-Ankunft: statischer Befund aus der
  Abnahmekette #434/#438: der Browser änderte die Werkstatt-Ankunft
  um nur vier Weltpixel; der Gameplay-Replay bestätigte bislang nur den
  Raumwechsel, nicht die tatsächliche Position. Der Browser ändert jetzt
  X=60 auf X=104, prüft Save/Reload und liest die Ankunft aus dem
  heruntergeladenen Projekt. Der unveränderte native Replay misst vor
  weiterer Eingabe die Ego-Silhouette im festen Werkstatt-Viewport
  (derselbe Schwarzpixel-Vertrag wie die native Exit-Position-Probe).
  Der Verifier verlangt beide X-Werte mit maximal 10 Weltpixeln Abweichung;
  die alte Position und fehlende Messungen scheitern. Screenshot und
  Messwerte verbleiben in der bestehenden LH-Evidenz. RED-Spezifikation
  [3e0f89f](https://github.com/nauen/adventure_studio/commit/3e0f89fb13b99702f600870fc84e89dfb0a5be8d).
  Kein neuer Testjob, keine Änderung an Produktmodell oder Exporter.
  RED/GREEN und Native-Evidenz nicht ausgeführt; LH-Abnahme bleibt aktiv.

- LH/R08: die regulären Leuchtturm-Räume verwendeten bisher keine
  authorierten Walkboxes (native entry setzte IgnoreBoxes). Alle
  vier Räume erhalten über vorhandenes Studio-Authoring eine native
  Walkbox, X=24 bis Raumbreite−24, Y=80 bis 145, ohne vorhandene
  Ausgänge oder Ankünfte zu verändern. Save/Reload, Story-Sync,
  BOXD/BOXM-Export und Start-/Zielkoordinaten im Akzeptanztest.
  Bestehender Browser-Export liefert die linke Werkstattgrenze;
  im selben LH-Replay fordert ein Klick auf X=4 einen nicht
  begehbaren Punkt an. Ego muss bei X=24 (±8 Weltpixel) stehen
  bleiben; Verifier verlangt die Messung. RED-Spezifikation
  [e28faf9](https://github.com/nauen/adventure_studio/commit/e28faf988da73666e24f55dba18d4fa16154ddd5).
  Keine neue Enginefähigkeit, kein neuer Testjob; Vordergrundmasken
  und Perspektive im LH-Referenzprojekt bleiben offen. RED/GREEN
  und Native-Evidenz nicht ausgeführt.

- LH/R06: im Maschinenraum eigene gemalte Vordergrundmaschine mit
  deckungsgleicher ZP01-PNG (X152–215, Y24–142), über vorhandene
  Studio-Import- und Walkbox-Zuordnung authoriert. Save/Reload/Sync,
  Maskenpixel, native BMP-/boxd-Ausgabe und Maskenindex spezifiziert.
  Der bestehende LH-Replay prüft im Maschinenraum vor dem ersten
  Laternenbesuch die sichtbare Ego-Figur bei X60, deren Verdeckung
  bei X184 und Wiederauftauchen bei X240; Raumfarbe, Pixelzahlen
  und Screenshots bleiben in derselben Evidenzkette. Verifier
  verwirft fehlende oder unplausible Sichtbar–Verdeckt–Sichtbar-Messwerte.
  RED-Spezifikation [7ca36be](https://github.com/nauen/adventure_studio/commit/7ca36beea19586b2177ea009166735b98c5cb087).
  Außerdem #441-Exportassertion auf das tatsächlich ausgegebene
  ScummC-Quellformat `boxd` (kleingeschrieben) korrigiert.
  Kein neuer Produktpfad, Testjob oder eigener Interpreter. Perspektive
  im LH-Projekt offen; RED/GREEN und Native-Evidenz nicht ausgeführt.

- LH/R10: Laternenraum nutzt die in #197 nativ geprüfte SCAL-Kurve
  Slot 1 (80 bei Y70, 255 bei Y155) über reguläres Studio-Authoring
  und Zuordnung zur vorhandenen Walkbox. Andere Räume und die
  Verdeckung in #442 bleiben unverändert. Roundtrip und tatsächliches
  SCAL-/Box-Feld im Export spezifiziert. Im gleichen LH-Browser-
  zu-ScummVM-Replay vor dem ersten Lichtschalterversuch läuft Ego
  bei X80 zu Y90,115,140 und zurück zu Y90 (alle Klicks innerhalb
  des 144-Zeilen-Spielbereichs). Position, sichtbare
  Kostümfläche und Raumfarbe werden nach dem Stillstand gemessen;
  der Verifier verwendet den bestehenden R10-Wachstumsvertrag und
  verlangt die Rückkehr zur kleineren Silhouette. RED-Spezifikation
  [5e38ea3](https://github.com/nauen/adventure_studio/commit/5e38ea3561e35a139f9d85b1295c847d799e2ecb).
  Fehlenden export_document-Import aus #441/#442 korrigiert.
  Alle in der LH-Prämisse geforderten Raumgestaltungselemente sind
  damit authoriert; vollständige LH01–LH05-Abnahme bleibt offen.
  Keine zusätzliche CI und keine ausgeführten RED/GREEN-Tests.

- LH01–LH05 Abschlussreview: der Verifier verlangte bisher vor
  allem End-/Save-Booleans und Geometriemessungen, nicht alle
  bereits vom Replay erzeugten fachlichen Einzelprüfungen. Jetzt
  explizite LH01–LH05-Gates inklusive falscher Items/Rezepte,
  einmaliger NPC-Belohnung, Inventarerhalt, Strom/Licht-Persistenz,
  Dialog vor Licht und Wiederherstellung; beide Exitcodes und der
  tatsächlich erhaltene native Save-Slot mit erneut geprüftem
  SHA256 sind Pflicht. Das Replay setzt WalkTo vor Navigation
  explizit und bestätigt Notizerhalt auch nach Vorlicht-Dialog.
  RED-Spezifikation [60dc2b6](https://github.com/nauen/adventure_studio/commit/60dc2b66daf7da90eda3fb8233e02ef7a4652ef9).
  Keine zusätzlichen CI-Jobs oder Produktänderung; statisch
  geprüft, RED/GREEN und vollständige native Abnahme offen.

- LH Studio-Bedienungsreview: die verwendeten Authoring-Operationen
  für Story, PNG, Actors, Ausgänge, Walkboxes, Z-Masken, SCAL,
  Use-Verbrauch und Abläufe sind über reguläre Studio-Controls
  erreichbar. Konkrete Lücke: SCAL-Formular zeigte beim Raum-/Slotwechsel
  lediglich Start-/Altwerte statt gespeicherter Kurven und Boxzuordnung.
  Jetzt liest es den tatsächlichen Slot aus dem nativen Projekt;
  unbenutzte Slots zeigen Standardwerte und nur noch nicht an
  andere Kurven gebundene Boxnummern.
  Der vorhandene LH-Chrome-Replay ändert neben der Ankunft den
  SCAL-Endpunkt des Laternenraums von Y155 auf Y150, verlangt die
  geladenen Werte nach Save/Reload/Sync und exakt denselben
  exportierten Spielstand im nativen Replay. Verifier verlangt
  zusätzlich die Browser-Perspektivprüfung.
  RED-Spezifikation [4ef5daf](https://github.com/nauen/adventure_studio/commit/4ef5daf9fcda165568d5820b900a4df5e3876f21).
  Keine zusätzlichen CI-Jobs; RED/GREEN und Native-Evidenz offen.
  Nicht sämtliche Authoring-Operationen im LH-Browser neu angelegt;
  vorhandene separate Browser-Teilprüfungen bleiben unverändert.

- LH Studio-Walkbox-Bearbeitung: gespeicherte Eckpunkte und
  Z-Ebene werden bei Raum-/Indexwechsel gelesen, Dreiecke erscheinen
  wieder mit drei Eckpunkten, neue Boxen haben leere Eingabefelder.
  Bestehende BOXM-/SCAL-Zuordnungen bleiben beim Geometrie-Edit erhalten.
  Der vorhandene LH-Browser-Replay ändert die Werkstattgrenze X24→40
  und prüft nach Reload die neue Geometrie und die Z-Ebenen 0/1 von
  Werkstatt/Maschinenraum. Native Messung liest die tatsächliche
  exportierte Boxgrenze statt des alten Festwerts; Verifier verlangt
  zusätzlich die Browser-Edit-Prüfung. RED-Spezifikation
  [b140f72](https://github.com/nauen/adventure_studio/commit/b140f722dd3c5c4c7ed2d03e4981015ae77edbc0).
  Bestehende Browser-Teilprüfungen warten auf geladenen Feldinhalt.
  Keine neuen Jobs; RED/GREEN und vollständige native Abnahme offen.

- Studio-BOXM-Weiterbearbeitung: vorhandene direkte beidseitige
  Kanten werden aus der Next-Hop-Matrix geladen, indirekte Wege
  nicht als Kanten interpretiert. Unveränderte Studio-Matrizen
  bleiben verlustfrei; importierte oder nach Geometrieänderung
  nicht reproduzierbare Matrizen erhalten einen expliziten Hinweis.
  Kein Matrix-Umbau beim Anzeigen, nur bei bewusstem Übernehmen.
  Der bestehende Chrome-BOXM-Test prüft Reload, Raumwechsel,
  Trennen und Wiederverbinden desselben Netzes mit unveränderter
  Walkbox-Geometrie. RED-Spezifikation
  [038d745](https://github.com/nauen/adventure_studio/commit/038d745ffbd2853a0c0308fd3eeb537f0e0934f6).
  Keine zusätzliche CI und keine ausgeführten RED/GREEN-Tests.
  LH01–LH05 bleiben erster Abnahme-Meilenstein.

- Studio-R09-Tür-Gate-Weiterbearbeitung: Auswahl lokaler Use-Ziele
  mit Open-State statt fest vorgegebener Tür-ID. Pro Raum/Tür
  werden gespeicherte Walkbox und reversibler Modus geladen;
  unkonfigurierte Türen zeigen keine vorausgewählte Walkbox.
  Bestehende Validierung verhindert doppelte Boxzuordnungen und
  reversible Gates mit Verbrauch. Der vorhandene Chrome-BOXM-
  Test authoriert ein reversibles Gate, lädt es erneut, wechselt
  Räume und ändert den Modus auf einmalige Öffnung; Boxen und
  Matrix müssen unverändert bleiben. RED-Spezifikation
  [1581fc5](https://github.com/nauen/adventure_studio/commit/1581fc57ecd2a8ff88af95acc823b603be0fa859).
  Kein neuer Job; RED/GREEN und vollständige native Abnahme offen.

- Studio-R09: explizite Entfernung einer Tür-Walkbox-Zuordnung
  setzt ausschließlich unlock_walkbox und reversible_walkbox zurück.
  Use-Regel, Türzustandsbilder, Inventarregeln, andere Gates,
  Geometrie und BOXM bleiben erhalten. Button nur für vorhandene
  Gates aktiv; bestehender Chrome-BOXM-Test prüft Entfernen,
  exakte Gleichheit mit dem Ausgangsprojekt und erneutes Laden.
  RED-Spezifikation [929bc44](https://github.com/nauen/adventure_studio/commit/929bc44ef70e92883e069bd106582fe9506de12d).
  Kein neuer Job, RED/GREEN und vollständige native Abnahme offen.

- Studio-R08: schreibgeschützte Walkbox-Vorschau über dem echten
  Raumhintergrund in Weltpixeln, ausgewählte Box orange, übrige grün,
  direkte beidseitige BOXM-Kanten hellblau, ausgewählte Z-Maske
  magenta und Boxnummer/Z-Ebene als Beschriftung. Aktualisierung
  nach Raum-/Indexwechsel und gespeichertem Native-Edit; keine
  Änderung an Projekt oder Export. Bestehende Chrome-BOXM-Prüfung
  kontrolliert Bildgröße und Raumwechsel; Core-Spezifikation prüft
  ausgewählte Kanten, direkte Links, Z-Masken und unveränderte Pixel
  außerhalb der Overlays. RED-Spezifikation
  [b5aad47](https://github.com/nauen/adventure_studio/commit/b5aad47253db680aa0db4f8b796d2a53228a9d82).
  Kein neuer Job; RED/GREEN und vollständige native Abnahme offen.
  Vorschau zeigt gespeicherte, nicht ungesicherte Eingaben.

- Studio-R08: visuelle Walkbox-Eckpunkte über Gradio-Bildauswahl
  in Weltpixeln setzen, weißer Entwurf, letzten Punkt zurücknehmen
  oder Entwurf leeren. Bestehende Textfelder bleiben editierbar;
  nur Übernehmen ruft die unveränderte native Polygonvalidierung auf.
  Keine Änderung der Ressourcen beim Klick. Bestehender Chrome-
  BOXM-Test klickt vier Punkte in Cellar, nimmt den letzten zurück,
  exportiert das Dreieck und prüft unveränderten Harbor.
  RED-Spezifikation [8c93a82](https://github.com/nauen/adventure_studio/commit/8c93a82b8c460e84025797bf3f1bfddc6520fc5a).
  Kein neuer Job; tatsächliche Browser-Pixelabbildung, RED/GREEN
  und vollständige native Referenzabnahme offen.

- Studio-R08: vorhandene Eckpunkte einzeln per Auswahl 1–4 und
  Bildklick verschieben. Entwurf bleibt von Projekt und Export
  getrennt; die Punktreihenfolge bleibt erhalten. Doppelte und
  außerhalb liegende Punkte werden abgewiesen, native konvexe
  Geometrie weiterhin erst beim Übernehmen geprüft. Nummerierte
  Entwurfspunkte und automatischer Rückwechsel in Hinzufügen beim
  Raum-/Boxwechsel und Leeren. Bestehende Chrome-Abnahme prüft
  gezieltes Verschieben und exportierte Geometrie. RED-Spezifikation
  [9ef26d7](https://github.com/nauen/adventure_studio/commit/9ef26d72f4b9ca7521229b2fc55e9b6540fdb765).
  Kein neuer Job; RED/GREEN und vollständige native Abnahme offen.

- LH-Studio-Abnahme nutzt den grafischen Eckpunkteditor: in der
  Werkstatt werden Punkte 1 und 4 per Bildklick von X24 auf X40
  verschoben; der andere Eckpunktbestand bleibt unverändert.
  Chrome prüft die exakten Zwischenwerte, dokumentiert beide
  Klick-Ergebnisse und speichert eine Vorschauaufnahme. Verifier
  vergleicht Klick-Ergebnisse und vollständige BOXD-Geometrie mit
  dem echten ZIP-Projekt; native Grenzmessung bleibt unverändert
  an den exportierten Wert gebunden. RED-Spezifikation
  [44971ab](https://github.com/nauen/adventure_studio/commit/44971ab8db91e6c4c4afe99756bddc1f8baeb6aa).
  Kein neuer Job; echte Browser-Koordinatenabbildung, RED/GREEN
  und vollständige native Abnahme offen.

- Studio-R06: vorhandene Raum-Z-Masken als binären Entwurf direkt
  über dem Raumhintergrund korrigieren (quadratischer Klickpinsel,
  Verdecken/Freigeben, Radius 0–32 Weltpixel, Randbeschnitt).
  Verwerfen lädt die gespeicherte Ebene, Übernehmen ersetzt nur
  die ausgewählte Z-Maske; veraltete Entwürfe werden abgewiesen.
  RED-Spezifikation [c85c3ae](https://github.com/nauen/adventure_studio/commit/c85c3aed41c0bcbd151d95486062533364659549).
  Bestehender Chrome-Z-Ebenen-Test prüft Malen, Radieren,
  ungesicherten Export und exakte Änderung nur einer Maske.
  Kein neuer Job; RED/GREEN und vollständige native Abnahme offen.
  Bestehende Masken müssen zuvor importiert worden sein; keine
  Objektmasken-Bearbeitung oder freihändiger Ziehmodus in diesem Paket.

- Studio-R06: neue Raum-Z-Masken direkt ohne PNG-Datei anlegen.
  Expliziter leerer Entwurf nur für die nächste freie Ebene 1–9,
  Bemalen mit vorhandenem Pinsel/Radierer, Verwerfen ohne Änderung,
  Übernehmen hängt genau eine Ebene an. Kein Überschreiben bereits
  angelegter Ebenen durch veraltete Neuentwürfe. Bestehende Chrome-
  Z-Ebenen-Abnahme prüft Erstellen in Cellar, Export vor/nach
  Übernehmen und unveränderte übrige Projektdaten. RED-Spezifikation
  [c8504c5](https://github.com/nauen/adventure_studio/commit/c8504c503c1770c851e477d69490a22ba6c18a15).
  Kein neuer Job; RED/GREEN und vollständige native Abnahme offen.

- LH-Studio-Abnahme erstellt die Maschinenraum-Z-Maske erstmals
  im Browser statt aus der vorbereiteten PNG. Die Browser-Variante
  des Referenzprojekts startet ohne ZP01 und ohne Boxzuordnung;
  vier Pinselabdrücke mit Radius 31 bilden dieselbe Maschinenkontur
  (X152–215, Y24–142). Explizite Übernahme und Zuordnung ZP01
  zur Walkbox, gemeinsame Projektsicherung und Reload. Verifier
  prüft exakte Maskenpixel, SHA256 und BOXD-Zuordnung im ZIP;
  vorhandene native Sichtbar/Verdeckt/Sichtbar-Prüfung bleibt
  unverändert. Standard-Referenzprojekt weiterhin mit kompletter
  Maske. RED-Spezifikation [7596f96](https://github.com/nauen/adventure_studio/commit/7596f96741284604151f562ccd6f72aabd69e7c9).
  Kein neuer Job; echte Browser-Pixelabbildung, RED/GREEN und
  vollständige native Abnahme offen.

- Studio-R07: vorhandene Objekt-Z-Masken für IM01/IM02/IM03,
  jeweils ZP01–04, visuell korrigieren. Auswahl bindet Entwurf an
  Raum, Objekt, Bildzustand, Ebene, Originalbild und Originalmaske.
  Gemeinsamer binärer Pinsel/Radierer mit Raum-Z-Masken; explizite
  Übernahme ändert nur das gewählte Maskenfeld. Verwerfen lädt
  gespeicherte Pixel. RED-Spezifikation
  [020b8c8](https://github.com/nauen/adventure_studio/commit/020b8c84386f7325b8ad6f24ceec20f1fbecc6c3)
  prüft alle zwölf Kombinationen und native BMP-Ausgabe.
  Bestehende Chrome-Abnahme prüft IM03 ZP04 malen, IM01 ZP01
  radieren, unveränderten Export vor Übernahme und Zustandstrennung.
  Kein neuer Job; RED/GREEN und vollständige native Abnahme offen.
  Neuanlage von Objektmasken bleibt im PNG-Import.

- Studio-R07: neue Objekt-Z-Masken direkt ohne PNG-Datei anlegen.
  Expliziter leerer Entwurf für vorhandenes IM01/IM02/IM03-Bild
  und nächste freie ZP01–04, ohne Lücken oder Überschreiben.
  Bestehender Pinsel und Radierer, Verwerfen/Übernehmen;
  unveränderte übrige Bilder und Masken. Core-Spezifikation
  prüft Neuanlage aller zwölf Kombinationen, veraltete Entwürfe
  und native BMP-Ausgabe. Bestehende Chrome-Abnahme erstellt
  die erste Key-Maske ohne Upload und vergleicht den Export
  vor/nach Übernahme. RED-Spezifikation
  [800e76a](https://github.com/nauen/adventure_studio/commit/800e76ae9ced94571efa913fbe3a74b014120d1d).
  Kein neuer Job; RED/GREEN und vollständige native Abnahme offen.

- Studio-R06/R07: höchste gespeicherte Raum-/Objekt-Z-Maske
  gezielt löschen, ohne Nummerierung oder andere Masken zu ändern.
  Raum-Walkbox-Zuordnungen blockieren das Löschen; native
  Projektvalidierung schützt zusätzlich Actor-Z-Clip-Referenzen.
  Objektzustände bleiben getrennt. Löschung nur aus aktuellem,
  unverändertem gespeicherten Entwurf; neue oder geänderte
  Entwürfe müssen zuerst verworfen bzw. übernommen werden.
  Bestehende Chrome-Abnahmen erstellen und entfernen eine Maske
  und vergleichen das vollständige Projekt mit dem Ausgangszustand.
  RED-Spezifikation [9a2c9c4](https://github.com/nauen/adventure_studio/commit/9a2c9c4c917ff2d3c0c0f86e4472e5e77d1f6b99).
  Kein neuer Job; RED/GREEN und vollständige native Abnahme offen.

- Studio: native Hotspot-Vorschau auf dem tatsächlichen
  Raumhintergrund in Weltpixeln; alle gespeicherten Rechtecke,
  ausgewählter Hotspot, tatsächliche Breite/Höhe und weißer
  Klick-Entwurf. Position prüft die vollständige Objektgröße.
  Raumausgänge und eigenständige native Objekte direkt verschieben;
  verknüpfte normale Story-Objekte über bestehende Vorschlagsprüfung
  und anschließenden Story-Sync, keine konkurrierende native
  Positionsquelle. Keine Größenänderung von Bildressourcen.
  Bestehende Chrome-Hintergrund-Abnahme setzt Ausgang und
  Story-Gegenstand grafisch und prüft Save/Reload/Sync sowie
  Story-Bestätigung; Core-Spezifikation prüft Ressourcen-
  und Story-Erhalt. RED-Spezifikation
  [bb2053c](https://github.com/nauen/adventure_studio/commit/bb2053c83a990b8fa2755e4ba5f93eec75cfda28).
  Kein neuer Job; RED/GREEN und vollständige native Abnahme offen.

- Studio-R04: grafische Ego-Ankunft im tatsächlichen Zielraum
  mit dessen Walkboxes, normalem Raumstart, gespeicherter Ankunft
  und Klick-Entwurf. Validierung gegen Zielraumgeometrie statt
  Quellraum; Rücksetzen als Entwurf, bestehende Ausgangsspeicherung.
  Chrome-LH-Abnahme setzt X104/Y100 grafisch und prüft Reload,
  Verifier verlangt beide grafisch gesetzten Koordinaten und
  exakt diese Ankunft im exportierten Harbor/Door; derselbe
  Export bleibt Eingabe der nativen X-Positionsmessung.
  Bestehende Hintergrund-Abnahme setzt ebenfalls Ankunft grafisch.
  Keine zusätzliche Beschränkung auf Walkboxes; Runtime kann
  Positionen außerhalb begehbarer Flächen korrigieren.
  RED-Spezifikationen [d5f4692](https://github.com/nauen/adventure_studio/commit/d5f4692d6cd0ad32b840c75d6e24d37aca17e96c),
  [72f5021](https://github.com/nauen/adventure_studio/commit/72f50216e70eba7c95ef16920a9f272b76ceb0c9).
  Kein neuer Job; RED/GREEN und vollständige native Abnahme offen.

- LH01–LH05: Abschluss-Verifier bindet die gespeicherte und erneut
  geladene Studio-v1-Datei zusätzlich an **beide** kanonischen JSON-Dateien
  im tatsächlich heruntergeladenen ZIP. Identische, aber ungültige oder
  in Story bzw. Native-Layer abweichende Speicherstände werden abgewiesen.
  Der bestehende Verifier-Test verwendet dafür den regulären
  Leuchtturm-Projektgenerator und die vorgesehenen Authoring-Operationen
  statt eines beliebigen Dummy-Speicherstands. RED-Spezifikation
  [72734e3](https://github.com/nauen/adventure_studio/commit/72734e3ef2d0f8fbefc6c83116e4389576da31f6);
  statisch geprüft, RED/GREEN und vollständige Browser-/Native-Abnahme offen.
  Keine zusätzliche CI-Ausführung, kein neuer Produktpfad.

- LH01 / Studio-A02: vorhandene Actors erhalten ein eigenes
  Positionsformular mit Actor-Auswahl, Zielraum, gespeicherten X/Y-Werten
  und Blickrichtung. Neuanlage und Raum der Interaktionsbearbeitung sind
  davon unabhängig; ein veralteter Positionsentwurf wird abgewiesen.
  Die bestehende native Actor-/Talk-Bindungsvalidierung bleibt erhalten.
  Chrome-LH-Abnahme wechselt zunächst in die Werkstatt und verschiebt
  dann die Hafenmeisterin im Hafen von X160 auf X168, ohne Y130 oder
  Blickrichtung W zu ändern. Speichern/Reload und exakter nativer
  ZIP-Projektvergleich prüfen den vollständigen Stand.
  RED-Spezifikation [43e41d3](https://github.com/nauen/adventure_studio/commit/43e41d3cd4ea34e4b0476c3c0c30e952f63e417e);
  keine zusätzliche CI-Ausführung; RED/GREEN und Native-Evidenz offen.

- LH01 / Studio-A02: vorhandene Actors grafisch über dem tatsächlichen
  Zielraum positionieren. Die Vorschau zeigt gespeicherte Walkboxes,
  Actor-Fußpunkte (ausgewählt/andere) und einen getrennten Klick- bzw.
  Zahlenentwurf. Beim Zielraumwechsel werden fremde Koordinaten nicht
  ungeprüft übernommen. Die bestehende native Speicherung und
  NPC-Dialogbindungsvalidierung bleiben unverändert. Keine Simulation
  von Costume, Perspektive oder Z-Verdeckung in dieser Positionsvorschau.
  Bestehende Chrome-LH-Abnahme setzt die Hafenmeisterin X168/Y130 per
  Bildklick, prüft den unveränderten Projektstand vor Übernahme und
  danach Save/Reload und exakten ZIP-Projektstand. Core-Spezifikation
  prüft Raumdimensionen, Marker und ungültige Klickkoordinaten.
  RED-Spezifikationen [b5e2395](https://github.com/nauen/adventure_studio/commit/b5e2395f13cd2c0d7f3fd8eafb794c64c8766e0a),
  [54c5ad8](https://github.com/nauen/adventure_studio/commit/54c5ad8259992fa5b32a9939f915dbc89cc3c0ab);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R04: normalen Ego-Raumstart grafisch im tatsächlichen
  Raumhintergrund mit gespeicherten Walkboxes positionieren. Gelber
  gespeicherter Fußpunkt und weißer Klick-/Zahlenentwurf; Übernahme
  weiterhin über den bestehenden nativen Kameraeditor. Veraltete
  Raum-/Kameraentwürfe werden abgewiesen. Ausgangsspezifische Ankünfte
  bleiben unverändert. Kein Kostüm- oder Runtime-Rendering.
  Bestehende Chrome-LH-Abnahme setzt Harbor X68/Y100 statt X60/Y100
  per Bildklick, erhält follow_ego und deaktivierten Demo-Lauf und prüft
  Save/Reload und exakten nativen ZIP-Projektstand. Core-Spezifikation
  prüft Marker, Weltpixelgrenzen und Story-Sync. Eine unabhängige
  native Messung des neuen initialen Ego-Fußpunkts ist nicht enthalten.
  RED-Spezifikationen [d2e2a33](https://github.com/nauen/adventure_studio/commit/d2e2a33e4921e446d5cd497bbfd0705191148e10),
  [1df2013](https://github.com/nauen/adventure_studio/commit/1df20130b642ec897400074e47542d75efe7cb49);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-A02: Actor-Laufziele und direkte Versetzpositionen
  grafisch auf dem echten Hintergrund des aktuell ausgewählten
  Interaktionsraums mit gespeicherten Walkboxes festlegen. Andere
  X/Y-Aktionen behalten ihre bisherige Bedeutung; ein Bildentwurf
  für einen fremden Sequenzraum wird bei allen drei Speicherwegen
  (Anhängen, Varianten-Anhängen, Ersetzen) abgewiesen. Die normale
  native Actor-/Transfer-/Koordinatenvalidierung bleibt erhalten.
  Bestehende Chrome-LH-Abnahme authoriert optionales HarborNote/Push
  mit Laufziel X144/Y130 per Bildklick und anschließendem Actor-Wait;
  Save/Reload und exakter nativer ZIP-Projektstand prüfen die Folge.
  Keine Laufwegsimulation und keine separate native Ausführung
  dieser optionalen Interaktion im bestehenden Gameplay-Probe.
  RED-Spezifikation [f5561e2](https://github.com/nauen/adventure_studio/commit/f5561e2be2c6f41f95e03f0b52d8ac80ad663bed),
  ergänzt um Core-Spezifikation für Weltpixel und Raumguard.
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-A02: grafische Actor-Raumtransfers verwenden den
  ausgewählten Zielraum statt des auslösenden Interaktionsraums.
  Z-Auswahl bietet nur vorhandene Zielmasken, Automatik und zulässige
  Actor-Raumprofile an; die gewählte Maske wird magenta überlagert.
  Der Positionsentwurf wird bei allen drei Speicherwegen an den
  tatsächlichen Zielraum gebunden. Native Transferregeln bleiben
  unverändert. Die bestehende Chrome-LH-Abnahme authoriert optionales
  HarborNote/Pull mit Transfer nach MachineRoom X200/Y120, ZP01, nach
  der Maskenerstellung und prüft Save/Reload und exakten ZIP-Projektstand.
  Core-Spezifikation prüft Zielraumgrenzen, Maskenwahl/Overlay und
  veraltete Zielraumkoordinaten. Kein simuliertes Costume-Rendering
  und keine separate native Ausführung des optionalen Transfers.
  RED-Spezifikationen [fa9f6a7](https://github.com/nauen/adventure_studio/commit/fa9f6a75a5515d1af7ca9e28298334ba5467583a),
  [1026a8d](https://github.com/nauen/adventure_studio/commit/1026a8da2f206aae53f8558c836f0292b7c2967a);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-O01: bewegliche Raumobjekte in nativen Interaktionen
  grafisch positionieren. Klicks rasten auf die linke obere Ecke der
  8-Pixel-Zelle ein; die vollständige Bildfläche muss im Raum liegen.
  Vorschau auf echtem Hintergrund mit gelbem Ausgangsrechteck und
  weiß umrandetem IM01-Zielbild. Inventargegenstände und Objekte ohne
  Bild sind ausgeschlossen. Klickentwurf ist an Raum und Objekt
  gebunden; alle drei bestehenden Speicherwege bleiben erhalten.
  Chrome-LH-Abnahme authoriert optionales LightSwitch/Pull mit
  LampCover-Ziel X208/Y112 (Klick X211/Y115) und prüft Save/Reload
  sowie exakten nativen ZIP-Projektstand. Core-Spezifikation prüft
  Raster, Bildgrenzen, Vorschau, Zielbindung und unveränderte
  Ausgangsgeometrie. Keine separate native Ausführung der optionalen
  Objektbewegung, kein vollständiges Runtime-Rendering.
  RED-Spezifikationen [911508c](https://github.com/nauen/adventure_studio/commit/911508c04c40574637de8d996eb1bb8a516bdf58),
  [7a8b5df](https://github.com/nauen/adventure_studio/commit/7a8b5dfc230591464f76afe7e2179e879729be8e);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R06: native Interaktionsaktion „Kamera schwenken“
  grafisch auf dem tatsächlichen Raumhintergrund bearbeiten.
  Bildklick übernimmt Welt-X ohne Y-Änderung; cyan zeigt den
  geometrisch begrenzten Viewport, weiß das gewünschte X und gelb
  bei Randbegrenzung dessen effektive Mitte. Raumgebundener
  Klickentwurf wird bei allen drei Speicherwegen geprüft.
  Native PanCameraStep-/ScummC-Logik bleibt unverändert.
  Chrome-LH-Abnahme authoriert optionales HarborNote/Close mit
  Kamera-X460 und prüft sichtbaren Ausschnitt X300–619 sowie
  Save/Reload und exakten nativen ZIP-Projektstand. Core-Spezifikation
  prüft linke/rechte Randbegrenzung, 320-/640-Pixel-Räume,
  Weltkoordinaten, Vorschau und Raumguard. Keine Simulation des
  zeitlichen Kameraverlaufs oder separate native Ausführung des
  optionalen Schwenks.
  RED-Spezifikationen [220edb9](https://github.com/nauen/adventure_studio/commit/220edb95cecb0e40777a56296367fe42373b1146),
  [7bb5f37](https://github.com/nauen/adventure_studio/commit/7bb5f37da1ab197614120f982e4d6e3e702fbc55);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R06: Raum-Kamerafolgen strukturiert bearbeiten:
  set/pan mit grafischer Welt-X-/Viewport-Vorschau, wait/hold und
  follow_ego als native Schritte. Anhängen, Ersetzen, Verschieben
  und Entfernen verändern nur den Textentwurf; ausdrückliches
  Übernehmen schreibt den validierten nativen Projektstand.
  Gemeinsamer Parser für Text und Einzelschritte, Raum-/Ladeguard,
  keine neue Laufzeitsemantik. Chrome-LH-Abnahme wählt im Harbor
  set:160 per Bildklick, hängt es an follow_ego an und verschiebt
  es nach vorn. Save/Reload und exakter nativer ZIP-Projektstand
  prüfen die Folge set:160;follow_ego. Core-Spezifikation für
  alle fünf Cue-Arten, Reihenfolge, Grenzwerte und unveränderten
  Ausgangsstand. Keine separate native Messung des Kameraverlaufs.
  RED-Spezifikationen [9f1c261](https://github.com/nauen/adventure_studio/commit/9f1c261e7bce554425059263f1df94ce1f817be0),
  [cff2bc4](https://github.com/nauen/adventure_studio/commit/cff2bc417848aa3ad117c51b157510eb0b890b46);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R: native BOXM-Verbindungen grafisch im Raum
  auswählen und bearbeiten. Zwei Walkboxen per Bildklick oder
  Auswahlfeld bestimmen; gemeinsame Grenzen und Mehrdeutigkeit
  werden abgewiesen. Entwurfsverbindungen cyan, ausgewählte Kante
  weiß, erste Box gelb. Verbinden/Trennen verändert nur den
  Textentwurf; ausdrückliches Übernehmen erzeugt die bestehende
  native Next-Hop-Matrix. Raum-, Geometrie- und Matrixguard gegen
  veraltete Entwürfe. Chrome-LH-Abnahme ergänzt am rechten
  Harbor-Rand Box 2 (616..639), wählt Box 1 und 2 grafisch,
  verbindet beide und prüft Save/Reload und exakten nativen
  ZIP-Projektstand. Core-Spezifikation für eindeutige Polygonwahl,
  gemeinsame Kanten, Entwurfsoperationen und 3-Box-Next-Hop-Matrix.
  Keine separate native Wegmessung über die neue Kante.
  RED-Spezifikationen [5da98a5](https://github.com/nauen/adventure_studio/commit/5da98a51241ee4c992692fbb5fd529bf01a717af),
  [b75d97b](https://github.com/nauen/adventure_studio/commit/b75d97b437abfd9f089ffa3b39a62b6228352aef);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R10: SCAL-Perspektive grafisch bearbeiten.
  Oberen und unteren Y-Anker per Bildklick setzen, zugeordnete
  Walkboxen cyan markieren und eine eindeutige Box am gewünschten
  Weltpunkt prüfen. Gemeinsame native Interpolationsformel mit
  dem SCAL-Probe; schematische 48-Pixel-Referenzfigur mit berechneter
  Größe (kein Kostümrenderer). Vorschau prüft den vollständigen
  Entwurf mit bestehender SCAL-Validierung; Raum-/Slot-/Geometrieguard
  vor Übernahme. Chrome-LH-Abnahme setzt LanternRoom Y2=150 per
  Bildklick, prüft an X160/Y110 Skalierung 167/255 und 31 Pixel
  Referenzhöhe, Save/Reload und exakten nativen ZIP-Projektstand.
  Core-Spezifikation für Ankergrenzen, Interpolation, Slot-Boxen
  und erhaltene BOXM-Wege. Keine separate native Messung des
  neuen Vorschaupunkts.
  RED-Spezifikationen [004491e](https://github.com/nauen/adventure_studio/commit/004491e11c8f4608f46580a2db6178d19e321a76),
  [643266b](https://github.com/nauen/adventure_studio/commit/643266b40d2df8cbc9cb78d0e6e31f3398cf8a70);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R10: SCAL-Perspektivprobe mit vorhandenen Actors
  und auswählbaren Richtungen der authorierten Standpose.
  Lokale COST-Palette und Transparenzindex 0, erster tatsächlicher
  Frame der gewählten Standrichtung, skalierter nativer Frame-Ursprung
  und Nearest-Neighbor-Editorvorschau. Referenzfigur bleibt verfügbar;
  auch Actors aus anderen Räumen können als reine Vorschau dienen.
  Keine Änderung der Actor-Position, Blickrichtung oder Animation,
  keine Simulation nativer Rasterisierung oder Z-Verdeckung.
  Chrome-LH-Abnahme wählt im LanternRoom zusätzlich die Hafenmeisterin
  in W-Richtung und prüft Pose0, 167/255, 31 Pixel und rote Costume-Pixel
  im Raumhintergrund. Core-Spezifikation für unterschiedliche
  Richtungsframes, Palette, Transparenz, Ursprung und Projektinvarianz.
  RED-Spezifikationen [a73e4e9](https://github.com/nauen/adventure_studio/commit/a73e4e91e46c28de7b324e675c5da55ca6553026),
  [9781266](https://github.com/nauen/adventure_studio/commit/978126698641be83b3f2106634a370248362f5ad);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R06/R10: SCAL-Actor-Vorschau berücksichtigt
  die binäre Raum-Z-Maske am skalierten COST-Frame-Ursprung.
  Automatik (BOXD-Maske der eindeutig gewählten Walkbox),
  vorhandene explizite Actor-Z-Ebenen 1–4 und ein reiner
  Editor-Vergleich ohne Maske stehen zur Auswahl. Nur eine
  gewählte Ebene wirkt; transparente Framepixel bleiben transparent.
  Keine Änderung der Actor-Z-Clips oder des Projekts durch die Probe,
  keine Simulation dynamischer Objektmasken oder nativer Rasterisierung.
  Chrome-LH-Abnahme vergleicht im MachineRoom die durch ZP01
  verdeckte Hafenmeister-Standpose mit der sichtbaren Pose ohne
  Maske. Core-Spezifikation prüft unterschiedliche Masken,
  Automatik und unveränderte Actor-Daten.
  RED-Spezifikationen [af9750e](https://github.com/nauen/adventure_studio/commit/af9750e97d710e7ab0db119d2730c679c8d7a93d),
  [6783424](https://github.com/nauen/adventure_studio/commit/6783424dbde5ce943320d28cb07b5b40cb8cbfaa);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R07/R10: SCAL-Perspektivprobe mit einem ausgewählten
  deckenden Raumobjekt und seinen tatsächlich vorhandenen Zuständen
  0 (verborgen), IM01, IM02, IM03. Objektgrafik aus der Raum-Palette
  am nativen X-Streifenursprung, entsprechende Z-Maskenfläche ersetzt
  die Raumebene bei vorhandener Zustandsmaske; fehlende Ebene oder
  Zustand 0 belassen die Raummaske. Grundlage: ScummC scc_roobj.c
  (opaque SMAP) und ScummVM gfx.cpp decodeMask / object.cpp drawObject.
  Keine pauschale Vereinigung der Masken, keine Projektmutation,
  keine Simulation mehrerer überlappender Objekte oder der nativen
  Redraw-Queue. Chrome-LH-Abnahme vergleicht LampCover IM01 und
  verborgen mit tatsächlich authorierten Palette-Pixeln; Core-
  Spezifikation prüft alle drei Bildzustände, Maskenersetzung,
  unabhängige Ebene, fehlende Ebene und Actor-Verdeckung.
  RED-Spezifikationen [2a68998](https://github.com/nauen/adventure_studio/commit/2a6899895f243dcabdfe560c8bfdb039c92b3c5c),
  [5de1ee0](https://github.com/nauen/adventure_studio/commit/5de1ee03fa40cf48b6eb7370f79b7e250893e9ab);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R07/R10: SCAL-Kompositionsprobe mit mehreren
  Raumobjekten und unabhängigen Bildzuständen 0/IM01–IM03.
  Temporäre Folge enthält jede Objekt-ID höchstens einmal;
  Übernehmen aktualisiert ihren Zustand, Früher/Später ändert
  die explizite Editor-Zeichenfolge, Entfernen/Leeren verwirft
  Einträge. Raum-/Objektdaten-Guard und Reset bei Projektänderung
  oder Raumwechsel. Spätere deckende Bilder und vorhandene
  Maskenflächen ersetzen frühere; fehlende Ebene und Zustand 0
  lassen die bisherige Maske unverändert. Kein native Redraw-
  Queue-Modell, keine automatische Engine-Sortierung, kein Export
  der Editorfolge. Chrome-LH-Spezifikation kombiniert LampCover
  und LightSwitch, ändert Zustand/Reihenfolge und leert die Folge.
  Core-Spezifikation prüft überlappende Bilder, Masken, Actor-
  Verdeckung, ungültige Einträge und Projektinvarianz.
  RED-Spezifikationen [1ebd58c](https://github.com/nauen/adventure_studio/commit/1ebd58c1c75f7b8ce2135661a23fc91ac09869a8),
  [5ecc940](https://github.com/nauen/adventure_studio/commit/5ecc940ce6684ad09febdc6d3c59f8745df4d0a5);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R06/R10: mehrere Actor-Standposen gemeinsam
  mit der temporären Objektkomposition prüfen. Actor, Welt-X/Y,
  verfügbare Standrichtung und Z-Ebene einzeln übernehmen,
  aktualisieren und entfernen. Eindeutige Walkbox ermittelt
  feste Skalierung oder ihre authorierte SCAL-Kurve; pro Ebene
  wird die zusammengesetzte Maske wiederverwendet. Sortierung
  nach Y, bei Gleichstand Eingabereihenfolge (Editorentscheidung,
  keine native Actor-ID-/Layer-Sortierung). Readout je Actor mit
  Box, Position, Scale, Höhe, Z-Ebene und Frame. Projekt-/Raumguard,
  Reset bei Projektänderung oder Raumwechsel. Keine Projektmutation
  oder Runtime-Simulation. Core-Spezifikation für zwei Actors,
  unterschiedliche Scale-Werte, Überlappung, Verdeckung und Tie-Break.
  LH-Chrome-Spezifikation prüft Übernahme und Repositionierung
  der vorhandenen Hafenmeisterin (Lighthouse enthält nur einen
  authorierten NPC-Actor); keine Mehr-Actor-Browser-/Native-Abnahme.
  RED-Spezifikationen [64d9954](https://github.com/nauen/adventure_studio/commit/64d9954becc76c0fc35294b793d0d69f1b7f2eea),
  [7457785](https://github.com/nauen/adventure_studio/commit/745778539a2177aba38d501a368cfef5e4b9c35a);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R06/R10: Actor-Komposition mit auswählbaren
  Costume-Animationen, vorhandenen Blickrichtungen und tatsächlichen
  Bildframes. Frame-IDs in Befehlsreihenfolge (Duplikate entfernt);
  reine Steuerbefehle und Richtungen ohne Bildframe sind nicht
  auswählbar. Standard bleibt der erste Bildframe von stand,
  alternative Animation/Frame wird je Vorschaupose gespeichert.
  Einzelprobe und Mehr-Actor-Komposition nutzen dieselbe COST-Palette,
  Transparenz, Frame-Ursprung, Skalierung und Z-Verdeckung.
  Keine Ausführung von COST-Steuerbefehlen, Animationstiming oder
  Änderungen an Actor-/Costume-Daten. Core-Spezifikation für
  unterschiedliche Bildfarben, Frame-Ursprünge und ungültige Auswahl;
  LH-Chrome-Spezifikation wählt gesture/Pose0 der Hafenmeisterin
  und prüft temporäre Übernahme; die Fixture besitzt nur ein
  Bild für diese Animation. RED-Spezifikationen
  [68c379a](https://github.com/nauen/adventure_studio/commit/68c379a5cc5f0259fd216a4644f49d1a6724a240),
  [cb6c054](https://github.com/nauen/adventure_studio/commit/cb6c05424a9bab2844c0907f442bc0b5e9f8da29);
  RED/GREEN und Native-Evidenz offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R07/R10 Konsolidierung: SCAL-Komposition mit
  abschaltbaren Walkbox-/Anker-/Wegenetz-Markierungen. Reine
  Raum-/Objektfarben bleiben ohne Overlay unverändert; Actor-Proben,
  Z-Masken und SCAL-Werte verwenden weiterhin dieselben Daten.
  Geometrie standardmäßig eingeblendet, Umschaltung nur im Editor.
  Der bisherige LampCover-Farbpunkt liegt außerhalb der Walkbox;
  ein zusätzlicher LightSwitch-Pixel innerhalb der markierten
  Fläche prüft jetzt gezielt die unverfälschte Palette.
  Core-Spezifikation für gleiche Probeparameter und unverfälschte
  Hintergrund-/Objektpixel; Chrome-Spezifikation schaltet Geometrie
  für die Farbprüfung aus und anschließend wieder ein.
  RED-Spezifikationen [743a15d](https://github.com/nauen/adventure_studio/commit/743a15dce6273ed97efb36fdfb98dac9885723c0),
  [4438df8](https://github.com/nauen/adventure_studio/commit/4438df8c3db5d296d0ca51108dd6b8d8aa421861).
  Keine Änderung der nativen Exportsemantik. Täglicher CI-Workflow
  ist auf main weiterhin für 02:15 UTC definiert; neuer Lauf war
  bei der Statusabfrage nicht sichtbar. RED/GREEN und Native-
  Evidenz bleiben offen, kein zusätzlicher CI-Lauf.

- LH01 / Studio-R06 Konsolidierung: Raumtransfer-Z-Auswahl
  an den nativen Modellvertrag angeglichen. Der bisherige
  Selektor bot auch ZP05–ZP09 an, die der vorhandene
  TransferActorZClipStep-Validator ablehnt. Jetzt nur vorhandene
  ZP01–ZP04, Automatik und gegebenenfalls das konfigurierte
  Raumprofil; ungültiger Ausgangsraum liefert keine Auswahl.
  Raum-Z-Daten bis Ebene 9 bleiben im Autorenmodell erhalten;
  die vorhandene Exportgrenze wird nicht erweitert.
  Core-RED-Spezifikation [8bbd7ad](https://github.com/nauen/adventure_studio/commit/8bbd7ad022e6f9b6fedb5ae643a0ee4cb0e1c8d3)
  prüft neun gespeicherte Ebenen, gültige Auswahl/Transfer ZP04
  und Ablehnung von ZP05 sowie unbekannten Ausgangsraum.
  Statischer Vertragsbefund, RED/GREEN noch nicht ausgeführt.
  Bei der Statusabfrage kein neuer täglicher CI-Lauf sichtbar.


- LH01 / R10 Abnahmekonsolidierung: Der Lighthouse-Verifier
  bindet die visuelle SCAL-Änderung Y155→150 nun an das
  unveränderte heruntergeladene Projekt: echter Browser-Report
  mit Y2=150 und Exportflag, Slot 1 mit 80@Y70–255@Y150 sowie
  Walkbox-Bindung an Slot 1. Der bisherige native Größenvergleich
  bleibt erforderlich, genügt allein aber nicht zum Nachweis
  der tatsächlich authorierten Kurve. RED-Spezifikation
  [5c14043](https://github.com/nauen/adventure_studio/commit/5c14043a045f51dca54eb1e27e832a2b76e57af5)
  für fehlende/alte Berichtswerte, unveränderte Kurve und falsche
  Boxbindung trotz konsistentem ZIP/Save. Keine Produktcode- oder
  CI-Änderung. RED/GREEN und Native-Evidenz nicht ausgeführt.
  Bei der einmaligen Statusabfrage kein neuer Daily-Lauf sichtbar.

- R06 / LH01 Abnahmekonsolidierung: Der letzte sichtbare
  native Lauf [46513400483](https://github.com/nauen/adventure_studio/actions/runs/46513400483/job/142182560843)
  (Head e77ecb0, 30.11.2026) scheiterte in geometry-masks bei
  der Vier-Z-Ebenen-Kameraprobe mit `Missing camera sample for outgoing at X=460`.
  Der bisherige kontinuierliche Schwenk konnte kurze Messpositionen
  zwischen asynchronen Screenshots überspringen. Die stationäre
  Probe authoriert jetzt je Z-Ebene die bereits geforderten Hin- und
  Rückwegpositionen als native pan/wait/hold-Schritte (180 Ticks)
  und erfasst 35 statt 20 Sekunden. Endpunkte 160→480→160,
  echte Screenshots, ±40-Koordinatenfenster, >110 Pixel Parallaxe,
  Verdeckung und beide Negativkontrollen unverändert.
  Der Vergleichsreport enthält die tatsächlichen Kamera-Pläne pro
  Z-Ebene; bewegte Actor-Probe bleibt unverändert.
  RED-Spezifikation [75a7313](https://github.com/nauen/adventure_studio/commit/75a7313d24ce3c8dc2ef62b1dad60ac2dfbd3358)
  prüft authorierte Cue-Folge für alle vier Ebenen.
  Statischer Fix des Aufnahmevertrags; keine Aussage zu einem
  nativen Produktfehler oder grüner Wiederholung. Keine neue CI,
  kein manueller Testlauf; Daily-Ergebnis weiterhin nicht sichtbar.


- LH01 / Studio-R10: gespeicherte SCAL-Walkbox-Zuordnungen
  korrigierbar. Der Formularwert ist die vollständige Liste für
  den gewählten Slot, nicht nur eine additive Liste. Weggelassene
  Boxen dieses Slots verlieren die Bindung und verwenden ihren
  festen Scale-Wert (bei Studio-Zuordnung 255); andere Boxen,
  Kurven, BOXM, Geometrie und Masken bleiben erhalten. Leere Liste
  für eine bestehende Kurve erlaubt; neue Kurve weiterhin nur
  mit mindestens einer Box. Vorschau und Speichern verwenden
  dieselbe Modelloperation. RED-Spezifikationen
  [e1ee30f](https://github.com/nauen/adventure_studio/commit/e1ee30f8d23604f8da9ffd2a4fbf2e68b38c2abe),
  [1c291a9](https://github.com/nauen/adventure_studio/commit/1c291a9ed7aa5e01381ff3b68451059da286128f):
  Core inklusive BOXD-Wert, bestehender Chrome-SCAL-Pfad mit
  Änderung 1,2→1 und Export/Reload; Vorschau-Regression ergänzt.
  Keine Schema-/Compileränderung oder zusätzliche CI. RED/GREEN
  und Browser-/Native-Evidenz offen; kein neuer Daily-Lauf sichtbar.

- LH01 / R04: Ankunftsnachweis um vertikale Weltkoordinate
  vervollständigt. Chrome verschiebt den Workshop-Zieleintritt
  von (60,100) auf (104,120), statt nur X zu ändern. Gespeichertes,
  erneut geladenes und exportiertes Projekt muss beide Werte
  enthalten; native Messung des Ego-Median-X und untersten
  Kostümpixels Y vor weiteren Eingaben. Toleranz X ±10, Y ±8,
  analog zum bestehenden Perspektivnachweis. Alte Y100, fehlende
  oder ungültige Messwerte scheitern auch bei richtigem X.
  RED-Spezifikationen [8a644ac](https://github.com/nauen/adventure_studio/commit/8a644acfd9f20f9e8a2ce65b1dad60ac2dfbd3358)
  und [cba949e](https://github.com/nauen/adventure_studio/commit/cba949e359581d22e129ce11e09e0b01ac874487).
  Keine Änderung der Produkt-/Exportsemantik, keine zusätzliche
  CI. RED/GREEN und Native-Evidenz offen; Daily nicht sichtbar.

- LH02 / Studio-Rezeptbearbeitung: bestehendes Inventarrezept
  im Rätsel-Tab auswählen, Erfolgstext und zwei Zutaten ändern,
  Vorschau prüfen und übernehmen. Stabile Rezept- und Ergebnis-ID,
  Ergebnisobjekt sowie native Synchronisation bleiben erhalten.
  Gleiches Raum-/Inventarobjektmodell wie bei der Neuanlage,
  Ergebnis selbst, doppelte, raumfremde oder Dekorationszutaten
  werden abgelehnt. Ersetzte letzte Zutatenreferenz bewahrt
  Gegenstand/Platzierung/Assets als explizit optional, statt
  unbeabsichtigt durch Story-Konsolidierung zu löschen.
  RED-Spezifikation [86302bc](https://github.com/nauen/adventure_studio/commit/86302bc543fd18a3a56fe61ab2d4f7d763d564f8)
  für Rezeptänderung mit erhaltener nativer Werkstatt und
  [3774296](https://github.com/nauen/adventure_studio/commit/37742963bf9a77b9b28339330b3595d97146edcc)
  für Erhalt ersetzter Zutaten. Bestehender Lighthouse-Chrome-Pfad
  ändert RepairFuse (Text und Zutatenreihenfolge), synchronisiert,
  speichert, lädt neu und exportiert das bearbeitete Projekt.
  Keine zusätzliche CI, kein Schema-/Compilerwechsel.
  RED/GREEN und Browser-/Native-Evidenz bleiben offen.
  Beide nativen Klickreihenfolgen sind noch nicht gemeinsam belegt;
  Daily-Lauf bei Statusabfrage nicht sichtbar.

- LH02: beide Zutaten-Klickreihenfolgen im selben regulär
  exportierten Spiel als Pflichtnachweis spezifiziert. Vor
  Kombination echter ScummVM-Save mit beiden Zutaten, Schlüssel
  und Notiz; Reihenfolge gemäß exportierter Rezeptregel, Neustart
  mit genau diesem Save, Wiederherstellung des Inventars, dann
  Gegenreihenfolge. Beide Eingänge verschwinden, Ergebnis
  erscheint und Schlüssel/Notiz bleiben pixelgleich; falsche
  Paarung muss das gesamte gemessene Inventar unverändert lassen.
  Ergebnis-/Inventarmessung muss in beiden Replays gleich sein.
  Unveränderten Pre-Rezept-Save separat mit SHA-256 aufbewahren;
  bisheriger LH05-Save bleibt Slot 1 und beide Endpfade bleiben
  erhalten. Kein weiterer Build, kein separates Spiel, kein
  zusätzlicher Workflow. RED-Spezifikation
  [bf370ce](https://github.com/nauen/adventure_studio/commit/bf370ce3ce46a08a17b6f65bdef6c3476882244a).
  Statischer Review; RED/GREEN und native Ausführung offen.
  Daily-Lauf bei Statusabfrage nicht sichtbar.

- LH03 / Inventarverbrauch: Studio zeigt alle Use-Regeln samt
  Behalten-/Verbrauchen-Status, auch Story-generierte Regeln
  ohne Verbrauch. Beim Umschalten bleibt das gewählte Use-Ziel
  ausgewählt. Bestehende Chrome-Abnahme schaltet die Sicherungs-
  regel auf Behalten, speichert und lädt dasselbe Projekt,
  schaltet anschließend auf Verbrauchen, speichert, lädt neu und
  exportiert. Abnahme verlangt das Zwischenprojekt mit exakt
  dieser einen Änderung und die finale lokale Open-State-Regel
  mit RepairedFuse-Verbrauch. Bisherige native LH03-Positiv-/
  Negativ- und Persistenzprüfung bleibt unverändert.
  RED-Spezifikationen [a50daf8](https://github.com/nauen/adventure_studio/commit/a50daf8d1fb09a6a4fffe89963e50eca6527878c)
  und [3c122d9](https://github.com/nauen/adventure_studio/commit/3c122d95121e6094eb8eb019a235519a755faffd).
  Keine Schema-/Compileränderung, kein zusätzlicher Workflow.
  Statischer Review; RED/GREEN und Browser-/Native-Evidenz
  offen; Daily bei Statusabfrage nicht sichtbar.

- LH04 / Zustandsbedingungen: eine geänderte Bedingung ändert
  die Varianten-ID; der Studio-Editor behält jetzt die tatsächlich
  bearbeitete Variante anhand ihrer unveränderten Listenposition,
  statt auf die erste Interaktion zurückzuspringen.
  Chrome bearbeitet beide bestehenden raumübergreifenden Guards
  (LightSwitch: Workshop::DoorLocalRestorePower 2 → 1,
  HarborMaster: LanternRoom::LampCover 0 → 1), speichert das
  Zwischenprojekt, lädt neu und stellt 2 bzw. 0 wieder her.
  Abnahme verlangt das Zwischenprojekt mit exakt diesen zwei
  Änderungen und den finalen Export mit Strombedingung,
  Lampenzustand 0 sowie bedingter Erfolgssprechzeile und
  abschließendem EndGameStep. Keine unbedingte Zusatzvariante
  für diese Auslöser. Native LH04/05-Positiv-/Negativprüfung
  unverändert. RED-Spezifikationen
  [2fe0111](https://github.com/nauen/adventure_studio/commit/2fe011175da2e22b00a07a1a521a6a6691ec7cd8)
  und [f05a800](https://github.com/nauen/adventure_studio/commit/f05a80082f300515fc46c952d3b537329790cfc7).
  Keine Schema-/Compileränderung oder zusätzliche CI.
  Statischer Review; RED/GREEN und Browser-/Native-Evidenz
  offen; Daily bei Statusabfrage nicht sichtbar.

- LH05 / native Save-Load-Abnahme: zusätzlich zu den bisherigen
  booleschen Gates konkrete Inventar-Pixelwerte am gespeicherten
  und geladenen Reparaturzustand sowie nach erneutem Gespräch
  mit der Hafenmeisterin vor Lichtaktivierung. Zutaten und
  Ergebnis dürfen weder im Inventar noch in der Werkstatt
  wiederauftauchen; Stromkasten bleibt im geöffneten Zustand,
  Schlüssel und optionale Notiz behalten ihre gemessene Größe.
  Das geladene Vorlicht-Gespräch muss dem ursprünglichen
  nichtterminalen Text entsprechen (normalisierte Glyphenmaske,
  mindestens 85 % Überlappung wie beim bestehenden Endvergleich).
  Weiterhin beide Endpfade und unveränderter nativer Save.
  RED-Spezifikation [8cb1cd3](https://github.com/nauen/adventure_studio/commit/8cb1cd300cf619349f4419a78076bbf22dc2fa54).
  Kein neuer Workflow, kein Produkt-/Schema-/Compilerwechsel.
  Statischer Review; RED/GREEN und Native-Evidenz offen.
  Daily-Lauf bei Statusabfrage nicht sichtbar.

- LH-Abnahmekette / LH02-Konsistenz: der Chrome-Rezeptumbau
  aus #485 war im unabhängigen Verifier noch nicht verpflichtend;
  dessen Unit-Fixture benutzte weiterhin das ursprüngliche Rezept.
  Verifier verlangt jetzt die Chrome-Sync-/Reload-Checks und
  RepairFuse mit unveränderter Ergebnis-ID, dem neuen Antworttext
  und der authorierten Reihenfolge BrokenFuse, Wire in Story
  und nativer Kombinationsregel. Beide nativen Klickreplays
  werden an genau diese exportierte Regel gebunden.
  Unit-Fixture bildet dieselbe echte Story-Änderung und erneute
  Komposition ab; unveränderte Story samt passendem alten Export
  und alte/falsche native Regel werden abgewiesen.
  RED-Spezifikation [6b43292](https://github.com/nauen/adventure_studio/commit/6b432922c4adca637a93b8bf522117518bd2e55d).
  Statischer Review; RED/GREEN und Native-Evidenz offen.
  Keine Änderung an Produktcode/Schema/Compiler, kein zusätzlicher
  Workflow. Daily-Lauf bei Statusabfrage nicht sichtbar.

- LH-Abnahmekette / visuelle Autorenänderungen: der abschließende
  Verifier verlangt jetzt zusätzlich die bereits im Chrome-Test
  erfassten Actor-/Ego-Positionen, Kamerafolge und BOXM-Verbindung
  samt Reload-Checks sowie die exportierten Lauf-/Warte-, Transfer-,
  Objektversetzungs- und Kameraschwenk-Schritte. Exakte Werte in
  Browser-Bericht und exportiertem Projekt; keine neuen Testspiele.
  Die Unit-Fixture bildet dieselben Änderungen ab, Gegenbeispiele
  prüfen fehlende Flags, falsche Werte und veraltete Platzierungen.
  Das ist ein Autoren-/Exportvertrag, kein zusätzlicher nativer
  Bewegungsnachweis für optionale Aktionen außerhalb LH01–LH05.
  RED-Spezifikation [8b5cdd1](https://github.com/nauen/adventure_studio/commit/8b5cdd10957ed51d5830edcfc1b5998ded73a084).
  Statischer Review; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schema-/Compileränderung oder zusätzliche CI.
  Daily-Lauf bei Statusabfrage nicht sichtbar.

- LH-Autorenworkflow / BOXD–BOXM: Geometrieänderung einer
  verbundenen Walkbox konnte bisher eine gemeinsame Kante
  beseitigen, ohne die bestehende Next-Hop-Matrix zu ändern.
  Die Geometrieübernahme weist nun den Verlust einer zuvor
  gültigen direkten Verbindung zurück und nennt die betroffenen
  Boxen; bestehende Wege werden nicht stillschweigend entfernt.
  Wiederverwendung derselben Kantenprüfung wie beim BOXM-Editor.
  Teilweise gemeinsame Kanten bleiben zulässig, bereits
  vorhandene Legacy-Geometrien werden nicht global umgedeutet.
  Für einen gewollten Umbau zuerst betroffene Verbindung(en)
  entfernen, Geometrie ändern und passende Wege neu authorieren.
  Bestehende BOXM-Chrome-Abnahme prüft abgewiesenen Entwurf
  anhand eines danach frisch exportierten, explizit getrennten
  Wegenetzes und den anschließenden R08-Umbau mit Neuverbindung.
  RED-Spezifikation [141dfc2](https://github.com/nauen/adventure_studio/commit/141dfc21f03d9bf679176fd00071257f149817fd).
  Statischer Review; RED/GREEN und Native-Evidenz offen.
  Keine Schema-/Compileränderung oder zusätzliche CI.
  Daily-Lauf bei Statusabfrage nicht sichtbar.

- Walkbox-/Tür-Gate-Konsistenz: der bisherige ScummC-Writer
  setzte beim Öffnen, Schließen und Raumwiedereintritt die
  kompletten BOXD-Flags auf 0 bzw. 128. Damit gingen zulässige
  authorierte Richtungs-/sonstige Flags zur Laufzeit verloren.
  Jetzt wird die gespeicherte Flagmaske für den offenen Zustand
  verwendet und nur das native Unsichtbarkeitsbit 0x80 zur
  Sperre ergänzt. Bestehende Validierung (keine initial
  gesperrte/unsichtbare Gate-Box) und createBoxMatrix bleiben
  unverändert. Unit-Regression prüft Geometrieänderung mit
  erhaltener gemeinsamer Kante, Z-Ebene, SCAL-Slot, BOXM und
  Türbindung sowie generierte Flags für einmaliges und
  reversibles Gate inklusive Raumwiedereintritt.
  RED-Spezifikation [3bd8e8f](https://github.com/nauen/adventure_studio/commit/3bd8e8f3c5e3dcff90f55079f6740b77bd9d5ae8).
  Kein neuer Workflow oder Schemawechsel; statischer Review,
  RED/GREEN und Native-Evidenz offen. Daily-Lauf bei
  Statusabfrage nicht sichtbar. Native Neuberechnung der
  Nachbarschaft durch createBoxMatrix ist unverändert.

- Walkbox-/Tür-Gate-Konsistenz: statisches Review des
  [ScummVM-v2.9.0-Quelltexts](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/boxes.cpp)
  (createBoxMatrix, calcItineraryMatrix, areBoxesNeighbors)
  bestätigt die Neuberechnung anhand sichtbarer Boxen und
  achsenparalleler Kanten; die bisherige BOXM ist keine Vorgabe.
  Export von Räumen mit Tür-Gates weist nun Abweichungen
  zwischen authorierten direkten BOXM-Kanten und nativer
  Nachbarschaft mit Raum/Boxpaar zurück. Insbesondere können
  absichtlich fehlende Kanten nicht unbemerkt entstehen und
  diagonale Kanten nicht unbemerkt entfallen. Statische Räume
  und bearbeitbare Projektzwischenstände bleiben unverändert.
  Studio-Hinweis ergänzt. Keine eigene Runtime, kein neuer
  Workflow oder Schemawechsel. Gleiche direkte Nachbarschaft
  ist kein Nachweis identischer Next-Hop-Auswahl bei Gleichstand.
  RED-Spezifikation [180270c](https://github.com/nauen/adventure_studio/commit/180270c611551735778ab5232015efb75d216fef).
  Statischer Review; RED/GREEN und Native-Evidenz offen.
  Daily-Lauf bei Statusabfrage nicht sichtbar.

- R09 / Kapazität der dynamischen BOXM-Neuberechnung:
  [ScummVM v2.9.0, boxes.cpp](https://github.com/scummvm/scummvm/blob/v2.9.0/engines/scumm/boxes.cpp)
  verwendet zwei feste 64×64-Matrizen sowie 2000 Byte für
  die komprimierte Matrix. [ScummC, scc_roobj.c](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_roobj.c)
  ergänzt die isolierte reservierte Box 0. Export von Räumen
  mit Tür-Gates begrenzt daher die eigenen Boxen auf 63.
  Zusätzlich konservative Pufferobergrenze: Zeilentrenner
  plus drei Byte je potenziell erreichbarem Boxpaar, berechnet
  aus den Zusammenhangskomponenten bei geöffneten Gates.
  Geschlossene Gates können diese Komponenten nur aufteilen.
  Obergrenze muss strikt unter 2000 Byte liegen. Die Prüfung
  kann auch tatsächlich ausreichend komprimierbare große
  Netze abweisen; keine exakte Enumeration aller Gate-Zustände.
  Statische BOXM und speicherbare Projektzwischenstände
  erhalten durch diese Änderung keine neue Kapazitätsgrenze.
  RED-Spezifikation [4ac10bd](https://github.com/nauen/adventure_studio/commit/4ac10bdaf3cc8e7f04c17f57f106c7bdfbf28b08).
  Regression für 63/64 isolierte und 25/26 vollständig
  verbundene eigene Boxen; bestehender Workflow unverändert.
  Statisches Review; RED/GREEN und Native-Evidenz offen.
  Daily-Lauf bei Statusabfrage nicht sichtbar.

- LH02/LH05 / statischer Integrationsreview: Rezept-IDs,
  Manifeststruktur, Kombinationsregel, Guard-Schritte und
  visuelle Fixture-Daten mit den tatsächlichen Quellen
  abgeglichen. Der bisherige native Replay verschob den
  ersten Save während ScummVM lief und erwartete für den
  zweiten Save erneut Slot 1. Jetzt erkennt der Probe nur
  einen neu angelegten, nichtleeren manuellen Slot (01–99,
  kein Autosave), lädt die tatsächliche Slotnummer und
  behält beide Originaldateien im nativen Save-Verzeichnis.
  Verifier verlangt unterschiedliche Slots im selben
  Verzeichnis und unveränderte, verschiedene SHA-256-Digests;
  prüft Pfade und lehnt identische Dateien ab.
  RED-Spezifikationen [c00026f](https://github.com/nauen/adventure_studio/commit/c00026f2090e719de2a0edd4af8a38c55ed7ca7e)
  und [8084f01](https://github.com/nauen/adventure_studio/commit/8084f013f669d690de3da090cc712cbbb90ac332).
  Keine Änderung an Produktcode/Compiler/Projektformat,
  keine zusätzliche CI. Statischer Review; RED/GREEN und
  Native-Evidenz offen. Daily-Lauf bei Statusabfrage nicht sichtbar.

- LH01–LH05 / RGB-Inventarnachweis: die fünf
  Inventarmarker und ihre Manifest-/Sprite-Zuordnung
  statisch abgeglichen. Der native Lighthouse-Probe
  prüft vor dem Start die tatsächlich verwendeten
  Paletteinträge (nicht unbenutzte Einträge), andere
  Inventar-Sprites und sichtbare Raumobjektzustände
  sowie den Hintergrund in den jeweiligen Herkunftsräumen
  Harbor/Workshop. Konservative RGB-Trennung: mehr als
  30 in mindestens einem Kanal bei Messung mit ±15.
  Native ausgeblendete Talk-Ersatzgrafik ist ausgenommen;
  die gelbe Lampe im LanternRoom ist kein Welt-Pickup.
  Regression auf Basis des echten authorierten Projekts
  und exportierten Manifests, inklusive absichtlicher
  Farbkonflikte und ungebundenem NPC. Kein neuer
  Produkt-Exportzwang; reine Probe-Voraussetzung, keine
  allgemeine Garantie für Actor-Kostüme, UI oder
  dynamische Paletteffekte. RED-Spezifikation
  [ecd8f65](https://github.com/nauen/adventure_studio/commit/ecd8f65fe09fd9ccba64621b36f97671e9853d20).
  Statischer Review; RED/GREEN und Native-Evidenz offen.
  Daily-Lauf bei Statusabfrage nicht sichtbar.

- Inventar / LH02 und gemeinsamer nativer Eingabepfad:
  [ScummC Road common.scc](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc)
  zeigt 4×2 Inventarslots (logisch Y160/180). Die gemeinsame
  Screenshot-Messung und Klicklokalisierung erfasste nur
  die erste Reihe. Jetzt gemeinsamer Bereich für beide
  Reihen, auch Station-Observation verwendet ihn.
  Lighthouse hat höchstens vier gleichzeitig gehaltene
  Gegenstände; kein zusätzlicher Seitenwechsel erforderlich.
  Produktfehler im bisherigen Paging-Patch für mehr als
  acht Icons: Darstellung nutzte den Offset, Leerplatzprüfung
  und mouseWatch-Objektauflösung nicht. Beide verwenden
  jetzt denselben Seitenoffset; 0–8 Icons unverändert.
  Bestehender Neun-Objekt-Probe prüft alle acht sichtbaren
  Marker, ausschließlich neuntes Icon auf Seite 2, Rückkehr
  und tatsächlichen Use des neunten Gegenstands auf ein
  natives lokales Schloss. Kein neues separates Testspiel,
  keine eigene Runtime, kein Schemawechsel oder neuer Workflow.
  RED-Spezifikationen [334257e](https://github.com/nauen/adventure_studio/commit/334257ee20137fc81b786d8873df911f585f480f)
  und [07f1a43](https://github.com/nauen/adventure_studio/commit/07f1a4396662e0349a4ec300c41c5394b258cb57).
  Statisches Review; RED/GREEN und Native-Evidenz offen.
  Daily-Lauf bei Statusabfrage nicht sichtbar.

- LH01 / native NPC-Abnahme: der abschließende Lighthouse-Verifier
  verlangt jetzt die bereits im Gameplay-Probe erfasste Actor-Sichtbarkeit
  beim Start, beim TalkTo-Klick und nach der Rückkehr (je mindestens
  1200 Pixel). Die alte Talk-Ersatzgrafik vor und nach Rückkehr sowie
  der maximale Schlüssel-Nachweis beim Klick auf den alten Hotspot
  müssen jeweils unter 10 Pixel bleiben. Der Probe protokolliert auch
  die bisher nur inline geprüfte Ersatzgrafik nach Rückkehr.
  Fehlende, typfalsche und außerhalb der Grenzen liegende Messwerte
  werden trotz passed=true abgewiesen. RED-Spezifikation
  [8740425](https://github.com/nauen/adventure_studio/commit/8740425978c3a1713a86d81add1589338f0e4a5b).
  Statischer Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI.
  Geplanter Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH02 / gemeinsamer Inventar- und Rezept-Klickpfad:
  `authored_item_center` sollte nach leerem 4%-Farbtreffer mit
  8% erneut suchen, behandelte den ImageMagick-Leerwert
  `1x1-1-1` im Inventar aber als ungültige Geometrie.
  Jetzt wird genau dieser Leerwert vor der geometrischen
  Auswertung beider Viewports typisiert erkannt; nur er löst
  die zweite Suche aus. Ungültige oder außerhalb des Viewports
  liegende Bounds werden sofort abgewiesen. Der bestehende
  Kamera-Sweep für verdeckte/nicht sichtbare Rezeptzutaten
  benutzt denselben Leerwertvertrag und bleibt erhalten.
  RED-Spezifikation
  [a65cedf](https://github.com/nauen/adventure_studio/commit/a65cedfa2bdec94e4c1bde78b1151c0fda7486e1);
  Regressionen über den echten Parser mit simuliertem
  ImageMagick-Output für beide Viewports, direkte Treffer,
  leere Zweitsuche und fehlerhafte Bounds.
  Statisches Review; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI;
  keine Änderung an den Farbtoleranzen oder Viewportgrenzen.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01–LH05 / gemeinsamer Studio-Export (Datenintegrität):
  Story- und Native-ZIP wurden bisher nach einer frühen Existenzprüfung
  mit copyfile veröffentlicht. Eine zwischenzeitlich entstandene Zieldatei
  konnte überschrieben werden; ein Kopierfehler konnte eine Teil-ZIP
  hinterlassen. Jetzt wird das vollständige Archiv im privaten temporären
  Verzeichnis auf dem Zieldateisystem geschrieben und erst geschlossen
  per atomarem Hardlink ohne Überschreiben veröffentlicht.
  Existiert das Ziel inzwischen, bleibt es unverändert; bei Fehler wird
  die temporäre Datei aufgeräumt. Dateisysteme ohne Hardlink-Unterstützung
  weisen den Export explizit ab (kein unsicherer Kopier-Fallback).
  Keine Crash-Durabilitätsgarantie oder Änderung am ZIP-Inhalt/-Format.
  RED-Spezifikation
  [46ba669](https://github.com/nauen/adventure_studio/commit/46ba669d0a70f7376c5d2a18aa907f5549b4202d)
  für beide öffentlichen Exportpfade, späte Zielkollision und
  fehlgeschlagene Veröffentlichung; bestehende Determinismus- und
  ZIP-Vertragstests bleiben erhalten. Statisches Review; RED/GREEN
  und Browser-/Native-Evidenz offen. Kein zusätzlicher Workflow.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01 / native Schlüsselübergabe: die bisherige Abwesenheitsprüfung
  vor TalkTo verwendete ausschließlich das Startbild, obwohl der
  alte Hotspot und die verschlossene Tür bereits angeklickt wurden.
  Der Probe misst nun die Schlüssel-Farbpixel in Szene und Inventar
  sowohl am Start als auch im aktuellen Locked-Frame vor dem
  echten NPC-Klick. Nach Übergabe und Wiederholung muss der
  Schlüssel weiterhin in der Szene unsichtbar sein; der positive
  Inventarwert und dessen unveränderte Wiederholung bleiben Pflicht.
  Abschlussverifier verlangt alle sechs Abwesenheitsmessungen als
  Integer 0–9, auch bei passed=true. RED-Spezifikation
  [839ebf5](https://github.com/nauen/adventure_studio/commit/839ebf5763bae67fbe57bf43d40da75a70e5bfac).
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI. Die Messung
  belegt die erfassten Frames, keine lückenlose Zwischenbildüberwachung.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH02 / genau ein sichtbares Rezeptresultat: die bisherige
  RGB-Gesamtsumme konnte gleiche Resultatmarker in mehreren
  Inventarslots nicht unterscheiden. Der Probe misst nun die
  acht Slots beider Reihen separat, mit dem bestehenden
  Viewport und derselben RGB-Toleranz. Geometrie entsprechend
  [Road common.scc](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/examples/road/common.scc)
  (4 Spalten, 2 Reihen, 40/20 logische Pixel Abstand).
  In beiden Rezept-Klickreihenfolgen genau ein Slot mit mindestens
  40 Resultatpixeln, alle übrigen unter 10; Summe muss der
  bisherigen Inventarmessung entsprechen. Abschlussverifier
  weist fehlende, typfalsche oder widersprüchliche Slotwerte ab.
  RED-Spezifikationen
  [8318d2f](https://github.com/nauen/adventure_studio/commit/8318d2feb802d357ecccdb0e047f0a790caf259d)
  und [392ba9b](https://github.com/nauen/adventure_studio/commit/392ba9bfb898f9ebd0054641bf4ab1695f10e8c0).
  Statisches Review; RED/GREEN und Native-Evidenz offen.
  Nachweis für sichtbare Icons im Lighthouse-Spiel mit höchstens
  vier regulär gehaltenen Gegenständen, kein direkter Nachweis
  interner Owner-Tabellen oder unsichtbarer Inventarseiten.
  Keine Produkt-/Schemaänderung oder zusätzliche CI.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH03 / selektiver Sicherungsverbrauch und Strom-Persistenz:
  bisher verlangte der Abschlussverifier für den eigentlichen
  Einsetzvorgang und Raumrückkehr nur Erfolgsflags, quantitative
  Inventar-/Kastenmessungen erst für LH05. Jetzt erfasst der
  Lighthouse-Probe vor Use am Kasten, nach Use und nach Rückkehr
  jeweils dieselben fünf Inventarmarker und fünf Workshop-Marker.
  Vor Use muss die reparierte Sicherung entsprechend dem
  Rezeptresultat vorhanden, der Kasten unversorgt sein;
  danach müssen die Sicherung verschwunden, der Kasten versorgt
  und Schlüssel/Notiz unverändert sein. Verbrauchte Zutaten und
  Resultat dürfen in keinem der drei Workshop-Frames erscheinen.
  Der Abschlussverifier erzwingt diese Messungen unabhängig von
  passed=true und der späteren Save/Load-Abnahme.
  RED-Spezifikation
  [591bfa4](https://github.com/nauen/adventure_studio/commit/591bfa4eee120c3b7bc2b86e40185e8f59734249).
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI; Nachweis
  über sichtbare RGB-Marker, nicht interne Owner-/State-Tabellen.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH04/LH05 / native Lichtzustände: bisher prüfte der Gameplay-Probe
  die beiden Lampenfarben, der Abschlussverifier verlangte dafür
  jedoch nur Erfolgsflags. Jetzt werden sieben definierte Frames
  mit jeweils zwei RGB-Messwerten protokolliert: vor/nach
  Schalterbetätigung ohne Strom, vor/nach Betätigung mit Strom,
  nach Raumrückkehr sowie nach Laden und erneuter Betätigung.
  Der Abschlussverifier fordert exakt diese sieben Messpaare
  (erwartete Farbe mindestens 40 Pixel, andere unter 10,
  nichtnegative Integer). Fehlende, typfalsche, gemischte und
  widersprüchliche Zustände werden trotz passed=true abgewiesen.
  RED-Spezifikation
  [04ebd48](https://github.com/nauen/adventure_studio/commit/04ebd48fb1918dc6ae24a269fa0156987354ab35).
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI; Messung
  definierter Frames, keine lückenlose Zwischenbildüberwachung.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH04/LH05 / native NPC-Abschlussdialoge: der bisherige
  Abschlussverifier akzeptierte die gemeldeten Overlap-Quotienten
  und das Unterschiedsflag ohne die zugrunde liegenden Messwerte.
  Der Probe protokolliert jetzt für vier Vergleiche die Größen
  beider translationsnormalisierten Schriftpixelmasken und ihrer
  Schnittmenge: Vorlichtdialog nach Laden, Vorlichtdialog gegen
  beide Erfolgsmeldungen und Erfolgsmeldung beider Endreplays.
  Der Verifier fordert konsistente Maskengrößen (mindestens
  40 Pixel), plausible Schnittmengen, je Erfolgsmeldung weniger
  als 85% der ursprünglichen Pixelzahl und mindestens 40 Pixel
  symmetrische Differenz. Beide Reload-Overlaps werden aus den
  Messwerten neu berechnet und müssen >=0,85 sowie identisch
  zum jeweiligen Reportquotienten sein. Bestehende native
  Exitcode-Gates bleiben unverändert.
  RED-Spezifikation
  [80beef8](https://github.com/nauen/adventure_studio/commit/80beef8fe2079160f48bdb66eb85a88400a3fa04).
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI. Vergleich
  sichtbarer Schriftbilder, keine semantische OCR-Textprüfung
  oder unabhängige Neuauswertung der Screenshots im Verifier.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01–LH05 / Identität der nativen Abnahme: der äußere
  Abnahmevertrag band die Linkerdateien und den CI-Kontext,
  nicht jedoch den Gameplay-Report selbst daran. Der native
  Lighthouse-Probe protokolliert jetzt SHA-256 der drei
  Linkerressourcen vor und nach dem gesamten Replay sowie
  seinen eigenen Run-Kontext (Revision, Run, Attempt, Job und
  ScummC-Revision, soweit in der Umgebung gesetzt). Ein
  Ressourcenwechsel zwischen den Messzeitpunkten bricht den
  Probe ab. Der Abschlussverifier verlangt beide Digest-Sätze
  identisch zu den bereits geprüften exportierten Ressourcen
  und den Report-Kontext identisch zum aktuellen Kontext.
  Damit reicht ein neuer äußerer Record nicht aus, um einen
  alten Gameplay-Report eines anderen CI-Attempts zu akzeptieren.
  RED-Spezifikation
  [c5ca1b3](https://github.com/nauen/adventure_studio/commit/c5ca1b3dd48abb16db3abae370fa610e7f6b1a00).
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI. Keine
  kryptografische Signatur des Reports, keine kontinuierliche
  Dateiüberwachung; lokale Läufe ohne CI-Kontext bleiben
  anhand der Ressourcenidentität prüfbar.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01–LH05 / Identität der Browser-Abnahme: die vorangegangene
  Bindung des nativen Reports an CI-Kontext und Ressourcen
  ließ den Browserreport bei bytegleichem Export aus einem
  anderen Attempt noch zu. Jetzt erfasst der Chrome-Probe
  seinen eigenen Run-Kontext, den der Abschlussverifier
  zusätzlich zu ZIP- und Projektidentität abgleicht.
  Im bestehenden Lighthouse-Job wird die ScummC-Revision
  bereits nach der Road-Vorbereitung vor Browserexport und
  Serverstart in GITHUB_ENV gesetzt; äußerer Record, Browser
  und natives Replay verwenden damit denselben Kontext.
  RED-Spezifikation
  [cc3dfb9](https://github.com/nauen/adventure_studio/commit/cc3dfb99e2132aaf3767fff9c5a4f10eee3139f2)
  verlangt auch bei aktuellem nativen Report die Ablehnung
  eines Browserreports aus einem anderen Attempt.
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung, kein zusätzlicher Job oder
  Trigger; täglicher Zeitplan unverändert. Keine Signatur
  oder eindeutige Attempt-Bindung lokaler Läufe ohne CI-Kontext.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01–LH05 / Veröffentlichung des Abnahmeberichts: ein
  fehlgeschlagener erneuter Record oder CLI-Verify konnte
  den alten erfolgreichen reference-report.json stehen
  lassen. Beide Einstiegspunkte entfernen jetzt den alten
  Abschlussbericht vor der Ressourcen-/Evidenzprüfung,
  auch wenn diese scheitert. Ein neuer Bericht wird erst
  nach erfolgreicher Verifikation vollständig in einem
  privaten temporären Verzeichnis auf dem Zieldateisystem
  geschrieben, geschlossen und per os.replace atomar
  veröffentlicht. Fehler räumen das temporäre Verzeichnis auf.
  RED-Spezifikation
  [977ee1b](https://github.com/nauen/adventure_studio/commit/977ee1b95121c28302ea36520e9832cf1ea0b45e)
  für neuen Record mit/ohne Fehler, fehlgeschlagene LH-Verifikation
  und simulierten Veröffentlichungsfehler mit erneuter Erholung.
  Gemeinsamer Abnahme-Einstiegspunkt; keine Änderung der PF/ST-Gates.
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI. Keine
  Crash-Durabilitätsgarantie oder parallele Writer-Koordination;
  die reine verify_reference-Funktion bleibt ohne Schreibeffekte.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01–LH05 / Retry-Preflight und isolierte Identitätsregression:
  im statischen Review wurde ein Testkonflikt zwischen #507 und
  #508 gefunden. Beim simulierten nächsten CI-Attempt blieb
  auch der Browserreport alt, weshalb der neue Browser-Gate
  vor dem erwarteten Gameplay-Gate ablehnt. Der Test hält
  jetzt Browser und äußeren Record aktuell und lässt gezielt
  nur den Gameplay-Report alt. Keine Abschwächung der Gates.
  Zusätzlich entfernt der Lighthouse-Probe einen alten
  dialogue-report.json vor der Projekt-/Manifestprüfung und
  Prozessinitialisierung, die vor dem report-schreibenden
  finally scheitern können. RED-Spezifikation
  [53a474a](https://github.com/nauen/adventure_studio/commit/53a474a6f8ce3e13d0d1a676a9994146202b0997)
  für fehlendes exportiertes Projekt mit altem Erfolgsreport;
  Testkorrektur [159961a](https://github.com/nauen/adventure_studio/commit/159961a21112906815c0229442b200ecd6586643).
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI; keine
  parallele Writer-Koordination oder Crash-Durabilitätsgarantie.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01–LH05 / Browser-Retry-Preflight: der Chrome-Probe läuft
  vor dem äußeren Record; scheiterte die Fixture-Prüfung oder
  Chrome-Initialisierung, konnten der alte Browserreport und
  der alte Abschlussbericht stehen bleiben. Beide kanonischen
  Berichte werden jetzt vor der Fixture-Prüfung entfernt.
  Playwright wird erst danach importiert, damit dieser
  Preflight ohne Browserabhängigkeit im Core-Test prüfbar ist.
  RED-Spezifikation
  [5f99d61](https://github.com/nauen/adventure_studio/commit/5f99d61968c3eb2697c05d4b8ea3e44627abc005)
  für fehlende Fixture und beide vorherigen Erfolgsberichte.
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI; keine
  parallele Writer-Koordination oder Crash-Durabilitätsgarantie.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH02/LH03 / negative Inventarinteraktionen: die falsche
  Sicherungskasten-Use-Aktion kontrollierte bisher nur Schlüssel,
  Notiz und Kastenzustand, nicht versehentlich erhaltene Zutaten.
  Vor und nach falscher Use-Aktion sowie falscher Kombination
  werden jetzt alle fünf Inventarmarker protokolliert.
  Der Probe fordert unveränderte Werte und unversorgten Kasten
  im Workshop; beim falschen Use fehlen Zutaten und Resultat,
  bei falscher Kombination bleibt das vollständige Inventar
  unverändert. Der Abschlussverifier verknüpft die Messungen
  mit dem Rezeptcheckpoint und verwirft auch übereinstimmende,
  aber falsche Messpaare. RED-Spezifikation
  [28d70b1](https://github.com/nauen/adventure_studio/commit/28d70b105710fc446637e99b5fbd2c2b7f39b9a4).
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI; Nachweis
  sichtbarer Inventarmarker an diskreten Messzeitpunkten.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01 / native Türzustände und Inventarerhalt: die Türöffnung
  wurde bislang zunächst nur anhand der Türfarbe geprüft.
  Der Probe fordert jetzt bereits beim Aufnehmen der Notiz
  die geschlossene Tür, den Hafen und den erhaltenen Schlüssel;
  beim Öffnen werden Hafen, offene Tür sowie Schlüssel und Notiz
  gemeinsam geprüft. Die vier Zustände locked, note-picked,
  wrong-item und opened enthalten jeweils vier Pixelmesswerte
  (geschlossene/offene Tür, Schlüssel, Notiz). Der Verifier
  fordert alle vier Zustände mit konsistenten Inventarwerten
  gegenüber dem Rezeptcheckpoint. RED-Spezifikation
  [be217b8](https://github.com/nauen/adventure_studio/commit/be217b87bfa471910afbbb06325a78d533be8db3).
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI; Messung
  sichtbarer Marker an diskreten Zeitpunkten.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH04/LH05 / vollständiges Inventar beim Spielabschluss:
  während der Erfolgsmeldung wurden bisher nur Schlüssel und
  Notiz erneut geprüft, nicht das Fortbleiben der verbrauchten
  Zutaten und Sicherung. Beide Abschlussreplays verwenden
  jetzt vor dem Gespräch und während der sichtbaren Meldung
  dieselbe Harbor-Prüfung (Raum, offene Tür, alle fünf
  Inventarmarker). Vier Messvektoren werden protokolliert
  und vom Abschlussverifier mit dem Rezeptcheckpoint
  abgeglichen. Fehlende/unerwartete Messzeitpunkte,
  typfalsche Werte, wieder erschienene Zutaten/Resultat
  und veränderte Schlüssel-/Notizwerte führen zur Ablehnung.
  RED-Spezifikation
  [fe8346c](https://github.com/nauen/adventure_studio/commit/fe8346cbbab1bbc7684b9cf024f1bdeb3e5585b4).
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI;
  sichtbare Inventarmarker an diskreten Messzeitpunkten,
  keine internen Owner-Tabellen oder Prüfung nach Prozessende.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH04/LH05 / Inventar beim nichtterminalen NPC-Gespräch:
  die ursprüngliche Prelight-Meldung wurde nur anhand ihrer
  Schriftpixel erkannt. Jetzt müssen dabei und nach ihrem
  Verschwinden auch Hafen, offene Tür und das vollständige
  phasengerechte Inventar vorliegen. Eine gemeinsame
  Harbor-Prüfung unterscheidet den Zustand vor Stromreparatur
  (reparierte Sicherung vorhanden) vom Zustand nach Laden
  (Sicherung verbraucht). Der Verifier fordert drei zusätzliche
  Inventarmessungen während und nach dem ursprünglichen
  Gespräch sowie während des geladenen Gesprächs; der bereits
  vorhandene Messwert nach dem geladenen Gespräch bleibt
  erforderlich. RED-Spezifikation
  [7f3d2ce](https://github.com/nauen/adventure_studio/commit/7f3d2ce91cc00562c43cbd5718bc79eb4ef062e0).
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI;
  sichtbare Inventarmarker an diskreten Messzeitpunkten.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01–LH05 / zeitkritische Inventarmessungen: der native
  Probe hat bislang pro Inventarvektor bis zu fünf separate
  ImageMagick-Prozesse gestartet. Der neue gemeinsame
  RGB-Histogrammhelfer liest den Screenshot einmal und
  misst alle angeforderten Marker im unveränderten
  Inventarausschnitt mit der bisherigen Kanaltoleranz ±15.
  Unvollständige Screenshots werden abgewiesen, statt
  fehlende Inventarpixel vorzutäuschen. Die Tür- und
  Rezeptinventarvektoren nutzen den Helfer; einzelne
  Messungen und Slot-Geometrie bleiben unverändert.
  RED-Spezifikation
  [67fa96a](https://github.com/nauen/adventure_studio/commit/67fa96a9f2ffaa894d380c481577f1196ed616e8)
  für RGB-/Paletten-PNG, Toleranz, Randpixel und verkürzte
  Viewports. Statisches Vertragsreview; RED/GREEN,
  native Gleichwertigkeit und Laufzeitgewinn nicht gemessen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI;
  Pillow ist bereits native/Core-Abhängigkeit.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH03/LH05 / gebündelte Stromzustandsmessung: die
  Workshop-Prädikate verwendeten noch einzelne externe
  Inventar- und Szenenmessungen und prüften Sicherung
  und Kasten teilweise doppelt. Der gemeinsame RGB-
  Histogrammhelfer misst jetzt auch die drei Weltmarker
  im bestehenden Szenenausschnitt. Vor und nach
  Stromreparatur verwenden die Prädikate dieselben
  Inventar- und Weltvektoren wie der Abnahmebericht;
  Raumprüfung erfolgt vor den aufwendigeren Messungen.
  Grenzwerte und Kastenmessregion bleiben unverändert.
  RED-Spezifikation
  [f0ca26b](https://github.com/nauen/adventure_studio/commit/f0ca26bb136dab4c1a7ffa6db3f04fffbf451fab)
  für RGB-/Paletten-PNG, Szenenränder, Toleranz und
  verkürzte Viewports. Statisches Vertragsreview;
  RED/GREEN, native Gleichwertigkeit und Laufzeitgewinn
  nicht gemessen. Keine Produkt-/Schemaänderung,
  neue Abhängigkeit oder zusätzliche CI.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01–LH05 / Identität der nativen Messmetadaten: der Probe
  liest project.json und game-goal.json zur Bestimmung der
  Messregeln; die bisherige Ressourcenbindung erfasste nur
  die verlinkten Ressourcen und das Goal-Manifest, nicht die
  tatsächlich geparste Projektdatei. Jetzt werden die
  eingelesenen Bytes gehasht, das Manifest gegen den initialen
  Ressourcenhash abgeglichen und der Projekthash vor/nach
  dem Replay im nativen Bericht festgehalten. Der Verifier
  vergleicht beide Projekthashes mit dem bereits gegen ZIP
  und gespeichertes Studio-Projekt geprüften Export.
  RED-Spezifikation
  [d4d5a01](https://github.com/nauen/adventure_studio/commit/d4d5a01e8193cf39914a8f7ff679907e7ce9ad56)
  für fehlende/falsche und gemeinsam falsche Projekthashes.
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI;
  kein Nachweis kontinuierlicher Dateiunverändertheit
  zwischen den Messzeitpunkten oder kryptografische Signatur.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01–LH05 / Build-Record bei fehlgeschlagener Neuerfassung:
  bisher entfernte record_linked_game den Abschlussbericht,
  ließ bei fehlenden Ressourcen aber alte Hash-/Kontextdateien
  stehen. Jetzt werden diese vor Ressourcenprüfung invalidiert,
  beide neuen JSON-Dateien vollständig vorbereitet und der
  notwendige Ressourcenrecord zuletzt veröffentlicht. Bei
  OSError werden beide kanonischen Identitätsdateien entfernt.
  RED-Spezifikation
  [0f57798](https://github.com/nauen/adventure_studio/commit/0f577981d9e493b2ecd2f83a6c8fbe60d69917e6)
  für fehlende Ressource mit Wiederherstellung sowie simulierten
  Fehler beim zweiten Veröffentlichungsschritt und anschließende
  erfolgreiche Neuerfassung. Gemeinsamer Record-Einstiegspunkt,
  keine Änderung der PF/ST-Abnahmekriterien.
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI;
  kein atomarer Zwei-Dateien-Commit, keine parallele
  Writer-Koordination oder Crash-Durabilitätsgarantie.
  Erfolgreiches erneutes Record identischer Ressourcen im
  selben Kontext erzwingt weiterhin keinen neuen Replay.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH02 / Konsolidierung der Rezeptmessung: Rezeptcheckpoint
  und beide Kombinationsreplays verwenden jetzt den bereits
  vorhandenen gebündelten Szenenhelfer statt jeweils drei
  einzelnen ImageMagick-Aufrufen. Ausschnitt und Grenzwerte
  bleiben unverändert. Charakterisierungstest
  [e8f005a](https://github.com/nauen/adventure_studio/commit/e8f005a4764d643a5cceb99f35795b038bc3d575)
  vergleicht den alten RGB-Histogrammparser mit den neuen
  Szenen-/Inventarhelfern anhand desselben synthetischen
  RGB-Histogramms, ohne externe Core-Abhängigkeit.
  Statisches Vertragsreview; Testausführung, Gleichwertigkeit
  auf nativen Screenshots und Laufzeitgewinn bleiben offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH03/LH05 / konsistente Hafenrückkehr: nach Stromreparatur
  verwendete die Probe noch eine schwächere Prüfung als bei
  den übrigen Rückkehrzuständen. Jetzt gilt auch dort die
  vorhandene vollständige Harbor-Prüfung mit fehlenden
  Zutaten und Sicherung, erhaltenem Schlüssel und Notiz
  sowie offener statt gleichzeitig geschlossener Tür.
  Beide Türmarker werden gemeinsam im bestehenden
  Szenenausschnitt gemessen; Raumprüfung zuerst.
  RED-Spezifikation
  [949853a](https://github.com/nauen/adventure_studio/commit/949853adac29169b6038c864c5b4c28e236e1b2a)
  für gleichzeitige Türzustandsmessung, Farbgrenzen und
  Ausschluss des Inventars ohne externen Prozess.
  Statisches Vertragsreview; RED/GREEN, native Gleichwertigkeit
  und Laufzeitgewinn bleiben offen. Keine Produkt-/Schemaänderung
  oder zusätzliche CI.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01 / tatsächlich wiederholtes NPC-Gespräch: ein zweiter
  TalkTo-Klick mit anschließender fixer Wartezeit und gleichem
  Schlüsselbestand konnte auch bei ignoriertem Klick bestehen.
  Der Probe wartet jetzt auf sichtbare zusätzliche Schriftpixel
  und deren anschließendes Verschwinden im Hafen. Erst danach
  werden unveränderter Schlüsselbestand und weiterhin fehlender
  Schlüssel im Raum geprüft. Der Verifier fordert beide
  Schriftmessungen. RED-Spezifikation
  [cbac35c](https://github.com/nauen/adventure_studio/commit/cbac35cf08781d2e0f7c6ee6cfc2c535c9e18b86)
  für fehlende/falsche Werte und Grenzfälle.
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Schriftpixelmessung ist keine OCR oder semantische Textprüfung.
  Keine Produkt-/Schemaänderung oder zusätzliche CI.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH01/LH04/LH05 / Schriftmessung bei unvollständigem
  Screenshot: Pillow kann beim Zuschneiden außerhalb der
  Bildgrenzen schwarze Pixel ergänzen; diese würden als
  Schrift gezählt. Der gemeinsame Schriftmesshelfer lehnt
  jetzt Bilder ohne vollständige Messregion (192,184) bis
  (831,343) ab. Ausschnitt und Schwarz-Toleranz unverändert;
  Konvertierung nur noch für den Ausschnitt.
  RED-Spezifikation
  [f6ff5b7](https://github.com/nauen/adventure_studio/commit/f6ff5b7a244cf79ccdfbdcad16389cd60a504d80)
  für verkürzte Breite/Höhe und exakte Randpixel.
  Gemeinsamer Dialoghelfer, keine Änderung der PF/ST-Gates.
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Produkt-/Schemaänderung oder zusätzliche CI.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH02/LH03 / Diagnosebilder der falschen Use-Aktion:
  der Screenshot recipe-ready mit der Vorher-Messung wurde
  vor dem Aufnehmen der Zutaten durch eine zweite Aufnahme
  überschrieben. Abnahmevertrag: recipe-ready bleibt als
  Vorher-Bild erhalten, wrong-fuse als Nachher-Bild; die
  nachfolgende Aufnahme zur Zutatenlokalisierung hat den
  separaten Namen recipe-pickup-ready. Keine geänderten
  Gameplay-Prädikate, Messgrenzen oder Berichtsfelder.
  Statisches Vertragsreview der Aufrufstellen; keine neue
  synthetische Unit-Test-Attrappe nur für Dateinamen.
  Tatsächlicher Nachweis der drei Bilder im Native-Artefakt
  offen. Keine Produkt-/Schemaänderung oder zusätzliche CI.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH-Authoring / Schutz nativer Raumdaten bei Story-Sync:
  die Zusammenführung lehnte das Entfernen eines Raums mit
  eigenem Hintergrund, Musik oder Exit-Regeln bereits ab,
  konnte aber eigenständig erstellte Laufbereiche, Raum-Z-Masken,
  Perspektiv-/Routingdaten und Kamerapläne samt geändertem
  Ego-Start still verwerfen. Der gemeinsame produktive
  compose_story_project-Pfad weist solche Raumentfernungen
  jetzt mit Raumname zurück. Unveränderte generierte Räume
  bleiben entfernbar. RED-Spezifikation
  [f7787e9](https://github.com/nauen/adventure_studio/commit/f7787e97cc253fcfdcd1f5c800ce2cd8ca6cb61e)
  für Walkbox, Z-Maske, Kameraplan und geänderten Ego-Start,
  jeweils mit Studio-Save/Reload und erneuter Zusammenführung.
  Keine neue Schemaeigenschaft, keine Sonderbehandlung für
  ein Referenzspiel. Statisches Vertragsreview; RED/GREEN
  und Native-Evidenz offen. Keine zusätzliche CI.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- LH-Authoring / Schutz nativer Objektbilder beim Entfernen
  ganzer Räume: die vorhandene Schutzprüfung für entfernte
  Hotspots wurde beim Entfernen des gesamten Raums übersprungen.
  Derselbe Guard schützt jetzt IM02, IM03 und alle zwölf
  Objekt-Z-Maskenfelder auch in entfernten Räumen. Automatisch
  generierte Türbilder ohne native Zusatzdaten bleiben
  entfernbar; Fehlermeldung nennt Raum und Objekt.
  RED-Spezifikation
  [f8c19ab](https://github.com/nauen/adventure_studio/commit/f8c19ab5d683b19b299eedad4fb6677a8b2665f7)
  für eigenes IM02, IM03 und Objekt-Z-Maske nach Studio-
  Save/Reload, jeweils bei Sync und erneutem Speichern.
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine neue Schemaeigenschaft, zusätzliche CI oder
  spielabhängige Sonderlogik. Daily-Lauf am 01.12. bei
  Statusabfrage nicht sichtbar.

- LH-Authoring / stationärer Ego ohne Kameraschritte:
  der Story-Sync übernahm demo_walk_to_x/y nur bei
  nichtleerer nativer Kamerafolge und konnte dadurch eine
  ausdrücklich deaktivierte automatische Laufbewegung
  beim Speichern oder Export wieder einschalten. Bei
  unveränderter Raumgeometrie bleibt ein zuvor stationärer
  Raum jetzt auch ohne Kameraschritte stationär.
  Bestehende Kamerafolgen behalten ihren Bewegungsplan;
  neue Räume und Geometrieänderungen ohne Kamerafolge
  verwenden weiterhin den Story-Default. Ohne neues
  Schemafeld lässt sich ein ehemals automatisch stationärer
  Raum nicht von einer expliziten Deaktivierung unterscheiden:
  auch nach Entfernen eines Story-NPC bleibt er bei gleicher
  Geometrie stationär.
  RED-Spezifikation
  [5e66bf1](https://github.com/nauen/adventure_studio/commit/5e66bf1521fce41eb38cee9727b3fe42a4a59529)
  für leere Kamerafolge, Story-Sync, Studio-Save/Reload,
  Titeländerung und unveränderten generierten Default.
  Statisches Vertragsreview; RED/GREEN und Native-Evidenz offen.
  Keine Schemaänderung oder zusätzliche CI.
  Daily-Lauf am 01.12. bei Statusabfrage nicht sichtbar.

- Tatsächlicher Diagnoselauf
  [46637506776](https://github.com/nauen/adventure_studio/actions/runs/46637506776)
  auf isoliertem Branch mit Produktcode c42a616 (einziger
  zusätzlicher Commit c0fa2c1 ändert nur den einmaligen
  CI-Trigger; nicht nach main übernehmen).
  Studio-Shards scheiterten im Persistenztest
  test_audio_voice_and_templates_survive_combined_project_and_story_sync
  bei fehlendem music_assets-Feld. RED tatsächlich beobachtet
  im [Chrome-Dialog-Job](https://github.com/nauen/adventure_studio/actions/runs/46637506776/job/142607784282).
  Kombinierte Studio-Dateien verlangen nun beim Speichern und
  Laden eingebettete MIDI-Daten für jede Raum-Musikreferenz;
  eigenständige native GameDocuments mit externen
  vorkompilierten Ressourcen bleiben unverändert zulässig.
  Zusätzliche Spezifikation
  [43cb57a](https://github.com/nauen/adventure_studio/commit/43cb57ac1116f6bcf1849ff6d42bfd4b27100e97).
  Statisches Review; GREEN und native Abnahme offen.
  Weitere rote Gruppen werden separat ausgewertet;
  tägliche CI-Konfiguration auf main unverändert.

- LH01 / reales Chrome-RED
  [Job 142607783954](https://github.com/nauen/adventure_studio/actions/runs/46637506776/job/142607783954):
  Actor-Positionsklick erwartete X168, erhielt X94.
  Gradio 6.32.0 verwendet object-fit: scale-down
  (Skalierung maximal 1, Zentrierung und Math.round).
  Die bisherige Browser-Klickrechnung setzte contain und
  halbe Pixel voraus. Alle LH-Bildklicks verwenden nun
  denselben inversen Geometriepfad mit echten ganzzahligen
  Mauskoordinaten, neuer Geometrie bei jedem Klick und
  explizitem Fehler bei nicht erreichbarem Weltpixel.
  Erwartete Koordinaten, Objektzentrierung und Abnahmeziele
  unverändert. Quelle:
  [Gradio 6.32.0](https://github.com/gradio-app/gradio/blob/gradio%406.32.0/js/image/shared/utils.ts).
  Spezifikation
  [338a76d](https://github.com/nauen/adventure_studio/commit/338a76d00fd53e0bb7a2420fee5358d8c7d9d979).
  Statisches Review; erneuter Chrome-/Native-Lauf offen.
  Keine Änderung der Studio-Produktlogik.

- LH/R08 und Core: tatsächliches RED im
  [Core-Job 142607784517](https://github.com/nauen/adventure_studio/actions/runs/46637506776/job/142607784517),
  fünf Maskenexport-Assertions lasen 0 statt 255 aus BMP.
  Lokal isoliert mit Pillow 12.3.0 reproduziert: 8-bpp
  BMP mit genau zwei Schwarz-Weiß-Paletteneinträgen wird
  als gepacktes 1-bpp-Bild interpretiert. Native ScummC-
  Eingabe unterstützt laut
  [scc_img.c](https://github.com/AlbanBedel/scummc/blob/2f61ce0f7b5051e920876dc4b71935dc99f38fff/scc_img.c)
  echte 1-bpp-Daten MSB-first und DWORD-Zeilenpadding;
  die Packung erhält die 0/1-Maskenwerte und zwei
  Paletteneinträge. Raum-Z-Masken und alle zwölf
  Objektmasken werden daher als echtes monochromes BMP
  geschrieben; gewöhnliche Raum-/Objekt-/Inventarbilder
  bleiben unverändert. Spezifikation
  [751bf5e](https://github.com/nauen/adventure_studio/commit/751bf5ee23d756e229c78c260bc5be53905c22aa)
  prüft Header, exakte Bytes, unabhängige Zeilen und
  Pillow-Decode. Isolierter lokaler Byte-/Pillow-Test
  tatsächlich grün (Pillow 12.3.0, kein vollständiger
  Repository-Test). Native ScummC-/ScummVM-Regression
  und vollständiges Core-GREEN noch offen.

- Tatsächliche Core-RED-Befunde im
  [Job 142607784517](https://github.com/nauen/adventure_studio/actions/runs/46637506776/job/142607784517)
  (709 Tests, 7 Fehlerassertions, 5 Exceptions, 2 skips):
  LH-Optional-Pickup-Test erwartete trotz integriertem
  Neun-Objekt-Palettenvertrag noch die alte Drei-Objekt-
  Ablehnung. Prüft jetzt vier/fünf gültige optionale
  Pickups im letzten Raum samt Positionen und weiterhin
  Ablehnung von neun zusätzlichen Pickups plus Schlüssel
  über der bestehenden globalen Neun-Objekt-Grenze.
  ST-Fixture scheiterte in allen fünf Core-Tests und im
  [ST-Build](https://github.com/nauen/adventure_studio/actions/runs/46637506776/job/142607784117)
  an fehlendem Pflichtfeld opens_scene_id im lokalen
  RepairPower-Puzzle. Explizites null entspricht dem
  bestehenden strikten Story-Format, kein Szenenwechsel.
  Keine neue Spielfunktion oder Lockerung des Parsers;
  vorhandene native Abnahmebedingungen unverändert.
  Statisches Review; erneutes Core-/Native-GREEN offen.

- LH/R05/O01/O05 / eigene Grundbilder (IM01) für bestehende
  Raumobjekte und Pickups: produktiver Studio-PNG-Import nutzt
  denselben Bildimport wie IM02/IM03. Position, Verben, weitere
  Bilder und Z-Masken bleiben unverändert. Optionales natives
  JSON-v1-Feld authored_sprite unterscheidet den expliziten
  Bild-Override von generierten Story-Sprites (alte Projekte
  unverändert). Story-Sync übernimmt die RGB-Werte in die
  aktuelle Raumpalette, lehnt gelöschte oder inkompatible
  Ziele/fehlende Farben ab. Raum- und Inventar-BMP-Export
  nutzt unverändert die vorhandenen Writer. Grenzen:
  exakte vorhandene Objektgröße, deckende PNG-Pixel aus
  der Raumpalette; kein separater Inventar-Icon-Editor oder
  neues Bildformat. RED-Spezifikation
  [bd1b5d9](https://github.com/nauen/adventure_studio/commit/bd1b5d92247e726fe2266ef6b65a2dfb69321c46)
  mit Lighthouse-Schalter und Draht, Save/Reload, Titeländerung,
  BMP/Inventar-Icon und Löschschutz. Bestehende LH-Chrome-Abnahme
  importiert eigenes Schalter-PNG, prüft sichtbaren geänderten
  Pixel in der Raumvorschau sowie Save/Reload und exakten ZIP-Stand.
  Statisches Vertragsreview; tatsächliche RED/GREEN-, Browser-
  und Native-Evidenz offen. Keine neue CI pro Feature, tägliche
  nächtliche Vollregression bleibt unverändert.

- Inventar-Paginierung: [wiederholtes reales RED auf 082a2a1](https://github.com/nauen/adventure_studio/actions/runs/46642198927/job/142623962227), [Artefakt](https://github.com/nauen/adventure_studio/actions/runs/46642198927/artifacts/15484839508). Item0 vor dem Pickup 240 passende RGB-Pixel in der Szene; bei Retry-Aufnahme null, rotes Inventar-Icon sichtbar. Der Retry lokalisierte das bereits aufgenommene Objekt ohne erneute Abwesenheitsprüfung. Jetzt wird dieselbe bestehende <10-Bedingung auch nach dem erneuten Screenshot ausgewertet, bevor eine Position gesucht wird. Alle neun Pickups, beide Seitentasten, vollständige Rückkehr und echte Use-Wirkung von Item8 bleiben Pflicht. Kein neuer Produktcode; native Wiederholung offen.

- Inventar-Recheck [46643810084](https://github.com/nauen/adventure_studio/actions/runs/46643810084) erreicht Item2. [Screenshots](https://github.com/nauen/adventure_studio/actions/runs/46643810084/artifacts/15486322296) zeigen gelben Ego und gelbes Item2; der globale Farb-Boundingbox-Mittelpunkt liegt bei (523,378), das tatsächliche Objekt bei (560,400). Der Probe erkennt nun den sichtbaren 32x32 Rahmen samt dunklem Inneren, nicht die Farbe allein. Für die ersten acht Aufnahmen wird zusätzlich das jeweilige Inventarsymbol verlangt. Alle bestehenden Paging- und Use-Gates bleiben unverändert. RED-Spezifikation c552cf1; [GREEN 46645794173](https://github.com/nauen/adventure_studio/actions/runs/46645794173) mit [Evidenz](https://github.com/nauen/adventure_studio/actions/runs/46645794173/artifacts/15487563158): beide deterministischen Sprite-Tests, alle neun Pickups, beide Inventarseiten und Use von Item8; außerdem manueller und automatischer Vier-Rezept-Abschluss einschließlich umgekehrter Deklarationen erfolgreich.

- D02 / verschachtelte native Dialogantworten: [reales RED](https://github.com/nauen/adventure_studio/actions/runs/46639941478/job/142616148075), [Artefakt mit Screenshots und Harbor.scc](https://github.com/nauen/adventure_studio/actions/runs/46639941478/artifacts/15484676306). Die 1056 magentafarbenen Pixel in options.png stammen vom gesprochenen Text; noch kein Antwortobjekt sichtbar. nested.png zeigt weiterhin beide Root-Objekte, nicht die zweite Ebene. Der Replay prüft jetzt die zwei konkreten 16x16-Antwortslots getrennt (magenta Rand und gelber Kern), statt gleichfarbige Schrift und NPC außerhalb der Slots mitzuzählen. Beide Optionen müssen sichtbar sein; alte Ebene muss weiterhin verschwinden. RED-Spezifikation [9001d81](https://github.com/nauen/adventure_studio/commit/9001d81b21043375ef4eb895e657f974f1ea9a40); kein geänderter Produktcode oder gelockertes Gameplay-Gate. [GREEN 46646348785](https://github.com/nauen/adventure_studio/actions/runs/46646348785): native verschachtelte Antwortauswahl, Rückkehr und Ende erfolgreich.

- D02 / einfacher Dialog: [erneuter Lauf 46643478508](https://github.com/nauen/adventure_studio/actions/runs/46643478508), [Engine-Log im Artefakt](https://github.com/nauen/adventure_studio/actions/runs/46643478508/artifacts/15487685052) belegt echten Produktfehler: Gdi::drawBitmap zeichnet bis Y146 unter den nativen Spielbereich Y144; drawStripToScreen-Assertion beendet ScummVM. Flat-Root-Antworten lagen bei Y130 mit Höhe16. Alle Root-Optionen liegen nun bei Y120, zweite Ebene bleibt Y100; Editorannotation und native Klick-/Messposition entsprechend angepasst. RED-Spezifikation 33bb63f, [GREEN 46646348785](https://github.com/nauen/adventure_studio/actions/runs/46646348785): Flat-Dialog, VOC, Multi-Actor, Posen und Rezept-Gates vollständig erfolgreich.

- PF/ST: [Professor RED](https://github.com/nauen/adventure_studio/actions/runs/46646732042/job/142639873728) zeigt fehlenden Assistant trotz korrekter Actor-Position im exportierten Projekt; [Station RED](https://github.com/nauen/adventure_studio/actions/runs/46646732042/job/142639874137) erreicht service-ready mit beiden Actors nicht. Gemeinsame statische Hypothese: importierte COSTs belegen explizite Stand-/Talk-/Walk-Indizes, NPC-Bootstrap bindet im Gegensatz zu Ego keine Frame-Rollen. Bestehende native NPC-Probe setzte stand als explizite Startanimation. Jetzt bindet der Bootstrap vor setActorCostume vorhandene explizite Rollen; statischer NPC ohne init verwendet stand, implizite Alt-COSTs behalten Standardrollen. Regressionstest 21bb301; native Bestätigung offen.

- [PF/ST-Recheck 46648172037](https://github.com/nauen/adventure_studio/actions/runs/46648172037): beide deterministischen COST-Rollen-Tests grün; Professor erreicht nach Rollenbindung 2076 statt 60 Actor-Pixel, negative Kontrolle, sichtbares Dialogmenü und Notizbuchaufnahme; Station zeigt beide NPCs im Service. Beide vollständigen Replays dennoch rot. [PF-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/46648172037/artifacts/15490121361) belegt falschen zweiten Talk-Klick: tatsächlicher zusammenhängender Assistant-Körper x484..539, y388..427 (2016 Pixel), globaler Farbmittelpunkt durch Ego-Pixel bei x406..428 verschoben. [ST-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/46648172037/artifacts/15488857095): Robot-Körper 1268 Pixel x748..787, acht getrennte Ego-Pixel x304..313; alte Messung x176.75 statt x287.75. Actor-Ortsmessung verwendet größte zusammenhängende Farbkomponente mit Mehrdeutigkeitsprüfung; Objekt-/Panel-/Masken-Leck-Gates bleiben unverändert. Spezifikation 4400f31, erneute Abnahme offen.

- [PF/ST-Recheck 46650356347](https://github.com/nauen/adventure_studio/actions/runs/46650356347): Professor erreicht nun beide Antwortobjekte nach Notizbuchaufnahme; scheitert an professor-question. [Screenshot-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/46650356347/artifacts/15488883650) zeigt 996 magenta Textpixel im vorherigen Farewell-Caption, kein Schwarz. PF-spezifische Caption-Messung korrigiert, bisherige schwarze Messung anderer Spiele unverändert. [Station-Trace](https://github.com/nauen/adventure_studio/actions/runs/46650356347/artifacts/15489798126) belegt beide NPC-Wege mit sichtbaren Zwischenpositionen, vollständiger Verdeckung und Zielpositionen; Alarm ab Frame 003 mit 644 roten Pixeln, null grünen Cover-Pixeln, durch Ego teilweise verdeckt. Panel-Gate verlangt mindestens die Hälfte der 1024 aktiven Pixel UND Verschwinden des grünen Covers. Kein Verzicht auf interaktive Quittierung während Bewegung oder andere Spiel-Gates. Spezifikation 48a3e46; vollständige Abnahme noch offen.

- [PF/ST-Recheck 46651541206](https://github.com/nauen/adventure_studio/actions/runs/46651541206): PF-Frage tatsächlich sichtbar (1160 magenta Pixel); Antwort-Gate noch rot. ScummVM Actor::initActor setzt Sprechfarbe 15, Ego im Road-Bootstrap abweichend. Exportiertes Office-Palettenfeld 15 ist (100,72,54), Cafe (85,66,52), Labor (210,85,145), Archive ungefüllt/schwarz. PF-Probe bestimmt die Palette des aktuellen Raums, verlangt bei erster Antwort explizit NPC-Farbink zusätzlich zur unterschiedlichen Frage. [ST-Trace](https://github.com/nauen/adventure_studio/actions/runs/46651541206/artifacts/15491235607): echte Quittierung sichtbar, jedoch 0,43 s Aufnahmeabstand und beide NPCs bereits vor Quittierung am Ziel. Direkter Xvfb-Screenshot über Pillow ImageGrab, C-basierte exakte RGB-Maske und gebündelte echte X11-Klicks reduzieren die Mess-/Eingabelatenz; beide Wege, Verdeckungsframes und Eingabe während Bewegung weiterhin zwingend. Spezifikation 1e17874; native Bestätigung offen.

- [PF/ST-Recheck 46653448499](https://github.com/nauen/adventure_studio/actions/runs/46653448499): neue deterministische Tests bestanden; PF-Replays durch fehlenden Projektpfad abgebrochen (linked game enthält nur tentacle.* und Manifest, Quell-JSON liegt unter /tmp/reference-story). CLI und regulärer Workflow übergeben jetzt explizit den exportierten Projektpfad, Test ccf781f. ST-direkte X11-Aufnahme funktioniert, letzter Screenshot zeigt unveränderten Control-Raum mit "Walk to Zum Technikgang"; einmaliger Wiederholungsversuch nur bei positiv nachgewiesenem unverändertem Control-Raum. Unveränderte native Service-/Motion-/Ending-Gates. Native Bestätigung offen.

- [ST-Recheck 46654556320](https://github.com/nauen/adventure_studio/actions/runs/46654556320/job/142667380494), [Trace](https://github.com/nauen/adventure_studio/actions/runs/46654556320/artifacts/15490752226): Service-Eintritt erreicht, direkte X11-Aufnahme ca. 50 ms pro Frame statt 430 ms. Frames 013–020 Actor-Zwischenpositionen, 021–024 Verdeckung beider Figuren, 026–031 Gegenseite, ab 032 beide Ziele. Quittierung rot; letzter Screenshot zeigt "Walk to Alarm quittieren" statt Push, grünes Status-Cover unverändert. Gebündelter Zero-delay-Eingabeweg verworfen, wieder zwei echte getrennte Klicks bei schneller Messung. Schleife nach Echtzeit (20 s) statt alter 120-Frame-Grenze; vorher endete sie durch schnelle Aufnahme bereits nach 6 s und konnte die bestehende 8-s-Bedingung nicht erreichen. Native Gates unverändert, erneute Abnahme offen.

- [Station-Recheck 46655176334](https://github.com/nauen/adventure_studio/actions/runs/46655176334/job/142669574364), [Trace](https://github.com/nauen/adventure_studio/actions/runs/46655176334/artifacts/15492098221): Alarm erstmals 0,675 s, zwei getrennte native Klicks führen zur tatsächlichen Quittierung 1,694 s, Zielpositionen beider NPCs jedoch bereits bei 1,576 s. Keine Abnahmeabschwächung: physische StatusPanel-Position im regulären ST-Spiel (80,40) auf (56,40) direkt neben AlarmPanel verschoben, passende Hintergrundmarkierung und Messregion; Ego muss für Push weiterhin zum jeweiligen Objekt laufen. Bestehende Sperre vor Alarm, beide unabhängigen Wege und Quittierung während Bewegung bleiben. Spezifikation 7c4bd15. Neue native Bestätigung offen.

- [Station-Recheck 46656487260](https://github.com/nauen/adventure_studio/actions/runs/46656487260): echter deterministischer RED, Position nach Compose weiterhin (80,40). Grund: bestehender Nicht-Exit-Positionseditor setzte nur x/y, ohne explizite Markierung für Story-Recompose. Rückwärtskompatibles optionales Boolean authored_position analog authored_sprite/exit_position, nur explizite Edits erhalten; entfernte oder dimensionsgeänderte Ziele abgelehnt, Standard-Story-Hotspots unverändert. Bestehende ST-Spezifikation prüft die tatsächliche kanonische Recompose-Runde. [PF-Recheck 46654556320](https://github.com/nauen/adventure_studio/actions/runs/46654556320): shared Palette[0] erzeugte mehrdeutigen Raum-Marker; tatsächliche exportierte Pixelposition (8,20) unterscheidet Office, Archive, Cafe und Labor. Helper und Spezifikation 5873800 korrigieren Zuordnung, native Antwortmessung weiterhin erforderlich.

- ST02: [Recheck 46657196579](https://github.com/nauen/adventure_studio/actions/runs/46657196579), [Station-Artefakt](https://github.com/nauen/adventure_studio/actions/runs/46657196579/artifacts/15493856241): echte überlappende Actor-Wege, Verdeckung, Quittierung während beider Bewegungen, Alarm-Audio, negativer Reparaturpfad und selektiver Relaisverbrauch belegt. Bei `cooling-active` scheitert die Messung mit 696 aktiven Kühlpixeln (statt 900) und 0 alten Abdeckpixeln; davor 0 aktive und 784 Abdeckpixel. Wiederverwendung des bestehenden Halbflächen-/Abdeckungs-Gates für 32×32-Indikatoren, unveränderte Raum-, Strom- und Inventarprüfungen. Deterministische RED-Spezifikation mit echten Messwerten, Negativfällen und altem Zustand; GREEN und vollständige ST-Abnahme offen. PF-Artefakt 15494155268 zeigt auf beiden Wegen noch den jeweiligen Ausgangsraum trotz WalkTo-Beschriftung; Ursache offen. Keine zusätzliche CI gestartet.

- [Kombinierte LH-Abnahme 46656619598](https://github.com/nauen/adventure_studio/actions/runs/46656619598): Browser grün, sichtbarer NPC 1864/1924 Pixel und einmalige Schlüsselausgabe 240 Inventarpixel; tatsächliches RED beim Wiederholungsdialog. Im [exportierten Projekt](https://github.com/nauen/adventure_studio/actions/runs/46656619598/artifacts/15493689500) ist Harbor-Palette[15] (211,210,198), der native NPC spricht mit Actor-initActor-Farbindex 15. LH-Messung hatte noch Schwarz vorausgesetzt; jetzt vorhandene NPC-/Ego-Farbmessung mit Raum-Palette und Baseline-Differenz auch für alle LH-Abschlussdialoge. Keine Aussage über erneute native Abnahme. PF-WalkTo-Messung: echte Mausklicks nach 150 ms Pointer-Settling statt ungetrennter Move/Click-Ereignisse; Timing-Hypothese, nicht belegte Produktursache. [Kombinierter Core/Studio-Lauf 46660800760](https://github.com/nauen/adventure_studio/actions/runs/46660800760): bestehender StudioPosition-Test erwartet noch authored_position=False; vollständiger Dokumentvergleich auf ausdrücklich gesetzte Markierung korrigiert, übrige Ressourcen unverändert geprüft. Nutzerauftrag 01.12. 14:49 MEZ: manuelle Acceptance-Läufe starten und Ursachen beheben; isolierte Diagnose-Trigger nicht nach main übernehmen. GREEN offen.

- PF02/LH01/LH02: [Professor-RED 46660800760](https://github.com/nauen/adventure_studio/actions/runs/46660800760), [Originalartefakt](https://github.com/nauen/adventure_studio/actions/runs/46660800760/artifacts/15494844718) `archive-card-granted-done` zeigt die Karte sichtbar sowohl im Inventar als auch im Raum (vollständiges Rechteck). DOBJ im exportierten tentacle.000 bestätigt initiale versteckte Raumobjekte als 0x0F; [ScummVM o6_pickupObject](https://github.com/scummvm/scummvm/blob/37b09d6391b5ba0e6f2fed59f3c23d54b5565744/engines/scumm/script_v6.cpp) setzt Owner=Ego und State=1. Wie beim normalen Pickup nach Übernahme State=0 setzen; Talk-Belohnung nur aus ursprünglichem Raum-Owner 0xF und verborgenem Zustand. Verbrauch setzt Owner=0 und darf nicht erneut grantbar sein. Beide vorhandenen Rezept-Ausgabepfade halten Resultate ebenfalls verborgen, kein neues Flag oder Schema. Vorhandene native LH/PF-/Rezept-Gates bleiben. Alte benutzerdefinierte Bedingungen, die für eine Belohnung oder ein Rezeptergebnis State=1 als Besitzmarker verwendeten, müssen stattdessen den Owner prüfen. Kein Claim über Save/Load-Kompatibilität bereits fehlerhaft exportierter Spiele. Deterministische Source-Assertions erweitert; native Bestätigung offen.

- [Station-Recheck 46660800760](https://github.com/nauen/adventure_studio/actions/runs/46660800760/artifacts/15494523368): Quittierung während beider Actor-Wege erneut positiv, später `reactor` bleibt im Service-Raum (Marker RGB 82/105/123). Bereits im vorherigen Stand war dieser Weg erfolgreich; noch keine gesicherte Produktursache. Für Station alle realen WalkTo-Passagen einschließlich negativer Zugangsgates mit dem vorhandenen Pointer-Settling-Helfer synchronisieren, keine Änderung an zeitkritischen Alarm-/Quittierungsklicks. Native GREEN offen.

- [Core-RED 46664193178 / 142701533886](https://github.com/nauen/adventure_studio/actions/runs/46664193178/job/142701533886): 730 Tests, eine fehlerhafte alte Quelltext-Erwartung im Cutscene-Override für Badge (State=1). Der bewusst korrigierte native Vertrag hält erzeugte Gegenstände auch bei Escape verborgen (State=0), Owner/Pickup bleiben nativ; Test verlangt jetzt auch die Reihenfolge Pickup vor Verbergen und verbietet State=1 im normalen und Override-Pfad. Neue Core-Abnahme offen. PF-Vorläufer 46662043233 erreicht mit zeitlich getrennter Eingabe beide Räume und im witness-first-Pfad das Labor, scheitert noch an der negativen Terminalprüfung; aktueller Native-Lauf mit Inventar-Fix läuft, keine voreilige Produktursachenzuschreibung.

- [PF witness-first 46662043233](https://github.com/nauen/adventure_studio/actions/runs/46662043233/artifacts/15496183240): `witness-only-no-briefings-protect-blocked.png` zeigt unverändertes grünes Schutzterminal (496 grüne Pixel) mit magentafarbenem Cursor (108 Pixel im Endfarbbereich); vor dem Klick 784 grüne und 0 magentafarbene Pixel. Generierter Labor.scc hat die beiden Briefing-Guards unverändert. Echte Push-Eingabe mit zeitlicher Trennung, Cursor danach außerhalb des Messbereichs, weiterhin beide sichtbaren Sperren, Inventar, NPCs und laufender Prozess gefordert. Endkonsequenz muss Glyphen außerhalb beider Terminalflächen zeigen (Palettenindex 15 ist zugleich Schutz-Hintergrundfarbe); zusätzliche Negativspezifikation für neu sichtbares Artwork ohne Sprache. Kein Produktfehler aus diesem Screenshot abgeleitet, GREEN offen.

- [Station-Recheck 46664193178](https://github.com/nauen/adventure_studio/actions/runs/46664193178/artifacts/15498950535): ST01 Bewegung/Verdeckung/Alarm und ST02 alle negativen Guards, selektiver Verbrauch, Kühlung, Reaktor-/Service-Rückkehr und Persistenz tatsächlich grün. RED erst `checkpoint-ready` im Airlock. Originalbild: Idle, Hatch, Evacuation und Launch je 784 grüne Pixel, alle abweichenden Zustände 0; Kamerazeile Y224 mit 316 linken Wandpixeln und vier Vordergrundpixeln bei Welt-X194–197 (RGB 90/88/106 links). Alte Kameraformel 480 minus Anzahl linker Pixel ergibt 164 statt 160. Jetzt tatsächliche positionsbasierte Wandgrenze bzw. linker/rechter Viewportrand; mindestens 300 erkannte Pixel weiterhin nötig, verdeckte oder nichtmonotone Grenze ergibt None. Reproduzierende Tests mit Vordergrund und unklarer Grenze ergänzt. ST03–ST05 noch offen; keine Test-Gate-Abschwächung.

- [PF02 46664193178](https://github.com/nauen/adventure_studio/actions/runs/46664193178/artifacts/15498241148): Archive-first erreicht jetzt echte einmalige Kartenvergabe ohne Raumduplikat, beide Missing-Item-Guards und erfolgreichen Vergleich unter Erhalt aller drei Gegenstände. RED bei identischen Glyphenmasken. Originale `archive-card-granted-caption` und `archive-hint-caption` zeigen beide keinen Untertitel, sondern jeweils exakt 104 schwarze Ego-Silhouettenpixel X238–253/Y330–343; Archive-Palette[15] ist aufgefülltes Schwarz. Archivist-Probe misst nur NPC-Farbe oberhalb Y328, entfernt die Baseline und behält alle Caption-/Dismiss-/Inventar-/Unterschiedsgates; Negativtest für die realen falschen Glyphenkoordinaten ergänzt. Keine Behauptung über erfolgreich sichtbar gewordenen Archivdialog bis zum erneuten Lauf.

- [Station-Recheck 46667396418](https://github.com/nauen/adventure_studio/actions/runs/46667396418/artifacts/15499531429): ST01/ST02 erneut positiv, echte native Save-Datei vor dem Zeitfenster erzeugt, Launch-/Evakuierungs-/Hatch-Negativkontrollen bestanden. RED erst `window-active-first`; letztes Frame zeigt tatsächlich abgelaufenen Timer mit 724 roten Pixeln, Idle/Active 0. Exportierte Window-/Hatch-State-Bilder belegen volle 32×32 Markerfläche; Ego/Cursor überdecken Teile. Gleiche etablierte `indicator_active`-Prüfung (mindestens 512, abweichender Zustand <10) für aktive/abgelaufene Fenster und offenen Hatch, Idle/Closed-Gates, 12-Sekunden-Zeitvertrag und Inventar unverändert. Native Push-Eingabe mit Pointer außerhalb der Messregion wie PF, ST01-Alarmeingabe unverändert. Letzte fehlgeschlagene Messwerte im Report. Test mit beobachteten 724 Pixeln und negativen Varianten ergänzt; neuer Lauf nötig, kein GREEN-Claim.

- 02.12.: [PF-Recheck 46667900407](https://github.com/nauen/adventure_studio/actions/runs/46667900407/artifacts/15499997081) bestätigt Archivwissen samt Persistenz, einmalige Kartenvergabe und beide Laborzugänge. RED bei gesperrtem Protect-Terminal: in beiden Pfaden je 784 grüne Pixel, 0 Endfarbpixel in beiden Terminalflächen, Inventarmarker je 240 unverändert, NPCs 2144/2016 Körperpixel. Der bisherige Raumprüfpunkt (700,280) liegt jetzt in Egos Laufspur; stabiler Wandpixel (208,224) RGB 106/145/98, wie bei Station. Lab-Raumprüfung nutzt diesen belegten Punkt mit Toleranz 8; Test mit verdecktem Altpunkt und falschem Raum. Terminal-/Inventar-/Actor-Gates unverändert. [Core und Studio-Dialog 46668918662](https://github.com/nauen/adventure_studio/actions/runs/46668918662) grün, Station nur Paketdownload HTTP 503; gezielter Job-Rerun angefordert. [Daily 46724011474](https://github.com/nauen/adventure_studio/actions/runs/46724011474) auf main e95debf rot; zusätzlicher R09-Gate-Return-Pickup offen. Keine vollständige Referenzfreigabe.

- 02.12.: [R09 Zwei-Gate-Rückkehr RED 46724011474](https://github.com/nauen/adventure_studio/actions/runs/46724011474/artifacts/15527253631): Kontrollspiel, erster Key-Pickup. Original `pickup-0-before` zeigt Key-Mitte X448/Y400, `pickup-0-after` Key X320/Y400 und Cursor X448/Y400, keine Inventaraufnahme. Kamera um 128 Bildschirm-Pixel verschoben; kein Beleg eines Produktfehlers. Einmalige Wiederholung nach 18 Beobachtungen nur bei positiv sichtbarem Raumobjekt und fehlendem Inventarmarker, erneute Messung nach Verbwahl wie bestehender Pickup-Vertrag, keine erneute Interaktion bei bereits erfolgter Aufnahme. Erfolgsnachweis unverändert: Objekt aus Raum verschwunden und im Inventar sichtbar. Deterministische Tests mit beobachteten Klickkoordinaten und zwischenzeitlichem Pickup. Neuer gezielter Native-Recheck erforderlich.

- 02.12.: [Station 46936379718](https://github.com/nauen/adventure_studio/actions/runs/46936379718/artifacts/15639570164) nach Pointer-/Schwellenfix erneut bis echtem Save und drei Negativgates positiv; `window-active-first` bleibt RED. Letzte Messung jetzt Expired=1024, Active=Idle=0, HatchClosed=784, Kamera=160, Tool=240, übriges Inventar 0. Exportierte Airlock-Palette[12]=240/160/35 und WindowPanel-IM02 ist vollständig Index 12; Airlock.scc setzt State 2 und startet 12s-Timer, anschließend State 0. Das bisherige wait_for überschreibt alle transienten Frames, daher kein Beleg, ob orange tatsächlich gezeichnet wurde oder ein anderes Gate vor Ablauf blockierte. Jetzt jeder echte Fenster-/Hatch-Übergangssample mit Screenshot, Zeit, Farb-Histogramm, Inventar und Room-Pixel im Report erhalten. Keine Änderung an Produktionscode oder Abnahmegrenzen ohne diese Evidenz. Neuer gezielter Recheck nötig.

- 02.12. [PF 46936379718](https://github.com/nauen/adventure_studio/actions/runs/46936379718/artifacts/15637896286): beide Reihenfolgen erfüllen beide Briefing-Negativgates, unabhängige NPC-Kenntnis, Rückkehr, native Save-Erzeugung. Beide beenden den Interpreter vor der bisher geforderten Bildmessung; archive-first Original `uninterrupted-publish-consequence` zeigt den vollständigen Text "Die Forschung ist jetzt oeffentlich.", 536 cyanfarbene Terminalpixel, 0 alte grüne Pixel, anderes Terminal 784 grün, NPCs 2144/2016. Terminal-Mehrheitsfläche >=512 mit Abwesenheit des alten Zustands statt 900 bei nachgewiesener Überdeckung; echte Caption außerhalb beider Terminalflächen und sauberer Exit unverändert nötig. Schnelle X11-Aufnahme mit fortlaufend erhaltenen Originalframes und Messwerten statt Überschreiben des Enddialogs durch schwarzen Exit. Test für 536/511 und falsche Zustände ergänzt. Save/Load-Replays weiterhin offen.
- 02.12. [ST 46938622042](https://github.com/nauen/adventure_studio/actions/runs/46938622042/artifacts/15638170768): diesmal RED vor Timer, `launch-before-window-denied`. Echtes Frame: Window 784 grün, Hatch 332 grün (größte Fläche 292), 12 Pixel exakter Hatch-Open-Palettenfarbe in Egos bewegter Figur (zwei getrennte Flächen 8 und 4), Launch 784 grün, Tool 240. Keine tatsächliche Öffnung. Window/Hatch misst jetzt zusätzlich größte zusammenhängende Farbfläche für den Ausschluss konkurrierender Zustände (<10 unverändert), Positivflächen unverändert; Test für getrennte 8+4 und zusammenhängendes falsches Signal. Fehlsample der Stabilitätsprüfung ebenfalls im Report. Neuer Native-Recheck erforderlich.

- 02.12. [ST03 Timer-Recheck 46940260867](https://github.com/nauen/adventure_studio/actions/runs/46940260867/artifacts/15638687909) nach zusammenhängender Hatch-Prüfung erneut alle drei Negativgates positiv. Vollständige 105-Sample-Spur belegt 42 unmittelbar aufeinanderfolgende aktive Frames bei 3,470–15,233s, je 996/1024 orange und 28 rot (Egos Schuh im oberen linken Eck), Idle=0, HatchClosed=784, Tool=240. Ab 15,520s 1024 rot. Nativer Timer tatsächlich sichtbar und Dauer circa 12s; formelles Gate blieb wegen gleichfarbiger 28-Pixel-Fläche rot. Vollflächige native Zustände verlangen weiterhin >=512 bei konkurrierender Fläche <10; zusätzlich nur bei >=900 zusammenhängenden Pixeln des erwarteten 32×32-Artworks gilt konkurrierender Fragmentanteil <40 (kleinste positive Markererkennung) als Vordergrund, kein zweiter Zustand. Test mit 996/28, falschen Phasen und >=40 Gegenfläche. Zeit-/Restart-/Abandon-/Retry-/SaveLoad-/Evakuierungsgates bleiben bestehen, weiterer Lauf nötig.

- 02.12. [LH 46936379718](https://github.com/nauen/adventure_studio/actions/runs/46936379718/artifacts/15638097095) vollständiger Browser-Report passed=true, unverändert daraus gelinktes Spiel, native NPC-/Reward-/Repeat-/WrongItem-/Door-/Arrival-/Boundary-/ZPlane-Gates positiv. RED bei erster Perspektivprobe Y90 nach Beruhigung: Originalbild zeigt Ego X80,5/Y90,5 mit 284 schwarzen Pixeln; volle Silhouette 392 Pixel (X80,75/Y90,5), 108 andere Costume-Farben. Exportierter Lantern-Hintergrund ist über alle 144 spielbaren Zeilen im Streifen Welt-X44–115 identisch zum Referenzpixel X8. Probe misst daher vollständige Farbabweichung vom gleichen Wand-/Bodenzeilenpixel, prüft diese Voraussetzung am tatsächlichen Export und behält Mindestfläche >=300, Positionstoleranzen, Größenzuwachs und Rückkehr unverändert. Test mit farbigem Costume und getrenntem Boden. LH03–05 vollständige End-/SaveLoad-Abnahme noch offen.

- 02.12. ST01 / statischer Autoren- und Vertragsreview von #536: Der in 261dc11 eingeführte zweite Positionsspeicher überschreibt bei Story-Recompose auch eine bestätigte neue Story-Position. Das reguläre verknüpfte Positionswerkzeug würde deshalb am StatusPanel mit „Story-Position passt nicht zur nativen Objektgeometrie“ abbrechen. RED-Spezifikation [c89db81](https://github.com/nauen/adventure_studio/commit/c89db810252f04931051f3b5b358c1bc3c91aaba) prüft kanonische Story-Position (56,40), echte Positionsproposal, Bestätigung, Save/Reload und vollständige native Dokumentgleichheit bis auf die neue Position (72,40). Statt neuer Modellfelder steht die gewünschte Nachbarschaft in der regulären Story-Placement-Liste; die nur im ungemergten PR eingeführte authored_position-Erweiterung wird vor Integration zurückgenommen. Bestehende native-only Positionsbearbeitung, Exit-Positionen, Hintergrundmarkierung und native ST01-Messwerte bleiben erhalten; kein neues Datenformat auf main. Temporäre Diagnoseprojekte mit dem experimentellen Feld aus dem PR-Vorläufer müssen aus der Story neu erzeugt werden (alte Commits/Artefakte bleiben erhalten). RED/GREEN und Native-GREEN für diesen neuen Head offen; keine zusätzliche CI gestartet.

- 02.12. [Station 46941800670](https://github.com/nauen/adventure_studio/actions/runs/46941800670/artifacts/15639123957): tatsächliche Zeitfensterdauer 12,23 s, spätes Öffnen gesperrt, Abbruch/Reentry und erfolgreicher Retry nach 4,202 s. RED erst bei erneutem Start nach Erfolg; Original-PNG zeigt 780/784 grüne Idle-Pixel, 12 rote Vordergrundpixel, 1024 offene Hatch-Pixel, unverändertes Werkzeug (240). [Spezifikation 420d9cf](https://github.com/nauen/adventure_studio/commit/420d9cf7bf0bf44b398e4daf8ae3f433b878cac3), [Fix f6c9ca0](https://github.com/nauen/adventure_studio/commit/f6c9ca044eac4f7c9045e80dee104e8ba364b532): nahezu vollständiger zusammenhängender Idle-Kern (28×28, weniger als 40 fehlende Pixel) beweist Idle trotz kleiner konkurrierender Vordergrundfläche (<40); sonst alte Abwesenheitsprüfung. Negative Phasen, Hatch- und Inventarbedingungen unverändert. Native Bestätigung offen.

- 02.12. [Professor 46940260867](https://github.com/nauen/adventure_studio/actions/runs/46940260867/job/143672588085) auf Diagnose-Vorläufer vollständige unabhängige native Abnahme grün. [LH 46942577552](https://github.com/nauen/adventure_studio/actions/runs/46942577552/artifacts/15642020560) Browser grün, Perspektive 392→1040→1512→392, Verdeckung 652→0→596; RED beim Rückweg nach Schalterversuch. Original-PNG lamp-blocked misst Ego X172,5/Y100,5, tatsächlicher Schalter X224/Y100, Back4 X120/Y100; letztes Bild weiterhin LanternRoom mit Ego X119,5/Y102,5. Negativtest prüfte nur unveränderte Lampe nach festem 3s-Schlaf und konnte die vorherige Bewegung unterbrechen. [Spezifikation 20f7174](https://github.com/nauen/adventure_studio/commit/20f71745e7b2b321ebd5123fca7c5f3db36702ed), [Fix 80042f4](https://github.com/nauen/adventure_studio/commit/80042f4c3d8fef7641617a74ca6785bbf62b9adc): echte getrennte Push-Klicks, Schalterposition aus exportiertem Projekt, unveränderte Lampe erst nach beobachteter Zielannäherung und stabiler Messung als Negativgate anerkennen. Kein neuer Produktcode oder gelockertes Rückkehrgate; Ursache der fehlenden Raumtransition weiterhin Hypothese bis neuer Native-Lauf.

- 02.12. LH04: unabhängiger Akzeptanzverifier verlangt jetzt die gemessene Ego-Ankunft am Schalter aus dem tatsächlich exportierten LanternRoom (X-Toleranz 10, Y-Toleranz 8), nicht nur einen unveränderten Lampenzustand und die boolesche Erfolgsmeldung. [Spezifikation e0d0751](https://github.com/nauen/adventure_studio/commit/e0d0751de7b614cf9aca8ddb33ae1e6b764a58a4), [Korrektur 375d9d1](https://github.com/nauen/adventure_studio/commit/375d9d12927f412d31fef7832c13962e3672d5cc). Lokal tatsächlich ausgeführt: isolierte Python-Nachrechnung der neuen Prüfprädikate auf Original-PNG (172,5/100,5 wird gegen exportiertes Ziel 224/100 abgelehnt), 12 positive/negative isolierte Fälle erfolgreich, darunter fehlende/fehlerhafte Werte, NaN, Inf und Toleranzgrenzen. Station-Original-PNG ebenfalls gemessen (Idle 780, Active 0, Expired 12, HatchClosed 0, HatchOpen 1024, jeweilige zusammenhängende Komponenten gleich groß); nur Idle/Open akzeptiert, synthetischer konkurrierender 64-Pixel-Marker abgelehnt. Kein Lauf der vollständigen Unit-/Native-Suite in dieser Umgebung: kein ScummVM, kein Repository-Klon über lokales Netz. GitHub-API bestätigt weiterhin keine Run-ID zu den beiden Triggern ec1f4de/a3105d3, LH-Rerun 46942577552 queued auf altem SHA. Keine redundanten unveränderten Starts und kein Merge vor nachgewiesener vollständiger Abnahme.

- 02.12. [Vollregression 46948063904](https://github.com/nauen/adventure_studio/actions/runs/46948063904) und [46948068269](https://github.com/nauen/adventure_studio/actions/runs/46948068269) durch GitHub verzögert um 19:09 UTC gestartet; keine fehlenden Push-Events für diese Vorläufer mehr. Der Station-Job [143701684262](https://github.com/nauen/adventure_studio/actions/runs/46948063904/job/143701684262) erneut RED bei window-after-success-denied (Timeout 12,344s, Retry 4,274s). [Original-Artefakt 15641763904](https://github.com/nauen/adventure_studio/actions/runs/46948063904/artifacts/15641763904): 780 grüne und 56 rote Pixel, davon 52 am braunen Rand und nur vier im eigentlichen grünen 28×28-Kern, Hatch 1024 offen, Werkzeug 240. [Spezifikation 2e46fd8](https://github.com/nauen/adventure_studio/commit/2e46fd8972a3b497549d387f50c0278037e70d06), [Fix c654db9](https://github.com/nauen/adventure_studio/commit/c654db9dd1d2afd172b026ff92aa0381b225caf6): zusammenhängenden grünen Kern in seiner tatsächlichen Bildregion messen, nicht die roten Randpixel gegen einen pauschalen Grenzwert rechnen. Lokale isolierte Nachrechnung beider Original-PNGs: neuer Frame RED vor Änderung, GREEN nach Änderung, ausschließlich Idle/Open akzeptiert; synthetische gleich große falsch positionierte grüne Fläche (780 insgesamt, 626 im Kern) abgelehnt. Kein ausgeführter Repo-GREEN; neue native Station-Abnahme erforderlich. Andere Prüfbedingungen unverändert. 

- 02.12. [Station-Job 143701695803](https://github.com/nauen/adventure_studio/actions/runs/46948068269/job/143701695803) auf a3105d3 erneut RED bei window-after-success-denied. [Artefakt 15644686549](https://github.com/nauen/adventure_studio/actions/runs/46948068269/artifacts/15644686549): 708 grüne/92 rote Pixel, 68 rote im 28×28-Kern; 200 unveränderte braune Randpixel, 116 Abweichungen im gesamten Marker. Die Abweichungen sind zusammenhängend mit der außerhalb liegenden mehrfarbigen Ego-Silhouette einschließlich dunkler Pixel. [Spezifikation 86f594c](https://github.com/nauen/adventure_studio/commit/86f594c175f906e5cb51cb089151aeceb6dadb4f), [Fix e2d1285](https://github.com/nauen/adventure_studio/commit/e2d1285e73f3e8b0274529ecf522d59cee91736d): zusätzlicher räumlicher Nachweis (mindestens 512 tatsächlich passende Kernpixel, 120 Randpixel, jede überdeckende Abweichungskomponente mit dunkler Silhouette außerhalb des Markers verbunden); keine globale Erhöhung der erlaubten roten Pixel. Lokale isolierte Ausführung der neuen Funktion auf drei Original-PNGs erfolgreich (12/60/116 überdeckte Pixel erkannt), synthetisch getrennte Störfläche abgelehnt, verbundene Fläche 124 erkannt, zusätzlicher getrennter Konflikt abgelehnt. Nicht die gesamte Repo-Suite ausgeführt; native CI für neuen SHA erforderlich. Chrome-Dialog-Job 143701683206 auf ec1f4de jetzt GREEN; Professor ebenfalls GREEN. Gezielter Station/Core-Run 46951697796 auf c654db9 und Vollregression 46951232558 auf bc682d55 noch aktiv; diese enthalten noch nicht e2d1285.

- 02.12. [LH-Job 143701695601](https://github.com/nauen/adventure_studio/actions/runs/46948068269/job/143701695601) auf a3105d3 bestätigt 80042f4: Ego am Schalter (223,5/102,5), Rückweg erfolgreich, falsches Fuse-/Rezept-Use abgewiesen, native Save/Load-Rezeptreihenfolgen beide mit gleicher Inventarfolge [0,0,240,240,240]. Neuer RED erst bei Native NPC binding was not preserved on return. [Originalartefakt 15644913728](https://github.com/nauen/adventure_studio/actions/runs/46948068269/artifacts/15644913728): Actor 1924 Körperpixel, 128 violette Pixel bei X386..397/Y456..471 am Verbmenü-Rand; ehemalige Story-NPC-Rechteckposition X562..593/Y404..435 enthält keine Marker-Pixel. [Test 3e0db52](https://github.com/nauen/adventure_studio/commit/3e0db52fe94b20b94f45f51bfc8fb6685cef7ad5), [Fix 6f2c8cc](https://github.com/nauen/adventure_studio/commit/6f2c8cc1713f58faa9d4c3f4bb0e240164091dd9): tatsächliches altes Objektrechteck aus exportierter Geometrie und gemessenem geschlossenem/offenem Door-Farbrand bestimmen, bei fehlendem/eingeschränktem Anker fehlschlagen. Anfangs- und Rückkehrkontrolle auf LH begrenzt, NPC-Körpergrenze und initiale negative Talk-Kontrolle unverändert. Isolierte lokale Nachrechnung Original-PNGs 0→0 und 128→0; fünf synthetische Checks bestanden (zwei Kamerapositionen, tatsächlicher Platzhalter jeweils 1024 Pixel, fehlender Anker RED). Vollständiger nativer LH-Lauf noch erforderlich. Erste Vollregression 46948063904 abgeschlossen: 18/20 grün, nur LH und ST auf Vorgängerständen RED.

- 02.12. [Station-Job 143721808845](https://github.com/nauen/adventure_studio/actions/runs/46953679260/job/143721808845) auf 0b76cc5 bestätigt e2d1285: Zeitfenster 12,292s, Retry 4,239s, erneuter Start nach Erfolg abgewiesen, Hatch nach Raumwechsel weiterhin offen. Neuer RED erst bei evacuation-normal-ready. [Artefakt 15645836654](https://github.com/nauen/adventure_studio/actions/runs/46953679260/artifacts/15645836654): Kamera 160, Pilot 1136 Körperpixel bei X106,25, Panel geschlossen 784, Hatch offen 1024, Idle 784, Werkzeug 240; 16 Signal-Farbpixel ausschließlich beim entfernten Ego X298..325, Pilot-Körper X386..423. [Test 6786dc6](https://github.com/nauen/adventure_studio/commit/6786dc6487888f9486c6e51b7441871b3a462f4f), [Fix 5efb189](https://github.com/nauen/adventure_studio/commit/5efb189ddfa6d6b1df78d0007c3f24468ceb5847): Signal im horizontalen 48-Pixel-Umfeld des größten Pilot-Körperfarbkomponenten-Zentrums messen, nicht im ganzen Raum; bisherige Gesten-/Positions-/Kamera-/Audio-Grenzen unverändert. Isolierte lokale Nachrechnung Original-PNG 16→0, synthetischer stehender Pilot 0, Signalpose 280 trotz 16 entfernter Ego-Pixel. Noch keine vollständige native Bestätigung.

- 02.12. [Station-Job 143730583673](https://github.com/nauen/adventure_studio/actions/runs/46956064032/job/143730583673) auf 62b5fcd RED bei launch-before-window-denied (vor Evakuierungsprüfung). [Artefakt 15647286660](https://github.com/nauen/adventure_studio/actions/runs/46956064032/artifacts/15647286660): Timer idle 784, Luke geschlossen 692, offene Farbpixel 16 (größte Komponente 12), 184 braune Randpixel. Ego verdeckt die obere rechte Ecke der geschlossenen Luke. Regression [d0486ac](https://github.com/nauen/adventure_studio/commit/d0486ac5d357e8e80cbec5d726fe34a9cf94f18b), Fix [4144ebf](https://github.com/nauen/adventure_studio/commit/4144ebf3b3ab195f55b6dbce4bd06b10d681c427): vorhandenen räumlichen Nachweis für geschlossenes Timer-Artwork auch auf das gleichartige Hatch-Artwork anwenden. Keine Änderung der offenen Hatch-Prüfung oder der Gameplay-Gates. Lokale isolierte Ausführung der neuen Messfunktion: Original 148 überdeckte Pixel, synthetisch verbundene Überdeckung 140, getrennte Konflikte und vollständig offene Luke liefern 0. Core auf 62b5fcd GREEN (748 Tests inkl. 2 Skips), Professor GREEN; Chrome Dialog und Objekte auf cf1df45 GREEN. Nativer Nachweis auf neuem SHA erforderlich.

- 02.12. [LH-Job 143727141994](https://github.com/nauen/adventure_studio/actions/runs/46955125923/job/143727141994) auf d16617e bestätigt 6f2c8cc: alter Marker 0, Actor 1924, prelight-Dialog, Sicherung und Verbrauch des Fuse, Power und Lamp-Persistenz GREEN; sichtbare echte Schlusszeile „Das Leuchtfeuer brennt wieder!“ im [Artefakt 15647072732](https://github.com/nauen/adventure_studio/actions/runs/46955125923/artifacts/15647072732), Test RED erst ScummVM exited during uninterrupted-harbor-success-caption. Ursache: generischer Textausschnitt bis Y344 erfasst nur zwei der vier Begrüßungszeilen (1844 Pixel) und beide Schlusszeilen (1688, 91,5 % statt <85 %); LH-spezifischer Ausschnitt bis Y400 erfasst vier Zeilen (3240) und Schluss (1696, 52,3 %). Dismissed-Delta 8 (<10), bestehende Inventar- und Tür-Prüfung bleibt erfüllt. [Regression b982e58](https://github.com/nauen/adventure_studio/commit/b982e58be2cade2feeed3b9ba8b34049896cb7d7), [Fix d689731](https://github.com/nauen/adventure_studio/commit/d68973194c4d9808a675cb80e708f08258b2916f): LH-spezifische vollständige Texthöhe, unveränderte Kürze-, Differenz-, Überlappungs-, Inventar- und Exit-Gates, andere Dialoge behalten Y344. Lokale isolierte Nachrechnung der Original-PNGs erfolgreich; native zweite Replay-Abnahme noch erforderlich. Vorgänger-Vollregression 46951232558 abgeschlossen 18/20 GREEN (Chrome Dialog/Objekte/Routing, Professor und Geometrie GREEN); Station/Core 46959597755 mit 4144ebf läuft.

- 02.12. [Station-Job 143743533346](https://github.com/nauen/adventure_studio/actions/runs/46959597755/job/143743533346) auf 5312e2c bestätigt 4144ebf und 5efb189: alle negativen Timer-/Launch-Gates, offene Luke nach Raumwechsel, Evakuierungsstart und sichtbare Geste GREEN. Neuer RED bei evacuation-normal: missing gesture, Escape or completed cutscene. [Artefakt 15649780429](https://github.com/nauen/adventure_studio/actions/runs/46959597755/artifacts/15649780429), 240 Frames: Kamera 480, Pilot 503,75, 280 Signalpixel ab 4,393s bis 10,470s, danach Kamera 160/Pilot 218,25/Signal 0; fertiges Panel 580 Pixel (548 zusammenhängend + 32 rechts), alte Abdeckung 0. Der Bulkhead und Ego verdecken die restlichen Pixel. [Test de7386b](https://github.com/nauen/adventure_studio/commit/de7386b7211d8520a4f296b997c152d9d578ac2a), [Fix fc26001](https://github.com/nauen/adventure_studio/commit/fc2600186ed79b66d92de1f1a07c827b04400261): räumlich zusammenhängende Mehrheit (>=512 von 1024) des vollständigen Ready-Artworks statt globaler >=900 Pixel, alter Zustand weiterhin <10. Gleiche Prüfung beim Startabschluss; Kamera-/Pilot-/Signal-/Escape-/Audio-/Save-/Exit-Gates unverändert. Isolierte lokale Nachrechnung Original fertig (580,548,0) GREEN, Original geschlossen RED, synthetische gleiche Fläche GREEN, zusätzliche alte Farbe und fragmentierte Mehrheit RED. Vollständiges normales und Escape-Replay noch nicht bestätigt.

- 02.12. [Station-Job 143749993442](https://github.com/nauen/adventure_studio/actions/runs/46961361875/job/143749993442) auf 6ab219b bestätigt fc26001: normaler Evakuierungsabschluss bei 13,19s, Kamera 160/Pilot 218,25/Signal 0/Ready-Komponente 548/alte Abdeckung 0; VOC- und MIDI-Phasen hörbar. RED erst „cutscene audio or final state did not settle“. [Artefakt 15648159032](https://github.com/nauen/adventure_studio/actions/runs/46961361875/artifacts/15648159032): Abschluss/quiet-start/quiet-end PNG pixelidentisch, PCM-Aktivität nach Abschluss fällt von ca. 0,807 über 0,549 auf 0,221 (letzte 8192-Byte-Blöcke); Befund spricht für ausklingenden FluidSynth-Release/Nachhall, nicht nachgewiesenen Gameplay-Fehler. [Test 82f6cf8](https://github.com/nauen/adventure_studio/commit/82f6cf88f64437a68a4ca2beddbb9416ca1c65bc), [Fix a066586](https://github.com/nauen/adventure_studio/commit/a0665867ad4e448ef7a1ed4bb85baad06d7bc074): maximal sechs vollständige Zwei-Sekunden-Intervalle nach bisheriger Anfangsruhe, unveränderte Lautlosigkeitsgrenze baseline+0,02 und fertiger Zustand vor/nach jeder Messung, Rohdatenoffsets und Peak-Trace auch bei Fehler. Lokale isolierte Funktionsprüfung: abklingendes Audio akzeptiert, Dauerton und Zustandsverlust abgelehnt. Kein Beweis der tatsächlichen Stille bis neuer nativer Run. Core auf 6ab219b GREEN (751 Tests inkl. 2 Skips); Vollregression 46956064032 abgeschlossen 18/20 GREEN.

- 02.12. [R06-Job 143749993446](https://github.com/nauen/adventure_studio/actions/runs/46961361875/job/143749993446) RED in verify_native_rendezvous_release nach erfolgreicher Kamera-Reacquisition und manuellem Pan-Tour-Nachweis. [Originalartefakt 15650850443](https://github.com/nauen/adventure_studio/actions/runs/46961361875/artifacts/15650850443): unabhängige Messung der 300 transparenten Frames mit den bestehenden Lane-/Sky-Farben zeigt A von X530 nach X468 (fehlende Zwischenbilder, Delta 62 >55), dann X436/404/395; nur 73 statt 90 nachweisbare World-Pixel der Ankunft. A-Abgang 395→260, B-Ankunft 254→395 und B-Abgang 395→545, Kamera 392→480 sichtbar. [Test cfd333e](https://github.com/nauen/adventure_studio/commit/cfd333e7e9f085c4776d50ebc569be4e10f92346), [Fix 72f6071](https://github.com/nauen/adventure_studio/commit/72f607160030c86224371549d187ee2f9c385557): Kamera-Resume-Aufnahme analog Rendezvous/Release 480 Frames, 0,02s statt 300/0,07s. Keine Änderung der nativen Aktionen, der Bewegungs-/Kamera-/Maskengrenzen. Lokale Rekonstruktion der vorhandenen Aufnahme bestätigt Lücke, neue dichte native Aufnahme erforderlich. PF auf 6ab219b erneut GREEN.


- 02.12. [LH-Browser/Native 143749993075](https://github.com/nauen/adventure_studio/actions/runs/46961361875/job/143749993075): Chrome-Export und ununterbrochenes natives Ende (Exit 0) erfolgreich; nach Save/Load ursprünglicher Dialog (Overlap 1,0), Lichtzustand zurückgesetzt und erneut schaltbar. RED erst beim geladenen Abschlussdialog. [Originalartefakt 15651135952](https://github.com/nauen/adventure_studio/actions/runs/46961361875/artifacts/15651135952): der voreilig akzeptierte Harbor-Screenshot zeigt noch violette Workshop-Ränder des Raumübergangs; zusammenhängende NPC-Körperfarbe 872 Pixel statt 1924 in drei vollständigen Harbor-Aufnahmen, bisherige Mindestanforderung 1200 unverändert. [RED-Spezifikation 3364363](https://github.com/nauen/adventure_studio/commit/3364363323b6711bb4195a3edf7a0a78accb2441), [Fix 2f1339b](https://github.com/nauen/adventure_studio/commit/2f1339b6712303cdf11d1c545cc208ac68ed495d): alle drei Rückkehrdialog-Gates (inkl. beider Endreplays) warten auf bisherigen Hafen-/Inventarzustand plus eindeutige sichtbare Actor-Komponente, bevor Baseline und Klick ermittelt werden. Test prüft Teilbild, vollständigen Actor und mehrdeutige Farbkomponenten. Isolierte Nachmessung der Originalbilder und Diff-Review erfolgt; neuer Test und native Wiederholung nicht ausgeführt. Kein Produktcode oder abgesenktes Abnahmekriterium, kein Merge vor vollständiger Abnahme.

- 02.12. [Station-Recheck 143758542947](https://github.com/nauen/adventure_studio/actions/runs/46963693236/job/143758542947) auf 8e6f409 weiterhin RED, jetzt unerwarteter Interpreter-Exit während einer Window-State-Wartephase nach normaler Evakuierung. [Artefakt 15651951249](https://github.com/nauen/adventure_studio/actions/runs/46963693236/artifacts/15651951249) gesichert; genauer Exit-Auslöser noch nicht geklärt. Keine Wiederholung oder Änderung der ST-Gates als Teil des LH-Fixes. PF, Core, Chrome-Routing/Dialog, Inventory, Language, Font, Actors, Story und Mask auf 6ab219b erfolgreich; weitere Jobs noch offen. Einzelne grüne Pfade sind keine Gesamtfreigabe.


- 02.12. Nutzerauftrag 21:48 MEZ: fehlende/rote Actions-Abnahmen jetzt aktiv auslösen und auswerten. Letzte fünf main-Merges per API geprüft: e95debf8 [Vollregression 46724011474](https://github.com/nauen/adventure_studio/actions/runs/46724011474) 14/20 grün, zweiter Versuch weiterhin rot; erneute Ausführung der sechs fehlgeschlagenen Jobs per Actions-API angenommen (Attempt 3). 0a9878a, 082a2a1, 9f80fb8, 0ab2fde ohne eigenen Run; kumulativer neuer kombinierter Kandidat wird vollständig geprüft, historische Einzelläufe nicht als grün behauptet. [LH/Core 46966241233](https://github.com/nauen/adventure_studio/actions/runs/46966241233) auf aba861c (nur Diagnose-Workflow-Diff) Core grün, LH noch im Browser. [R06/Core 46964888328](https://github.com/nauen/adventure_studio/actions/runs/46964888328) Core grün, Native offen.

- ST04/ST05: Originalartefakt 15651951249 bestätigt normalen Abschluss der Evakuierungssequenz und Audio-Ruhe (Baseline 0,202393, final 0,201904; beide Phasen hörbar). Prozess endet erst während der Prüfung des Launch-Dialogs; letzte Aufnahme schwarz, kein Crash im Engine-Log, tatsächlicher Exit-Code und Text nicht belegt. Exportiertes Airlock-Projekt hat NPC-Sprechfarbe Palette[15]=(117,130,149), Probe erwartete nur Schwarz; bereits dokumentierter v6-initActor-Vertrag (LH/PF). [Test 53e49a1](https://github.com/nauen/adventure_studio/commit/53e49a146077b3a55f8fb4e1b4d717066ba0e966), [Fix 0051e52](https://github.com/nauen/adventure_studio/commit/0051e522a65e32998fe3ec2a8addce5556e11b88): CLI erhält dasselbe exportierte project.json, misst Palette[15] im Sprechbereich bis Y400, schließt Launch-Artwork aus und erhält transiente Abschlussframes. Launch-/Inventar-/Zeit-/Audio-/Exit-Gates unverändert. Hypothese zur letzten Ursache, neue Native-Evidenz erforderlich.

- R06 [Geometry-Clipping 143749993047](https://github.com/nauen/adventure_studio/actions/runs/46961361875/job/143749993047): [Originalartefakt 15650681720](https://github.com/nauen/adventure_studio/actions/runs/46961361875/artifacts/15650681720) zeigt masked R (1,021–11,375s), L (11,515–27,307s), R (27,443s), transparent R (1,035–13,0s), L (13,136–35,004s); Beobachtung endet vor zweitem Wechsel. [Fix 5be7cb1](https://github.com/nauen/adventure_studio/commit/5be7cb1e18f12754657e2744e4a674f751a52a5a): begrenztes Beobachtungsfenster 75s statt 35s, bestehende Prüfung zweier echter Wechsel, Pixelgrenzen, Idle-Kontrolle und native Transferschritte unverändert; vorhandener Core-Test prüft weiterhin, dass nur ein Wechsel nicht genügt. Ursache der langsamen Animation nicht abschließend belegt. Kein Produktcode geändert, neue echte Abnahme erforderlich.


- 02.12. [R06/Core 46964888328](https://github.com/nauen/adventure_studio/actions/runs/46964888328) vollständig GREEN auf 05396b0 (Produktkandidat 8813bd0, nur Trigger-Diff). [Job 143762924017](https://github.com/nauen/adventure_studio/actions/runs/46964888328/job/143762924017) bestätigt Rendezvous, Stillstand, A-/B-Abgang sowie Kamera-Resume nach scripted meeting inspection. [Native Camera-Resume-Evidenz](https://github.com/nauen/adventure_studio/actions/runs/46964888328/artifacts/15653636915). Fix 72f6071 damit für dieses Gate nativ bestätigt, keine vollständige Matrix-/Gesamtfreigabe. Neuer kombinierter Kandidat 059db9b, Trigger cccbf36 nur Workflow-Diff, [Vollregression 46968475873](https://github.com/nauen/adventure_studio/actions/runs/46968475873) bestätigt (20 Jobs, 11 in_progress und 9 queued bei Abfrage). Aktueller main-Attempt 3 erreicht Station RED bereits service-ready auf alter Revision; neue NPC-COST-Rollen im Kandidaten, nicht auf main. LH 46966241233 Core grün, Browser läuft. Bestehende stündliche CI-Nachverfolgung auf den aktuellen kombinierten Run und offene Gates aktualisiert.

- 02.12. [LH/Core 46966241233](https://github.com/nauen/adventure_studio/actions/runs/46966241233) vollständig GREEN, einschließlich [LH-Browser/Native 143767849042](https://github.com/nauen/adventure_studio/actions/runs/46966241233/job/143767849042) und [Originalartefakt 15653209969](https://github.com/nauen/adventure_studio/actions/runs/46966241233/artifacts/15653209969). Fix 2f1339b nativ bestätigt, kein Gesamtmerge vor übrigen Gates.
- 02.12. [ST01–ST05 143776067215](https://github.com/nauen/adventure_studio/actions/runs/46968475873/job/143776067215) RED auf cccbf36. [Originalartefakt 15654547766](https://github.com/nauen/adventure_studio/actions/runs/46968475873/artifacts/15654547766), normal-launch-consequence-trace-013 bis -023: vollständiger Pilot-Text „Station 7 wurde erfolgreich evakuiert.“ sichtbar; 2060 neue Glyphenpixel außerhalb der Launch-Anzeige, 544 zusammenhängende magentafarbene Launch-Pixel, keine geschlossene grüne Anzeige, 160 Glyphen- und 292 direkt angrenzende Outline-Pixel im Marker (2x-Skala), 28 Ego-Pixel. Alte 900 sichtbare Pixel deshalb unmöglich, obwohl das Launch-Artwork nachweislich freigelegt ist. [Test d191092](https://github.com/nauen/adventure_studio/commit/d191092f9b3763b094c8bcce2e062749fc03c91e), [Fix b8a95c5](https://github.com/nauen/adventure_studio/commit/b8a95c5403b99b78700eb7d853c93e71ab71d0c7): unveränderte 900-Pixel-Schwelle bei unbedecktem Marker; bei Textüberdeckung nur neue native Glyphen und unmittelbar (max. 2 Bildschirm-Pixel) angrenzende Outline in tatsächlicher Projektpalette anrechnen, dazu mindestens 512 zusammenhängende tatsächlich sichtbare Launch-Pixel und geschlossene Anzeige <10. Summe im Originalframe 996. Isolierte Nachmessung der fünf Originalbilder bestätigt nur -013/-023; vor Launch, geschlossen mit Textfragment und schwarzes Schlussbild abgelehnt. Kein Produktcode geändert; Exit-Code 0, zweiter Replay, Textübereinstimmung, Save-/Inventar-/Audio-/Zeit-/Masken-Gates bleiben Pflicht. Neuer Core-/Native-Test erforderlich.


- LH-Browser-Abnahme: tatsächliches RED im [Job 142616148307](https://github.com/nauen/adventure_studio/actions/runs/46639941478/job/142616148307) auf Produktstand 9f80fb8: Ego-Kameravorschau im DOM vorhanden, aber lazy geladen und unsichtbar. Der Browser-Replay scrollt nun vor jeder positiven Bildsichtbarkeitsprüfung den Gradio-Bildblock in den Viewport; echte Bildsichtbarkeit, Pixelmaße, Koordinaten und sämtliche Gameplay-Gates bleiben unverändert. Ursache als Lazy-Load-Hypothese, GREEN noch offen. Nutzerauftrag 01.12.: zusätzliche manuelle Regression und gezielte Wiederholung ausdrücklich autorisiert; [Vollregression 46642198927](https://github.com/nauen/adventure_studio/actions/runs/46642198927) prüft 082a2a1 einschließlich IM01. Diagnosebranch enthält nur einmaligen Trigger, nicht nach main übernehmen.

- LH/R06: [Recheck 46642624818](https://github.com/nauen/adventure_studio/actions/runs/46642624818) überwindet die Kameravorschau und erreicht den Raum-Z-Masken-Editor. Dort verschwindet ein neu angelegter Entwurf vor dem ersten Pinsel-Klick. Mehrere unabhängige Change-Handler können identische Auswahlstände neu laden. Produktfix serialisiert Maskeneditor-Ereignisse und ignoriert doppelte Refreshs für denselben Projektinhalt, Raum und Ebene; echte Wechsel und expliziter Reset laden weiterhin die gespeicherte Maske. Deterministische RED-Spezifikation 8c9a3dc, native Bestätigung offen.

- [Routing RED 142642381506](https://github.com/nauen/adventure_studio/actions/runs/46647455474/job/142642381506), [Exportartefakt](https://github.com/nauen/adventure_studio/actions/runs/46647455474/artifacts/15487889938): alle drei Walkboxen korrekt, aber gespeicherte BOXM-Matrix isoliert alle Boxen statt Kante 1-2 zu erhalten. Konkrete Refresh-Hypothese: zwei unabhängige Handler überschreiben den noch nicht gespeicherten Verbindungstext. BOXM-Refresh dedupliziert vollständigen Projekt-/Raumkontext, coalesced Gradio-Events, serialisiert mit Save; echte Änderungen laden neu. Raum-Z-Masken-Refresh ebenfalls coalesced. Actor-Auswahl-Refresh validiert gelieferte Werte gegen das Projekt statt gegen veraltete Dropdown-Choices; keine Änderung an mutierenden Handlern. Browser-Sync behält Status-Gate, erhält 60s Klickbudget. Deterministische Spezifikation 6763eca; Browser-/Native-Bestätigung ausstehend.

- [Routing-Recheck 46648974317](https://github.com/nauen/adventure_studio/actions/runs/46648974317/job/142647690089) trotz erfolgreicher deterministischer Refresh-Tests erneut rot: Artefakt 15488878303 enthält isolierte Matrix. Der vorherige Duplikat-Schutz allein genügt nicht. Walkbox- und BOXM-Save liefern nun abhängiges Routing-Formular, geladenen Kontext und Status gemeinsam statt erst durch nachgelagerten Refresh; explizite Verbindung steht im tatsächlichen Speicherbericht. Browser-RED-Spezifikation b8151af prüft zusätzlich den Zwischenexport mit zwei verbundenen Boxen und frischen Download nach der dritten Box; bestehende Matrix-Gates bleiben. Browser-Bestätigung offen.

- [LH-Recheck 46648905745](https://github.com/nauen/adventure_studio/actions/runs/46648905745): vollständige visuelle Z-Maskenmalerei und Speichern erstmals erreicht, danach tatsächlicher Save-Bericht "Walkbox 1 verwendet Z-Ebene 0" statt 1. Walkbox-Maskenform aktualisiert nur bei geänderter Projektidentität, Raum, Box oder gespeicherter Zuordnung; das Anlegen der Raum-Z-Maske allein darf den Entwurf nicht auf 0 setzen. Coalesced Refresh/Save in einer Queue. [Studio-Dialog-Recheck 46648974317](https://github.com/nauen/adventure_studio/actions/runs/46648974317/job/142647690669) erreicht beide PNG-Posen, scheitert nach Speichern der zweiten Pose auf gesture; Pose-Save liefert jetzt tatsächliche Animation im Bericht und aktualisiert zugehörige Auswahl/Vorschau atomar. Spezifikationen d2d6250. Browser-Bestätigung offen.

- [Studio-Atomic-Recheck 46651897041](https://github.com/nauen/adventure_studio/actions/runs/46651897041): Routing passiert den expliziten Zwei-Boxen-Zwischenexport und die dritte Box, danach weitere Kanten/Matrix- und Gate-Gates bis zum ersten Bildklick im zweiten Raum (Zeile 351; Eckpunktfeld bleibt leer). Walkbox-Geometrie-Refresh dedupliziert gespeicherten Kontext; Bildklick/Reset/Undo und Save verwenden gemeinsame Queue, Save liefert Geometrie-Kontext mit. [Dialog-Shard](https://github.com/nauen/adventure_studio/actions/runs/46651897041/job/142657990422) passiert Sprechposen und mehrere Export/Reimport-Gates bis zur Dateiwechselliste nach richtungsspezifischem Speichern (Zeile 525); aktualisierte Liste und Sitzung werden nun in derselben Save-Antwort geliefert. [Objekt-Shard](https://github.com/nauen/adventure_studio/actions/runs/46648974317/job/142647690645): vorhandenes lazy img hidden; Browser scrollt vor positiver Sichtbarkeitsprüfung, Pixel-/Speicher-Gates unverändert. Spezifikation f8a0a1c; neue Browser-Bestätigung offen.

- [Studio-Geometry-Recheck 46654362506](https://github.com/nauen/adventure_studio/actions/runs/46654362506): BOXM weiterhin RED beim ersten visuellen Cellar-Eckpunkt, Objekt-Shard erreicht erstmals visuellen IM03/ZP04-Save, danach Pixel-Gate RED (erwartet 9 Pixel, [Export](https://github.com/nauen/adventure_studio/actions/runs/46654362506/artifacts/15491209534) enthält exakt vier Pixel (14,14),(15,14),(14,15),(15,15) statt Mitte (8,8)). Beide Browser-Skripte verwendeten noch eine unbeschränkte Upscaling-Formel. Wiederverwendung des bestehenden, getesteten Gradio-Scale-down-Helfers aus LH (#529); echte Mausklicks und alle Pixel-/Speicher-Gates bleiben. LH 46654362506 erreicht Kameraschwenk, dort Wert noch 208 statt 460; gemeinsamer COST/Studio-Run 46656619598 läuft. Neue Browser-Bestätigung offen.

- [Dialog-Recheck 46654362506](https://github.com/nauen/adventure_studio/actions/runs/46654362506/job/142666710153): frühere Dateiwechselliste passiert, weitere PNG-, Isolations-, Stapel-/Sprite-Sheet-Gates bis Zeile 1241; Abschlussgalerie bleibt 8 statt 17 nach Import. Keine Exception im Gradio-Log. Stapel-Save liefert tatsächliche persistierte Abschlussframe-Anzahl, Galerie und Auswahl gemeinsam; Refresh coalesced und serialisiert. Browser-Spezifikation 657e29a verlangt expliziten Save-Bericht mit 17 Frames, behält Galerie- und Export-Gates. Native Bestätigung offen.

- [Studio-Scaled-Click-Recheck 46657591121](https://github.com/nauen/adventure_studio/actions/runs/46657591121): BOXM und Objektmasken erreichen weitere unabhängige Browser-Spezifikationen. Tatsächliches RED in Raumhintergrund-Test (Hotspot-Klick X559 statt X480) durch dieselbe veraltete Scale-up-Formel; vorhandener Gradio-Scale-down-Helfer für alle drei Raumhintergrund-Klicks und die folgende Z-Maskenmalerei wiederverwendet. Z-Plane-Shard meldet Walkbox 2 Z-Ebene 0 statt 1: vorherige 0 ist kein Beleg, dass der neue Boxkontext geladen ist. Sichtbarer geladener Raum/Box-Kontext, Stale-Guard und atomarer Save-Refresh; Browser wartet auf tatsächlichen Kontext, bestehende Persistenz-/Export-Gates bleiben. LH ebenfalls auf exakten Kontext synchronisiert. Neuer manueller Volltest ausdrücklich beauftragt. GREEN offen.

- [Dialog-RED 46658098498](https://github.com/nauen/adventure_studio/actions/runs/46658098498/job/142679919898): der 17-Frame-Abschlussimport und die folgenden Dialogschritte werden passiert; nach Indexwechsel wird Walkbox 1 statt 2 gespeichert. Analog zur Maskenzuordnung sichtbarer geladener Raum/Box-Kontext und Stale-Guard auch für Geometrie, atomarer Save-Refresh, alle fünf betroffenen Browser-Skripte warten auf den tatsächlichen Kontext vor der jeweiligen Eingabe. Bestehende BOXD/BOXM-, Pixel- und Persistenzanforderungen bleiben bestehen. Native/Browser-GREEN offen.

- [Kombinierter Recheck 46664193178](https://github.com/nauen/adventure_studio/actions/runs/46664193178): Lighthouse-Browser-RED; Fehler-Screenshot-Timeout verdeckte die ursprüngliche Exception. Im Artefakt [15496363524](https://github.com/nauen/adventure_studio/actions/runs/46664193178/artifacts/15496363524) alte Story-Dropdownwerte Key/OpenCellar nach neuem Projekt. Programmgesteuerte Selector-Updates liefern die zugehörigen Felder bereits atomar; redundante .change-Ereignisse dieser vollständig gelieferten Felder auf Benutzer-.input begrenzt. Originaltraceback künftig im Report, Screenshot best effort. [Vorläufer 46662043233](https://github.com/nauen/adventure_studio/actions/runs/46662043233): 730 Unit-Tests grün; LH Kameraziel blieb X208 statt X460, Dialogvorlage blieb Speak statt Speak, SpeakAlt. Bewegungsvorschau mit gemeinsamem always_last-Event und sichtbarem Kontext, gemeinsamer Serialisierung mit Bildklick. Uniformer Sprechfolgen-/Vorlagensave aktualisiert gespeicherten Zustand, Session-Entwurf und sichtbare Felder zusammen; unabhängige Zeilenentwürfe erhalten. Native/Browser-GREEN des neuesten Stands offen. Keine Gate-Abschwächung.

- [Studio-Dialog-RED 46666382208](https://github.com/nauen/adventure_studio/actions/runs/46666382208/job/142709352381): die Vorlagenübernahme erreicht jetzt Speak, SpeakAlt, aber die direkt anschließende neue Eingabe wird wieder durch die gespeicherte Folge ersetzt. Nach atomarem Save erneutes native_state.change durfte weiterhin das Textfeld überschreiben. Autoritative gespeicherte Folge bei Projekt-/Zeilen-/Richtungswechsel zusammen mit sichtbarer Auswahl aktualisieren; wenn dieselbe geladene Zeile/Richtung und dieselbe gespeicherte Folge vorliegen, Projektrefresh überspringt das aktive Entwurfsfeld. Separate Baseline-Writer entfernt, Selektionsereignisse serialisiert. Deterministischer Test für unveränderten Kontext sowie geänderte Folge/Zeile/Richtung/Projekt. Keine native Editor-GREEN-Aussage vor Lauf.

- 02.12.: [Studio-Dialog 46668918662](https://github.com/nauen/adventure_studio/actions/runs/46668918662/job/142718433385) und Core grün. [LH 46666382208](https://github.com/nauen/adventure_studio/actions/runs/46666382208/job/142709347234) erreicht die zweite BOXM-Bildauswahl, dann RED: zweites Feld leer. Bildklick und Auswahlvorschau nun atomar in derselben Box-Routen-Queue, kein programmatisch ausgelöster redundanter Preview-Writer durch Dropdown-Werte; Browser wartet auf tatsächliche Auswahl und geladenes neues Bild. [Objects 142709352422](https://github.com/nauen/adventure_studio/actions/runs/46666382208/job/142709352422) erwartete fälschlich Keine statt nichtverbrauchender Use-Regeln; Browser prüft exakte vollständige Zusammenfassung vor/nach gezieltem Verbrauch und identischen JSON-Roundtrip. [Routing 142709352567](https://github.com/nauen/adventure_studio/actions/runs/46666382208/job/142709352567) SCAL-Erstexport erfolgreich, Reload-Dateieingabe fehlte bei belegter Gradio File-Komponente; explizit Clear vor erneutem Upload. Neuer Recheck nötig, keine Gate-Abschwächung.

- 02.12. [Studio-Dialog 46936379718](https://github.com/nauen/adventure_studio/actions/runs/46936379718/job/143659048610) kommt bis zur grafischen Timeline nach erfolgreicher Vorlagen-/Entwurfs-/Richtungsbearbeitung, RED bei erstem Anhängen (Zeile 648, SpeakAlt, Speak statt SpeakAlt, Speak, SpeakAlt). Die Timeline speicherte bisher nur das native Projekt; erst ein nachgelagerter State-Refresh aktualisierte die Sprechfolge und konnte den alten Session-Entwurf anzeigen. Timeline speichert jetzt in derselben serialisierten Dialog-Queue zusammen mit aktueller gespeicherter Folge, Session-Ziel und sichtbaren Dialogfeldern; andere Zeilen/Richtungsentwürfe erhalten. Browser prüft den gespeicherten Status auch nach Anhängen und Verschieben. GREEN erneut offen.
 
- 02.12. [SCAL 46936379718](https://github.com/nauen/adventure_studio/actions/runs/46936379718/job/143659048951): erster Datei-Reload, reduzierte Boxzuordnung und exakter Export (Box 2 ohne Slot, Maßstab 255, unveränderte BOXM/SCAL-Ressourcen) erreicht. RED erst dritter Upload Zeile 114: weiterhin belegte Gradio File-Komponente. Ein gemeinsamer Open-Project-Helper räumt die belegte Datei über den echten Clear-Button vor jedem Upload; alle Roundtrip-Prüfungen unverändert, erneute Abnahme offen.

- 02.12. [Studio-Routing 46941036867](https://github.com/nauen/adventure_studio/actions/runs/46941036867) grün, [Studio-Dialog 46940776390](https://github.com/nauen/adventure_studio/actions/runs/46940776390/job/143674418505) nach Timeline-Korrektur RED beim Wiederöffnen der Sprechphase: 1 statt 12. Phasen- und Abschlussfelder sind jetzt an gespeicherten Zeilenkontext gebunden und in gemeinsamer Dialogqueue gespeichert; unveränderte Kontext-Refreshes überschreiben keine laufende Eingabe, stale Formulare werden abgewiesen. Gespeicherte Werte sind direkt sichtbar und werden im Chrome-Replay geprüft ([Spezifikation 6ee556b](https://github.com/nauen/adventure_studio/commit/6ee556b346b7dfb39996c113bb178bacd1548a24), [Fix d1bd3d6](https://github.com/nauen/adventure_studio/commit/d1bd3d6375f15e13dc449db53e80bbab683d1be9)). Neuer gemeinsamer Volltest ausdrücklich angefordert; kein vollständiger Nachweis auf neuem Head.

- 02.12. [Chrome-Objektjob 143701695656](https://github.com/nauen/adventure_studio/actions/runs/46948068269/job/143701695656) RED nach erfolgreichem erstem IM01-Export: beim zweiten Reimport wurde die Kombobox aufgelöst, sichtbar/stabil und tatsächlich geklickt; Playwright wartete anschließend auf scheduled navigations bis zum Timeout. [Artefakt 15641609921](https://github.com/nauen/adventure_studio/actions/runs/46948068269/artifacts/15641609921) enthält ersten exportierten Maskenzustand und Fehleraufnahme. [ed2b7db](https://github.com/nauen/adventure_studio/commit/ed2b7db29f7b92d2ee501bf64da841c8e0b8a741): bei jedem Reimport vorherige Page nach gesichertem Download schließen, unabhängigen Browser-Kontext öffnen; lokale Objekt-Kombobox-Klicks nicht auf Seitennavigation warten lassen, nachfolgende Options-/Wert-/JSON-/Maskenprüfungen beibehalten. Ursache der unerwarteten Navigationswartezeit nicht abschließend bewiesen; neue reale Chrome-Abnahme erforderlich. Keine Produktänderung und keine Abschwächung der fachlichen Gate-Anforderungen.

- 02.12. Zwei weitere zeitabhängige Browserfehler: [LH 143712766311](https://github.com/nauen/adventure_studio/actions/runs/46951232558/job/143712766311) erwartete Probeziel X200/Y120, während die nach dem Actor-Stack-Edit asynchron aktualisierte Vorschau noch X160/Y110 zeigte. [822e9dd](https://github.com/nauen/adventure_studio/commit/822e9dd3aa2d705476f96aeff92d1ecc61d81eae) wartet vor dem nächsten echten Pixelklick auf die komponierte Vorschau samt aktualisierter Notiz und geladenem Bild; Koordinaten-/Stack-Prüfungen unverändert. [Dialog 143701695710](https://github.com/nauen/adventure_studio/actions/runs/46948068269/job/143701695710) erwartete zwei Abschlussframes, DOM noch eins; die unmittelbar danach erstellte [Fehleraufnahme 15643723998](https://github.com/nauen/adventure_studio/actions/runs/46948068269/artifacts/15643723998) zeigt bereits beide Frames und die private Abschlussanimation, somit verzögerte Sichtbarkeit statt nachgewiesenem Datenverlust. [Test 35f2508](https://github.com/nauen/adventure_studio/commit/35f25081555f9a96e3b3b555be783875aa36cede), [Fix c43fa8c](https://github.com/nauen/adventure_studio/commit/c43fa8c8dffaa22317f47f17f7824eafdcdf9b75): Änderungen der Abschlussfolge in derselben serialisierten Queue wie Timeline-Refresh/PNG-Stapel speichern und Gallery/Schritt-/Frame-Auswahl plus aussagekräftige Speichermeldung im selben Callback zurückgeben. Test verlangt gespeicherte Länge, tatsächlich sichtbare Gallery und bisherige Export-/JSON-Prüfungen. Ursache des SCAL-Rennens nicht abschließend bewiesen; reale Chrome-Nachprüfung für beide Änderungen erforderlich.

### Historische Nachabnahme (L07–L10)

L07.1 integriert, kumulative Nachabnahme 20/20 GREEN. L07.2 #541 Core, Hub, Zyklus und Save/Load GREEN und integriert. #542 Chrome-Nachlauf GREEN und integriert. Keine offene konkrete rote Pflichtabnahme für diese Teilpakete. Lokale Endbedingungen #543 integriert; Core-Suite vor Rückwegkorrektur GREEN (766 Tests, 2 skips), natives Ein-Raum-Gate GREEN, gezielte Rückweg-Regression GREEN. Nativer Mehrraum-Replay #546 GREEN. #544 und #545 integriert; ausdrücklich angeforderte Core-, gezielte native und breite Inventory-Nachabnahme GREEN. L09 #547: alle angeforderten Abnahmen GREEN, integriert. L10.1 #548 Core, native beide Reihenfolgen und Chrome GREEN, integriert. Keine offene Pflichtabnahme für L09/L10.1. Kein Release.

### Historischer Ausblick auf Phase 3

PF06 und LH06 waren bereits abgenommen. Station 7 (ST06) wurde parallel vorbereitet; Integration und formale Abnahme wurden bis zum Abschluss von 2-V6 zurückgestellt.

## Zuletzt integrierte Teilnachweise

- **Integriert:** R01 [#383](https://github.com/nauen/adventure_studio/pull/383) integriert ([d61b065](https://github.com/nauen/adventure_studio/commit/d61b065ede3c6d30cef21b4f6c94fc64d6234d88)); [Core](https://github.com/nauen/adventure_studio/actions/runs/46126605994), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46126610242), [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46136138257) grün; [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46126610242/artifacts/15256301668) sechs RGB-Messungen mit max. 5 Abweichung bei Toleranz 8, [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46126610242/artifacts/15256501215) Import/Speichern/Reload/Sync grün.
- **Integriert:** R01/R03 [#384](https://github.com/nauen/adventure_studio/pull/384), Merge [`99fd276`](https://github.com/nauen/adventure_studio/commit/99fd27616910e32ae2ffe146dc8d73a3b3fed1ae), finaler Head `10d6776`: [Core](https://github.com/nauen/adventure_studio/actions/runs/46147196013), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46147199272), [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46158049856) grün. [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46147199272/artifacts/15264253049) Import/Reload/Sync 640×200 und 960×200; [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46147199272/artifacts/15264142721) sechs RGB-Messungen X=680–920, max. Kanalabweichung 5 bei Toleranz 8. Bestehende Weltkoordinaten, Walkboxes, andere Räume und Masken erhalten; neue Maskenspalten transparent. Native Evidenz belegt statisches Rendering der erweiterten Raumkante, nicht sämtliche Breiten oder dynamische Bewegung dort.
- **Integriert:** R04 [#386](https://github.com/nauen/adventure_studio/pull/386), Merge [`d73b887`](https://github.com/nauen/adventure_studio/commit/d73b887efe093f9b525a7f3397990857bc216007), finaler Head `56c5a18`: [Core](https://github.com/nauen/adventure_studio/actions/runs/46192637965), [Native/Studio](https://github.com/nauen/adventure_studio/actions/runs/46192642061), [Main-Core](https://github.com/nauen/adventure_studio/actions/runs/46202103883) grün. Individuelle Position vorhandener Hin-/Rückausgänge persistent über Studio/JSON-v1/Story-Sync und bestehenden ScummC-Writer. [Chrome](https://github.com/nauen/adventure_studio/actions/runs/46192642061/artifacts/15282533995); [ScummVM](https://github.com/nauen/adventure_studio/actions/runs/46192642061/artifacts/15282233096) Harbor→Cellar→Archive→Cellar→Harbor, beide Türen geöffnet und alle sechs Rückkehr-Zustandsprüfungen grün. Vier gemessene Ausgangsbildmittelpunkte Y=360, Back3 X=512; übrige X-Weltpositionen durch Export/Roundtrip und erfolgreiche Interaktionen belegt, nicht unabhängig aus Kamerapixeln rekonstruiert. R04 bleibt V (Teil).
- R07 IM01–03/ZP01–04 integriert (#348, #363–#366); R06/R08/R09
  vorhandene Teilfähigkeiten einschließlich Z-Masken, konkavem Korridor
  und reversiblen Gates verwenden. ZP05+ fail-closed.
- #374 integriert Produktcode #338–#343; nur tatsächlich belegte
  native Teilfähigkeiten als V führen. NPC-Komfort nach #190 beendet.

## Historie – keine aktiven Aufträge

[Projektchronik](PROJECT_HISTORY.md) ·
[vollständiger Status vor der Bereinigung](https://github.com/nauen/adventure_studio/blob/6420a8072a4810349de8d2b7ab456c37e4b74c02/docs/PROJECT_STATUS.md) ·
[Roadmap-Archiv](roadmap-history.md).
Historische CI- und PR-Informationen sind Belege, keine Live-Zustände.
