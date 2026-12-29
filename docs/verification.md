# Đối chiếu 36 tệp đầy đủ giai đoạn 2023–2025

Các bảng dưới đây lưu bằng chứng của lần nạp đủ 36 tháng với 7 khối và 24 phép thử dbt mỗi tháng. Xem [kết quả chạy mẫu](sample_results.md) cho phiên bản hiện tại gồm 8 khối và 25 phép thử.

All 36 monthly files from January 2023 through December 2025 were processed in full. PostgreSQL 16.14 holds **128,202,548 rows** across 36 verified partitions. No sample partitions remain.

## Published controls

Amounts are in USD. Gross sums positive published totals. The negative column preserves the original sign. Net is their sum. Durations are wall-clock intervals from the audit log, rounded independently.

| Source month | Run | Parquet rows | Published rows | Gross | Negative | Net | Elapsed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2023-01 | 11 | 3,066,766 | 3,066,766 | 83,470,189.06 | -604,996.84 | 82,865,192.22 | 19m 45.88s |
| 2023-02 | 21 | 2,913,955 | 2,913,955 | 78,974,247.69 | -593,274.29 | 78,380,973.40 | 13m 32.43s |
| 2023-03 | 22 | 3,403,766 | 3,403,766 | 95,365,471.15 | -729,114.09 | 94,636,357.06 | 12m 11.46s |
| 2023-04 | 23 | 3,288,250 | 3,288,250 | 93,710,028.87 | -752,790.49 | 92,957,238.38 | 14m 39.64s |
| 2023-05 | 14 | 3,513,649 | 3,513,649 | 102,573,881.02 | -808,129.06 | 101,765,751.96 | 12m 08.10s |
| 2023-06 | 15 | 3,307,234 | 3,307,234 | 96,951,378.15 | -814,301.43 | 96,137,076.72 | 10m 20.48s |
| 2023-07 | 24 | 2,907,108 | 2,907,108 | 83,877,466.22 | -827,648.63 | 83,049,817.59 | 13m 23.92s |
| 2023-08 | 25 | 2,824,209 | 2,824,209 | 81,700,883.81 | -848,902.82 | 80,851,980.99 | 9m 50.30s |
| 2023-09 | 26 | 2,846,722 | 2,846,722 | 85,586,172.06 | -805,275.81 | 84,780,896.25 | 11m 03.87s |
| 2023-10 | 27 | 3,522,285 | 3,522,285 | 103,734,954.47 | -985,072.81 | 102,749,881.66 | 13m 55.85s |
| 2023-11 | 28 | 3,339,715 | 3,339,715 | 96,783,497.29 | -947,815.48 | 95,835,681.81 | 13m 50.69s |
| 2023-12 | 29 | 3,376,567 | 3,376,567 | 97,419,541.78 | -1,046,977.93 | 96,372,563.85 | 16m 14.27s |
| 2024-01 | 30 | 2,964,624 | 2,964,624 | 80,349,763.32 | -893,379.04 | 79,456,384.28 | 13m 25.90s |
| 2024-02 | 31 | 3,007,526 | 3,007,526 | 80,992,847.79 | -919,232.51 | 80,073,615.28 | 10m 49.68s |
| 2024-03 | 32 | 3,582,628 | 3,582,628 | 98,337,121.68 | -1,174,207.71 | 97,162,913.97 | 11m 33.74s |
| 2024-04 | 33 | 3,514,289 | 3,514,289 | 97,809,563.42 | -1,189,671.07 | 96,619,892.35 | 12m 12.76s |
| 2024-05 | 12 | 3,723,833 | 3,723,833 | 107,022,646.40 | -1,359,843.20 | 105,662,803.20 | 16m 28.21s |
| 2024-06 | 16 | 3,539,193 | 3,539,193 | 100,207,902.34 | -1,353,263.97 | 98,854,638.37 | 20m 54.46s |
| 2024-07 | 34 | 3,076,903 | 3,076,903 | 87,895,742.46 | -1,477,245.92 | 86,418,496.54 | 10m 07.01s |
| 2024-08 | 35 | 2,979,183 | 2,979,183 | 85,808,475.87 | -1,583,430.87 | 84,225,045.00 | 9m 35.66s |
| 2024-09 | 36 | 3,633,030 | 3,633,030 | 105,313,371.49 | -1,629,972.63 | 103,683,398.86 | 11m 30.82s |
| 2024-10 | 37 | 3,833,771 | 3,833,771 | 110,743,293.28 | -1,750,606.85 | 108,992,686.43 | 67m 13.33s |
| 2024-11 | 38 | 3,646,369 | 3,646,369 | 102,524,317.09 | -1,694,852.11 | 100,829,464.98 | 10m 36.11s |
| 2024-12 | 17 | 3,668,371 | 3,668,371 | 105,882,990.71 | -1,993,204.25 | 103,889,786.46 | 51m 15.49s |
| 2025-01 | 13 | 3,475,226 | 3,475,226 | 90,662,516.37 | -1,657,489.57 | 89,005,026.80 | 12m 05.41s |
| 2025-02 | 39 | 3,577,543 | 3,577,543 | 91,044,906.74 | -1,497,037.60 | 89,547,869.14 | 12m 34.36s |
| 2025-03 | 40 | 4,145,257 | 4,145,257 | 110,813,649.03 | -1,934,751.29 | 108,878,897.74 | 11m 18.81s |
| 2025-04 | 41 | 3,970,553 | 3,970,553 | 107,707,929.79 | -2,111,358.87 | 105,596,570.92 | 11m 22.14s |
| 2025-05 | 18 | 4,591,845 | 4,591,845 | 125,948,068.54 | -2,517,767.92 | 123,430,300.62 | 17m 36.48s |
| 2025-06 | 19 | 4,322,960 | 4,322,960 | 120,633,313.28 | -2,239,439.10 | 118,393,874.18 | 14m 00.89s |
| 2025-07 | 42 | 3,898,963 | 3,898,963 | 106,960,836.78 | -2,361,640.24 | 104,599,196.54 | 10m 57.29s |
| 2025-08 | 43 | 3,574,091 | 3,574,091 | 96,775,515.12 | -2,459,707.74 | 94,315,807.38 | 12m 48.43s |
| 2025-09 | 44 | 4,251,015 | 4,251,015 | 120,268,704.54 | -2,459,161.07 | 117,809,543.47 | 16m 14.73s |
| 2025-10 | 45 | 4,428,699 | 4,428,699 | 121,711,598.66 | -2,253,749.43 | 119,457,849.23 | 16m 46.44s |
| 2025-11 | 46 | 4,181,444 | 4,181,444 | 108,886,795.07 | -1,779,297.69 | 107,107,497.38 | 15m 58.98s |
| 2025-12 | 20 | 4,305,006 | 4,305,006 | 134,462,432.12 | -1,538,096.91 | 132,924,335.21 | 14m 35.35s |
| **Total** | | **128,202,548** | **128,202,548** | **3,598,912,013.46** | **−51,592,707.24** | **3,547,319,306.22** | **9h 32m 59.37s** |

