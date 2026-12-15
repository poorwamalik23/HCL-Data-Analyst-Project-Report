# Viva Preparation & Code Walkthrough (Prompt P18)

## 1. Line-by-Line Explanation of Core Logic (`clean_data.py` & `analyze_and_plot.py`)
1. **Deduplication (`drop_duplicates`)**: First removes exact duplicate rows, then sorts by `post_id` and `likes` and keeps the last row (`keep='last'`) so conflict duplicates retain the latest interaction counts.
2. **Text Standardization (`PLATFORM_MAP`, `CONTENT_TYPE_MAP`, `REGION_MAP`)**: Strips extra spaces, lowercases strings, and maps aliases (`ig` -> `Instagram`, `short-video` -> `Short Video`) before grouping so metrics aren't split across duplicate labels.
3. **Edge-Case Protection (`is_deleted`, `views == 0`, `likes > views`)**: Instead of silently deleting anomalous rows, deleted posts are flagged with `is_deleted = 1`, zero-view posts get `engagement_rate = NULL` (avoiding division by zero), and raw counter glitches where `likes > views` are capped at `95%` of views and logged in `reports/data_quality_log.csv`.
4. **Viral Outlier Flagging (`np.percentile(..., 99)`)**: Computes the 99th percentile threshold (`640,643` views) over active non-zero posts and sets `is_viral_outlier = 1` so both headline and baseline KPIs can be compared fairly.
5. **Engagement Rate Formula**: Uses `np.where((is_deleted == 0) & (views > 0), round((likes + comments + shares + saves) / views * 100, 4), np.nan)` to standardize comparison across all platforms.

---

## 2. Ten Viva Questions & Model Answers

1. **Q1: Why did you include `saves` and `shares` in the engagement rate formula instead of only `likes`?**  
   *Answer:* Shares and saves signal high-intent audience value (especially on Short Video and Carousel Posts), whereas likes alone can overstate passive scrolling.
2. **Q2: Why did you divide by `views` instead of `subscriber_count`?**  
   *Answer:* Algorithmic feeds on TikTok, YouTube Shorts, and Instagram Reels distribute posts far beyond a creator's follower base; dividing by views measures how engaging a post was to everyone who actually saw it.
3. **Q3: How do you prevent a `ZeroDivisionError` when `views = 0`?**  
   *Answer:* In Python (`np.where` + `replace(0, np.nan)`) and SQL (`WHERE views > 0` / `NULLIF(views, 0)`), zero-view posts receive `NULL` (`NaN`) engagement rate and are excluded from rate averages while still staying in the warehouse.
4. **Q4: Why didn't you delete the 65 deleted posts and 36 viral outliers from the CSV?**  
   *Answer:* Silently dropping rows breaks auditability. Keeping `is_deleted` and `is_viral_outlier` flags lets analysts audit deletion volume, check outlier skew (`17.39%` of views), and filter cleanly in SQL/Power BI/Streamlit.
5. **Q5: What is the difference between a Star Schema and a flat CSV?**  
   *Answer:* A Star Schema separates repetitive attributes (`dim_creator`, `dim_content_type`, `dim_date`, `dim_time`) from numeric events (`fact_post_engagement`), reducing storage redundancy, enforcing referential integrity via foreign keys, and enabling fast Power BI/SQL slicing.
6. **Q6: What changes when moving your SQLite DDL and queries to Oracle SQL?**  
   *Answer:* `TEXT` becomes `VARCHAR2(n)`, `INTEGER`/`REAL` become `NUMBER`, `LIMIT 15` becomes `FETCH FIRST 15 ROWS ONLY`, `DROP TABLE IF EXISTS` becomes `DROP TABLE ... CASCADE CONSTRAINTS`, and Oracle supports `CREATE OR REPLACE VIEW` and `PERCENTILE_CONT(0.5)` for SQL medians.
7. **Q7: Why does `Long-Form Video` rank last in engagement rate (`4.5939%`) despite having the highest average views (`153,401`)?**  
   *Answer:* Because engagement rate is interactions divided by views. Long-form videos earn large view counts, so even healthy interaction counts produce a smaller percentage than punchy 15–60s `Short Video` clips (`8.3774%`).
8. **Q8: Why did you report both Mean (`6.6430%`) and Median (`6.0842%`) engagement rate?**  
   *Answer:* Engagement metrics are right-skewed due to viral outliers; the median represents the typical post's performance without being pulled upward by extreme spikes.
9. **Q9: How did you verify that Python and SQL produced identical results?**  
   *Answer:* `tests/test_pipeline.py` (Test `T4` & `T6`) queries `data/social_media.db` directly and asserts that total active views (`358,255,383`), mean ER (`6.6430%`), and all 10 benchmark post engagement rates match Python within `1e-4`.
10. **Q10: How does `LAG()` in Query 7 help content analysts?**  
    *Answer:* `LAG(total_views) OVER (ORDER BY month_num)` compares each month directly against the previous month in a single SQL pass, computing Month-over-Month view growth (%) without self-joins.
