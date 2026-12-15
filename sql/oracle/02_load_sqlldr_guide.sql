-- Oracle SQL*Loader Control Templates & Sample Inserts
-- Run order after 01_ddl.sql:
--   1. dim_creator
--   2. dim_content_type
--   3. dim_date
--   4. dim_time
--   5. fact_post_engagement

-- =========================================================================
-- A. SQL*Loader Control File for dim_creator (save as load_dim_creator.ctl)
-- Command: sqlldr userid=user/pass@orcl control=load_dim_creator.ctl
-- =========================================================================
/*
OPTIONS (SKIP=1)
LOAD DATA
INFILE '../../data/clean/dim_creator.csv'
TRUNCATE INTO TABLE dim_creator
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    creator_id,
    creator_handle,
    creator_name,
    platform,
    region,
    niche,
    follower_tier,
    subscriber_count
)
*/

-- =========================================================================
-- B. SQL*Loader Control File for fact_post_engagement (load_fact.ctl)
-- Command: sqlldr userid=user/pass@orcl control=load_fact.ctl
-- =========================================================================
/*
OPTIONS (SKIP=1)
LOAD DATA
INFILE '../../data/clean/fact_post_engagement.csv'
TRUNCATE INTO TABLE fact_post_engagement
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    post_id,
    creator_id,
    content_type_id,
    date_id,
    hour_id,
    post_title,
    published_at TIMESTAMP "YYYY-MM-DD HH24:MI:SS",
    duration_sec,
    views,
    likes,
    comments,
    shares,
    saves,
    is_deleted,
    is_viral_outlier,
    engagement_rate
)
*/

-- =========================================================================
-- C. Standard Dimension Lookup Inserts (dim_content_type)
-- =========================================================================
INSERT INTO dim_content_type (content_type_id, content_type, format_category, target_duration_bucket)
VALUES (1, 'Short Video', 'Short-Form', '15-60s');
INSERT INTO dim_content_type (content_type_id, content_type, format_category, target_duration_bucket)
VALUES (2, 'Highlight Reel', 'Short-Form', '60-240s');
INSERT INTO dim_content_type (content_type_id, content_type, format_category, target_duration_bucket)
VALUES (3, 'Live Stream', 'Long-Form', '20-90m');
INSERT INTO dim_content_type (content_type_id, content_type, format_category, target_duration_bucket)
VALUES (4, 'Carousel Post', 'Visual/Static', '0s (Static)');
INSERT INTO dim_content_type (content_type_id, content_type, format_category, target_duration_bucket)
VALUES (5, 'Podcast Clip', 'Short-Form', '45-180s');
INSERT INTO dim_content_type (content_type_id, content_type, format_category, target_duration_bucket)
VALUES (6, 'Long-Form Video', 'Long-Form', '7-30m');

COMMIT;
