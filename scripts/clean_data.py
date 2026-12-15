"""Clean raw Social Media Engagement CSVs into star-schema CSVs and log all fixes.

Reads:
  data/raw/raw_creators.csv
  data/raw/raw_posts.csv

Writes:
  data/clean/dim_creator.csv
  data/clean/dim_content_type.csv
  data/clean/dim_date.csv
  data/clean/dim_time.csv
  data/clean/fact_post_engagement.csv
  reports/data_quality_log.csv
"""

from pathlib import Path
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"


PLATFORM_MAP = {
    "youtube": "YouTube",
    "yt": "YouTube",
    "instagram": "Instagram",
    "ig": "Instagram",
    "x": "X",
    "twitter": "X",
    "tiktok": "TikTok",
    "tik tok": "TikTok",
}

REGION_MAP = {
    "india": "India",
    "in": "India",
    "north america": "North America",
    "na": "North America",
    "europe": "Europe",
    "eu": "Europe",
    "latam": "LATAM",
    "apac": "APAC",
}

CONTENT_TYPE_MAP = {
    "short video": "Short Video",
    "short-video": "Short Video",
    "highlight reel": "Highlight Reel",
    "live stream": "Live Stream",
    "carousel post": "Carousel Post",
    "carousel": "Carousel Post",
    "podcast clip": "Podcast Clip",
    "long-form video": "Long-Form Video",
    "long form video": "Long-Form Video",
}


def build_dim_content_type() -> pd.DataFrame:
    """Create canonical dim_content_type lookup table."""
    rows = [
        (1, "Short Video", "Short-Form", "15-60s"),
        (2, "Highlight Reel", "Short-Form", "60-240s"),
        (3, "Live Stream", "Long-Form", "20-90m"),
        (4, "Carousel Post", "Visual/Static", "0s (Static)"),
        (5, "Podcast Clip", "Short-Form", "45-180s"),
        (6, "Long-Form Video", "Long-Form", "7-30m"),
    ]
    return pd.DataFrame(
        rows,
        columns=["content_type_id", "content_type", "format_category", "target_duration_bucket"],
    )


def build_dim_date() -> pd.DataFrame:
    """Create full 2025 calendar dimension table."""
    dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    return pd.DataFrame(
        {
            "date_id": dates.strftime("%Y%m%d").astype(int),
            "full_date": dates.strftime("%Y-%m-%d"),
            "year": dates.year,
            "quarter": dates.quarter,
            "month_num": dates.month,
            "month_name": dates.month_name(),
            "year_month": dates.strftime("%Y-%m"),
            "day_of_week": dates.day_name(),
            "day_num_of_week": dates.dayofweek + 1,  # 1=Monday .. 7=Sunday
            "is_weekend": (dates.dayofweek >= 5).astype(int),
        }
    )


def build_dim_time() -> pd.DataFrame:
    """Create 24-hour time dimension table."""
    rows = []
    for h in range(24):
        if h <= 5:
            slot = "Late Night (00-05)"
        elif h <= 11:
            slot = "Morning (06-11)"
        elif h <= 17:
            slot = "Afternoon (12-17)"
        else:
            slot = "Evening Prime (18-23)"
        rows.append((h, h, f"{h:02d}:00", slot))
    return pd.DataFrame(rows, columns=["hour_id", "hour_24", "hour_label", "time_slot"])


def clean_creators(raw_creators: pd.DataFrame, log: list[dict]) -> pd.DataFrame:
    """Clean creator dimension records without silent drops."""
    df = raw_creators.copy()
    df["creator_id"] = df["creator_id"].astype(str).str.strip()

    # 1. Deduplicate creators
    dup_count = int(df.duplicated(subset=["creator_id"], keep="first").sum())
    df = df.drop_duplicates(subset=["creator_id"], keep="first").reset_index(drop=True)
    log.append(
        {
            "issue": "Duplicate creator records",
            "rule_applied": "Keep first row per trimmed creator_id in raw_creators.csv",
            "rows_affected": dup_count,
        }
    )

    # 2. Standardize platform text
    raw_plat = df["platform"].astype(str).str.strip()
    norm_plat = raw_plat.str.lower().map(PLATFORM_MAP).fillna(raw_plat)
    plat_changed = int((raw_plat != norm_plat).sum())
    df["platform"] = norm_plat
    log.append(
        {
            "issue": "Inconsistent creator platform text",
            "rule_applied": "Trim whitespace and map lowercase platform aliases to canonical names",
            "rows_affected": plat_changed,
        }
    )

    # 3. Missing region imputation
    missing_reg = int(df["region"].isna().sum())
    df["region"] = df["region"].fillna("Unknown")
    log.append(
        {
            "issue": "Missing creator region",
            "rule_applied": "Fill missing creator region values with 'Unknown' for auditability",
            "rows_affected": missing_reg,
        }
    )

    # 4. Standardize region text
    raw_reg = df["region"].astype(str).str.strip()
    norm_reg = raw_reg.str.lower().map(REGION_MAP).fillna(raw_reg)
    reg_changed = int((df["region"].astype(str) != norm_reg).sum())
    df["region"] = norm_reg
    log.append(
        {
            "issue": "Inconsistent creator region text",
            "rule_applied": "Trim whitespace and map region abbreviations/casing to canonical labels",
            "rows_affected": reg_changed,
        }
    )

    df["subscriber_count"] = df["subscriber_count"].astype(int)
    return df


