"""执行 Pandas / PySpark 性能基准。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from monitoring.performance import benchmark  # noqa: E402


if __name__ == "__main__":
    benchmark()
