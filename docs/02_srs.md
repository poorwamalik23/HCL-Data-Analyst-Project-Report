# Software Requirements Specification (SRS)
**Project:** Social Media Engagement Analysis (Sports & Entertainment)  
**Target Level:** B.Tech 2nd-Year Data Analytics Capstone  

---

## 1. Introduction
### 1.1 Purpose
This Software Requirements Specification defines the functional, non-functional, data, and acceptance requirements for the **Social Media Engagement Analysis** pipeline. The system ingests raw social media post and creator records, executes deterministic cleaning and quality logging, loads a star-schema warehouse (SQLite and Oracle-compatible SQL), runs analytical queries and Python KPI scripts, and exposes interactive dashboards and reproducible test reports.

### 1.2 Scope
The pipeline covers:
- Reproducible synthetic dataset generation (`data/raw/`) with realistic Sports & Entertainment metrics and controlled data-quality defects.
- Automated pandas cleaning (`scripts/clean_data.py`) producing `data/clean/` and `reports/data_quality_log.csv`.
- Star-schema relational modeling (`sql/sqlite/` and `sql/oracle/`).
- Python KPI calculation, PNG visualization, and Jupyter Notebook reporting.
- Interactive Streamlit dashboard (`app/streamlit_app.py`), Power BI / Excel implementation guides, and automated validation (`tests/test_pipeline.py`).

---

## 2. Overall Description
### 2.1 User Personas
- **Data Analyst / Student Developer**: Runs data generation, cleaning, SQL scripts, and automated tests; inspects `data_quality_log.csv`.
- **Content Strategist / Channel Manager**: Uses the Streamlit / Power BI dashboard to filter by platform, region, niche, and content type to pick optimal posting windows.
- **Evaluator / Reviewer**: Verifies deliverables, 10-post engagement rate math, Oracle & SQLite SQL scripts, and automated test results.

### 2.2 Assumptions
1. Engagement rate is defined uniformly across platforms as `(likes + comments + shares + saves) / views * 100` for active posts (`is_deleted = 0` and `views > 0`).
2. Deleted posts (`is_deleted = 1`) and zero-view posts (`views = 0`) must remain traceable in the cleaned fact table/audit log rather than being silently discarded.
3. Viral outliers are defined statistically (posts exceeding the 99th percentile of views or IQR fence `Q3 + 3 * IQR`, or explicitly marked viral events) and are flagged via `is_viral_outlier = 1` rather than removed.
4. Timestamps represent creator local-market posting times aligned with `dim_date` and `dim_time` (`hour_id` 0–23).

### 2.3 Constraints
1. Synthetic data generation must use a fixed random seed (`42`) so all outputs, KPIs, and test assertions are 100% deterministic.
2. Python scripts must run offline using standard open-source libraries (`pandas`, `numpy`, `matplotlib`, `streamlit`, `sqlite3`).
3. SQL logic must be delivered for both local SQLite execution and Oracle SQL syntax (`VARCHAR2`, `NUMBER`, `CREATE OR REPLACE VIEW`, `FETCH FIRST N ROWS ONLY`).

---

