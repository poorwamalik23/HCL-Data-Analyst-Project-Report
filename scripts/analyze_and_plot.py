"""Compute Social Media Engagement KPIs, verify 10 sample posts, and generate 4 PNG charts.

Assumptions documented as required by P9:
1. Engagement rate (%) = (likes + comments + shares + saves) / views * 100
   for active posts (is_deleted == 0 and views > 0).
2. Deleted posts (is_deleted == 1) and zero-view posts (views == 0) remain in
   fact_post_engagement.csv for auditability, but are excluded from active
   engagement rate averages so division-by-zero never occurs.
3. Viral outliers (is_viral_outlier == 1, views >= 99th percentile) are retained
   in headline totals and also reported separately as baseline vs. viral segments.
"""

import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
REPORTS_DIR = BASE_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"


def load_star_frame() -> pd.DataFrame:
    """Join fact_post_engagement with all 4 dimension tables."""
    fact = pd.read_csv(CLEAN_DIR / "fact_post_engagement.csv")
    dim_creator = pd.read_csv(CLEAN_DIR / "dim_creator.csv")
    dim_ctype = pd.read_csv(CLEAN_DIR / "dim_content_type.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    dim_time = pd.read_csv(CLEAN_DIR / "dim_time.csv")

    df = (
        fact.merge(dim_creator, on="creator_id", how="left")
        .merge(dim_ctype, on="content_type_id", how="left")
        .merge(dim_date, on="date_id", how="left")
        .merge(dim_time, on="hour_id", how="left")
    )
    return df


def verify_ten_posts(df: pd.DataFrame) -> pd.DataFrame:
    """Verify engagement rate formula across 10 diverse benchmark posts."""
    active_valid = df[(df["is_deleted"] == 0) & (df["views"] > 0)].copy()

    # Pick 10 representative posts covering multiple platforms, content types, and a viral outlier
    selected_parts = []
    for ctype in active_valid["content_type"].unique():
        selected_parts.append(active_valid[active_valid["content_type"] == ctype].iloc[[0]])
    viral_sample = active_valid[active_valid["is_viral_outlier"] == 1].iloc[[0]]
    selected_parts.append(viral_sample)

    sample = pd.concat(selected_parts, ignore_index=True).drop_duplicates(subset=["post_id"])
    if len(sample) < 10:
        extra = active_valid[~active_valid["post_id"].isin(sample["post_id"])].head(10 - len(sample))
        sample = pd.concat([sample, extra], ignore_index=True)
    sample = sample.head(10).copy()

    sample["total_interactions"] = (
        sample["likes"] + sample["comments"] + sample["shares"] + sample["saves"]
    )
    sample["manual_formula_er_pct"] = (
        (sample["total_interactions"] / sample["views"]) * 100.0
    ).round(4)
    sample["abs_diff"] = (sample["engagement_rate"] - sample["manual_formula_er_pct"]).abs().round(6)
    sample["verified_match"] = sample["abs_diff"] <= 1e-4

    cols = [
        "post_id",
        "platform",
        "content_type",
        "is_viral_outlier",
        "views",
        "likes",
        "comments",
        "shares",
        "saves",
        "total_interactions",
        "engagement_rate",
        "manual_formula_er_pct",
        "abs_diff",
        "verified_match",
    ]
    return sample[cols]


def compute_kpis(df: pd.DataFrame) -> dict:
    """Compute all project KPIs on the cleaned star-schema dataset."""
    active = df[df["is_deleted"] == 0].copy()
    valid_er = active[active["views"] > 0].copy()
    baseline = valid_er[valid_er["is_viral_outlier"] == 0].copy()
    viral = valid_er[valid_er["is_viral_outlier"] == 1].copy()

    # Content type ranking
    ct_summary = (
        valid_er.groupby("content_type", as_index=False)
        .agg(
            active_posts=("post_id", "count"),
            total_views=("views", "sum"),
            mean_er_pct=("engagement_rate", "mean"),
            median_er_pct=("engagement_rate", "median"),
        )
        .sort_values("mean_er_pct", ascending=False)
    )
    ct_summary["mean_er_pct"] = ct_summary["mean_er_pct"].round(4)
    ct_summary["median_er_pct"] = ct_summary["median_er_pct"].round(4)

    # Best posting day and best posting hour
    day_summary = (
        valid_er.groupby(["day_of_week", "day_num_of_week"], as_index=False)
        .agg(active_posts=("post_id", "count"), mean_er_pct=("engagement_rate", "mean"))
        .sort_values("mean_er_pct", ascending=False)
    )
    hour_summary = (
        valid_er.groupby(["hour_id", "hour_label", "time_slot"], as_index=False)
        .agg(active_posts=("post_id", "count"), mean_er_pct=("engagement_rate", "mean"))
        .sort_values("mean_er_pct", ascending=False)
    )
    day_hour_summary = (
        valid_er.groupby(["day_of_week", "hour_label"], as_index=False)
        .agg(active_posts=("post_id", "count"), mean_er_pct=("engagement_rate", "mean"))
    )
    day_hour_filtered = day_hour_summary[day_hour_summary["active_posts"] >= 10].sort_values(
        "mean_er_pct", ascending=False
    )

    # Region & platform
    reg_summary = (
        valid_er.groupby("region", as_index=False)
        .agg(
            active_posts=("post_id", "count"),
            total_views=("views", "sum"),
            mean_er_pct=("engagement_rate", "mean"),
        )
        .sort_values("total_views", ascending=False)
    )
    plat_summary = (
        valid_er.groupby("platform", as_index=False)
        .agg(
            active_posts=("post_id", "count"),
            total_views=("views", "sum"),
            mean_er_pct=("engagement_rate", "mean"),
        )
        .sort_values("mean_er_pct", ascending=False)
    )

    # Interaction mix
    tot_likes = int(active["likes"].sum())
    tot_comments = int(active["comments"].sum())
    tot_shares = int(active["shares"].sum())
    tot_saves = int(active["saves"].sum())
    tot_interactions = tot_likes + tot_comments + tot_shares + tot_saves

    best_day_row = day_summary.iloc[0]
    best_hour_row = hour_summary.iloc[0]
    best_slot_row = day_hour_filtered.iloc[0]
    top_ct_row = ct_summary.iloc[0]
    bottom_ct_row = ct_summary.iloc[-1]

    return {
        "warehouse_counts": {
            "total_posts_in_warehouse": int(len(df)),
            "active_posts": int(len(active)),
            "deleted_posts": int((df["is_deleted"] == 1).sum()),
            "zero_view_active_posts": int((active["views"] == 0).sum()),
            "valid_er_posts": int(len(valid_er)),
            "viral_outlier_posts": int(len(viral)),
        },
        "headline_metrics": {
            "total_active_views": int(active["views"].sum()),
            "total_active_interactions": tot_interactions,
            "mean_engagement_rate_pct": round(float(valid_er["engagement_rate"].mean()), 4),
            "median_engagement_rate_pct": round(float(valid_er["engagement_rate"].median()), 4),
            "baseline_non_outlier_mean_er_pct": round(float(baseline["engagement_rate"].mean()), 4),
            "viral_outlier_mean_er_pct": round(float(viral["engagement_rate"].mean()), 4),
            "viral_share_of_total_views_pct": round(
                float(viral["views"].sum() / active["views"].sum() * 100.0), 2
            ),
            "avg_views_baseline": round(float(baseline["views"].mean()), 2),
            "avg_views_viral_outlier": round(float(viral["views"].mean()), 2),
        },
        "interaction_mix_pct": {
            "likes_pct": round(tot_likes / tot_interactions * 100.0, 2),
            "comments_pct": round(tot_comments / tot_interactions * 100.0, 2),
            "shares_pct": round(tot_shares / tot_interactions * 100.0, 2),
            "saves_pct": round(tot_saves / tot_interactions * 100.0, 2),
        },
        "best_posting_schedule": {
            "best_day": str(best_day_row["day_of_week"]),
            "best_day_mean_er_pct": round(float(best_day_row["mean_er_pct"]), 4),
            "best_hour": str(best_hour_row["hour_label"]),
            "best_hour_time_slot": str(best_hour_row["time_slot"]),
            "best_hour_mean_er_pct": round(float(best_hour_row["mean_er_pct"]), 4),
            "best_day_hour_combo": f"{best_slot_row['day_of_week']} {best_slot_row['hour_label']}",
            "best_day_hour_combo_er_pct": round(float(best_slot_row["mean_er_pct"]), 4),
        },
        "content_type_highlights": {
            "top_content_type": str(top_ct_row["content_type"]),
            "top_content_type_mean_er_pct": float(top_ct_row["mean_er_pct"]),
            "lowest_content_type": str(bottom_ct_row["content_type"]),
            "lowest_content_type_mean_er_pct": float(bottom_ct_row["mean_er_pct"]),
            "ranking": ct_summary.to_dict(orient="records"),
        },
        "platform_summary": [
            {
                "platform": str(r["platform"]),
                "active_posts": int(r["active_posts"]),
                "total_views": int(r["total_views"]),
                "mean_er_pct": round(float(r["mean_er_pct"]), 4),
            }
            for _, r in plat_summary.iterrows()
        ],
        "region_summary": [
            {
                "region": str(r["region"]),
                "active_posts": int(r["active_posts"]),
                "total_views": int(r["total_views"]),
                "mean_er_pct": round(float(r["mean_er_pct"]), 4),
            }
            for _, r in reg_summary.iterrows()
        ],
    }


def make_charts(df: pd.DataFrame) -> None:
    """Create 4 clean, labeled PNG charts in reports/figures/."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.dpi": 150, "axes.edgecolor": "#cccccc", "axes.linewidth": 0.8})

    valid = df[(df["is_deleted"] == 0) & (df["views"] > 0)].copy()

    # 1. Monthly Trend: Views (bar) + Mean Engagement Rate (line)
    monthly = (
        valid.groupby(["month_num", "year_month"], as_index=False)
        .agg(total_views=("views", "sum"), mean_er=("engagement_rate", "mean"))
        .sort_values("month_num")
    )
    fig, ax1 = plt.subplots(figsize=(10, 5))
    bars = ax1.bar(monthly["year_month"], monthly["total_views"] / 1e6, color="#2563eb", alpha=0.82, label="Total Views (M)")
    ax1.set_title("Monthly Total Views vs. Mean Engagement Rate (2025)", fontsize=13, fontweight="bold", pad=12)
    ax1.set_xlabel("Month (YYYY-MM)", fontsize=10)
    ax1.set_ylabel("Total Views (Millions)", fontsize=10, color="#1d4ed8")
    ax1.tick_params(axis="x", rotation=40)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)

    ax2 = ax1.twinx()
    ax2.plot(monthly["year_month"], monthly["mean_er"], color="#ea580c", marker="o", linewidth=2.3, label="Mean ER (%)")
    ax2.set_ylabel("Mean Engagement Rate (%)", fontsize=10, color="#c2410c")
    ax2.set_ylim(0, max(monthly["mean_er"]) * 1.25)

    for b in bars:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h + 0.4, f"{h:.1f}M", ha="center", va="bottom", fontsize=7.5)

    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "01_monthly_trend.png")
    plt.close(fig)

    # 2. By Region: Total Views & Mean Engagement Rate
    reg = (
        valid.groupby("region", as_index=False)
        .agg(total_views=("views", "sum"), mean_er=("engagement_rate", "mean"), posts=("post_id", "count"))
        .sort_values("total_views", ascending=True)
    )
    fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(11, 4.8))
    ax_left.barh(reg["region"], reg["total_views"] / 1e6, color="#0f766e", alpha=0.88)
    ax_left.set_title("Total Views by Region", fontsize=12, fontweight="bold")
    ax_left.set_xlabel("Total Views (Millions)")
    ax_left.set_ylabel("Region")
    ax_left.grid(axis="x", linestyle="--", alpha=0.35)
    for i, v in enumerate(reg["total_views"] / 1e6):
        ax_left.text(v + 0.8, i, f"{v:.1f}M", va="center", fontsize=8.5)

    ax_right.barh(reg["region"], reg["mean_er"], color="#7c3aed", alpha=0.85)
    ax_right.set_title("Mean Engagement Rate (%) by Region", fontsize=12, fontweight="bold")
    ax_right.set_xlabel("Mean Engagement Rate (%)")
    ax_right.set_xlim(0, max(reg["mean_er"]) * 1.22)
    ax_right.grid(axis="x", linestyle="--", alpha=0.35)
    for i, v in enumerate(reg["mean_er"]):
        ax_right.text(v + 0.1, i, f"{v:.2f}%", va="center", fontsize=8.5)

    fig.suptitle("Regional Reach vs. Engagement Efficiency", fontsize=13, fontweight="bold", y=1.01)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "02_by_region.png", bbox_inches="tight")
    plt.close(fig)

    # 3. By Content Type: Mean vs Median Engagement Rate
    ct = (
        valid.groupby("content_type", as_index=False)
        .agg(mean_er=("engagement_rate", "mean"), median_er=("engagement_rate", "median"))
        .sort_values("mean_er", ascending=True)
    )
    y = np.arange(len(ct))
    height = 0.36
    fig, ax = plt.subplots(figsize=(9.5, 5))
    ax.barh(y + height / 2, ct["mean_er"], height, label="Mean ER (%)", color="#2563eb")
    ax.barh(y - height / 2, ct["median_er"], height, label="Median ER (%)", color="#10b981")
    ax.set_yticks(y)
    ax.set_yticklabels(ct["content_type"])
    ax.set_xlabel("Engagement Rate (%)")
    ax.set_ylabel("Content Type")
    ax.set_title("Content Type Ranking: Mean vs. Median Engagement Rate", fontsize=13, fontweight="bold")
    ax.set_xlim(0, max(ct["mean_er"]) * 1.18)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.legend(loc="lower right")
    for idx_bar, val in enumerate(ct["mean_er"]):
        ax.text(val + 0.1, idx_bar + height / 2, f"{val:.2f}%", va="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "03_by_content_type.png")
    plt.close(fig)

    # 4. Problem Area: Optimal Posting Window (Day x Time Slot) & Viral Outlier Skew
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    slot_order = ["Late Night (00-05)", "Morning (06-11)", "Afternoon (12-17)", "Evening Prime (18-23)"]
    piv = (
        valid.pivot_table(index="day_of_week", columns="time_slot", values="engagement_rate", aggfunc="mean")
        .reindex(index=day_order, columns=slot_order)
    )

    baseline_views = valid[valid["is_viral_outlier"] == 0]["views"].mean() / 1e3
    viral_views = valid[valid["is_viral_outlier"] == 1]["views"].mean() / 1e3

    fig, (ax_hm, ax_out) = plt.subplots(1, 2, figsize=(12.2, 4.8), gridspec_kw={"width_ratios": [1.55, 1.0]})
    im = ax_hm.imshow(piv.values, cmap="YlGnBu", aspect="auto")
    ax_hm.set_xticks(np.arange(len(slot_order)))
    ax_hm.set_xticklabels(["Late Night\n(00-05)", "Morning\n(06-11)", "Afternoon\n(12-17)", "Evening Prime\n(18-23)"], fontsize=8.5)
    ax_hm.set_yticks(np.arange(len(day_order)))
    ax_hm.set_yticklabels(day_order, fontsize=9)
    ax_hm.set_title("Mean Engagement Rate (%) by Day & Time Slot", fontsize=11.5, fontweight="bold")
    ax_hm.set_xlabel("Time Slot (Local Posting Window)")
    ax_hm.set_ylabel("Day of Week")
    for r in range(piv.shape[0]):
        for c in range(piv.shape[1]):
            val = piv.values[r, c]
            txt_color = "white" if val > np.nanmean(piv.values) * 1.03 else "black"
            ax_hm.text(c, r, f"{val:.2f}%", ha="center", va="center", color=txt_color, fontsize=8.5)
    fig.colorbar(im, ax=ax_hm, fraction=0.046, pad=0.04, label="Mean ER (%)")

    seg_labels = ["Baseline Posts\n(99.0% of active)", "Viral Outliers\n(Top 1.0%, >=P99)"]
    seg_vals = [baseline_views, viral_views]
    bars_out = ax_out.bar(seg_labels, seg_vals, color=["#64748b", "#ef4444"], width=0.52)
    ax_out.set_title("Viral Outlier Skew on Average Views", fontsize=11.5, fontweight="bold")
    ax_out.set_ylabel("Average Views per Post (Thousands)")
    ax_out.set_xlabel("Post Segment")
    ax_out.set_ylim(0, viral_views * 1.18)
    ax_out.grid(axis="y", linestyle="--", alpha=0.35)
    for b in bars_out:
        h = b.get_height()
        ax_out.text(b.get_x() + b.get_width() / 2, h + 30, f"{h:,.1f}K", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle("Scheduling Optimization & Viral Outlier Skew Analysis", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / "04_best_posting_window_and_outliers.png", bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    df = load_star_frame()

    ver_df = verify_ten_posts(df)
    ver_df.to_csv(REPORTS_DIR / "engagement_10_posts_verification.csv", index=False)

    kpis = compute_kpis(df)
    (REPORTS_DIR / "kpis.json").write_text(json.dumps(kpis, indent=2), encoding="utf-8")

    make_charts(df)

    print("Analysis complete:")
    print(f"  10-post verification -> {REPORTS_DIR / 'engagement_10_posts_verification.csv'} (all match={ver_df['verified_match'].all()})")
    print(f"  KPI JSON -> {REPORTS_DIR / 'kpis.json'}")
    print(f"  4 PNG charts saved to -> {FIGURES_DIR}")


if __name__ == "__main__":
    main()
