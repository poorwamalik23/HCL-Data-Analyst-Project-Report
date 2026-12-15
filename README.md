# Social Media Engagement Analysis (Sports & Entertainment)

End-to-end B.Tech Data Analytics capstone project covering reproducible synthetic data generation, auditable Python data cleaning, Star Schema modeling (SQLite & Oracle SQL), KPI computation, 10-post engagement verification, Jupyter Notebook analysis, Power BI / Excel implementation guides, a Streamlit dashboard, and automated pipeline tests.

---

## 1. Problem Statement
Sports and entertainment creators publish across YouTube, Instagram, X, and TikTok, but raw exports contain zero-view records, deleted posts, duplicate IDs, inconsistent labels, invalid timestamps, and extreme viral outliers that distort average performance metrics. This project implements a standardized engagement rate pipeline (`(likes + comments + shares + saves) / views * 100`) over a 5-table Star Schema to rank content formats, discover optimal posting days and hours, and quantify viral outlier skew.

---

## 2. Key Results (Verified from `reports/kpis.json`)
- **Warehouse Coverage**: `3,600` deduplicated posts (`3,535` active, `65` deleted, `25` zero-view active, `3,510` valid engagement-rate posts) across `60` creators (`64` raw creator rows, `3,650` raw post rows).
- **Total Reach & Engagement**: `358,255,383` total active views, `25,770,192` total interactions, **6.6430%** mean engagement rate (**6.0842%** median).
- **Top Content Types**: **Short Video** ranks #1 (**8.3774%** mean ER, **7.9205%** median), followed by **Highlight Reel** (**7.6795%**), **Live Stream** (**6.3656%**), **Carousel Post** (**5.5116%**), **Podcast Clip** (**5.4094%**), and **Long-Form Video** (**4.5939%**).
- **Best Posting Day & Hour**: **Saturday** leads all days (**7.4554%** mean ER), **20:00 (`Evening Prime`)** leads all hours (**8.2314%**), and **Saturday 14:00** leads day-hour slots with >=10 posts (**10.6509%**).
- **Viral Outlier Skew**: `36` viral outlier posts (top 1.0%, `>= 640,643` views) average `1,730,746.53` views (vs. `85,189.55` baseline) and generate **17.39%** of all active views.
- **Validation**: `7/7` automated tests in `tests/test_pipeline.py` **PASS**, including exact `0.000000` variance across `10` verified posts (`reports/engagement_10_posts_verification.csv`).

---

