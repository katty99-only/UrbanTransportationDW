"""生成 UI 升级改造前后对比图。

输入：reports/screenshots/0X_*.png（改造前，711×844）
      reports/screenshots_v2/0X_*.png（改造后，1600×1000）
输出：reports/ui_compare/0X_<页面>_对比.png  逐页对比
      reports/ui_compare/00_九页总览.png      九页改造后缩略总览
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BEFORE_DIR = ROOT / "reports" / "screenshots"
AFTER_DIR = ROOT / "reports" / "screenshots_v2"
OUT_DIR = ROOT / "reports" / "ui_compare"

FONT_PATH = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")

BG = (246, 248, 251)
CARD = (255, 255, 255)
BORDER = (228, 234, 242)
TEXT = (15, 23, 42)
MUTED = (100, 116, 139)
ACCENT = (37, 99, 235)


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BOLD if bold and FONT_BOLD.exists() else FONT_PATH
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:
        return ImageFont.load_default()


def fit(img: Image.Image, height: int) -> Image.Image:
    w, h = img.size
    return img.resize((int(w * height / h), height), Image.LANCZOS)


def rounded_card(size, radius=16):
    card = Image.new("RGB", size, CARD)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius, fill=255)
    out = Image.new("RGB", size, BG)
    out.paste(card, (0, 0), mask)
    ImageDraw.Draw(out).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius,
                                          outline=BORDER, width=1)
    return out


def compare_page(before: Path, after: Path, name: str) -> Path:
    b = fit(Image.open(before).convert("RGB"), 760)
    a = fit(Image.open(after).convert("RGB"), 760)
    pad, head, label = 26, 78, 34
    width = pad * 3 + b.width + a.width
    height = head + label + 760 + pad
    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 22), f"改造前 / 改造后　·　{name}", font=font(26, True), fill=TEXT)
    draw.text((width - pad, 30), "UI Upgrade · 2026-12", font=font(15), fill=MUTED, anchor="ra")

    for idx, (img, tag, size_text) in enumerate((
            (b, "改造前 · 711×844 单栏推挤", f"{711}×{844}"),
            (a, "改造后 · 1600×1000 企业级布局", "1600×1000"))):
        x = pad + idx * (b.width + pad)
        draw.rounded_rectangle([x - 6, head - 8, x + img.width + 6, head + label + 760 + 6],
                               radius=12, outline=BORDER, width=1, fill=CARD)
        draw.text((x + 6, head + 6), tag, font=font(17, True),
                  fill=ACCENT if idx else MUTED)
        canvas.paste(img, (x, head + label))
    out = OUT_DIR / f"{name}_对比.png"
    canvas.save(out)
    return out


def overview(pages: list[tuple[str, Path]]) -> Path:
    cols, thumb_w, thumb_h = 3, 520, 325
    gap, head = 22, 92
    rows = (len(pages) + cols - 1) // cols
    width = gap * (cols + 1) + thumb_w * cols
    height = head + rows * (thumb_h + 56) + gap
    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((gap, 24), "九页视觉重构总览（1600×1000 视口，真实业务数据）",
              font=font(26, True), fill=TEXT)
    draw.text((gap, 60), "统一配色 / 页头 / 指标卡 / 面板 / 表格规范，逐页检查无异常与溢出",
              font=font(15), fill=MUTED)
    for i, (name, path) in enumerate(pages):
        r, c = divmod(i, cols)
        x = gap + c * (thumb_w + gap)
        y = head + r * (thumb_h + 56)
        img = Image.open(path).convert("RGB").resize((thumb_w, thumb_h), Image.LANCZOS)
        draw.rounded_rectangle([x - 4, y - 4, x + thumb_w + 4, y + thumb_h + 4],
                               radius=10, outline=BORDER, width=1, fill=CARD)
        canvas.paste(img, (x, y))
        draw.text((x, y + thumb_h + 12), name, font=font(16, True), fill=TEXT)
    out = OUT_DIR / "00_九页总览.png"
    canvas.save(out)
    return out


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    befores = sorted(BEFORE_DIR.glob("*.png"))
    afters = {p.stem: p for p in sorted(AFTER_DIR.glob("*.png")) if p.parent == AFTER_DIR}
    made = []
    for b in befores:
        a = afters.get(b.stem)
        if not a:
            print(f"跳过 {b.stem}：缺少改造后截图")
            continue
        made.append(compare_page(b, a, b.stem))
        print(f"生成 {made[-1].name}")
    page_list = [(p.stem, p) for p in sorted(AFTER_DIR.glob("*.png")) if p.parent == AFTER_DIR]
    if page_list:
        print(f"生成 {overview(page_list)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
