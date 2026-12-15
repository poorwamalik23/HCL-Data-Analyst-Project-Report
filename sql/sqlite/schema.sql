-- SQLite Star Schema DDL for Social Media Engagement Analysis

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_post_engagement;
DROP TABLE IF EXISTS dim_time;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_content_type;
DROP TABLE IF EXISTS dim_creator;

CREATE TABLE dim_creator (
    creator_id       TEXT PRIMARY KEY,
    creator_handle   TEXT NOT NULL UNIQUE,
    creator_name     TEXT NOT NULL,
    platform         TEXT NOT NULL CHECK (platform IN ('YouTube', 'Instagram', 'X', 'TikTok')),
    region           TEXT NOT NULL CHECK (region IN ('India', 'North America', 'Europe', 'LATAM', 'APAC', 'Unknown')),
    niche            TEXT NOT NULL,
    follower_tier    TEXT NOT NULL CHECK (follower_tier IN ('Micro (<100K)', 'Mid (100K-1M)', 'Macro (1M-5M)', 'Mega (5M+)')),
    subscriber_count INTEGER NOT NULL CHECK (subscriber_count >= 0)
);

CREATE TABLE dim_content_type (
    content_type_id        INTEGER PRIMARY KEY,
    content_type           TEXT NOT NULL UNIQUE,
    format_category        TEXT NOT NULL CHECK (format_category IN ('Short-Form', 'Long-Form', 'Visual/Static')),
    target_duration_bucket TEXT NOT NULL
);

CREATE TABLE dim_date (
    date_id         INTEGER PRIMARY KEY,
    full_date       TEXT NOT NULL UNIQUE,
    year            INTEGER NOT NULL CHECK (year >= 2020),
    quarter         INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month_num       INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name      TEXT NOT NULL,
    year_month      TEXT NOT NULL,
    day_of_week     TEXT NOT NULL,
    day_num_of_week INTEGER NOT NULL CHECK (day_num_of_week BETWEEN 1 AND 7),
    is_weekend      INTEGER NOT NULL CHECK (is_weekend IN (0, 1))
);

CREATE TABLE dim_time (
    hour_id    INTEGER PRIMARY KEY CHECK (hour_id BETWEEN 0 AND 23),
    hour_24    INTEGER NOT NULL CHECK (hour_24 BETWEEN 0 AND 23),
    hour_label TEXT NOT NULL UNIQUE,
    time_slot  TEXT NOT NULL
);

CREATE TABLE fact_post_engagement (
    post_id          TEXT PRIMARY KEY,
    creator_id       TEXT NOT NULL,
    content_type_id  INTEGER NOT NULL,
    date_id          INTEGER NOT NULL,
    hour_id          INTEGER NOT NULL,
    post_title       TEXT NOT NULL,
    published_at     TEXT NOT NULL,
    duration_sec     INTEGER NOT NULL CHECK (duration_sec >= 0),
    views            INTEGER NOT NULL CHECK (views >= 0),
    likes            INTEGER NOT NULL CHECK (likes >= 0),
    comments         INTEGER NOT NULL CHECK (comments >= 0),
    shares           INTEGER NOT NULL CHECK (shares >= 0),
    saves            INTEGER NOT NULL CHECK (saves >= 0),
    is_deleted       INTEGER NOT NULL CHECK (is_deleted IN (0, 1)),
    is_viral_outlier INTEGER NOT NULL CHECK (is_viral_outlier IN (0, 1)),
    engagement_rate  REAL CHECK (engagement_rate IS NULL OR engagement_rate >= 0),
    FOREIGN KEY (creator_id)      REFERENCES dim_creator(creator_id),
    FOREIGN KEY (content_type_id) REFERENCES dim_content_type(content_type_id),
    FOREIGN KEY (date_id)         REFERENCES dim_date(date_id),
    FOREIGN KEY (hour_id)         REFERENCES dim_time(hour_id)
);

CREATE INDEX idx_fact_creator ON fact_post_engagement(creator_id);
CREATE INDEX idx_fact_ctype   ON fact_post_engagement(content_type_id);
CREATE INDEX idx_fact_date    ON fact_post_engagement(date_id);
CREATE INDEX idx_fact_hour    ON fact_post_engagement(hour_id);
