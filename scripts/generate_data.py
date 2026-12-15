"""Generate deterministic synthetic Sports & Entertainment social media raw CSVs.

Seeded with SEED = 42 so raw datasets and injected data-quality anomalies
are 100% reproducible across runs.
"""

from pathlib import Path
import numpy as np
import pandas as pd


SEED = 42
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"


def build_creators(rng: np.random.Generator) -> pd.DataFrame:
    """Create 60 realistic Sports & Entertainment creator profiles."""
    platforms = ["YouTube", "Instagram", "X", "TikTok"]
    regions = ["India", "North America", "Europe", "LATAM", "APAC"]
    niches = [
        "Cricket",
        "Football",
        "Esports",
        "Music & Concerts",
        "Movies & Trailers",
        "Comedy & Pop Culture",
    ]
    tiers = [
        ("Micro (<100K)", 25_000, 95_000),
        ("Mid (100K-1M)", 120_000, 950_000),
        ("Macro (1M-5M)", 1_050_000, 4_800_000),
        ("Mega (5M+)", 5_200_000, 18_500_000),
    ]
    tier_weights = [0.25, 0.38, 0.25, 0.12]

    first_words = [
        "Cric", "Pitch", "Arena", "Goal", "Clutch", "Beat", "Cine", "Stage",
        "Boundary", "Pixel", "Rhythm", "Trailer", "Wicket", "Turbo", "Vibe",
        "Matchday", "Encore", "Showtime", "Striker", "FanZone",
    ]
    second_words = [
        "Pulse", "Hub", "Daily", "Central", "Nation", "Insider", "Live",
        "Chronicles", "Lab", "Digest", "Spotlight", "Zone", "Network", "Cast",
        "TV", "Media", "Crew", "Replay", "Express", "Beats",
    ]

    rows = []
    for i in range(1, 61):
        creator_id = f"CR{i:03d}"
        name = f"{first_words[(i - 1) % len(first_words)]} {second_words[(i * 3) % len(second_words)]}"
        handle = f"@{name.lower().replace(' ', '_')}_{i:02d}"
        platform = platforms[(i - 1) % len(platforms)]
        region = regions[int(rng.choice(len(regions), p=[0.28, 0.26, 0.20, 0.14, 0.12]))]
        niche = niches[int(rng.integers(0, len(niches)))]
        tier_idx = int(rng.choice(len(tiers), p=tier_weights))
        tier_label, low_sub, high_sub = tiers[tier_idx]
        subscribers = int(rng.integers(low_sub, high_sub + 1))

        rows.append(
            {
                "creator_id": creator_id,
                "creator_handle": handle,
                "creator_name": name,
                "platform": platform,
                "region": region,
                "niche": niche,
                "follower_tier": tier_label,
                "subscriber_count": subscribers,
            }
        )

    return pd.DataFrame(rows)


