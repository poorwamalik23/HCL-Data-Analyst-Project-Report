# Final Project Report: Social Media Engagement Analysis (Sports & Entertainment)

## 1. Abstract
This project delivers an end-to-end data analytics pipeline for **Social Media Engagement Analysis** across Sports and Entertainment creators on YouTube, Instagram, X, and TikTok. Starting from a seeded synthetic export (`3,650` raw posts and `64` raw creator rows) containing realistic anomalies, the Python cleaning pipeline audits and resolves `19` data-quality rules (`398` row fixes/flags) into a 5-table star schema (`3,600` fact rows, `60` creators). SQL queries in SQLite and Oracle SQL dialects, Python KPI computations, `4` visualization PNGs, an executed Jupyter Notebook, and a Streamlit dashboard establish that `Short Video` leads content formats at **8.3774%** mean engagement rate, **Saturday** (**7.4554%**) and **20:00** (**8.2314%**) maximize engagement, and just **36 viral outlier posts** account for **17.39%** of total active views (`358,255,383`). All `7/7` automated validation checks pass.

---

## 2. Problem
Sports and entertainment media teams rely on raw social media analytics exports that suffer from zero-view records, soft-deleted posts, duplicate post IDs, inconsistent platform/content labels, invalid timestamps, and extreme viral outliers. Without a standardized engagement rate formula and an audited star-schema warehouse, decision-makers cannot compare content formats fairly, pinpoint optimal posting days and hours, or separate repeatable baseline performance from rare viral spikes.

---

## 3. Data and Cleaning
Raw inputs (`data/raw/raw_creators.csv` and `data/raw/raw_posts.csv`) were generated deterministically (`SEED = 42`) and cleaned by `scripts/clean_data.py` without silent row drops. Every rule is recorded in `reports/data_quality_log.csv`:

| Data Quality Issue | Rule Applied | Rows Affected |
|---|---|---:|
| Duplicate creator records | Keep first row per trimmed `creator_id` | 4 |
| Inconsistent creator platform text | Trim whitespace and map aliases to canonical platform names | 3 |
| Missing creator region | Fill missing creator `region` with `'Unknown'` | 4 |
| Inconsistent creator region text | Trim whitespace and map abbreviations (`IN`, `india`, etc.) | 4 |
| Exact duplicate post rows | Drop identical duplicate rows | 35 |
| Conflict duplicate `post_id` rows | Keep highest-counter record per duplicate `post_id` | 15 |
| Inconsistent post platform text | Standardize casing/aliases to `YouTube`, `Instagram`, `X`, `TikTok` | 35 |
| Negative post `duration_sec` | Convert sign errors to non-negative absolute values | 16 |
| Missing post `content_type` | Infer from `duration_sec` bucket | 28 |
| Inconsistent `content_type` text | Normalize hyphen/case variants to 6 standard formats | 38 |
| Deleted or removed posts | Retain with `is_deleted=1`; exclude from active KPIs | 65 |
| Invalid/out-of-range `published_at` | Impute using creator median valid 2025 timestamp | 12 |
| Out-of-range `posted_hour` | Replace values outside `0..23` from repaired `published_at` | 10 |
| Negative post `views` | Convert sign errors to non-negative absolute values | 14 |
| Missing post `views` | Impute with `content_type` median non-zero views | 18 |
| Missing `likes` or `comments` | Fill missing counters with `0` | 24 |
| Zero-view posts (`views = 0`) | Zero stray sync-lag counters; keep `engagement_rate` `NULL` | 25 |
| Impossible `likes > views` | Cap `likes` at `95%` of `views` | 12 |
| Extreme viral outlier posts | Flag active posts with `views >= 640,643` (`P99`) as `is_viral_outlier=1` | 36 |

---

## 4. Design
The clean warehouse uses a **Star Schema** (`docs/04_data_model_and_er.md` and `docs/er_diagram.drawio`):
- **Fact Table**: `fact_post_engagement` (`3,600` rows) storing `views`, `likes`, `comments`, `shares`, `saves`, `duration_sec`, `is_deleted`, `is_viral_outlier`, and `engagement_rate = (likes + comments + shares + saves) / views * 100` (computed only when `is_deleted = 0` and `views > 0`).
- **Dimensions**: `dim_creator` (`60` rows), `dim_content_type` (`6` rows), `dim_date` (`365` calendar rows for 2025), and `dim_time` (`24` hourly rows `00:00–23:00`).

---

## 5. Implementation
1. **Data Generation & Cleaning (`scripts/generate_data.py`, `scripts/clean_data.py`)**: Produces reproducible raw data and transforms it into `data/clean/*.csv` + `reports/data_quality_log.csv`.
2. **SQL Warehouse (`sql/sqlite/*.sql`, `sql/oracle/*.sql`, `scripts/load_and_query_sqlite.py`)**: Enforces PK, FK, and `CHECK` constraints, builds analytical views (`vw_active_post_metrics`, `vw_content_type_summary`), and executes `7` business queries (`JOIN`, `GROUP BY`, `CASE`, `LAG()`) saving CSVs to `reports/sql_outputs/`. Full Oracle 19c/21c equivalents (`DDL`, SQL*Loader `.ctl` templates, queries, and `CREATE OR REPLACE VIEW`) reside in `sql/oracle/`.
3. **Python Analytics, Notebook & Dashboard (`scripts/analyze_and_plot.py`, `notebooks/social_media_engagement_analysis.ipynb`, `app/streamlit_app.py`)**: Computes `reports/kpis.json`, verifies `10` benchmark posts in `reports/engagement_10_posts_verification.csv`, exports `4` labeled PNG figures, executes all notebook cells, and serves an interactive Streamlit app. Power BI Desktop (`.pbix` build + DAX measures) and Excel Power Query guides are documented in `docs/05_powerbi_guide.md` and `docs/06_excel_route.md`.

