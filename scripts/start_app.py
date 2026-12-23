"""启动 Streamlit 看板。默认 http://localhost:8501

用法：python scripts/start_app.py [--port 8501] [--headless]
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="启动城市交通分析看板")
    parser.add_argument("--port", type=int, default=8501)
    parser.add_argument("--headless", action="store_true", help="不自动打开浏览器")
    args = parser.parse_args(argv)

    cmd = [sys.executable, "-m", "streamlit", "run", str(ROOT / "dashboard" / "首页总览.py"),
           "--server.port", str(args.port), "--server.address", "localhost",
           "--browser.gatherUsageStats", "false"]
    if args.headless:
        cmd += ["--server.headless", "true"]
    print("启动命令:", " ".join(cmd))
    print(f"访问地址: http://localhost:{args.port}")
    return subprocess.call(cmd, cwd=str(ROOT))


if __name__ == "__main__":
    raise SystemExit(main())
