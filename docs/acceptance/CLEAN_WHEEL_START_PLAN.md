# Studio ohne Entwickler-Checkout starten

**Vorbereitung zu 5-SETUP, keine Produktabnahme.**
Der lokale Start eines installierten Wheels hing am Pfad in einem
Git-Checkout. Im von dort getrennten Environment zeigte der erste
Leseversuch genau für `mini_story_chain.json` einen Dateifehler. Das
Starterprojekt wird künftig mitgeliefert und ist bytegleich mit dem
bisherigen, öffentlich nachvollziehbaren Beispiel. Der kleine Test
sichert, dass beide Fassungen nicht auseinanderlaufen.

## Gezielte Abnahme

1. Wheel aus einem unveränderten Checkout bauen. In ein neues Environment
   installieren, ohne veränderbare Installation und ohne `PYTHONPATH`.
2. Von einem anderen Verzeichnis aus `python -m adventure_studio.studio_gradio`
   starten. Die normale Startansicht und das Demo müssen ohne Checkout
   verfügbar sein.
3. Ein vorhandenes Studio-Projekt öffnen und mit dem vorgesehenen
   verwalteten oder kompatiblen ScummC-Profil normal exportieren.
   Das Ergebnis separat in unverändertem ScummVM öffnen.
4. Den gewählten Installationsweg, Plattform und verbliebene
   Voraussetzungen explizit dokumentieren. Eine Wheel-Startprüfung
   allein ersetzt weder die Toolchain-/Spielprüfung noch die
   Distributionsentscheidung oder Freigabe.
