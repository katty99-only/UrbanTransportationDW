"""数据字典生成器：读取真实 Parquet schema + 人工语义说明，输出 Markdown 与 CSV。

用法：python -m warehouse.dictionary.generate_dictionary
输出：
- docs/data_dictionary.md
- warehouse/dictionary/data_dictionary.csv
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from config.settings import (  # noqa: E402
    ADS_DIR, DWD_DIR, DWS_DIR, ODS_DIR, PROJECT_ROOT, QUARANTINE_DIR,
)

DESC = {
    # ODS
    "VendorID": ("供应商编码", "1=Creative Mobile Technologies, 2=VeriFone"),
    "tpep_pickup_datetime": ("上车时间", "原始字段，未清洗"),
    "tpep_dropoff_datetime": ("下车时间", "原始字段，未清洗"),
    "passenger_count": ("乘客数", "驾驶员录入，可能为空"),
    "trip_distance": ("行程距离（英里）", "计价器记录"),
    "RatecodeID": ("费率代码", "1=标准, 2=JFK, 3=Newark, 4= Nassau/Westchester, 5=谈判价, 6=团体"),
    "store_and_fwd_flag": ("离线暂存标记", "Y=网络中断时暂存后上传"),
    "PULocationID": ("上车区域 ID", "对应 taxi_zone_lookup LocationID"),
    "DOLocationID": ("下车区域 ID", "对应 taxi_zone_lookup LocationID"),
    "payment_type": ("支付方式", "1=信用卡, 2=现金, 3=免费, 4=争议, 5=未知, 6=作废"),
    "fare_amount": ("基础车费（美元）", "计价器车费"),
    "extra": ("附加费", "高峰/夜间附加"),
    "mta_tax": ("MTA 税", "固定 0.5 美元"),
    "tip_amount": ("小费", "信用卡小费"),
    "tolls_amount": ("过路费", ""),
    "improvement_surcharge": ("改善附加费", ""),
    "total_amount": ("总金额（美元）", "乘客实际支付总额"),
    "congestion_surcharge": ("拥堵附加费", ""),
    "Airport_fee": ("机场费", "JFK/LGA 机场费用"),
    "data_month": ("数据月份", "来源文件所属月份，分区键"),
    "source_file": ("来源文件", "原始 Parquet 文件名"),
    "source_url": ("来源 URL", "官方下载直链"),
    "batch_id": ("导入批次号", "与 ingest_batches 表对应"),
    "ingested_at": ("导入时间", "ODS 写入时间戳"),
    # DWD
    "trip_id": ("行程唯一 ID", "业务主键，SHA2-256 哈希"),
    "vendor_id": ("供应商编码", "同 VendorID"),
    "pickup_datetime": ("上车时间", "已标准化为 timestamp"),
    "dropoff_datetime": ("下车时间", "已标准化为 timestamp"),
    "trip_distance": ("行程距离（英里）", "清洗后 0.1~100"),
    "ratecode_id": ("费率代码", ""),
    "store_and_fwd_flag": ("离线暂存标记", ""),
    "pu_location_id": ("上车区域 ID", ""),
    "do_location_id": ("下车区域 ID", ""),
    "payment_type": ("支付方式代码", ""),
    "fare_amount": ("基础车费", ""),
    "extra": ("附加费", ""),
    "mta_tax": ("MTA 税", ""),
    "tip_amount": ("小费", ""),
    "tolls_amount": ("过路费", ""),
    "improvement_surcharge": ("改善附加费", ""),
    "total_amount": ("总金额", "清洗后 0~1000"),
    "congestion_surcharge": ("拥堵附加费", ""),
    "airport_fee": ("机场费", ""),
    "pickup_date": ("上车日期", "派生字段，用于日汇总"),
    "trip_year": ("上车年份", "派生字段"),
    "trip_month": ("上车月份", "派生字段"),
    "trip_hour": ("上车小时（0-23）", "派生字段"),
    "weekday_num": ("星期序号（1=周一）", "ISO 星期"),
    "weekday_name": ("星期名称", "中文"),
    "is_weekend": ("是否周末", "布尔"),
    "time_period": ("时段标签", "凌晨/早高峰/日间平峰/晚高峰/夜间"),
    "duration_min": ("行程时长（分钟）", "下车-上车"),
    "avg_speed_mph": ("平均速度（英里/小时）", "距离/时长"),
    "tip_ratio": ("小费占比", "小费/总金额"),
    "is_airport_trip": ("是否机场行程", "上车或下车区域属于机场"),
    "pu_zone": ("上车区域名称", "关联 taxi_zone_lookup"),
    "pu_borough": ("上车行政区", ""),
    "do_zone": ("下车区域名称", ""),
    "do_borough": ("下车行政区", ""),
    "reject_reason": ("隔离原因", "异常分类编码"),
    "quarantined_at": ("隔离时间", ""),
    # DWS / ADS 常见度量与维度
    "trip_count": ("行程量", "聚合计数"),
    "total_revenue": ("总营收（美元）", "sum(total_amount)"),
    "avg_fare": ("平均基础车费", ""),
    "avg_distance": ("平均行程距离（英里）", ""),
    "avg_duration": ("平均行程时长（分钟）", ""),
    "avg_speed": ("平均行程速度（mph）", ""),
    "total_passengers": ("乘客总量", "sum(passenger_count)"),
    "airport_trip_count": ("机场行程量", ""),
    "tip_total": ("小费总额", ""),
    "tip_rate_pct": ("小费率（%）", "小费/营收"),
    "month_label": ("月份标签", "YYYY-MM"),
    "active_days": ("有数据天数", ""),
    "avg_passengers": ("平均乘客数", ""),
    "avg_revenue": ("平均营收", ""),
    "avg_tip_ratio": ("平均小费占比", ""),
    "day_type": ("日类型", "工作日/周末"),
    "time_period": ("时段", ""),
    "pu_location_id": ("上车区域 ID", ""),
    "pu_zone": ("上车区域", ""),
    "pu_borough": ("上车行政区", ""),
    "demand_rank": ("需求排名", "按行程量降序"),
    "payment_type": ("支付方式代码", ""),
    "payment_label": ("支付方式名称", "中文映射"),
    "revenue_share_pct": ("营收占比（%）", ""),
    "distance_bucket": ("距离分桶", "0-1/1-3/3-5/5-10/10-20/20+"),
    "duration_bucket": ("时长分桶", "0-5/5-10/10-20/20-40/40-60/60+"),
    "share_pct": ("占比（%）", ""),
    "total_trips": ("总出行次数", ""),
    "total_revenue": ("总营收", ""),
    "avg_revenue_per_trip": ("单均收入", ""),
    "airport_trips": ("机场行程总量", ""),
    "airport_trip_pct": ("机场行程占比（%）", ""),
    "date_start": ("数据起始日期", ""),
    "date_end": ("数据结束日期", ""),
    "trip_date": ("日期", ""),
    "trip_mom_pct": ("行程量环比（%）", ""),
    "revenue_mom_pct": ("营收环比（%）", ""),
    "trip_hour": ("小时", ""),
    "trip_share_pct": ("需求占比（%）", ""),
    "weekday_num": ("星期序号", ""),
    "weekday_name": ("星期", ""),
    "day_count": ("天数", ""),
    "avg_daily_trips": ("日均行程量", ""),
    "avg_revenue_per_trip": ("单均收入", ""),
    "do_zone": ("下车区域", ""),
    "do_borough": ("下车行政区", ""),
    "do_borough_u": ("下车行政区", ""),
    "rows": ("行数", ""),
}

TABLES = {
    "ODS": (ODS_DIR, "ods_yellow_taxi_trips"),
    "DWD": (DWD_DIR, "dwd_trip_detail"),
    "QUARANTINE": (QUARANTINE_DIR, "yellow_taxi_rejects"),
    "DWS": (DWS_DIR, None),
    "ADS": (ADS_DIR, None),
}


def _schema(table_dir: Path) -> list[tuple[str, str]]:
    files = list(table_dir.rglob("*.parquet"))
    if not files:
        return []
    schema = pq.ParquetFile(sorted(files)[0]).schema_arrow
    return [(n, str(t)) for n, t in zip(schema.names, schema.types)]


def main() -> int:
    rows: list[dict] = []
    md = ["# 数据字典", "",
          "> 由真实 Parquet schema 自动生成，字段含义为人工维护的语义说明。", ""]

    for layer, (root, single) in TABLES.items():
        if not root.exists():
            continue
        table_dirs = [root / single] if single else sorted(d for d in root.iterdir() if d.is_dir())
        for tdir in table_dirs:
            if not tdir.exists():
                continue
            schema = _schema(tdir)
            if not schema:
                continue
            parts = len([p for p in tdir.iterdir() if p.is_dir() and "=" in p.name])
            md += [f"## {layer} · {tdir.name}", "",
                   f"- 存储路径：`{tdir.relative_to(PROJECT_ROOT).as_posix()}`",
                   f"- 字段数：{len(schema)}　分区数：{parts}", "",
                   "| 字段 | 类型 | 含义 | 说明 |", "|---|---|---|---|"]
            for name, typ in schema:
                cn, note = DESC.get(name, ("", ""))
                if not cn:
                    cn, note = name, ""
                md.append(f"| `{name}` | {typ} | {cn} | {note} |")
                rows.append({"layer": layer, "table": tdir.name, "field": name,
                             "type": typ, "name_cn": cn, "description": note})
            md.append("")

    out_md = PROJECT_ROOT / "docs" / "data_dictionary.md"
    out_md.write_text("\n".join(md), encoding="utf-8")

    out_csv = PROJECT_ROOT / "warehouse" / "dictionary" / "data_dictionary.csv"
    with out_csv.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["layer", "table", "field", "type",
                                               "name_cn", "description"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"数据字典已生成：{len(rows)} 个字段 → {out_md} / {out_csv}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
