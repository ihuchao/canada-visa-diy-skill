from pathlib import Path
import sys
import pytest

from canada_visa_diy.init_case import init_case

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))


@pytest.fixture
def case(tmp_path):
    root = tmp_path / "private-case"
    init_case(root, synthetic=True)
    return root
