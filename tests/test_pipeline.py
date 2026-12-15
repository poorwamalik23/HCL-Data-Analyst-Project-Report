"""Automated pipeline validation suite (Prompt P15 + 10-post engagement verification).

Checks:
  T1: No duplicate primary keys across all 5 star-schema tables
  T2: No missing required fields
  T3: Valid numeric/categorical ranges & zero-view/deleted invariants
  T4: Python totals equal SQLite warehouse totals
  T5: Referential integrity (every fact row matches every dimension table)
  T6: 10-post manual engagement rate verification matches Python & SQL
  T7: Data quality log completeness and non-negative impact counts

Prints PASS/FAIL per test case and writes reports/test_results.csv.
"""

from pathlib import Path
import sqlite3
import sys
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
DB_PATH = BASE_DIR / "data" / "social_media.db"
REPORTS_DIR = BASE_DIR / "reports"


def run_tests() -> int:
    dim_creator = pd.read_csv(CLEAN_DIR / "dim_creator.csv")
    dim_ctype = pd.read_csv(CLEAN_DIR / "dim_content_type.csv")
    dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
    dim_time = pd.read_csv(CLEAN_DIR / "dim_time.csv")
    fact = pd.read_csv(CLEAN_DIR / "fact_post_engagement.csv")
    dq_log = pd.read_csv(REPORTS_DIR / "data_quality_log.csv")
    ten_posts = pd.read_csv(REPORTS_DIR / "engagement_10_posts_verification.csv")

    results: list[dict] = []

    def record(test_id: str, test_name: str, passed: bool, details: str) -> None:
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {test_id} - {test_name}: {details}")
        results.append(
            {
                "test_id": test_id,
                "test_name": test_name,
                "status": status,
                "details": details,
            }
        )

    # T1: No duplicate primary keys
    dup_checks = {
        "dim_creator.creator_id": int(dim_creator["creator_id"].duplicated().sum()),
        "dim_content_type.content_type_id": int(dim_ctype["content_type_id"].duplicated().sum()),
        "dim_date.date_id": int(dim_date["date_id"].duplicated().sum()),
        "dim_time.hour_id": int(dim_time["hour_id"].duplicated().sum()),
        "fact_post_engagement.post_id": int(fact["post_id"].duplicated().sum()),
    }
    t1_pass = all(v == 0 for v in dup_checks.values())
    record("T1", "No duplicate primary keys", t1_pass, f"duplicate counts={dup_checks}")

    # T2: No missing required fields (engagement_rate allowed null when is_deleted=1 or views=0)
    req_dim_nulls = (
        int(dim_creator.isna().sum().sum())
        + int(dim_ctype.isna().sum().sum())
        + int(dim_date.isna().sum().sum())
        + int(dim_time.isna().sum().sum())
    )
    fact_req_cols = [c for c in fact.columns if c != "engagement_rate"]
    req_fact_nulls = int(fact[fact_req_cols].isna().sum().sum())
    unexpected_er_nulls = int(
        fact[(fact["is_deleted"] == 0) & (fact["views"] > 0) & fact["engagement_rate"].isna()].shape[0]
    )
    t2_pass = (req_dim_nulls == 0) and (req_fact_nulls == 0) and (unexpected_er_nulls == 0)
    record(
        "T2",
        "No missing required fields",
        t2_pass,
        f"dim_nulls={req_dim_nulls}, fact_req_nulls={req_fact_nulls}, unexpected_er_nulls={unexpected_er_nulls}",
    )

    # T3: Valid value ranges & edge-case invariants
    neg_counts = int(
        (fact["duration_sec"] < 0).sum()
        + (fact["views"] < 0).sum()
        + (fact["likes"] < 0).sum()
        + (fact["comments"] < 0).sum()
        + (fact["shares"] < 0).sum()
        + (fact["saves"] < 0).sum()
    )
    bad_hours = int((~fact["hour_id"].between(0, 23)).sum())
    bad_flags = int((~fact["is_deleted"].isin([0, 1])).sum() + (~fact["is_viral_outlier"].isin([0, 1])).sum())
    likes_gt_views = int(((fact["views"] > 0) & (fact["likes"] > fact["views"])).sum())
    zero_view_nonnull_er = int(((fact["views"] == 0) & fact["engagement_rate"].notna()).sum())
    deleted_nonnull_er = int(((fact["is_deleted"] == 1) & fact["engagement_rate"].notna()).sum())
    t3_pass = (
        neg_counts == 0
        and bad_hours == 0
        and bad_flags == 0
        and likes_gt_views == 0
        and zero_view_nonnull_er == 0
        and deleted_nonnull_er == 0
    )
    record(
        "T3",
        "Valid value ranges and edge-case rules",
        t3_pass,
        f"neg={neg_counts}, bad_hours={bad_hours}, likes>views={likes_gt_views}, bad_er_nulls={zero_view_nonnull_er + deleted_nonnull_er}",
    )

    # T4: Python total equals SQL total
    py_views = int(fact.loc[fact["is_deleted"] == 0, "views"].sum())
    py_mean_er = round(
        float(fact.loc[(fact["is_deleted"] == 0) & (fact["views"] > 0), "engagement_rate"].mean()),
        4,
    )
    conn = sqlite3.connect(DB_PATH)
    try:
        sql_row = pd.read_sql_query(
            """
            SELECT
                SUM(CASE WHEN is_deleted = 0 THEN views ELSE 0 END) AS sql_views,
                ROUND(AVG(CASE WHEN is_deleted = 0 AND views > 0 THEN engagement_rate END), 4) AS sql_mean_er
            FROM fact_post_engagement;
            """,
            conn,
        ).iloc[0]
    finally:
        conn.close()

    sql_views = int(sql_row["sql_views"])
    sql_mean_er = float(sql_row["sql_mean_er"])
    t4_pass = (py_views == sql_views) and (abs(py_mean_er - sql_mean_er) <= 1e-4)
    record(
        "T4",
        "Python totals match SQLite totals",
        t4_pass,
        f"views: py={py_views} vs sql={sql_views}; mean_er: py={py_mean_er} vs sql={sql_mean_er}",
    )

    # T5: Referential integrity across all 4 dimensions
    orphan_creator = int((~fact["creator_id"].isin(dim_creator["creator_id"])).sum())
    orphan_ctype = int((~fact["content_type_id"].isin(dim_ctype["content_type_id"])).sum())
    orphan_date = int((~fact["date_id"].isin(dim_date["date_id"])).sum())
    orphan_hour = int((~fact["hour_id"].isin(dim_time["hour_id"])).sum())
    t5_pass = (orphan_creator + orphan_ctype + orphan_date + orphan_hour) == 0
    record(
        "T5",
        "Every fact row has matching dimension rows",
        t5_pass,
        f"orphans(creator={orphan_creator}, ctype={orphan_ctype}, date={orphan_date}, hour={orphan_hour})",
    )

    # T6: 10-post engagement rate verification matches manual formula and SQLite
    t6_count = len(ten_posts) == 10 and bool(ten_posts["verified_match"].all())
    conn = sqlite3.connect(DB_PATH)
    try:
        ids_sql = ",".join(f"'{pid}'" for pid in ten_posts["post_id"])
        sql_ten = pd.read_sql_query(
            f"SELECT post_id, engagement_rate AS sql_er FROM fact_post_engagement WHERE post_id IN ({ids_sql});",
            conn,
        )
    finally:
        conn.close()
    merged_ten = ten_posts.merge(sql_ten, on="post_id", how="inner")
    max_sql_diff = float((merged_ten["manual_formula_er_pct"] - merged_ten["sql_er"]).abs().max())
    t6_pass = t6_count and (len(merged_ten) == 10) and (max_sql_diff <= 1e-4)
    record(
        "T6",
        "10-post engagement rate verified across formula, Python, and SQL",
        t6_pass,
        f"rows={len(merged_ten)}, max_sql_diff={max_sql_diff:.6f}",
    )

    # T7: Data quality log completeness
    t7_pass = (
        len(dq_log) >= 15
        and int(dq_log.isna().sum().sum()) == 0
        and bool((dq_log["rows_affected"] >= 0).all())
    )
    record(
        "T7",
        "Data quality audit log complete",
        t7_pass,
        f"rules_logged={len(dq_log)}, total_rows_touched={int(dq_log['rows_affected'].sum())}",
    )

    res_df = pd.DataFrame(results)
    res_df.to_csv(REPORTS_DIR / "test_results.csv", index=False)

    failed = int((res_df["status"] == "FAIL").sum())
    print(f"\nSummary: {len(res_df) - failed}/{len(res_df)} tests passed. Saved -> {REPORTS_DIR / 'test_results.csv'}")
    return 1 if failed > 0 else 0


if __name__ == "__main__":
    sys.exit(run_tests())
