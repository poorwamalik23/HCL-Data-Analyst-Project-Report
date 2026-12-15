# Social Media Engagement Analysis — Sports & Entertainment

## 1. Problem Statement
Sports and entertainment creators publish high volumes of posts across YouTube, Instagram, X, and TikTok, yet raw platform exports contain zero-view records, deleted posts, inconsistent text labels, duplicate IDs, and extreme viral outliers that distort average performance metrics. Without a standardized engagement rate formula and a clean star-schema analytical pipeline, content teams cannot reliably identify which content formats, niches, or posting day-and-hour windows generate genuine audience interaction. This project builds an end-to-end Python, SQL (SQLite & Oracle), and dashboard analytics pipeline to clean raw social media post logs, validate engagement rate calculations, and uncover actionable scheduling and content-strategy insights.

## 2. Measurable Objectives
1. **Data Quality & Auditability**: Clean 100% of injected anomalies (duplicates, missing values, invalid numbers/dates, inconsistent platform/region/content-type labels, zero-view posts, and deleted posts) in Python while preserving full row-count traceability in `reports/data_quality_log.csv` with zero silent row drops.
2. **Verified Engagement Calculation**: Standardize and verify the engagement rate formula across 100% of active posts and manually cross-check **10 benchmark posts** (`reports/engagement_10_posts_verification.csv`) to 4-decimal precision against SQL and Python outputs.
3. **Optimal Posting Schedule Discovery**: Aggregate active posts across all 7 days of the week and 24 hours of the day in SQL and Python to rank the top posting day-and-hour slots by median and mean engagement rate.
4. **Content Type & Outlier Impact Ranking**: Rank all 6 content formats across Sports and Entertainment niches and quantify the skew introduced by viral outliers (`is_viral_outlier = 1`) compared to baseline non-outlier posts.

## 3. Five Business Questions Answered
1. **Q1 (Content Format Ranking)**: Which content types (`Short Video`, `Highlight Reel`, `Live Stream`, `Long-Form Video`, `Carousel Post`, `Podcast Clip`) achieve the highest average and median engagement rates across Sports vs. Entertainment niches?
2. **Q2 (Best Posting Day & Hour)**: What are the top-performing posting days of the week and hour-of-day time slots for maximizing audience engagement rate?
3. **Q3 (Viral Outlier Distortion)**: How heavily do viral outlier posts skew average views and engagement rates compared to baseline non-outlier posts, and which creators/niches drive them?
4. **Q4 (Platform & Regional Efficiency)**: How do engagement rate, total views, and interaction mix (likes, comments, shares, saves) vary across platforms (`YouTube`, `Instagram`, `X`, `TikTok`) and regions (`India`, `North America`, `Europe`, `LATAM`, `APAC`)?
5. **Q5 (Monthly Trend & Momentum)**: How have monthly post volume, total views, and month-over-month engagement rate changed over the 12-month analysis window?

## 4. Official KPI & Engagement Rate Definitions

| KPI Name | Formula | Handling Edge Cases |
|---|---|---|
| **Engagement Rate (%)** | `(likes + comments + shares + saves) / views * 100` | Calculated only for active (`is_deleted = 0`) posts with `views > 0`. Zero-view or deleted posts receive `NULL` engagement rate so division-by-zero never occurs. |
| **Total Active Posts** | `COUNT(post_id)` where `is_deleted = 0` | Excludes soft-deleted/removed posts (`is_deleted = 1`). |
| **Total Views (Active)** | `SUM(views)` where `is_deleted = 0` | Negative raw views are quarantined/corrected during cleaning before aggregation. |
| **Mean Engagement Rate (%)** | `AVG(engagement_rate)` across active posts with `views > 0` | Also reported separately without viral outliers (`is_viral_outlier = 0`) to show robust baseline performance. |
| **Median Engagement Rate (%)** | 50th percentile of `engagement_rate` across active posts with `views > 0` | Less sensitive to viral spikes than the mean. |
| **Interaction Mix Share (%)** | `SUM(component) / SUM(likes + comments + shares + saves) * 100` | Computed individually for Likes, Comments, Shares, and Saves. |
| **MoM Views Growth (%)** | `(current_month_views - prev_month_views) / prev_month_views * 100` | Computed via SQL `LAG()` window function over `dim_date.year_month`. |