## Execution and verification

| Runs | Complete files | Rows | UTC start | UTC finish | Sum of run times |
| --- | ---: | ---: | --- | --- | ---: |
| 11–15 | 5 | 17,086,708 | 2026-12-19 13:45:02 | 2026-12-19 14:57:10 | 1h 10m 48.09s |
| 16–46 | 31 | 111,115,840 | 2026-12-24 05:28:52 | 2026-12-24 13:56:28 | 8h 22m 11.29s |

- The second batch took 8h 27m 36.11s from the first start to the last verified event, including gaps. Wall times include interruptions during the December 2024 and October 2024 loads. The combined run time excludes gaps between runs, independent checks and the BI refresh.
- The earlier demonstration partitions were cleared before run 11. Each full run used `run.py` in the Docker Mage service to execute the same seven Python steps as the Mage pipeline, with no sample argument or row limit. All 36 months used the same rule versions. No successful month was reloaded in the second batch.
- [Source controls](../mage/source_controls.py) read every Parquet row group independently, checked physical row counts and summed signed amounts in integer cents. All 36 SHA-256 digests matched the manifest. Every file matched the live row count and all three financial totals. No total was missing.
- [Reconciliation](../database/tests/backfill_controls.sql) returned true for all months. Each partition has a single source ID and ordinals from 1 through N. Counts and totals matched the COPY, Staging, tested, published and verified events. The warehouse had 38 manifest entries, 684 logged events, 360 rule results, 864 passing dbt checks, 36 publications and 36 verified events. No failed runs, blocking results or quarantine rows were present.
- [Release tests](../database/tests/verify.sql) passed for PostgreSQL version, file coverage, zone geometry and BI privileges. Checks against independent source totals also covered the pickup month, passenger coverage and reported passenger count.