## 3. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| **FR1** | Generate deterministic raw CSV files (`raw_creators.csv`, `raw_posts.csv`) into `data/raw/` with fixed seed and documented injected quality issues. | High |
| **FR2** | Read raw CSVs, standardize text casing/aliases, resolve duplicates, repair or flag missing/invalid values, zero-view posts, deleted posts, and viral outliers without silently dropping rows. | High |
| **FR3** | Export cleaned star-schema CSVs (`dim_creator.csv`, `dim_content_type.csv`, `dim_date.csv`, `dim_time.csv`, `fact_post_engagement.csv`) to `data/clean/` and write `reports/data_quality_log.csv` (`issue, rule_applied, rows_affected`). | High |
| **FR4** | Provide SQLite and Oracle DDL scripts (`CREATE TABLE` with PK, FK, and `CHECK` constraints), load scripts, analytical queries (using `JOIN`, `GROUP BY`, `CASE`, and `LAG()`), and SQL views. | High |
| **FR5** | Compute core KPIs in Python, save them to `reports/kpis.json`, and generate 4 labeled PNG charts in `reports/figures/`. | High |
| **FR6** | Verify the engagement rate formula manually/programmatically on 10 sample posts and export `reports/engagement_10_posts_verification.csv`. | High |
| **FR7** | Provide an executed Jupyter Notebook (`notebooks/social_media_engagement_analysis.ipynb`) with explanatory markdown before each code cell and quantitative recommendations. | Medium |
| **FR8** | Provide an interactive Streamlit dashboard (`app/streamlit_app.py`) with sidebar filters, 4 KPI tiles, 3 reactive charts, and data source caption. | High |
| **FR9** | Provide automated pipeline tests (`tests/test_pipeline.py`) printing `PASS`/`FAIL` per case and saving `reports/test_results.csv`. | High |
| **FR10** | Provide step-by-step Power BI Desktop (`.pbix` build + DAX measures) and Excel Power Query guides plus a complete final report and viva prep guide. | Medium |

---

## 4. Non-Functional Requirements

| ID | Requirement | How Measured |
|---|---|---|
| **NFR1** | **Reproducibility**: Re-running the pipeline produces identical CSVs, KPIs, and test outputs. | Running `generate_data.py` -> `clean_data.py` -> `analyze_and_plot.py` yields identical `reports/kpis.json` values across runs. |
| **NFR2** | **Referential Integrity**: 100% of fact rows reference valid dimension keys. | `test_pipeline.py` asserts 0 orphan `creator_id`, `content_type_id`, `date_id`, or `hour_id` values. |
| **NFR3** | **Cross-Engine Consistency**: Python KPI totals match SQL query totals within floating-point tolerance (`<= 1e-4`). | `test_pipeline.py` compares Python `SUM(views)` and `AVG(engagement_rate)` against SQLite query results. |
| **NFR4** | **Performance**: Full end-to-end generation, cleaning, SQL load, and testing completes quickly on a standard laptop. | End-to-end pipeline execution finishes in under 15 seconds. |
| **NFR5** | **Auditability**: Every cleaning rule states its purpose in one line and logs exact row counts. | `reports/data_quality_log.csv` has non-null `issue`, `rule_applied`, and integer `rows_affected` for every rule. |

---

## 5. Data Requirements
- **Raw Entities**:
  - `raw_creators.csv`: Creator metadata (~60 rows + injected duplicates/casing issues).
  - `raw_posts.csv`: Post engagement events (~3,600+ rows across 12 months of 2025, covering 4 platforms, 5 regions, 6 Sports & Entertainment niches, and 6 content types).
- **Cleaned Star Schema**:
  - 4 Dimension tables (`dim_creator`, `dim_content_type`, `dim_date`, `dim_time`) and 1 Fact table (`fact_post_engagement`).
- **Required Edge Cases**:
  - Zero-view posts (`views = 0`)
  - Deleted posts (`is_deleted = 1`)
  - Viral outlier posts (`is_viral_outlier = 1`)
  - Duplicate IDs, missing values, invalid negative/date values, inconsistent text formatting.

---

## 6. Acceptance Criteria
1. All raw and cleaned CSVs exist and pass every check in `tests/test_pipeline.py` with status `PASS`.
2. `reports/engagement_10_posts_verification.csv` demonstrates exact agreement between manual formula `(likes+comments+shares+saves)/views*100`, Python calculation, and SQL query output for 10 distinct posts.
3. All 7 SQL queries (including `JOIN`, `GROUP BY`, `CASE`, and `LAG()`) execute cleanly in SQLite and export CSV outputs to `reports/sql_outputs/`, with Oracle equivalents documented and included in `sql/oracle/`.
4. All 4 PNG charts, executed Jupyter Notebook, Streamlit app, README, and final report exist and cite only verified numbers from generated artifacts.
