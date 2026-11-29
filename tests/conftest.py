from pathlib import Path

import pytest

from task_factory.models import TaskContract

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "tests/fixture_cases"


@pytest.fixture
def contract():
    return TaskContract.model_validate_json((CASES / "records-cli/contract.json").read_bytes())
