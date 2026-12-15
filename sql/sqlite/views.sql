-- SQLite Analytical Views for Social Media Engagement Analysis

DROP VIEW IF EXISTS vw_active_post_metrics;
CREATE VIEW vw_active_post_metrics AS
SELECT
    f.post_id,
    f.creator_id,
    c.creator_name,
    c.platform,
    c.region,
    c.niche,
    c.follower_tier,
    ct.content_type,
    ct.format_category,
    d.full_date,
    d.year_month,
    d.day_of_week,
    d.day_num_of_week,
    d.is_weekend,
    t.hour_id,
    t.hour_label,
    t.time_slot,
    f.views,
    f.likes,
    f.comments,
    f.shares,
    f.saves,
    (f.likes + f.comments + f.shares + f.saves) AS total_interactions,
    f.is_viral_outlier,
    f.engagement_rate
FROM fact_post_engagement f
JOIN dim_creator c       ON f.creator_id = c.creator_id
JOIN dim_content_type ct ON f.content_type_id = ct.content_type_id
JOIN dim_date d          ON f.date_id = d.date_id
JOIN dim_time t          ON f.hour_id = t.hour_id
WHERE f.is_deleted = 0;

DROP VIEW IF EXISTS vw_content_type_summary;
CREATE VIEW vw_content_type_summary AS
SELECT
    content_type,
    format_category,
    COUNT(*) AS active_posts,
    SUM(views) AS total_views,
    ROUND(AVG(CASE WHEN views > 0 THEN engagement_rate END), 4) AS avg_engagement_rate_pct,
    ROUND(AVG(CASE WHEN views > 0 AND is_viral_outlier = 0 THEN engagement_rate END), 4) AS non_outlier_avg_er_pct
FROM vw_active_post_metrics
GROUP BY content_type, format_category;