## Quality flags

| Month | Missing passenger count | Reversal candidates | Invalid duration | Ineligible speed | Incomplete or unbalanced money |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2023-01 | 71,743 | 21,589 | 4,060 | 50,337 | 835,382 |
| 2023-02 | 76,817 | 21,480 | 4,098 | 45,804 | 807,158 |
| 2023-03 | 87,619 | 25,906 | 4,836 | 54,418 | 958,335 |
| 2023-04 | 90,690 | 26,146 | 4,444 | 45,352 | 910,302 |
| 2023-05 | 101,796 | 28,112 | 4,367 | 51,845 | 961,744 |
| 2023-06 | 99,887 | 27,332 | 4,079 | 52,192 | 908,668 |
| 2023-07 | 85,086 | 26,990 | 4,001 | 54,049 | 764,478 |
| 2023-08 | 87,886 | 26,909 | 3,905 | 61,351 | 731,724 |
| 2023-09 | 140,225 | 25,674 | 3,127 | 101,969 | 760,621 |
| 2023-10 | 154,929 | 32,245 | 3,868 | 125,731 | 922,577 |
| 2023-11 | 132,675 | 31,959 | 4,611 | 107,357 | 862,653 |
| 2023-12 | 180,003 | 34,712 | 3,635 | 77,356 | 926,409 |
| 2024-01 | 140,162 | 30,672 | 2,748 | 63,357 | 776,077 |
| 2024-02 | 185,610 | 31,183 | 2,605 | 70,931 | 817,043 |
| 2024-03 | 426,190 | 38,391 | 3,159 | 90,533 | 1,134,548 |
| 2024-04 | 408,576 | 37,825 | 3,185 | 49,042 | 1,109,841 |
| 2024-05 | 404,666 | 42,606 | 3,257 | 53,008 | 1,156,548 |
| 2024-06 | 410,781 | 42,313 | 3,189 | 56,075 | 1,114,226 |
| 2024-07 | 278,989 | 43,394 | 2,963 | 50,958 | 881,388 |
| 2024-08 | 258,667 | 45,785 | 2,921 | 60,280 | 828,546 |
| 2024-09 | 483,731 | 48,636 | 2,929 | 84,016 | 1,170,804 |
| 2024-10 | 393,895 | 53,310 | 2,878 | 84,575 | 1,153,143 |
| 2024-11 | 373,674 | 52,565 | 3,819 | 72,273 | 1,088,392 |
| 2024-12 | 326,291 | 60,630 | 3,231 | 78,751 | 1,026,371 |
| 2025-01 | 540,149 | 28,326 | 3,329 | 94,405 | 1,177,192 |
| 2025-02 | 806,937 | 48,263 | 6,375 | 106,217 | 1,400,671 |
| 2025-03 | 916,663 | 60,463 | 23,753 | 127,641 | 1,570,802 |
| 2025-04 | 745,730 | 64,127 | 36,237 | 127,817 | 1,386,115 |
| 2025-05 | 1,196,176 | 69,281 | 65,676 | 206,417 | 1,892,451 |
| 2025-06 | 1,212,946 | 65,958 | 69,836 | 204,075 | 1,847,399 |
| 2025-07 | 1,038,755 | 68,649 | 57,137 | 180,316 | 1,580,756 |
| 2025-08 | 886,234 | 69,584 | 48,982 | 153,406 | 1,385,686 |
| 2025-09 | 1,067,195 | 70,704 | 58,592 | 182,883 | 1,678,925 |
| 2025-10 | 990,887 | 61,481 | 69,438 | 194,708 | 1,646,093 |
| 2025-11 | 1,014,740 | 43,605 | 63,673 | 172,625 | 1,604,955 |
| 2025-12 | 1,195,482 | 43,938 | 59,996 | 211,361 | 1,773,060 |
| **Total** | **17,012,482** | **1,550,743** | **648,939** | **3,603,431** | **41,551,083** |