---

## 6. Results

| Metric / Segment | Verified Result |
|---|---:|
| Total Warehouse Posts / Active Posts / Deleted Posts | 3,600 / 3,535 / 65 |
| Zero-View Active Posts / Valid ER Posts | 25 / 3,510 |
| Total Active Views / Total Active Interactions | 358,255,383 / 25,770,192 |
| Mean Engagement Rate / Median Engagement Rate | 6.6430% / 6.0842% |
| Baseline Mean ER (excl. Outliers) / Viral Outlier Mean ER | 6.6342% / 7.4855% |
| Avg Views: Baseline vs. Viral Outliers (`36` posts) | 85,189.55 vs. 1,730,746.53 (17.39% of views) |
| Interaction Mix (Likes / Shares / Comments / Saves) | 69.95% / 12.17% / 10.63% / 7.25% |
| #1 Content Type: `Short Video` (`903` posts) | 8.3774% mean ER (7.9205% median) |
| #2 Content Type: `Highlight Reel` (`722` posts) | 7.6795% mean ER (6.8721% median) |
| #6 Content Type: `Long-Form Video` (`510` posts) | 4.5939% mean ER (3.9072% median) |
| Best Posting Day / Best Hour / Best Day-Hour (>=10 posts) | Saturday (7.4554%) / 20:00 (8.2314%) / Saturday 14:00 (10.6509%) |
| Top Platform by Mean ER: `TikTok` (`874` posts) | 8.0007% mean ER (104,159,543 views) |
| Top Region by Total Views: `North America` (`994` posts) | 104,428,929 views (7.1980% mean ER) |
| Peak Monthly Views (`2025-04`) / Peak Monthly Mean ER (`2025-05`) | 38,341,851 views / 7.9628% |

---

## 7. Insights and Recommendations
1. **Double Down on Short-Form Formats**: `Short Video` (`8.3774%`) and `Highlight Reel` (`7.6795%`) outperform `Long-Form Video` (`4.5939%`) in engagement rate, while `Long-Form Video` earns the highest views per post (`153,401.12`). Creators should pair flagship long-form releases with derivative short clips.
2. **Focus Publishing on Weekend & Evening Prime Slots**: **Saturday** (`7.4554%`), **Friday** (`7.4110%`), and **Sunday** (`7.0077%`) lead weekdays (`Wednesday` lowest at `5.7599%`), while **20:00** (`8.2314%`) and **Saturday 14:00** (`10.6509%`) deliver peak interaction efficiency.
3. **Evaluate Creators on Baseline & Median Benchmarks**: Because `36` viral posts generate `17.39%` of total views (`1.73M` average views vs. `85.2K` baseline), monthly creator reviews should use median ER (`6.0842%`) and non-outlier mean ER (`6.6342%`) rather than unadjusted mean views.

---

## 8. Testing
Automated verification in `tests/test_pipeline.py` achieved **7/7 PASS** (`reports/test_results.csv`):
- `T1`: Zero duplicate primary keys across all 5 star-schema tables.
- `T2`: Zero missing required fields (`engagement_rate` null only on deleted or zero-view posts).
- `T3`: Zero negative counters, zero out-of-range hours, and zero `likes > views` violations.
- `T4`: Exact Python vs. SQLite agreement (`358,255,383` total active views and `6.6430%` mean ER).
- `T5`: Zero orphan foreign keys across all 4 dimensions.
- `T6`: All `10` benchmark posts in `reports/engagement_10_posts_verification.csv` verified to `0.000000` difference across manual formula, Python, and SQLite.
- `T7`: `19` data-quality audit rules logged (`398` total rows touched).

---

## 9. Limitations
- The dataset is synthetic (`SEED = 42`) rather than live API telemetry from YouTube Data API or Instagram Graph API.
- Posting times represent local-market clock hours without explicit viewer timezone splits.
- A binary `.pbix` file must be saved inside Power BI Desktop on Windows using the steps in `docs/05_powerbi_guide.md` (not generated headlessly).

---

## 10. Conclusion
The project fulfills every analytical, architectural, and quality-audit requirement for Sports & Entertainment Social Media Engagement Analysis: raw anomalies are transparently logged, the star schema runs cleanly in SQLite with full Oracle SQL scripts, engagement rate math is verified across 10 benchmark posts and 7 automated tests, and clear scheduling and format recommendations are delivered across Jupyter, PNG visuals, and Streamlit.

---

## 11. References
- Kaggle Public Benchmarks: *Trending YouTube Video Statistics* (datasnaek, CC0), *YouTube Trending Videos Dataset* (rsrishav, CC0), *Social Media Engagement Dataset* (subashmaster0411).
- Project Specifications: `docs/01_problem_statement_and_kpis.md`, `docs/02_srs.md`, `docs/03_data_dictionary.md`, `docs/04_data_model_and_er.md`.
