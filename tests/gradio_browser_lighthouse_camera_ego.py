"""Author a cutaway that returns control to the playable character."""
from pathlib import Path
import sys

from gradio_browser_lighthouse_camera_cut import run
from lighthouse_camera_ego_contract import SEQUENCE, SHOTS


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]), sequence=SEQUENCE, shots=SHOTS, proof="camera-ego")
