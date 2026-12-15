"""Interactive Streamlit Dashboard for Social Media Engagement Analysis (P11)."""

from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_DIR = BASE_DIR / "data" / "clean"


st.set_page_config(
    page_title="Social Media Engagement Analysis",
    page_icon="📊",
    layout="wide",
)


@st.cache_data
def load_data() -> pd.DataFrame:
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


def main() -> None:
    st.title("Social Media Engagement Analysis — Sports & Entertainment")
    st.markdown(
        "Interactive content-performance and posting-window explorer built on the cleaned star-schema warehouse."
    )

    df = load_data()

    # Sidebar filters
    st.sidebar.header("Filters")
    platforms = sorted(df["platform"].unique().tolist())
    regions = sorted(df["region"].unique().tolist())
    niches = sorted(df["niche"].unique().tolist())
    ctypes = sorted(df["content_type"].unique().tolist())
    months = sorted(df["year_month"].unique().tolist())

    sel_platforms = st.sidebar.multiselect("Platform", platforms, default=platforms)
    sel_regions = st.sidebar.multiselect("Region", regions, default=regions)
    sel_niches = st.sidebar.multiselect("Niche", niches, default=niches)
    sel_ctypes = st.sidebar.multiselect("Content Type", ctypes, default=ctypes)
    sel_months = st.sidebar.multiselect("Month (YYYY-MM)", months, default=months)
    exclude_outliers = st.sidebar.checkbox("Exclude Viral Outliers (>= P99 views)", value=False)

    filtered = df[
        (df["is_deleted"] == 0)
        & (df["views"] > 0)
        & (df["platform"].isin(sel_platforms))
        & (df["region"].isin(sel_regions))
        & (df["niche"].isin(sel_niches))
        & (df["content_type"].isin(sel_ctypes))
        & (df["year_month"].isin(sel_months))
    ].copy()

    if exclude_outliers:
        filtered = filtered[filtered["is_viral_outlier"] == 0]

    if filtered.empty:
        st.warning("No active posts match the selected filters. Broaden at least one filter.")
        return

    # 4 KPI Tiles
    total_posts = len(filtered)
    total_views = int(filtered["views"].sum())
    mean_er = float(filtered["engagement_rate"].mean())
    median_er = float(filtered["engagement_rate"].median())

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Active Valid Posts", f"{total_posts:,}")
    c2.metric("Total Views", f"{total_views / 1e6:.2f}M")
    c3.metric("Mean Engagement Rate", f"{mean_er:.2f}%")
    c4.metric("Median Engagement Rate", f"{median_er:.2f}%")

    st.divider()

    # Chart 1 & Chart 2 side-by-side
    col_left, col_right = st.columns(2)

    with col_left:
        monthly = (
            filtered.groupby(["month_num", "year_month"], as_index=False)
            .agg(total_views=("views", "sum"), mean_er=("engagement_rate", "mean"))
            .sort_values("month_num")
        )
        fig_trend = go.Figure()
        fig_trend.add_trace(
            go.Bar(
                x=monthly["year_month"],
                y=monthly["total_views"] / 1e6,
                name="Total Views (M)",
                marker_color="#2563eb",
                yaxis="y",
            )
        )
        fig_trend.add_trace(
            go.Scatter(
                x=monthly["year_month"],
                y=monthly["mean_er"],
                name="Mean ER (%)",
                mode="lines+markers",
                line=dict(color="#ea580c", width=3),
                yaxis="y2",
            )
        )
        fig_trend.update_layout(
            title="Monthly Views (M) vs. Mean Engagement Rate (%)",
            xaxis_title="Month",
            yaxis=dict(title="Total Views (M)"),
            yaxis2=dict(title="Mean ER (%)", overlaying="y", side="right"),
            legend=dict(orientation="h", y=1.12),
            height=400,
        )
        st.plotly_chart(fig_trend, use_container_width=True)

    with col_right:
        ct_df = (
            filtered.groupby("content_type", as_index=False)
            .agg(mean_er=("engagement_rate", "mean"), posts=("post_id", "count"))
            .sort_values("mean_er", ascending=True)
        )
        fig_ct = px.bar(
            ct_df,
            x="mean_er",
            y="content_type",
            orientation="h",
            text=ct_df["mean_er"].map(lambda v: f"{v:.2f}%"),
            color="mean_er",
            color_continuous_scale="Blues",
            title="Content Type Ranking by Mean Engagement Rate (%)",
            labels={"mean_er": "Mean ER (%)", "content_type": "Content Type"},
        )
        fig_ct.update_layout(coloraxis_showscale=False, height=400)
        st.plotly_chart(fig_ct, use_container_width=True)

    # Chart 3: Best Posting Day & Time Slot Heatmap
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    slot_order = ["Late Night (00-05)", "Morning (06-11)", "Afternoon (12-17)", "Evening Prime (18-23)"]
    piv = (
        filtered.pivot_table(index="day_of_week", columns="time_slot", values="engagement_rate", aggfunc="mean")
        .reindex(index=day_order, columns=slot_order)
    )
    fig_hm = px.imshow(
        piv.round(2),
        text_auto=True,
        color_continuous_scale="YlGnBu",
        title="Best Posting Window: Mean Engagement Rate (%) by Day of Week & Time Slot",
        labels={"x": "Time Slot", "y": "Day of Week", "color": "Mean ER (%)"},
        aspect="auto",
    )
    fig_hm.update_layout(height=420)
    st.plotly_chart(fig_hm, use_container_width=True)

    st.caption(
        "Data Source: Cleaned Star-Schema Social Media Engagement Dataset "
        "(data/clean/fact_post_engagement.csv joined with dim_creator, dim_content_type, dim_date, dim_time; SEED=42)."
    )


if __name__ == "__main__":
    main()
