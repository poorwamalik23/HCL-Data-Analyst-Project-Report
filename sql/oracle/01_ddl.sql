-- Oracle 19c/21c Star Schema DDL for Social Media Engagement Analysis
-- Differences from SQLite:
--   1. TEXT -> VARCHAR2(n), INTEGER -> NUMBER(p), REAL -> NUMBER(10,4)
--   2. Explicit named PRIMARY KEY, FOREIGN KEY, and CHECK constraints
--   3. DROP TABLE statements use CASCADE CONSTRAINTS

DROP TABLE fact_post_engagement CASCADE CONSTRAINTS;
DROP TABLE dim_time CASCADE CONSTRAINTS;
DROP TABLE dim_date CASCADE CONSTRAINTS;
DROP TABLE dim_content_type CASCADE CONSTRAINTS;
DROP TABLE dim_creator CASCADE CONSTRAINTS;

CREATE TABLE dim_creator (
    creator_id       VARCHAR2(10)  NOT NULL,
    creator_handle   VARCHAR2(60)  NOT NULL,
    creator_name     VARCHAR2(80)  NOT NULL,
    platform         VARCHAR2(20)  NOT NULL,
    region           VARCHAR2(30)  NOT NULL,
    niche            VARCHAR2(40)  NOT NULL,
    follower_tier    VARCHAR2(25)  NOT NULL,
    subscriber_count NUMBER(12)    NOT NULL,
    CONSTRAINT pk_dim_creator PRIMARY KEY (creator_id),
    CONSTRAINT uq_dim_creator_handle UNIQUE (creator_handle),
    CONSTRAINT chk_creator_platform CHECK (platform IN ('YouTube', 'Instagram', 'X', 'TikTok')),
    CONSTRAINT chk_creator_region CHECK (region IN ('India', 'North America', 'Europe', 'LATAM', 'APAC', 'Unknown')),
    CONSTRAINT chk_creator_tier CHECK (follower_tier IN ('Micro (<100K)', 'Mid (100K-1M)', 'Macro (1M-5M)', 'Mega (5M+)')),
    CONSTRAINT chk_creator_subs CHECK (subscriber_count >= 0)
);

CREATE TABLE dim_content_type (
    content_type_id        NUMBER(4)    NOT NULL,
    content_type           VARCHAR2(30) NOT NULL,
    format_category        VARCHAR2(20) NOT NULL,
    target_duration_bucket VARCHAR2(25) NOT NULL,
    CONSTRAINT pk_dim_content_type PRIMARY KEY (content_type_id),
    CONSTRAINT uq_dim_content_type UNIQUE (content_type),
    CONSTRAINT chk_ct_category CHECK (format_category IN ('Short-Form', 'Long-Form', 'Visual/Static'))
);

CREATE TABLE dim_date (
    date_id         NUMBER(8)    NOT NULL,
    full_date       DATE         NOT NULL,
    year            NUMBER(4)    NOT NULL,
    quarter         NUMBER(1)    NOT NULL,
    month_num       NUMBER(2)    NOT NULL,
    month_name      VARCHAR2(15) NOT NULL,
    year_month      VARCHAR2(7)  NOT NULL,
    day_of_week     VARCHAR2(12) NOT NULL,
    day_num_of_week NUMBER(1)    NOT NULL,
    is_weekend      NUMBER(1)    NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_id),
    CONSTRAINT uq_dim_date_full UNIQUE (full_date),
    CONSTRAINT chk_date_year CHECK (year >= 2020),
    CONSTRAINT chk_date_quarter CHECK (quarter BETWEEN 1 AND 4),
    CONSTRAINT chk_date_month CHECK (month_num BETWEEN 1 AND 12),
    CONSTRAINT chk_date_dow CHECK (day_num_of_week BETWEEN 1 AND 7),
    CONSTRAINT chk_date_weekend CHECK (is_weekend IN (0, 1))
);

CREATE TABLE dim_time (
    hour_id    NUMBER(2)    NOT NULL,
    hour_24    NUMBER(2)    NOT NULL,
    hour_label VARCHAR2(10) NOT NULL,
    time_slot  VARCHAR2(25) NOT NULL,
    CONSTRAINT pk_dim_time PRIMARY KEY (hour_id),
    CONSTRAINT uq_dim_time_label UNIQUE (hour_label),
    CONSTRAINT chk_time_hour_id CHECK (hour_id BETWEEN 0 AND 23),
    CONSTRAINT chk_time_hour_24 CHECK (hour_24 BETWEEN 0 AND 23)
);

CREATE TABLE fact_post_engagement (
    post_id          VARCHAR2(15)  NOT NULL,
    creator_id       VARCHAR2(10)  NOT NULL,
    content_type_id  NUMBER(4)     NOT NULL,
    date_id          NUMBER(8)     NOT NULL,
    hour_id          NUMBER(2)     NOT NULL,
    post_title       VARCHAR2(160) NOT NULL,
    published_at     TIMESTAMP     NOT NULL,
    duration_sec     NUMBER(8)     NOT NULL,
    views            NUMBER(12)    NOT NULL,
    likes            NUMBER(12)    NOT NULL,
    comments         NUMBER(12)    NOT NULL,
    shares           NUMBER(12)    NOT NULL,
    saves            NUMBER(12)    NOT NULL,
    is_deleted       NUMBER(1)     NOT NULL,
    is_viral_outlier NUMBER(1)     NOT NULL,
    engagement_rate  NUMBER(10, 4) NULL,
    CONSTRAINT pk_fact_post PRIMARY KEY (post_id),
    CONSTRAINT fk_fact_creator FOREIGN KEY (creator_id) REFERENCES dim_creator (creator_id),
    CONSTRAINT fk_fact_ctype   FOREIGN KEY (content_type_id) REFERENCES dim_content_type (content_type_id),
    CONSTRAINT fk_fact_date    FOREIGN KEY (date_id) REFERENCES dim_date (date_id),
    CONSTRAINT fk_fact_hour    FOREIGN KEY (hour_id) REFERENCES dim_time (hour_id),
    CONSTRAINT chk_fact_dur CHECK (duration_sec >= 0),
    CONSTRAINT chk_fact_views CHECK (views >= 0),
    CONSTRAINT chk_fact_likes CHECK (likes >= 0),
    CONSTRAINT chk_fact_comments CHECK (comments >= 0),
    CONSTRAINT chk_fact_shares CHECK (shares >= 0),
    CONSTRAINT chk_fact_saves CHECK (saves >= 0),
    CONSTRAINT chk_fact_del CHECK (is_deleted IN (0, 1)),
    CONSTRAINT chk_fact_viral CHECK (is_viral_outlier IN (0, 1)),
    CONSTRAINT chk_fact_er CHECK (engagement_rate IS NULL OR engagement_rate >= 0)
);

CREATE INDEX idx_ora_fact_creator ON fact_post_engagement (creator_id);
CREATE INDEX idx_ora_fact_ctype   ON fact_post_engagement (content_type_id);
CREATE INDEX idx_ora_fact_date    ON fact_post_engagement (date_id);
CREATE INDEX idx_ora_fact_hour    ON fact_post_engagement (hour_id);
