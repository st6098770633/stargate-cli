"""Pytest conftest: make stargate_cli importable without `pip install -e .`.

Adds the project root to sys.path so tests can `from stargate_cli import ...`.
This keeps the test suite runnable from a fresh checkout with just
`pip install pytest` (no full install required).
"""
import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))
