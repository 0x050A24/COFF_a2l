from pathlib import Path


# ============================================================
# Project paths
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = PROJECT_DIR / "input"
OUTPUT_DIR = PROJECT_DIR / "output"
TEST_DIR = PROJECT_DIR / "tests"


# ============================================================
# TI OFD2000 configuration
# ============================================================

OFD_PATH = Path(
    r"D:\Program\TI\CCS21\ccs\tools\compiler"
    r"\ti-cgt-c2000_25.11.1.LTS\bin\ofd2000.exe"
)


# ============================================================
# Input / output configuration
# ============================================================

INPUT_OUT = INPUT_DIR / "H2MOTOR_CANB.out"

REFERENCE_A2L = TEST_DIR / "H2MOTOR_CANB.a2l"

OUTPUT_A2L = OUTPUT_DIR / "H2MOTOR_CANB.a2l"