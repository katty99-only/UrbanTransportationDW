"""NYC TLC 官方公开数据下载器。

- 数据来源：NYC Taxi & Limousine Commission Trip Record Data
  https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
- 文件直链：https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_YYYY-MM.parquet
- 区域字典：https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv

特性：断点续传式跳过已存在文件、SHA256 校验、下载清单 _manifest.json、失败可重试。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

from config.settings import (
    DATASET_ID, DATASET_NAME, RAW_DIR, TLC_PAGE_URL, TLC_TRIP_DATA_URL,
    TLC_ZONE_LOOKUP_URL, TLC_DATA_DICTIONARY_URL, DEFAULT_MONTHS,
)
from config.logging_config import setup_logging

log = setup_logging("ingestion")
MANIFEST_PATH = RAW_DIR / "_manifest.json"


def _sha256(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def _download(url: str, dest: Path, force: bool = False, retries: int = 3) -> dict:
    if dest.exists() and dest.stat().st_size > 0 and not force:
        log.info("跳过已存在文件 %s (%.1f MB)", dest.name, dest.stat().st_size / 1e6)
        return {"url": url, "path": str(dest), "skipped": True,
                "size_bytes": dest.stat().st_size, "sha256": _sha256(dest)}

    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, stream=True, timeout=(10, 120)) as resp:
                resp.raise_for_status()
                total = int(resp.headers.get("Content-Length", 0))
                downloaded = 0
                t0 = time.time()
                with tmp.open("wb") as f:
                    for chunk in resp.iter_content(chunk_size=1 << 20):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if total and downloaded % (10 << 20) < (1 << 20):
                                log.info("  %s %.0f%% (%.1f/%.1f MB)",
                                         dest.name, downloaded / total * 100,
                                         downloaded / 1e6, total / 1e6)
                elapsed = time.time() - t0
            if total and tmp.stat().st_size != total:
                raise IOError(f"文件大小不一致: {tmp.stat().st_size} != {total}")
            tmp.replace(dest)
            log.info("下载完成 %s (%.1f MB, %.1f MB/s)", dest.name,
                     dest.stat().st_size / 1e6, downloaded / 1e6 / max(elapsed, 1e-6))
            return {"url": url, "path": str(dest), "skipped": False,
                    "size_bytes": dest.stat().st_size, "sha256": _sha256(dest)}
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            log.warning("下载失败（第 %d 次）%s: %s", attempt, url, exc)
            time.sleep(2 * attempt)
    if tmp.exists():
        tmp.unlink(missing_ok=True)
    raise RuntimeError(f"下载失败: {url} -> {last_error}")


def _load_manifest() -> dict:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {"dataset_id": DATASET_ID, "dataset_name": DATASET_NAME,
            "source_page": TLC_PAGE_URL, "files": [], "zone_lookup": None,
            "updated_at": None}


def _save_manifest(m: dict) -> None:
    m["updated_at"] = datetime.now().isoformat(timespec="seconds")
    MANIFEST_PATH.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")


def download_months(months: list[str], force: bool = False) -> list[dict]:
    manifest = _load_manifest()
    entries = {e["month"]: e for e in manifest["files"]}
    results = []
    for month in months:
        fname = f"yellow_tripdata_{month}.parquet"
        url = f"{TLC_TRIP_DATA_URL}/{fname}"
        info = _download(url, RAW_DIR / fname, force=force)
        entry = {
            "dataset_id": DATASET_ID,
            "month": month,
            "file_name": fname,
            "source_url": url,
            "source_page": TLC_PAGE_URL,
            "size_bytes": info["size_bytes"],
            "sha256": info["sha256"],
            "download_time": datetime.now().isoformat(timespec="seconds"),
        }
        entries[month] = entry
        results.append(entry)
        manifest["files"] = sorted(entries.values(), key=lambda e: e["month"])
        _save_manifest(manifest)
    return results


def download_reference(force: bool = False) -> dict:
    manifest = _load_manifest()
    zone = _download(TLC_ZONE_LOOKUP_URL, RAW_DIR / "taxi_zone_lookup.csv", force=force)
    manifest["zone_lookup"] = {
        "file_name": "taxi_zone_lookup.csv",
        "source_url": TLC_ZONE_LOOKUP_URL,
        "size_bytes": zone["size_bytes"],
        "sha256": zone["sha256"],
        "download_time": datetime.now().isoformat(timespec="seconds"),
    }
    manifest["data_dictionary_url"] = TLC_DATA_DICTIONARY_URL
    _save_manifest(manifest)
    return manifest["zone_lookup"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="下载 NYC TLC Yellow Taxi 出行数据")
    parser.add_argument("--months", default=",".join(DEFAULT_MONTHS),
                        help="逗号分隔的月份，例如 2024-01,2024-02")
    parser.add_argument("--force", action="store_true", help="强制重新下载")
    args = parser.parse_args(argv)
    months = [m.strip() for m in args.months.split(",") if m.strip()]

    found = download_months(months, force=args.force)
    ref = download_reference(force=args.force)
    total = sum(f["size_bytes"] for f in found) + ref["size_bytes"]
    log.info("本次下载 %d 个数据文件，合计 %.1f MB，清单已写入 %s",
             len(found), total / 1e6, MANIFEST_PATH)
    for f in found:
        log.info("  %s | %.1f MB | sha256=%s…", f["file_name"],
                 f["size_bytes"] / 1e6, f["sha256"][:12])
    return 0


if __name__ == "__main__":
    sys.exit(main())
