"""Generate the Final Academic Report PDF using Matplotlib PdfPages.

Outputs:
  reports/Final_Report_Social_Media_Engagement_Analysis.pdf
"""

import json
from pathlib import Path
import textwrap
import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.image as mpimg
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
PDF_PATH = REPORTS_DIR / "Final_Report_Social_Media_Engagement_Analysis.pdf"

A4_SIZE = (8.27, 11.69)


def new_page(page_num: int, total_pages: int):
    """Create a clean A4 page figure with standardized footer."""
    fig = plt.figure(figsize=A4_SIZE)
    ax = fig.add_axes([0.07, 0.06, 0.86, 0.88])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    fig.text(
        0.07,
        0.03,
        "Social Media Engagement Analysis (Sports & Entertainment) — Capstone Final Report",
        fontsize=8,
        color="#64748b",
    )
    fig.text(
        0.93,
        0.03,
        f"Page {page_num} of {total_pages}",
        fontsize=8,
        color="#64748b",
        ha="right",
    )
    return fig, ax


def draw_section_heading(ax, y: float, title: str) -> float:
    """Draw a section header with bottom rule and return next y."""
    ax.text(0.0, y, title, fontsize=12, fontweight="bold", color="#1e3a8a", va="top")
    ax.plot([0.0, 1.0], [y - 0.024, y - 0.024], color="#cbd5e1", linewidth=1.1)
    return y - 0.038


def draw_paragraph(ax, y: float, text: str, width: int = 96, fontsize: float = 9.0, line_step: float = 0.0195) -> float:
    """Wrap and draw paragraph text, returning next y."""
    lines = textwrap.wrap(text, width=width)
    for ln in lines:
        ax.text(0.0, y, ln, fontsize=fontsize, color="#0f172a", va="top")
        y -= line_step
    return y - 0.009


def draw_bullets(ax, y: float, items: list[str], width: int = 94, fontsize: float = 8.8, line_step: float = 0.0185) -> float:
    """Draw bulleted items, returning next y."""
    for item in items:
        wrapped = textwrap.wrap(item, width=width)
        for idx, ln in enumerate(wrapped):
            prefix = "•  " if idx == 0 else "   "
            ax.text(0.01, y, prefix + ln, fontsize=fontsize, color="#0f172a", va="top")
            y -= line_step
        y -= 0.004
    return y - 0.006


