from pathlib import Path

APP_NAME = "Structural BOQ/BBS Calculator"
BASE_DIR = Path(__file__).resolve().parent
PROJECTS_DIR = BASE_DIR / "projects"
PROJECTS_DIR.mkdir(exist_ok=True)

DEFAULT_WASTAGE_PERCENT = 5.0
UNIT_SYSTEM = "mm"