The categories overlap. Of 1,959,948 negative records, 1,550,743 have a positive counterpart under the configured matching rules. 17,012,482 records lack an applicable amount and 24,538,601 have complete components with an absolute residual above one cent. The published charge is preserved. All 535,901 vendor 7 records in 2025 have equal timestamps, including 527,952 with positive distance.

An October 2023 record has a pickup on 2023-10-06 and a dropoff on 1970-01-20. The [calendar extension](../dbt/models/marts/dimensions/dim_date.sql) added 10,227 days to the original 1998–2041 seed. The record retained both dates, raised the historical outlier flag and failed duration and speed eligibility. Across all months 70 records are flagged as historical date outliers. The acceptance rules and historical window were unchanged.

## Calendar scope and reporting

1,364 pickups occurred outside the named file month. Of those, 1,217 belong to another month within 2023–2025. The other 147 sum to USD 6,561.98. In the reporting window there are **128,202,401 pickups** totaling **USD 3,547,312,744.24**, with 148,243,490 reported passengers on 111,189,919 records. There are 128,201,639 dropoffs in the window and 909 outside. The May 2018 CMT/VTS comparison is separate.

See [calendar controls](../powerbi/event_controls.csv), [quality totals](../report/queries/controls.sql), [audit checks](../report/queries/audit_summary.sql) and [block timings](../report/queries/timings.sql).

## Capacity

The 412.30 GB host drive uses a 20% reserve (82.46 GB) and a 3 GB start margin. After cleanup, approximately 95.11 GB was free at the start of the second batch. At verification the drive had 94.62 GB free. Docker reused free blocks inside its existing virtual disk during the monthly loads. Temporary work for the subsequent BI extracts grew the virtual disk from 63.98 GB to 73.51 GB. C: had 84.76 GB free after extraction. The database occupied 26.55 GB, including 25.57 GB of trip partitions and indexes and 0.95 GB for the current Staging trip table. These are decimal GB. The second drive held 26 additional Parquet files totaling 1,529,213,649 bytes. The remaining ten files were already local.

## Check the submitted evidence offline

Run `python docs/verify_evidence.py` from the repository root. The script checks all 36 months in [independent Parquet totals](evidence/source_controls.csv), [run metadata](evidence/manifest.csv) and [published partitions](evidence/published.csv). It compares [DDS pickup-month totals](evidence/event_months.csv) with the [calendar controls](../powerbi/event_controls.csv). A blank DDS event month corresponds to the Outside row. Source figures are in cents, while the DDS extracts use USD.

## Repeat the database checks

From the repository root with the database running, use the commands below. See [the run guide](../README.md) for the independent Parquet checks.

```powershell
docker compose exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/tests/full_months.sql
docker compose exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/tests/backfill_controls.sql
docker compose exec -T db psql -X -v ON_ERROR_STOP=1 -U etl_runner -d yellow -f /database/tests/verify.sql
```

The first check uses the catalog and audit metadata to require all 36 months, full-file status and attached monthly partitions. The next two read fact rows to verify counts, lineage, totals and access. The three-month demo uses only `verify.sql`.