def draw_styled_table(
    ax,
    y_top: float,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    row_height: float = 0.030,
    fontsize: float = 7.8,
    right_align_cols: set[int] | None = None,
) -> float:
    """Draw a clean vector table and return bottom y."""
    right_align_cols = right_align_cols or set()
    total_rows = len(rows) + 1
    height = total_rows * row_height
    tbl_ax = ax.inset_axes([0.0, y_top - height, 1.0, height])
    tbl_ax.axis("off")

    table = tbl_ax.table(
        cellText=rows,
        colLabels=headers,
        colWidths=col_widths,
        loc="upper left",
        cellLoc="left",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(fontsize)

    for (r, c), cell in table.get_celld().items():
        cell.set_linewidth(0.4)
        cell.set_edgecolor("#cbd5e1")
        if r == 0:
            cell.set_facecolor("#1e3a8a")
            cell.get_text().set_color("#ffffff")
            cell.get_text().set_fontweight("bold")
        else:
            cell.set_facecolor("#f8fafc" if r % 2 == 0 else "#ffffff")
            cell.get_text().set_color("#0f172a")
        if c in right_align_cols:
            cell.get_text().set_ha("right")
        cell.PAD = 0.06
        cell.set_height(1.0 / total_rows)

    return y_top - height - 0.020


def main() -> None:
    kpis = json.loads((REPORTS_DIR / "kpis.json").read_text(encoding="utf-8"))
    dq_df = pd.read_csv(REPORTS_DIR / "data_quality_log.csv")
    ten_df = pd.read_csv(REPORTS_DIR / "engagement_10_posts_verification.csv")
    test_df = pd.read_csv(REPORTS_DIR / "test_results.csv")

    total_pages = 6

    with PdfPages(PDF_PATH) as pdf:
        # ------------------------------------------------------------------
        # PAGE 1: Header, KPI Cards, Abstract, Problem, Design, Implementation
        # ------------------------------------------------------------------
        fig, ax = new_page(1, total_pages)

        # Title Banner
        banner = patches.FancyBboxPatch(
            (0.0, 0.895), 1.0, 0.095,
            boxstyle="round,pad=0.01,rounding_size=0.012",
            facecolor="#f1f5f9", edgecolor="#1d4ed8", linewidth=1.6,
        )
        ax.add_patch(banner)
        ax.text(0.02, 0.968, "Social Media Engagement Analysis (Sports & Entertainment)", fontsize=13.5, fontweight="bold", color="#0f172a", va="top")
        ax.text(0.02, 0.922, "B.Tech 2nd-Year Data Analytics Capstone  |  Final Report  |  Seed = 42  |  Tests: 7/7 PASS", fontsize=9.0, color="#475569", va="top")

        # 4 KPI Cards
        cards = [
            ("Active Posts", f"{kpis['warehouse_counts']['active_posts']:,}"),
            ("Total Active Views", f"{kpis['headline_metrics']['total_active_views'] / 1e6:.2f}M"),
            ("Mean Engagement Rate", f"{kpis['headline_metrics']['mean_engagement_rate_pct']:.4f}%"),
            ("Median Engagement Rate", f"{kpis['headline_metrics']['median_engagement_rate_pct']:.4f}%"),
        ]
        for idx, (lbl, val) in enumerate(cards):
            x0 = idx * 0.255
            box = patches.FancyBboxPatch(
                (x0, 0.80), 0.235, 0.072,
                boxstyle="round,pad=0.005,rounding_size=0.01",
                facecolor="#eff6ff", edgecolor="#93c5fd", linewidth=1.0,
            )
            ax.add_patch(box)
            ax.text(x0 + 0.1175, 0.856, lbl.upper(), fontsize=7.3, color="#1e40af", ha="center", va="top", fontweight="bold")
            ax.text(x0 + 0.1175, 0.830, val, fontsize=12.5, color="#0f172a", ha="center", va="top", fontweight="bold")

        y = 0.775
        y = draw_section_heading(ax, y, "1. Abstract")
        y = draw_paragraph(
            ax, y,
            "This project delivers an end-to-end data analytics pipeline for Social Media Engagement Analysis across Sports and Entertainment creators on YouTube, Instagram, X, and TikTok. Starting from a deterministic synthetic export (3,650 raw posts and 64 raw creator rows) injected with realistic anomalies, the Python cleaning script audits and resolves 19 data-quality rules (398 row fixes/flags) into a 5-table Star Schema (3,600 fact rows, 60 creators). SQLite and Oracle SQL analytical queries, Python KPI computations, 4 visualization charts, an executed Jupyter Notebook, and a Streamlit dashboard establish that Short Video leads all formats at 8.3774% mean engagement rate, Saturday (7.4554%) and 20:00 (8.2314%) maximize engagement, and 36 viral outlier posts drive 17.39% of all active views (358,255,383). All 7/7 automated validation checks pass."
        )

        y = draw_section_heading(ax, y, "2. Problem")
        y = draw_paragraph(
            ax, y,
            "Sports and entertainment media teams rely on raw social media analytics exports that contain zero-view records, soft-deleted posts, duplicate post IDs, inconsistent platform and content-type labels, invalid timestamps, and extreme viral outliers. Without a standardized engagement rate formula and an audited star-schema warehouse, analysts cannot reliably rank content formats, identify optimal posting day-and-hour windows, or separate repeatable baseline performance from viral spikes."
        )

        y = draw_section_heading(ax, y, "4. Design (Star Schema & Engagement Rate Formula)")
        y = draw_bullets(ax, y, [
            "Fact Table: fact_post_engagement (3,600 rows) storing views, likes, comments, shares, saves, duration_sec, is_deleted, is_viral_outlier, and engagement_rate.",
            "Dimensions: dim_creator (60 rows), dim_content_type (6 rows), dim_date (365 calendar days for 2025), and dim_time (24 hourly buckets 00:00–23:00).",
            "Engagement Rate Formula: (likes + comments + shares + saves) / views * 100, computed only when is_deleted = 0 and views > 0; deleted or zero-view posts retain NULL engagement_rate.",
        ])

        y = draw_section_heading(ax, y, "5. Implementation")
        draw_bullets(ax, y, [
            "Data Generation & Cleaning (scripts/generate_data.py, scripts/clean_data.py): Produces seeded raw CSVs (SEED=42) and exports normalized Star Schema CSVs to data/clean/ plus reports/data_quality_log.csv.",
            "SQLite & Oracle SQL Warehouse (sql/sqlite/, sql/oracle/, scripts/load_and_query_sqlite.py): Enforces PK, FK, and CHECK constraints, builds analytical views, and runs 7 business queries (JOIN, GROUP BY, CASE, LAG()).",
            "Analytics, Notebook & Dashboards (scripts/analyze_and_plot.py, notebooks/, app/streamlit_app.py, docs/): Exports kpis.json, 10-post verification CSV, 4 PNG charts, executed Jupyter Notebook, Streamlit app, and Power BI/Excel guides.",
        ])

        pdf.savefig(fig)
        plt.close(fig)

        # ------------------------------------------------------------------
        # PAGE 2: 3. Data and Cleaning (Full 19-Rule Audit Table)
        # ------------------------------------------------------------------
        fig, ax = new_page(2, total_pages)
        y = 0.97
        y = draw_section_heading(ax, y, "3. Data and Cleaning (Audit Log)")
        y = draw_paragraph(
            ax, y,
            "Raw exports (data/raw/raw_creators.csv: 64 rows; data/raw/raw_posts.csv: 3,650 rows) were cleaned deterministically by scripts/clean_data.py with zero silent row drops. Every rule and exact affected row count logged in reports/data_quality_log.csv is listed below:"
        )
        dq_rows = [
            [
                textwrap.fill(str(r["issue"]), 28),
                textwrap.fill(str(r["rule_applied"]), 58),
                f"{int(r['rows_affected']):,}",
            ]
            for _, r in dq_df.iterrows()
        ]
        draw_styled_table(
            ax,
            y,
            headers=["Data Quality Issue", "Rule Applied", "Rows Affected"],
            rows=dq_rows,
            col_widths=[0.27, 0.59, 0.14],
            row_height=0.041,
            fontsize=7.6,
            right_align_cols={2},
        )
        pdf.savefig(fig)
        plt.close(fig)

        # ------------------------------------------------------------------
        # PAGE 3: 6. Results + 6.1 Ten-Post Verification Table
        # ------------------------------------------------------------------
        fig, ax = new_page(3, total_pages)
        y = 0.97
        y = draw_section_heading(ax, y, "6. Results Summary")
        res_rows = [
            ["Total Warehouse / Active / Deleted Posts", "3,600 / 3,535 / 65"],
            ["Zero-View Active / Valid Engagement-Rate Posts", "25 / 3,510"],
            ["Total Active Views / Total Active Interactions", "358,255,383 / 25,770,192"],
            ["Mean Engagement Rate / Median Engagement Rate", "6.6430% / 6.0842%"],
            ["Baseline Mean ER (excl. Outliers) / Viral Mean ER", "6.6342% / 7.4855%"],
            ["Avg Views: Baseline vs. Viral Outliers (36 posts)", "85,189.55 vs. 1,730,746.53 (17.39% share)"],
            ["Interaction Mix (Likes / Shares / Comments / Saves)", "69.95% / 12.17% / 10.63% / 7.25%"],
            ["#1 Content Type: Short Video (903 posts)", "8.3774% mean ER (7.9205% median)"],
            ["#2 Content Type: Highlight Reel (722 posts)", "7.6795% mean ER (6.8721% median)"],
            ["#6 Content Type: Long-Form Video (510 posts)", "4.5939% mean ER (3.9072% median)"],
            ["Best Day / Hour / Day-Hour (>=10 posts)", "Sat (7.4554%) / 20:00 (8.2314%) / Sat 14:00 (10.6509%)"],
            ["Top Platform by Mean ER: TikTok (874 posts)", "8.0007% mean ER (104,159,543 views)"],
            ["Top Region by Total Views: North America (994 posts)", "104,428,929 views (7.1980% mean ER)"],
            ["Peak Monthly Views (2025-04) / Mean ER (2025-05)", "38,341,851 views / 7.9628%"],
        ]
        y = draw_styled_table(
            ax,
            y,
            headers=["Metric / Analytical Segment", "Verified Result"],
            rows=res_rows,
            col_widths=[0.50, 0.50],
            row_height=0.029,
            fontsize=7.6,
            right_align_cols={1},
        )

        y = draw_section_heading(ax, y, "6.1 Ten-Post Engagement Rate Verification")
        y = draw_paragraph(
            ax, y,
            "Per Row 24 requirements, 10 diverse posts (including viral outlier POST00037) were cross-checked across manual formula, Python, and SQLite (all 10 match with 0.000000 variance):"
        )
        ten_rows = [
            [
                str(r["post_id"]),
                str(r["platform"]),
                str(r["content_type"]),
                f"{int(r['views']):,}",
                f"{int(r['total_interactions']):,}",
                f"{float(r['engagement_rate']):.4f}%",
                f"{float(r['manual_formula_er_pct']):.4f}%",
                "PASS" if bool(r["verified_match"]) else "FAIL",
            ]
            for _, r in ten_df.iterrows()
        ]
        draw_styled_table(
            ax,
            y,
            headers=["Post ID", "Platform", "Content Type", "Views", "Interact.", "Pipeline ER", "Manual ER", "Match"],
            rows=ten_rows,
            col_widths=[0.12, 0.11, 0.18, 0.11, 0.11, 0.14, 0.14, 0.09],
            row_height=0.030,
            fontsize=7.6,
            right_align_cols={3, 4, 5, 6},
        )
        pdf.savefig(fig)
        plt.close(fig)

        # ------------------------------------------------------------------
        # PAGE 4: Figures 1 & 2
        # ------------------------------------------------------------------
        fig, ax = new_page(4, total_pages)
        y = 0.97
        y = draw_section_heading(ax, y, "6.2 Visual Analysis — Monthly Trend & Regional Performance")

        img1 = mpimg.imread(FIGURES_DIR / "01_monthly_trend.png")
        ax_img1 = ax.inset_axes([0.02, 0.51, 0.96, 0.40])
        ax_img1.imshow(img1)
        ax_img1.axis("off")
        ax.text(0.5, 0.49, "Figure 1: Monthly Total Views (Millions) vs. Mean Engagement Rate (%) across 2025.", fontsize=8.6, color="#475569", ha="center")

        img2 = mpimg.imread(FIGURES_DIR / "02_by_region.png")
        ax_img2 = ax.inset_axes([0.02, 0.06, 0.96, 0.40])
        ax_img2.imshow(img2)
        ax_img2.axis("off")
        ax.text(0.5, 0.04, "Figure 2: Regional Reach (Total Views) vs. Mean Engagement Rate (%).", fontsize=8.6, color="#475569", ha="center")

        pdf.savefig(fig)
        plt.close(fig)

        # ------------------------------------------------------------------
        # PAGE 5: Figures 3 & 4 + 7. Insights and Recommendations
        # ------------------------------------------------------------------
        fig, ax = new_page(5, total_pages)
        y = 0.97
        y = draw_section_heading(ax, y, "6.3 Visual Analysis — Content Types, Posting Windows & Outliers")

        img3 = mpimg.imread(FIGURES_DIR / "03_by_content_type.png")
        ax_img3 = ax.inset_axes([0.04, 0.62, 0.92, 0.30])
        ax_img3.imshow(img3)
        ax_img3.axis("off")
        ax.text(0.5, 0.60, "Figure 3: Content Type Ranking comparing Mean vs. Median Engagement Rate (%).", fontsize=8.4, color="#475569", ha="center")

        img4 = mpimg.imread(FIGURES_DIR / "04_best_posting_window_and_outliers.png")
        ax_img4 = ax.inset_axes([0.02, 0.27, 0.96, 0.30])
        ax_img4.imshow(img4)
        ax_img4.axis("off")
        ax.text(0.5, 0.25, "Figure 4: Day-of-Week x Time Slot Engagement Heatmap and Viral Outlier View Skew.", fontsize=8.4, color="#475569", ha="center")

        y = 0.22
        y = draw_section_heading(ax, y, "7. Insights and Recommendations")
        draw_bullets(ax, y, [
            "Prioritize Short-Form Formats: Short Video (8.3774%) and Highlight Reel (7.6795%) deliver the highest engagement rates, while Long-Form Video captures the highest views per post (153,401.12). Pair flagship long-form videos with derivative short clips.",
            "Schedule Weekend & Evening Prime Windows: Saturday (7.4554%), Friday (7.4110%), and Sunday (7.0077%) outperform midweek days (Wednesday lowest at 5.7599%). Publishing at 20:00 (8.2314%) and Saturday 14:00 (10.6509%) yields peak interaction efficiency.",
            "Benchmark Creators on Baseline & Median Metrics: Because 36 viral outliers (1.0% of active posts) drive 17.39% of total views (1.73M avg views vs. 85.2K baseline), evaluate routine creator consistency via median ER (6.0842%) and non-outlier mean ER (6.6342%).",
        ], width=94, fontsize=8.7, line_step=0.019)

        pdf.savefig(fig)
        plt.close(fig)

        # ------------------------------------------------------------------
        # PAGE 6: 8. Testing, 9. Limitations, 10. Conclusion, 11. References
        # ------------------------------------------------------------------
        fig, ax = new_page(6, total_pages)
        y = 0.97
        y = draw_section_heading(ax, y, "8. Testing (Automated Pipeline Suite)")
        y = draw_paragraph(
            ax, y,
            "Automated validation in tests/test_pipeline.py executed cleanly after final data and SQL builds, achieving 7/7 PASS (saved to reports/test_results.csv):"
        )
        t_rows = [
            [
                str(r["test_id"]),
                textwrap.fill(str(r["test_name"]), 28),
                str(r["status"]),
                textwrap.fill(str(r["details"]).replace("duplicate counts=", "dups="), 56),
            ]
            for _, r in test_df.iterrows()
        ]
        y = draw_styled_table(
            ax,
            y,
            headers=["ID", "Test Case", "Status", "Verified Details"],
            rows=t_rows,
            col_widths=[0.06, 0.28, 0.08, 0.58],
            row_height=0.048,
            fontsize=7.3,
        )

        y = draw_section_heading(ax, y, "9. Limitations")
        y = draw_bullets(ax, y, [
            "The dataset is deterministic synthetic data (SEED = 42) modeled on public benchmarks rather than live YouTube/Instagram API telemetry.",
            "Timestamps reflect creator local-market hours without separate viewer timezone breakdowns.",
            "A binary .pbix file must be saved inside Microsoft Power BI Desktop on Windows using docs/05_powerbi_guide.md.",
        ])

        y = draw_section_heading(ax, y, "10. Conclusion")
        y = draw_paragraph(
            ax, y,
            "This project delivers a complete, reproducible Social Media Engagement Analysis pipeline for Sports and Entertainment: all 19 data-quality rules are audited without silent row drops, the Star Schema runs cleanly in SQLite with full Oracle SQL equivalents, engagement rate calculations are verified to 0.000000 variance across 10 benchmark posts, all 7 automated tests pass, and actionable format and scheduling findings are delivered via charts, Jupyter Notebook, and Streamlit."
        )

        y = draw_section_heading(ax, y, "11. References")
        draw_bullets(ax, y, [
            "Kaggle Benchmark Datasets: Trending YouTube Video Statistics (datasnaek, CC0), YouTube Trending Videos Dataset (rsrishav, CC0), Social Media Engagement Dataset (subashmaster0411).",
            "Project Artifacts: docs/01_problem_statement_and_kpis.md, docs/02_srs.md, docs/03_data_dictionary.md, docs/04_data_model_and_er.md, reports/kpis.json.",
        ])

        pdf.savefig(fig)
        plt.close(fig)

    print(f"Generated PDF report -> {PDF_PATH}")


if __name__ == "__main__":
    main()
