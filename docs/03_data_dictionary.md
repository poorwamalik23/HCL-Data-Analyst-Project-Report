# Data Dictionary & Dataset Reference

## 1. Public Datasets Reference (Alternative / Benchmark Options)
Per Prompt **P4**, three public datasets that match this domain (Sports & Entertainment social media engagement) are listed below alongside our seeded synthetic dataset used in this repository:

| # | Dataset Name | Platform / Source | License | Link |
|---|---|---|---|---|
| 1 | **Trending YouTube Video Statistics** | Kaggle (datasnaek) | CC0: Public Domain | https://www.kaggle.com/datasets/datasnaek/youtube-new |
| 2 | **YouTube Trending Videos Dataset (Daily Updated)** | Kaggle (rsrishav) | CC0: Public Domain | https://www.kaggle.com/datasets/rsrishav/youtube-trending-video-dataset |
| 3 | **Social Media Engagement Dataset** | Kaggle (subashmaster0411) | CC0 / Open Data | https://www.kaggle.com/datasets/subashmaster0411/social-media-engagement-dataset |

> **Why Synthetic Data Was Generated Here (`SEED = 42`)**: Public datasets rarely contain all required edge cases in one place (explicit deleted post flags, zero-view sync-lag anomalies, inconsistent text casing, duplicate IDs, and timestamp hour granularity across 4 platforms). Generating a deterministic synthetic dataset gives 100% reproducibility and full testability.

---

## 2. Raw Tables (`data/raw/`)

### `raw_creators.csv` (64 rows before deduplication)
| Table | Column | Type | Description | Example / Rule |
|---|---|---|---|---|
| raw_creators | creator_id | STRING | Unique creator identifier | `CR001` (Primary Key after deduplication) |
| raw_creators | creator_handle | STRING | Creator social handle | `@cric_central_01` |
| raw_creators | creator_name | STRING | Display name of channel/account | `Cric Central` |
| raw_creators | platform | STRING | Source social platform (contains casing/alias noise) | `YouTube`, `youtube `, `ig` -> normalized |
| raw_creators | region | STRING | Geographic market (contains nulls/aliases) | `LATAM`, `IN`, `india`, `NaN` -> normalized |
| raw_creators | niche | STRING | Sports or Entertainment sub-domain | `Cricket`, `Football`, `Esports`, `Music & Concerts` |
| raw_creators | follower_tier | STRING | Audience size bracket | `Micro (<100K)` to `Mega (5M+)` |
| raw_creators | subscriber_count | INTEGER | Total followers/subscribers | `2695794` (>= 0) |

### `raw_posts.csv` (3,650 rows before deduplication)
| Table | Column | Type | Description | Example / Rule |
|---|---|---|---|---|
| raw_posts | post_id | STRING | Unique post identifier (contains duplicates) | `POST00001` |
| raw_posts | creator_id | STRING | Foreign key to creator | `CR051` |
| raw_posts | platform | STRING | Platform name (contains inconsistent text) | `X`, `youtube `, `Tik Tok` |
| raw_posts | content_type | STRING | Content format (contains nulls/aliases) | `Long-Form Video`, `short-video`, `NaN` |
| raw_posts | post_title | STRING | Title/caption of the post | `Behind the Scenes in Cricket` |
| raw_posts | published_at | STRING | Publish timestamp (contains invalid dates) | `2025-11-22 16:28:00`, `invalid_date` |
| raw_posts | posted_hour | INTEGER | Hour of day 0–23 (contains `-1` and `25`) | `16` (valid range 0–23) |
| raw_posts | duration_sec | INTEGER | Media duration in seconds (contains negatives) | `856` (>= 0) |
| raw_posts | views | FLOAT | Total post views (contains `0`, negatives, nulls) | `34652.0` (>= 0) |
| raw_posts | likes | FLOAT | Total likes (contains nulls and `likes > views`) | `821.0` (>= 0) |
| raw_posts | comments | FLOAT | Total comments (contains nulls) | `128.0` (>= 0) |
| raw_posts | shares | INTEGER | Total shares/reposts | `159` (>= 0) |
| raw_posts | saves | INTEGER | Total bookmarks/saves | `121` (>= 0) |
| raw_posts | post_status | STRING | Active vs deleted status variants | `active`, `deleted`, `DELETED`, `Removed` |

---

## 3. Clean Star-Schema Tables (`data/clean/`) — Excel-Ready Table

