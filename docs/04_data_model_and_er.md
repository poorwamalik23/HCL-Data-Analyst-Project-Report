# Star Schema Data Model & ER Diagram

## 1. Star Schema Overview
The warehouse uses a classic **Star Schema** centered on `fact_post_engagement` surrounded by 4 conformed dimensions:
- **`dim_creator`** (`creator_id` PK) — creator profile, platform, region, Sports/Entertainment niche, follower tier.
- **`dim_content_type`** (`content_type_id` PK) — content format (`Short Video`, `Highlight Reel`, `Live Stream`, `Carousel Post`, `Podcast Clip`, `Long-Form Video`).
- **`dim_date`** (`date_id` PK as `YYYYMMDD`) — calendar hierarchy (year, quarter, month, day of week, weekend flag).
- **`dim_time`** (`hour_id` PK `0..23`) — 24-hour clock and daypart time slot (`Late Night`, `Morning`, `Afternoon`, `Evening Prime`).

## 2. Entity-Relationship Diagram (Mermaid)

```mermaid
erDiagram
    dim_creator ||--o{ fact_post_engagement : "creator_id"
    dim_content_type ||--o{ fact_post_engagement : "content_type_id"
    dim_date ||--o{ fact_post_engagement : "date_id"
    dim_time ||--o{ fact_post_engagement : "hour_id"

    dim_creator {
        TEXT creator_id PK
        TEXT creator_handle
        TEXT creator_name
        TEXT platform
        TEXT region
        TEXT niche
        TEXT follower_tier
        INTEGER subscriber_count
    }

    dim_content_type {
        INTEGER content_type_id PK
        TEXT content_type
        TEXT format_category
        TEXT target_duration_bucket
    }

    dim_date {
        INTEGER date_id PK
        TEXT full_date
        INTEGER year
        INTEGER quarter
        INTEGER month_num
        TEXT month_name
        TEXT year_month
        TEXT day_of_week
        INTEGER day_num_of_week
        INTEGER is_weekend
    }

    dim_time {
        INTEGER hour_id PK
        INTEGER hour_24
        TEXT hour_label
        TEXT time_slot
    }

    fact_post_engagement {
        TEXT post_id PK
        TEXT creator_id FK
        INTEGER content_type_id FK
        INTEGER date_id FK
        INTEGER hour_id FK
        TEXT post_title
        TEXT published_at
        INTEGER duration_sec
        INTEGER views
        INTEGER likes
        INTEGER comments
        INTEGER shares
        INTEGER saves
        INTEGER is_deleted
        INTEGER is_viral_outlier
        REAL engagement_rate
    }
```

> A ready-to-open draw.io diagram file is included at `docs/er_diagram.drawio`.

## 3. SQLite vs. Oracle SQL Differences (P7 & P8)

| Feature | SQLite (`sql/sqlite/`) | Oracle (`sql/oracle/`) |
|---|---|---|
| **String Data Type** | `TEXT` | `VARCHAR2(n)` with explicit max lengths |
| **Numeric Types** | `INTEGER`, `REAL` | `NUMBER(p)` and `NUMBER(10, 4)` |
| **Date / Timestamp** | `TEXT` (`YYYY-MM-DD`) | `DATE` and `TIMESTAMP` |
| **Constraint Naming** | Inline `CHECK (...)` / `FOREIGN KEY` | Named constraints (`CONSTRAINT pk_fact_post PRIMARY KEY`, `CONSTRAINT chk_...`) |
| **Table Dropping** | `DROP TABLE IF EXISTS tbl;` | `DROP TABLE tbl CASCADE CONSTRAINTS;` |
| **Row Limiting** | `LIMIT 15` | `FETCH FIRST 15 ROWS ONLY` |
| **Views** | `DROP VIEW IF EXISTS ...; CREATE VIEW ...` | `CREATE OR REPLACE VIEW ...` |
| **Median in SQL** | Computed in Python (`pandas.Series.median`) | Native `PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY engagement_rate)` |
| **GROUP BY Alias** | Allows column aliases from `SELECT` in `GROUP BY` | Requires repeating `CASE` expression in `GROUP BY` (or wrapping in a CTE/subquery) |

## 4. Draw.io Layout Guide (if editing manually)
1. Place **`fact_post_engagement`** in the center as a 16-row Entity table (`post_id` PK at top, 4 FK columns `creator_id`, `content_type_id`, `date_id`, `hour_id` grouped below PK).
2. Place **`dim_creator`** top-left, **`dim_content_type`** bottom-left, **`dim_date`** top-right, and **`dim_time`** bottom-right.
3. Connect each dimension PK to the matching FK in `fact_post_engagement` using **1-to-Many (crow's-foot)** connectors (`1` on dimension side, `0..N` on fact side).