def infer_content_type(duration_sec: float) -> str:
    """Infer standardized content_type from non-negative duration when missing."""
    if pd.isna(duration_sec) or duration_sec <= 0:
        return "Carousel Post"
    if duration_sec <= 90:
        return "Short Video"
    if duration_sec <= 300:
        return "Highlight Reel"
    if duration_sec < 1200:
        return "Podcast Clip"
    return "Live Stream"


def clean_posts(
    raw_posts: pd.DataFrame,
    dim_creator: pd.DataFrame,
    dim_content_type: pd.DataFrame,
    log: list[dict],
) -> pd.DataFrame:
    """Clean raw posts, flag edge cases, and compute engagement_rate."""
    df = raw_posts.copy()
    df["post_id"] = df["post_id"].astype(str).str.strip()
    df["creator_id"] = df["creator_id"].astype(str).str.strip()

    # 1. Resolve exact & conflict-duplicate post_id rows
    exact_dups = int(df.duplicated(keep="first").sum())
    df = df.drop_duplicates(keep="first").reset_index(drop=True)
    log.append(
        {
            "issue": "Exact duplicate post rows",
            "rule_applied": "Drop identical duplicate rows while keeping one canonical record",
            "rows_affected": exact_dups,
        }
    )

    conflict_dups = int(df.duplicated(subset=["post_id"], keep="last").sum())
    df = (
        df.sort_values(by=["post_id", "likes"], na_position="first")
        .drop_duplicates(subset=["post_id"], keep="last")
        .reset_index(drop=True)
    )
    log.append(
        {
            "issue": "Conflict duplicate post_id rows",
            "rule_applied": "Keep the latest/highest-counter record per duplicate post_id",
            "rows_affected": conflict_dups,
        }
    )

    # 2. Standardize post platform text
    raw_plat = df["platform"].astype(str)
    norm_plat = raw_plat.str.strip().str.lower().map(PLATFORM_MAP)
    creator_plat_map = dim_creator.set_index("creator_id")["platform"].to_dict()
    norm_plat = norm_plat.fillna(df["creator_id"].map(creator_plat_map))
    plat_changed = int((raw_plat != norm_plat).sum())
    df["platform"] = norm_plat
    log.append(
        {
            "issue": "Inconsistent post platform text",
            "rule_applied": "Trim whitespace and map platform casing/aliases to YouTube/Instagram/X/TikTok",
            "rows_affected": plat_changed,
        }
    )

    # 3. Repair negative duration_sec before imputing missing content_type
    neg_dur_mask = df["duration_sec"] < 0
    neg_dur_count = int(neg_dur_mask.sum())
    df.loc[neg_dur_mask, "duration_sec"] = df.loc[neg_dur_mask, "duration_sec"].abs()
    log.append(
        {
            "issue": "Negative post duration_sec",
            "rule_applied": "Convert negative duration_sec sign errors to non-negative absolute values",
            "rows_affected": neg_dur_count,
        }
    )

    # 4. Missing & inconsistent content_type
    missing_ct_mask = df["content_type"].isna()
    missing_ct_count = int(missing_ct_mask.sum())
    df.loc[missing_ct_mask, "content_type"] = df.loc[missing_ct_mask, "duration_sec"].apply(
        infer_content_type
    )
    log.append(
        {
            "issue": "Missing post content_type",
            "rule_applied": "Infer missing content_type deterministically from post duration_sec bucket",
            "rows_affected": missing_ct_count,
        }
    )

    raw_ct = df["content_type"].astype(str)
    norm_ct = raw_ct.str.strip().str.lower().map(CONTENT_TYPE_MAP).fillna(raw_ct.str.strip())
    ct_changed = int((raw_ct != norm_ct).sum())
    df["content_type"] = norm_ct
    log.append(
        {
            "issue": "Inconsistent post content_type text",
            "rule_applied": "Trim whitespace and map lowercase/hyphenated content_type variants to 6 standard names",
            "rows_affected": ct_changed,
        }
    )

    # 5. Flag deleted posts explicitly (never silently drop)
    status_norm = df["post_status"].astype(str).str.strip().str.lower()
    is_del_mask = status_norm != "active"
    deleted_count = int(is_del_mask.sum())
    df["is_deleted"] = is_del_mask.astype(int)
    log.append(
        {
            "issue": "Deleted or removed posts",
            "rule_applied": "Retain rows with is_deleted=1 and exclude from active engagement KPIs",
            "rows_affected": deleted_count,
        }
    )

    # 6. Parse and repair invalid or out-of-window published_at timestamps
    parsed_ts = pd.to_datetime(df["published_at"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    out_of_window = parsed_ts.notna() & ((parsed_ts.dt.year != 2025))
    bad_ts_mask = parsed_ts.isna() | out_of_window
    bad_ts_count = int(bad_ts_mask.sum())

    valid_ts = parsed_ts[~bad_ts_mask]
    creator_median_ts = valid_ts.groupby(df.loc[~bad_ts_mask, "creator_id"]).median().to_dict()
    global_median_ts = pd.Timestamp("2025-07-01 12:00:00")
    for idx in df.index[bad_ts_mask]:
        cid = df.loc[idx, "creator_id"]
        parsed_ts.loc[idx] = pd.Timestamp(creator_median_ts.get(cid, global_median_ts)).floor("min")

    df["published_ts"] = parsed_ts
    df["published_at"] = df["published_ts"].dt.strftime("%Y-%m-%d %H:%M:%S")
    log.append(
        {
            "issue": "Invalid or out-of-range published_at timestamps",
            "rule_applied": "Impute unparseable or non-2025 timestamps using creator median valid timestamp",
            "rows_affected": bad_ts_count,
        }
    )

    # 7. Repair invalid posted_hour (must be 0..23)
    bad_hour_mask = df["posted_hour"].isna() | (df["posted_hour"] < 0) | (df["posted_hour"] > 23)
    bad_hour_count = int(bad_hour_mask.sum())
    df.loc[bad_hour_mask, "posted_hour"] = df.loc[bad_hour_mask, "published_ts"].dt.hour
    df["hour_id"] = df["posted_hour"].astype(int)
    log.append(
        {
            "issue": "Out-of-range posted_hour values",
            "rule_applied": "Replace hour values outside 0-23 with the hour extracted from published_at",
            "rows_affected": bad_hour_count,
        }
    )

    # 8. Repair negative views
    neg_views_mask = df["views"] < 0
    neg_views_count = int(neg_views_mask.sum())
    df.loc[neg_views_mask, "views"] = df.loc[neg_views_mask, "views"].abs()
    log.append(
        {
            "issue": "Negative post view counts",
            "rule_applied": "Convert negative views sign errors to non-negative absolute values",
            "rows_affected": neg_views_count,
        }
    )

    # 9. Impute missing views with median active views of same content_type
    missing_views_mask = df["views"].isna()
    missing_views_count = int(missing_views_mask.sum())
    ct_medians = (
        df.loc[~missing_views_mask & (df["views"] > 0)]
        .groupby("content_type")["views"]
        .median()
        .to_dict()
    )
    for idx in df.index[missing_views_mask]:
        df.loc[idx, "views"] = float(ct_medians.get(df.loc[idx, "content_type"], 40000.0))
    log.append(
        {
            "issue": "Missing post view counts",
            "rule_applied": "Impute missing views with content_type median non-zero views",
            "rows_affected": missing_views_count,
        }
    )

    # 10. Fill missing likes and comments with 0
    missing_likes_count = int(df["likes"].isna().sum())
    missing_comments_count = int(df["comments"].isna().sum())
    df["likes"] = df["likes"].fillna(0)
    df["comments"] = df["comments"].fillna(0)
    log.append(
        {
            "issue": "Missing likes or comments counters",
            "rule_applied": "Fill missing likes/comments with 0 so total interaction sums remain defined",
            "rows_affected": max(missing_likes_count, missing_comments_count),
        }
    )

    # 11. Handle zero-view posts (clear stray likes on views==0 and keep engagement_rate NULL)
    zero_view_mask = df["views"] == 0
    zero_view_count = int(zero_view_mask.sum())
    stray_zero_mask = zero_view_mask & (
        (df["likes"] > 0) | (df["comments"] > 0) | (df["shares"] > 0) | (df["saves"] > 0)
    )
    df.loc[stray_zero_mask, ["likes", "comments", "shares", "saves"]] = 0
    log.append(
        {
            "issue": "Zero-view posts (including stray sync-lag counters)",
            "rule_applied": "Zero out stray interactions on views=0 posts and leave engagement_rate NULL",
            "rows_affected": zero_view_count,
        }
    )

    # 12. Cap impossible likes > views where views > 0
    impossible_mask = (df["views"] > 0) & (df["likes"] > df["views"])
    impossible_count = int(impossible_mask.sum())
    df.loc[impossible_mask, "likes"] = (df.loc[impossible_mask, "views"] * 0.95).round().astype(int)
    log.append(
        {
            "issue": "Impossible likes exceeding views",
            "rule_applied": "Cap likes at 95% of views when raw likes > views due to counter sync lag",
            "rows_affected": impossible_count,
        }
    )

    # Cast integer metrics cleanly
    for col in ["duration_sec", "views", "likes", "comments", "shares", "saves"]:
        df[col] = df[col].round().astype(int)

    # 13. Flag viral outlier posts (active posts with views >= 99th percentile)
    active_nonzero = df[(df["is_deleted"] == 0) & (df["views"] > 0)]["views"]
    viral_threshold = float(np.percentile(active_nonzero, 99))
    viral_mask = (df["is_deleted"] == 0) & (df["views"] >= viral_threshold)
    viral_count = int(viral_mask.sum())
    df["is_viral_outlier"] = viral_mask.astype(int)
    log.append(
        {
            "issue": "Extreme viral outlier posts",
            "rule_applied": f"Flag active posts with views >= P99 ({int(viral_threshold):,}) as is_viral_outlier=1",
            "rows_affected": viral_count,
        }
    )

    # 14. Compute engagement_rate (%) safely
    valid_er_mask = (df["is_deleted"] == 0) & (df["views"] > 0)
    interactions = df["likes"] + df["comments"] + df["shares"] + df["saves"]
    df["engagement_rate"] = np.where(
        valid_er_mask,
        np.round((interactions / df["views"].replace(0, np.nan)) * 100.0, 4),
        np.nan,
    )

    # Map dimension foreign keys
    ct_map = dim_content_type.set_index("content_type")["content_type_id"].to_dict()
    df["content_type_id"] = df["content_type"].map(ct_map).astype(int)
    df["date_id"] = df["published_ts"].dt.strftime("%Y%m%d").astype(int)

    fact_cols = [
        "post_id",
        "creator_id",
        "content_type_id",
        "date_id",
        "hour_id",
        "post_title",
        "published_at",
        "duration_sec",
        "views",
        "likes",
        "comments",
        "shares",
        "saves",
        "is_deleted",
        "is_viral_outlier",
        "engagement_rate",
    ]
    return df[fact_cols].sort_values("post_id").reset_index(drop=True)


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    raw_creators = pd.read_csv(RAW_DIR / "raw_creators.csv")
    raw_posts = pd.read_csv(RAW_DIR / "raw_posts.csv")

    quality_log: list[dict] = []

    dim_creator = clean_creators(raw_creators, quality_log)
    dim_content_type = build_dim_content_type()
    dim_date = build_dim_date()
    dim_time = build_dim_time()
    fact_posts = clean_posts(raw_posts, dim_creator, dim_content_type, quality_log)

    dim_creator.to_csv(CLEAN_DIR / "dim_creator.csv", index=False)
    dim_content_type.to_csv(CLEAN_DIR / "dim_content_type.csv", index=False)
    dim_date.to_csv(CLEAN_DIR / "dim_date.csv", index=False)
    dim_time.to_csv(CLEAN_DIR / "dim_time.csv", index=False)
    fact_posts.to_csv(CLEAN_DIR / "fact_post_engagement.csv", index=False)

    log_df = pd.DataFrame(quality_log)
    log_df.to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    print("Cleaning completed:")
    print(f"  dim_creator:          {len(dim_creator)} rows")
    print(f"  dim_content_type:     {len(dim_content_type)} rows")
    print(f"  dim_date:             {len(dim_date)} rows")
    print(f"  dim_time:             {len(dim_time)} rows")
    print(f"  fact_post_engagement: {len(fact_posts)} rows")
    print(f"  quality rules logged: {len(log_df)} entries -> {REPORTS_DIR / 'data_quality_log.csv'}")


if __name__ == "__main__":
    main()
