# Blinkit Quick-Commerce Delivery Bottleneck Diagnosis

Ops-analytics investigation into 10-minute delivery SLA slippage across 8 dark-store clusters (17 dark stores, 6 product categories, 4,947 orders over 8 weeks) in Mumbai and Bengaluru.

---

## Part A — Database Foundation in MySQL

### A3 — Row Counts & Aggregate Totals

| Metric | Value |
| :--- | :---: |
| `clusters` row count | 8 |
| `dark_stores` row count | 17 |
| `categories` row count | 6 |
| `orders` row count | 4947 |
| `SUM(delivery_minutes)` | 45822 |
| `SUM(order_value_inr)` | 1826582 |

### A4 — Referential Integrity & Zero-Order Store Checks

#### `-- A4a` Orphan Orders Count
| `orphan_orders` |
| :---: |
| 0 |

#### `-- A4b` Store Order Counts via `COUNT(orders.order_id)`
| `store_id` | `store_name` | `order_count` |
| :---: | :--- | :---: |
| 17 | Thane East Pilot DS-17 | 0 |
| 8 | Mulund DS-8 | 190 |
| 16 | Bannerghatta DS-16 | 198 |
| 7 | Thane West DS-7 | 237 |
| 6 | Nerul DS-6 | 248 |
| 15 | Electronic City DS-15 | 258 |
| 3 | Colaba DS-3 | 293 |
| 5 | Vashi DS-5 | 312 |
| 11 | Whitefield DS-11 | 319 |
| 14 | MG Road DS-14 | 319 |
| 4 | Worli DS-4 | 341 |
| 12 | Marathahalli DS-12 | 342 |
| 1 | Andheri West DS-1 | 348 |
| 13 | Indiranagar DS-13 | 364 |
| 10 | HSR Layout DS-10 | 366 |
| 2 | Bandra West DS-2 | 396 |
| 9 | Koramangala DS-9 | 416 |

**Zero-order store identified:** `store_id = 17` (`Thane East Pilot DS-17`) has `0` orders.

#### `-- A4c` Store Order Counts via `COUNT(*)`
| `store_id` | `store_name` | `row_count` |
| :---: | :--- | :---: |
| 17 | Thane East Pilot DS-17 | 1 |
| 8 | Mulund DS-8 | 190 |
| 16 | Bannerghatta DS-16 | 198 |
| ... | *(all other stores unchanged)* | ... |

**Explanation:** Because `LEFT JOIN` preserves every row from `dark_stores`, `Thane East Pilot DS-17` still produces one joined output row with `NULL` values in all `orders` columns, so `COUNT(*)` counts that non-empty joined row and returns `1`. In contrast, `COUNT(orders.order_id)` ignores `NULL` values in `orders.order_id`, returning the true order count of `0`.

### A5 — Transaction Demonstration

```sql
START TRANSACTION;
SELECT COUNT(*) AS store16_week8_count FROM orders WHERE store_id = 16 AND order_week = 8;
DELETE FROM orders WHERE store_id = 16 AND order_week = 8;
SELECT COUNT(*) AS total_after_delete FROM orders;
ROLLBACK;
SELECT COUNT(*) AS total_after_rollback FROM orders;