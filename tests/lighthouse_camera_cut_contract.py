"""The regular Lighthouse editor adds a shot sequence to the Harbor door."""
SEQUENCE = ("Harbor", "Door", "Push")
SHOTS = (
    ("Kamera direkt setzen", 480, "Kamera direkt zu X=480"),
    ("Warten", 3, "Warten: 3 s"),
    ("Kamera schwenken", 240, "Kamera zu X=240"),
    ("Auf Kamera warten", None, "Auf Kamera warten"),
    ("Warten", 2, "Warten: 2 s"),
    ("Kamera direkt setzen", 160, "Kamera direkt zu X=160"),
)
