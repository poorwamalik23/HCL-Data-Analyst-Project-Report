-- 7 Analytical SQL Queries (SQLite Dialect, with Oracle Differences Noted)

-- [Q1] Overall Headline KPIs & Edge Case Summary
-- Oracle diff: Use ROUND(..., 4) identically; replace NULLIF(x, 0) identically.
SELECT
    COUNT(*) AS total_posts_in_warehouse,
    SUM(CASE WHEN is_deleted = 0 THEN 1 ELSE 0 END) AS active_posts,
    SUM(CASE WHEN is_deleted = 1 THEN 1 ELSE 0 END) AS deleted_posts,
    SUM(CASE WHEN is_deleted = 0 AND views = 0 THEN 1 ELSE 0 END) AS zero_view_active_posts,
    SUM(CASE WHEN is_deleted = 0 AND is_viral_outlier = 1 THEN 1 ELSE 0 END) AS viral_outlier_posts,
    SUM(CASE WHEN is_deleted = 0 THEN views ELSE 0 END) AS total_active_views,
    SUM(CASE WHEN is_deleted = 0 THEN (likes + comments + shares + saves) ELSE 0 END) AS total_active_interactions,
    ROUND(AVG(CASE WHEN is_deleted = 0 AND views > 0 THEN engagement_rate END), 4) AS mean_engagement_rate_pct,
    ROUND(AVG(CASE WHEN is_deleted = 0 AND views > 0 AND is_viral_outlier = 0 THEN engagement_rate END), 4) AS baseline_mean_er_pct
FROM fact_post_engagement;

-- [Q2] Top Content Types Ranked by Mean Engagement Rate (Q1 Business Question)
-- Oracle diff: Identical ANSI SQL JOIN + GROUP BY + ROUND.
SELECT
    ct.content_type,
    ct.format_category,
    COUNT(*) AS active_posts,
    SUM(f.views) AS total_views,
    ROUND(AVG(f.views), 2) AS avg_views_per_post,
    ROUND(AVG(f.engagement_rate), 4) AS mean_engagement_rate_pct,
    ROUND(AVG(CASE WHEN f.is_viral_outlier = 0 THEN f.engagement_rate END), 4) AS non_outlier_mean_er_pct
FROM fact_post_engagement f
JOIN dim_content_type ct ON f.content_type_id = ct.content_type_id
WHERE f.is_deleted = 0
  AND f.views > 0
GROUP BY ct.content_type, ct.format_category
ORDER BY mean_engagement_rate_pct DESC;

-- [Q3] Best Posting Day of Week and Time Slot (Q2 Business Question)
-- Oracle diff: Use FETCH FIRST 15 ROWS ONLY instead of LIMIT 15.
SELECT
    d.day_of_week,
    d.day_num_of_week,
    t.time_slot,
    t.hour_label,
    COUNT(*) AS active_posts,
    ROUND(AVG(f.views), 2) AS avg_views,
    ROUND(AVG(f.engagement_rate), 4) AS mean_engagement_rate_pct
FROM fact_post_engagement f
JOIN dim_date d ON f.date_id = d.date_id
JOIN dim_time t ON f.hour_id = t.hour_id
WHERE f.is_deleted = 0
  AND f.views > 0
GROUP BY d.day_of_week, d.day_num_of_week, t.time_slot, t.hour_label
HAVING COUNT(*) >= 10
ORDER BY mean_engagement_rate_pct DESC
LIMIT 15;

-- [Q4] Best Posting Day Summary & Best Hour Summary (Weekend vs Weekday via CASE)
-- Oracle diff: Identical CASE expression and GROUP BY.
SELECT
    d.day_of_week,
    d.day_num_of_week,
    CASE WHEN d.is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*) AS active_posts,
    SUM(f.views) AS total_views,
    ROUND(AVG(f.engagement_rate), 4) AS mean_engagement_rate_pct
FROM fact_post_engagement f
JOIN dim_date d ON f.date_id = d.date_id
WHERE f.is_deleted = 0
  AND f.views > 0
GROUP BY d.day_of_week, d.day_num_of_week, day_type
ORDER BY mean_engagement_rate_pct DESC;

-- [Q5] Viral Outlier vs Baseline Impact by Sports vs Entertainment Sector (CASE expression)
-- Oracle diff: Identical CASE expression and aggregation.
SELECT
    CASE
        WHEN c.niche IN ('Cricket', 'Football', 'Esports') THEN 'Sports'
        ELSE 'Entertainment'
    END AS domain_sector,
    CASE
        WHEN f.is_viral_outlier = 1 THEN 'Viral Outlier'
        ELSE 'Baseline Post'
    END AS post_segment,
    COUNT(*) AS post_count,
    SUM(f.views) AS total_views,
    ROUND(AVG(f.views), 2) AS avg_views,
    ROUND(AVG(f.engagement_rate), 4) AS mean_engagement_rate_pct
FROM fact_post_engagement f
JOIN dim_creator c ON f.creator_id = c.creator_id
WHERE f.is_deleted = 0
  AND f.views > 0
GROUP BY domain_sector, post_segment
ORDER BY domain_sector, post_segment;

-- [Q6] Platform & Regional Performance Breakdown
-- Oracle diff: Identical multi-table JOIN and interaction share calculation.
SELECT
    c.platform,
    c.region,
    COUNT(*) AS active_posts,
    SUM(f.views) AS total_views,
    SUM(f.likes + f.comments + f.shares + f.saves) AS total_interactions,
    ROUND(AVG(f.engagement_rate), 4) AS mean_engagement_rate_pct
FROM fact_post_engagement f
JOIN dim_creator c ON f.creator_id = c.creator_id
WHERE f.is_deleted = 0
  AND f.views > 0
GROUP BY c.platform, c.region
ORDER BY total_views DESC;

-- [Q7] Monthly Views & Engagement Rate Trend with LAG() Month-over-Month Growth
-- Oracle diff: Replace NULLIF(..., 0) identically; cast via * 100.0 identically.
WITH monthly_agg AS (
    SELECT
        d.year_month,
        d.month_num,
        COUNT(*) AS active_posts,
        SUM(f.views) AS total_views,
        ROUND(AVG(f.engagement_rate), 4) AS mean_engagement_rate_pct
    FROM fact_post_engagement f
    JOIN dim_date d ON f.date_id = d.date_id
    WHERE f.is_deleted = 0
      AND f.views > 0
    GROUP BY d.year_month, d.month_num
)
SELECT
    year_month,
    active_posts,
    total_views,
    LAG(total_views) OVER (ORDER BY month_num) AS prev_month_views,
    ROUND(
        (total_views - LAG(total_views) OVER (ORDER BY month_num)) * 100.0
        / NULLIF(LAG(total_views) OVER (ORDER BY month_num), 0),
        2
    ) AS mom_views_growth_pct,
    mean_engagement_rate_pct,
    ROUND(
        mean_engagement_rate_pct - LAG(mean_engagement_rate_pct) OVER (ORDER BY month_num),
        4
    ) AS mom_er_diff_pct_pts
FROM monthly_agg
ORDER BY month_num;