## 3. Folder Structure
```text
social-media-engagement-analysis/
├── app/
│   └── streamlit_app.py                     # Interactive Streamlit dashboard (4 KPIs, 3 charts, filters)
├── data/
│   ├── raw/
│   │   ├── raw_creators.csv                 # Seeded raw creator export (64 rows with anomalies)
│   │   └── raw_posts.csv                    # Seeded raw post export (3,650 rows with anomalies)
│   ├── clean/
│   │   ├── dim_creator.csv                  # Cleaned creator dimension (60 rows)
│   │   ├── dim_content_type.csv             # Content format dimension (6 rows)
│   │   ├── dim_date.csv                     # 2025 calendar dimension (365 rows)
│   │   ├── dim_time.csv                     # 24-hour time dimension (24 rows)
│   │   └── fact_post_engagement.csv         # Cleaned star-schema fact table (3,600 rows)
│   └── social_media.db                      # Generated SQLite warehouse
├── docs/
│   ├── 01_problem_statement_and_kpis.md     # Problem statement, objectives, 5 questions, KPI rules
│   ├── 02_srs.md                            # Software Requirements Specification (FR1-10, NFR1-5)
│   ├── 03_data_dictionary.md                # Public datasets + Excel-ready data dictionary
│   ├── 04_data_model_and_er.md              # Star schema, Mermaid ER diagram, SQLite vs Oracle notes
│   ├── 05_powerbi_guide.md                  # Click-by-click Power BI Desktop + DAX guide
│   ├── 06_excel_route.md                    # Excel Power Query + Pivot + Slicer guide
│   ├── 07_final_report.md                   # Complete academic project report
│   ├── 08_viva_prep.md                      # Line-by-line code walkthrough + 10 viva Q&As
│   └── er_diagram.drawio                    # Draw.io Star Schema ER diagram file
├── notebooks/
│   └── social_media_engagement_analysis.ipynb  # Executed Jupyter notebook with charts & insights
├── reports/
│   ├── figures/
│   │   ├── 01_monthly_trend.png
│   │   ├── 02_by_region.png
│   │   ├── 03_by_content_type.png
│   │   └── 04_best_posting_window_and_outliers.png
│   ├── sql_outputs/                         # CSV exports for Q1..Q7 SQL queries
│   ├── data_quality_log.csv                 # 19 cleaning rules with exact rows_affected
│   ├── engagement_10_posts_verification.csv # 10-post engagement rate verification table
│   ├── kpis.json                            # Machine-readable KPI summary
│   └── test_results.csv                     # Automated PASS/FAIL test log
├── scripts/
│   ├── generate_data.py                     # Reproducible raw CSV generator (SEED=42)
│   ├── clean_data.py                        # Pandas cleaner + quality audit logger
│   ├── load_and_query_sqlite.py             # SQLite DDL loader + 7-query runner
│   └── analyze_and_plot.py                  # KPI calculator, 10-post verifier, 4 PNG charts
├── sql/
│   ├── sqlite/
│   │   ├── schema.sql
│   │   ├── views.sql
│   │   └── queries.sql
│   └── oracle/
│       ├── 01_ddl.sql
│       ├── 02_load_sqlldr_guide.sql
│       ├── 03_queries.sql
│       └── 04_views.sql
├── tests/
│   └── test_pipeline.py                     # 7-case automated pipeline validation suite
├── requirements.txt
└── README.md
```

---

## 4. How to Run in 5 Steps
```powershell
# 1. Install dependencies (if not already present)
pip install -r requirements.txt

# 2. Generate raw data and run the cleaning pipeline
python scripts/generate_data.py
python scripts/clean_data.py

# 3. Build SQLite warehouse and run all 7 analytical SQL queries
python scripts/load_and_query_sqlite.py

# 4. Compute KPIs, verify 10 posts, generate 4 PNG charts, and run tests
python scripts/analyze_and_plot.py
python tests/test_pipeline.py

# 5. Launch the interactive Streamlit dashboard
streamlit run app/streamlit_app.py
```

---

## 5. Data Source & Assumptions
- **Data Source**: Deterministic synthetic Sports & Entertainment dataset (`SEED = 42`) modeled after public YouTube & social engagement benchmarks (listed in `docs/03_data_dictionary.md`).
- **Key Assumptions**:
  1. `engagement_rate (%) = (likes + comments + shares + saves) / views * 100` for active posts (`is_deleted = 0` and `views > 0`).
  2. Deleted (`is_deleted = 1`) and zero-view (`views = 0`) posts are retained in `fact_post_engagement.csv` with `NULL` engagement rate so no rows are silently dropped.
  3. Viral outliers (`views >= P99`, i.e., `640,643`) are flagged via `is_viral_outlier = 1` rather than removed.

---

## 6. AI Usage & Demo
- **AI Usage**: Used as an engineering assistant to scaffold deterministic data generation, cleaning audit logs, SQLite/Oracle SQL scripts, visualization code, documentation, and unit tests; all outputs and formulas were programmatically verified via `tests/test_pipeline.py` and `reports/engagement_10_posts_verification.csv`.
- **Interactive Demo**: Run `streamlit run app/streamlit_app.py` locally (`http://localhost:8501`), or follow `docs/05_powerbi_guide.md` to open and save the Power BI `.pbix` report.