def build_posts(rng: np.random.Generator, creators_df: pd.DataFrame) -> pd.DataFrame:
    """Create 3,600 base posts across 2025 with realistic engagement signals."""
    content_specs = {
        "Short Video": {"base_views": 52_000, "base_er": 0.072, "dur": (15, 60)},
        "Highlight Reel": {"base_views": 64_000, "base_er": 0.065, "dur": (60, 240)},
        "Live Stream": {"base_views": 38_000, "base_er": 0.056, "dur": (1200, 5400)},
        "Carousel Post": {"base_views": 29_000, "base_er": 0.049, "dur": (0, 0)},
        "Podcast Clip": {"base_views": 34_000, "base_er": 0.044, "dur": (45, 180)},
        "Long-Form Video": {"base_views": 78_000, "base_er": 0.036, "dur": (420, 1800)},
    }
    content_types = list(content_specs.keys())
    content_probs = [0.26, 0.20, 0.10, 0.16, 0.13, 0.15]

    platform_er_mult = {
        "TikTok": 1.18,
        "Instagram": 1.08,
        "YouTube": 0.94,
        "X": 0.85,
    }
    tier_view_mult = {
        "Micro (<100K)": 0.35,
        "Mid (100K-1M)": 0.90,
        "Macro (1M-5M)": 2.10,
        "Mega (5M+)": 4.20,
    }

    # Realistic hour weights (peak evening prime 18-22)
    hour_probs = np.array([
        0.015, 0.010, 0.008, 0.007, 0.008, 0.012,
        0.022, 0.030, 0.040, 0.048, 0.052, 0.055,
        0.058, 0.055, 0.052, 0.055, 0.062, 0.075,
        0.088, 0.092, 0.085, 0.068, 0.035, 0.022,
    ])
    hour_probs = hour_probs / hour_probs.sum()

    title_templates = [
        "{niche} Breakdown: Top Moments",
        "Behind the Scenes in {niche}",
        "Matchday & Fan Reactions — {niche}",
        "Weekly {niche} Countdown & Highlights",
        "Unfiltered {niche} Debate & Q&A",
        "Inside Look: {niche} Trending Story",
    ]

    all_dates = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    n_posts = 3600
    rows = []

    for idx in range(1, n_posts + 1):
        post_id = f"POST{idx:05d}"
        c_row = creators_df.iloc[int(rng.integers(0, len(creators_df)))]
        ctype = str(rng.choice(content_types, p=content_probs))
        spec = content_specs[ctype]

        pub_date = pd.Timestamp(rng.choice(all_dates))
        hour = int(rng.choice(np.arange(24), p=hour_probs))
        minute = int(rng.integers(0, 60))
        published_ts = pub_date + pd.Timedelta(hours=hour, minutes=minute)

        # Day-of-week & hour multipliers for engagement rate
        dow = pub_date.dayofweek  # 0=Mon .. 6=Sun
        dow_mult = 1.16 if dow in (4, 5, 6) else (1.03 if dow == 3 else 0.94)
        hour_mult = 1.24 if 18 <= hour <= 21 else (1.06 if 12 <= hour <= 17 else 0.88)
        month_mult = 1.15 if pub_date.month in (3, 4, 5, 10, 11, 12) else 0.96

        view_noise = float(rng.lognormal(mean=0.0, sigma=0.45))
        views = int(
            max(
                250,
                spec["base_views"]
                * tier_view_mult[c_row["follower_tier"]]
                * month_mult
                * view_noise,
            )
        )

        er_noise = float(rng.normal(loc=1.0, scale=0.14))
        er_noise = max(0.45, min(1.85, er_noise))
        target_er = (
            spec["base_er"]
            * platform_er_mult[c_row["platform"]]
            * dow_mult
            * hour_mult
            * er_noise
        )
        total_interactions = max(10, int(round(views * target_er)))

        # Split interactions into likes, comments, shares, saves
        if ctype == "Live Stream":
            weights = np.array([0.62, 0.22, 0.10, 0.06])
        elif ctype == "Short Video":
            weights = np.array([0.70, 0.08, 0.13, 0.09])
        elif ctype == "Carousel Post":
            weights = np.array([0.64, 0.09, 0.10, 0.17])
        else:
            weights = np.array([0.68, 0.11, 0.12, 0.09])

        shares_vec = rng.multinomial(total_interactions, weights)
        likes, comments, shares, saves = [int(x) for x in shares_vec]

        d_min, d_max = spec["dur"]
        duration_sec = 0 if d_max == 0 else int(rng.integers(d_min, d_max + 1))

        title = title_templates[idx % len(title_templates)].format(niche=c_row["niche"])
        rows.append(
            {
                "post_id": post_id,
                "creator_id": c_row["creator_id"],
                "platform": c_row["platform"],
                "content_type": ctype,
                "post_title": title,
                "published_at": published_ts.strftime("%Y-%m-%d %H:%M:%S"),
                "posted_hour": hour,
                "duration_sec": duration_sec,
                "views": views,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "saves": saves,
                "post_status": "active",
            }
        )

    return pd.DataFrame(rows)


