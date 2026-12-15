"""Create SQLite warehouse from sql/sqlite/schema.sql, load clean CSVs, and run queries.

Outputs:
  data/social_media.db
  reports/sql_outputs/q1_headline_kpis.csv .. q7_monthly_trend_lag.csv
"""

from pathlib import Path
import re
import sqlite3
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"
DB_PATH = BASE_DIR / "data" / "social_media.db"
SCHEMA_PATH = BASE_DIR / "sql" / "sqlite" / "schema.sql"
VIEWS_PATH = BASE_DIR / "sql" / "sqlite" / "views.sql"
QUERIES_PATH = BASE_DIR / "sql" / "sqlite" / "queries.sql"
OUT_DIR = BASE_DIR / "reports" / "sql_outputs"


QUERY_FILENAMES = {
    "Q1": "q1_headline_kpis.csv",
    "Q2": "q2_content_type_ranking.csv",
    "Q3": "q3_best_day_and_hour.csv",
    "Q4": "q4_day_of_week_summary.csv",
    "Q5": "q5_viral_outlier_impact.csv",
    "Q6": "q6_platform_region_breakdown.csv",
    "Q7": "q7_monthly_trend_lag.csv",
}


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split queries.sql into (Q-tag, SQL statement) pairs."""
    pattern = re.compile(r"--\s*\[(Q\d+)\][^\n]*\n", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    parsed = []
    for i, m in enumerate(matches):
        tag = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sql_text)
        stmt = sql_text[start:end].strip().rstrip(";")
        if stmt:
            parsed.append((tag, stmt))
    return parsed


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

        # Load dimensions first, then fact table (enforces FK constraints)
        load_order = [
            "dim_creator",
            "dim_content_type",
            "dim_date",
            "dim_time",
            "fact_post_engagement",
        ]
        for table_name in load_order:
            df = pd.read_csv(CLEAN_DIR / f"{table_name}.csv")
            df.to_sql(table_name, conn, if_exists="append", index=False)
            print(f"Loaded {len(df):,} rows into {table_name}")

        conn.executescript(VIEWS_PATH.read_text(encoding="utf-8"))
        print("Created SQLite analytical views.")

        queries = parse_named_queries(QUERIES_PATH.read_text(encoding="utf-8"))
        for tag, stmt in queries:
            res = pd.read_sql_query(stmt, conn)
            out_name = QUERY_FILENAMES.get(tag, f"{tag.lower()}.csv")
            res.to_csv(OUT_DIR / out_name, index=False)
            print(f"Executed {tag} -> {out_name} ({len(res)} rows)")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
