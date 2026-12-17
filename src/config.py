
from pathlib import Path


# ============================================================
# Project paths
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

OUTPUT_DIR = PROJECT_DIR / "output"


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

INPUT_OUT = Path(
    r"D:\Project\CCS_Project\demo"
    r"\Example_2833xAdcToDMA\Debug"
    r"\Example_2833xAdcToDMA.out"
)

OUTPUT_A2L = OUTPUT_DIR / "Example_2833xAdcToDMA.a2l"