def inject_quality_issues(
    rng: np.random.Generator,
    creators_df: pd.DataFrame,
    posts_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Inject controlled, realistic anomalies for cleaning & auditing."""
    creators = creators_df.copy()
    posts = posts_df.copy()

    # --- Creator anomalies ---
    # 1. Missing region (4 rows)
    creators.loc[[3, 17, 34, 51], "region"] = np.nan
    # 2. Inconsistent platform & region text (12 rows)
    creators.loc[[1, 9, 22], "platform"] = ["youtube ", "YOUTUBE", "ig"]
    creators.loc[[5, 14, 28, 41], "region"] = ["india", "IN", " North America", "europe "]
    # 3. Duplicate creator rows (4 rows)
    dup_creators = creators.iloc[[2, 11, 25, 44]].copy()
    creators = pd.concat([creators, dup_creators], ignore_index=True)

    # --- Post anomalies (use disjoint index slices where appropriate) ---
    # 1. Deleted posts (65 rows)
    deleted_idx = np.arange(10, 660, 10)[:65]
    status_variants = ["deleted", "DELETED", "Removed", "soft_deleted"]
    for j, idx in enumerate(deleted_idx):
        posts.loc[idx, "post_status"] = status_variants[j % len(status_variants)]

    # 2. Zero-view active posts (25 rows, disjoint from deleted)
    zero_view_idx = np.arange(15, 765, 30)[:25]
    for j, idx in enumerate(zero_view_idx):
        posts.loc[idx, "views"] = 0
        if j < 18:
            posts.loc[idx, ["likes", "comments", "shares", "saves"]] = 0
        else:
            # 7 posts with zero views yet non-zero stray likes (sync lag)
            posts.loc[idx, "likes"] = int(rng.integers(3, 25))
            posts.loc[idx, ["comments", "shares", "saves"]] = 0

    # 3. Genuine viral outlier posts (30 active posts with 18x-35x spike)
    viral_idx = np.arange(23, 3500, 115)[:30]
    for idx in viral_idx:
        mult = float(rng.uniform(18.0, 35.0))
        posts.loc[idx, "views"] = int(posts.loc[idx, "views"] * mult)
        posts.loc[idx, "likes"] = int(posts.loc[idx, "likes"] * mult * 1.35)
        posts.loc[idx, "shares"] = int(posts.loc[idx, "shares"] * mult * 1.80)
        posts.loc[idx, "comments"] = int(posts.loc[idx, "comments"] * mult * 1.40)

    # 4. Impossible likes > views anomalies (12 rows)
    impossible_idx = np.arange(47, 1500, 120)[:12]
    for idx in impossible_idx:
        posts.loc[idx, "likes"] = int(posts.loc[idx, "views"] * rng.uniform(1.15, 1.45))

    # 5. Negative invalid numeric values (14 negative views, 16 negative duration)
    neg_view_idx = np.arange(53, 1800, 125)[:14]
    posts.loc[neg_view_idx, "views"] = -posts.loc[neg_view_idx, "views"]

    neg_dur_idx = np.arange(61, 2000, 120)[:16]
    posts.loc[neg_dur_idx, "duration_sec"] = -abs(posts.loc[neg_dur_idx, "duration_sec"] + 30)

    # 6. Invalid date strings (12 rows) and invalid posted_hour (10 rows)
    bad_date_idx = np.arange(77, 2500, 200)[:12]
    bad_dates = ["2025-13-45 10:00:00", "invalid_date", "2099-01-01 12:00:00", "2025/99/01 08:30:00"]
    for j, idx in enumerate(bad_date_idx):
        posts.loc[idx, "published_at"] = bad_dates[j % len(bad_dates)]

    bad_hour_idx = np.arange(88, 2800, 260)[:10]
    for j, idx in enumerate(bad_hour_idx):
        posts.loc[idx, "posted_hour"] = 25 if j % 2 == 0 else -1

    # 7. Missing values (28 content_type, 18 views, 24 likes/comments)
    posts.loc[np.arange(102, 2902, 100)[:28], "content_type"] = np.nan
    posts.loc[np.arange(114, 2114, 110)[:18], "views"] = np.nan
    posts.loc[np.arange(126, 2600, 102)[:24], "likes"] = np.nan
    posts.loc[np.arange(126, 2600, 102)[:24], "comments"] = np.nan

    # 8. Inconsistent text formatting (platform & content_type)
    plat_mess_idx = np.arange(131, 3300, 90)[:35]
    plat_mess = ["youtube ", "YOUTUBE", "ig", "instagram ", "Tik Tok", "twitter", "X "]
    for j, idx in enumerate(plat_mess_idx):
        posts.loc[idx, "platform"] = plat_mess[j % len(plat_mess)]

    ct_mess_idx = np.arange(143, 3400, 85)[:38]
    ct_mess = [
        "short-video", "Short Video ", "highlight reel", "HIGHLIGHT REEL",
        "live stream", "carousel", "podcast clip", "long form video",
    ]
    for j, idx in enumerate(ct_mess_idx):
        posts.loc[idx, "content_type"] = ct_mess[j % len(ct_mess)]

    # 9. Exact & near-duplicate post rows (35 exact + 15 conflict-duplicate post_ids)
    exact_dups = posts.iloc[np.arange(5, 355, 10)[:35]].copy()
    near_dups = posts.iloc[np.arange(7, 307, 20)[:15]].copy()
    near_dups["likes"] = near_dups["likes"].fillna(0) + 5
    posts = pd.concat([posts, exact_dups, near_dups], ignore_index=True)

    return creators, posts


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    creators_clean = build_creators(rng)
    posts_clean = build_posts(rng, creators_clean)
    raw_creators, raw_posts = inject_quality_issues(rng, creators_clean, posts_clean)

    raw_creators.to_csv(RAW_DIR / "raw_creators.csv", index=False)
    raw_posts.to_csv(RAW_DIR / "raw_posts.csv", index=False)

    print(f"Generated {len(raw_creators)} raw creator rows -> {RAW_DIR / 'raw_creators.csv'}")
    print(f"Generated {len(raw_posts)} raw post rows -> {RAW_DIR / 'raw_posts.csv'}")


if __name__ == "__main__":
    main()
