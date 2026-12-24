"""看板截图与布局体检脚本（用于 UI 验收，不属于业务流水线）。

依赖：playwright（仅驱动本机已安装的 Microsoft Edge，不下载额外浏览器内核）
用法：python scripts/capture_dashboard.py [--width 1600] [--height 1000] [--out reports/screenshots_v2]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PAGES = [
    ("01_首页总览", "/"),
    ("02_数据管理", "/数据管理"),
    ("03_ETL任务", "/ETL任务"),
    ("04_数据仓库", "/数据仓库"),
    ("05_SQL分析中心", "/SQL分析中心"),
    ("06_时空分析", "/时空分析"),
    ("07_数据质量", "/数据质量"),
    ("08_性能与监控", "/性能与监控"),
    ("09_项目说明", "/项目说明"),
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8501")
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=1000)
    parser.add_argument("--out", default="reports/screenshots_v2")
    parser.add_argument("--only", default="", help="只截某一页，如 05")
    args = parser.parse_args(argv)

    out_dir = ROOT / args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "full").mkdir(parents=True, exist_ok=True)

    from playwright.sync_api import sync_playwright

    issues: list[dict] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": args.width, "height": args.height},
                                  device_scale_factor=1)
        page = ctx.new_page()
        for name, path in PAGES:
            if args.only and not name.startswith(args.only):
                continue
            page.goto(args.url + path, wait_until="load")
            # 等待 Streamlit 完成首屏渲染：页头出现 + 图表数量连续两次采样稳定
            page.wait_for_selector(".utdw-ph__title", timeout=40000)
            last, stable = -1, 0
            for _ in range(60):
                n = page.evaluate("document.querySelectorAll('.js-plotly-plot').length")
                stable = stable + 1 if n == last else 0
                if stable >= 3 and n > 0:
                    break
                last = n
                page.wait_for_timeout(400)
            page.wait_for_timeout(1800)
            page.screenshot(path=str(out_dir / f"{name}.png"), full_page=False)
            page.screenshot(path=str(out_dir / "full" / f"{name}.png"), full_page=True)

            # 布局体检：横向溢出、标题字体、空图
            metrics = page.evaluate(
                """() => {
                    const docW = document.documentElement.clientWidth;
                    const over = [];
                    document.querySelectorAll('div,section,table,canvas').forEach(el => {
                        const r = el.getBoundingClientRect();
                        if (r.width > docW + 2 && el.clientWidth > 200) {
                            over.push({tag: el.tagName, w: Math.round(r.width),
                                       testid: el.getAttribute('data-testid') || ''});
                        }
                    });
                    const charts = document.querySelectorAll('.js-plotly-plot').length;
                    const empties = document.querySelectorAll('.utdw-empty').length;
                    const errs = Array.from(document.querySelectorAll('[data-testid="stException"]')).map(e => (e.innerText || '').slice(0, 400));
                    return {docW, overflow: over.slice(0, 6), charts, empties, errs: errs.length, errText: errs,
                            scrollW: document.documentElement.scrollWidth};
                }"""
            )
            issues.append({"page": name, **metrics})
            print(f"{name}: charts={metrics['charts']} empty={metrics['empties']} "
                  f"overflow={len(metrics['overflow'])} scrollW={metrics['scrollW']}")
        browser.close()

    (ROOT / "reports" / "ui_layout_check.json").write_text(
        json.dumps(issues, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"截图输出目录：{out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