| Table | Column | Type | Description | Example / Rule |
|---|---|---|---|---|
| dim_creator | creator_id | VARCHAR(10) | Primary key for creator | `CR001`, unique non-null |
| dim_creator | creator_handle | VARCHAR(60) | Normalized handle | `@cric_central_01` |
| dim_creator | creator_name | VARCHAR(80) | Creator display name | `Cric Central` |
| dim_creator | platform | VARCHAR(20) | Standardized platform | `YouTube`, `Instagram`, `X`, `TikTok` |
| dim_creator | region | VARCHAR(30) | Standardized geographic region | `India`, `North America`, `Europe`, `LATAM`, `APAC`, `Unknown` |
| dim_creator | niche | VARCHAR(40) | Sports & Entertainment niche | `Cricket`, `Football`, `Esports`, `Music & Concerts`, `Movies & Trailers`, `Comedy & Pop Culture` |
| dim_creator | follower_tier | VARCHAR(25) | Audience size tier | `Micro (<100K)`, `Mid (100K-1M)`, `Macro (1M-5M)`, `Mega (5M+)` |
| dim_creator | subscriber_count | INTEGER | Subscriber count | `2695794`, `>= 0` |
| dim_content_type | content_type_id | INTEGER | Surrogate PK for content type | `1` to `6` |
| dim_content_type | content_type | VARCHAR(30) | Standardized format name | `Short Video`, `Highlight Reel`, `Live Stream`, `Carousel Post`, `Podcast Clip`, `Long-Form Video` |
| dim_content_type | format_category | VARCHAR(20) | Short vs Long vs Static | `Short-Form`, `Long-Form`, `Visual/Static` |
| dim_content_type | target_duration_bucket | VARCHAR(25) | Typical runtime range | `15-60s`, `60-240s`, `20-90m`, `0s (Static)` |
| dim_date | date_id | INTEGER | Primary key in `YYYYMMDD` format | `20251122` |
| dim_date | full_date | DATE | ISO calendar date | `2025-11-22` |
| dim_date | year | INTEGER | Calendar year | `2025` |
| dim_date | quarter | INTEGER | Calendar quarter (1–4) | `4` |
| dim_date | month_num | INTEGER | Month number (1–12) | `11` |
| dim_date | month_name | VARCHAR(15) | Full month name | `November` |
| dim_date | year_month | VARCHAR(7) | Year-Month sorting label | `2025-11` |
| dim_date | day_of_week | VARCHAR(12) | Weekday name | `Saturday` |
| dim_date | day_num_of_week | INTEGER | ISO weekday (1=Mon .. 7=Sun) | `6` |
| dim_date | is_weekend | INTEGER | Weekend flag (`1`=Sat/Sun, `0`=Mon–Fri) | `1` |
| dim_time | hour_id | INTEGER | Primary key hour of day (0–23) | `16` |
| dim_time | hour_24 | INTEGER | 24-hour clock integer (0–23) | `16` |
| dim_time | hour_label | VARCHAR(10) | Formatted HH:00 label | `16:00` |
| dim_time | time_slot | VARCHAR(25) | Daypart bucket | `Late Night (00-05)`, `Morning (06-11)`, `Afternoon (12-17)`, `Evening Prime (18-23)` |
| fact_post_engagement | post_id | VARCHAR(15) | Primary key for post | `POST00001` |
| fact_post_engagement | creator_id | VARCHAR(10) | Foreign key -> `dim_creator` | `CR051` |
| fact_post_engagement | content_type_id | INTEGER | Foreign key -> `dim_content_type` | `6` |
| fact_post_engagement | date_id | INTEGER | Foreign key -> `dim_date` | `20251122` |
| fact_post_engagement | hour_id | INTEGER | Foreign key -> `dim_time` | `16` |
| fact_post_engagement | post_title | VARCHAR(160) | Post title | `Behind the Scenes in Cricket` |
| fact_post_engagement | published_at | DATETIME | Repaired ISO timestamp | `2025-11-22 16:28:00` |
| fact_post_engagement | duration_sec | INTEGER | Non-negative runtime seconds | `856`, `>= 0` |
| fact_post_engagement | views | INTEGER | Non-negative view count | `34652`, `>= 0` |
| fact_post_engagement | likes | INTEGER | Non-negative likes (`<= views` if `views > 0`) | `821`, `>= 0` |
| fact_post_engagement | comments | INTEGER | Non-negative comments | `128`, `>= 0` |
| fact_post_engagement | shares | INTEGER | Non-negative shares | `159`, `>= 0` |
| fact_post_engagement | saves | INTEGER | Non-negative saves | `121`, `>= 0` |
| fact_post_engagement | is_deleted | INTEGER | Soft-delete flag (`1`=deleted, `0`=active) | `0` |
| fact_post_engagement | is_viral_outlier | INTEGER | Viral outlier flag (`1` if `views >= P99`, else `0`) | `0` |
| fact_post_engagement | engagement_rate | FLOAT | `(likes+comments+shares+saves)/views*100` for active `views>0`; else NULL | `3.5467` |
