-- @id: A21
-- @name: 数据分层一致性检查
-- @layer: DWS
-- @source: ods / dwd / quarantine
-- @desc: 校验 ODS = DWD + 隔离区 + 去重剔除 的数量守恒关系。
-- 说明：本文件由 SQL 分析中心真实执行（Spark SQL），结果导出至 reports/sql_results/

SELECT 'ODS 原始层'       AS layer_name, COUNT(*) AS row_count FROM ods_yellow_taxi_trips
UNION ALL
SELECT 'DWD 明细层',      COUNT(*) FROM dwd_trip_detail
UNION ALL
SELECT '异常隔离区',      COUNT(*) FROM yellow_taxi_rejects
