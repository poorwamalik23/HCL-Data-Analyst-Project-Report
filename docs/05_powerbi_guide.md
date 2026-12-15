# Power BI Desktop Implementation Guide (Prompts P12 & P13)

> **Note:** A binary `.pbix` file must be saved directly from Microsoft Power BI Desktop on Windows. Follow these exact click-by-click steps using the cleaned star-schema CSVs in `data/clean/` to build your `.pbix` dashboard with slicers, DAX measures, and drill-down.

---

## Part 1: Loading Data & Star Schema Modeling (P12)

### Step 1 — Load Clean CSVs
1. Open **Power BI Desktop** -> **Home** -> **Get data** -> **Text/CSV**.
2. Load each of the 5 files from `social-media-engagement-analysis/data/clean/`:
   - `fact_post_engagement.csv`
   - `dim_creator.csv`
   - `dim_content_type.csv`
   - `dim_date.csv`
   - `dim_time.csv`
3. Click **Transform Data** (Power Query Editor) to verify column types:
   - `dim_date[full_date]` -> **Date**
   - `dim_date[date_id]`, `dim_time[hour_id]`, `fact_post_engagement[views]`, `likes`, `comments`, `shares`, `saves`, `is_deleted`, `is_viral_outlier` -> **Whole Number**
   - `fact_post_engagement[engagement_rate]` -> **Decimal Number**
4. Click **Close & Apply**.

### Step 2 — Set Star Schema Relationships
1. Go to **Model view** (left sidebar icon).
2. Create / verify these 4 **One-to-Many (`1:*`)** single-direction relationships (from Dimension `1` to Fact `*`):
   - `dim_creator[creator_id]` -> `fact_post_engagement[creator_id]`
   - `dim_content_type[content_type_id]` -> `fact_post_engagement[content_type_id]`
   - `dim_date[date_id]` -> `fact_post_engagement[date_id]`
   - `dim_time[hour_id]` -> `fact_post_engagement[hour_id]`

### Step 3 — Mark `dim_date` as a Date Table
1. Select `dim_date` in the **Data** pane.
2. Under **Table tools** -> **Mark as date table** -> **Mark as date table**.
3. Choose `full_date` as the Date column and click **OK**.
4. Select `dim_date[year_month]` -> **Column tools** -> **Sort by column** -> `month_num`.
5. Select `dim_date[day_of_week]` -> **Sort by column** -> `day_num_of_week`.

### Step 4 — Core DAX Measures (with 1-Line Explanations)
Right-click `fact_post_engagement` -> **New measure** and paste each measure below:

```dax
Active Posts =
CALCULATE(
    COUNTROWS(fact_post_engagement),
    fact_post_engagement[is_deleted] = 0
)
```
*Counts only non-deleted posts in the warehouse.*

```dax
Total Active Views =
CALCULATE(
    SUM(fact_post_engagement[views]),
    fact_post_engagement[is_deleted] = 0
)
```
*Sums total views across all active posts.*

```dax
Total Interactions =
CALCULATE(
    SUMX(
        fact_post_engagement,
        fact_post_engagement[likes]
            + fact_post_engagement[comments]
            + fact_post_engagement[shares]
            + fact_post_engagement[saves]
    ),
    fact_post_engagement[is_deleted] = 0
)
```
*Computes combined likes, comments, shares, and saves across active posts.*

```dax
Mean Engagement Rate (%) =
CALCULATE(
    AVERAGE(fact_post_engagement[engagement_rate]),
    fact_post_engagement[is_deleted] = 0,
    fact_post_engagement[views] > 0
)
```
*Averages per-post engagement rate across active posts with non-zero views.*

```dax
Weighted Engagement Rate (%) =
DIVIDE([Total Interactions], [Total Active Views], 0) * 100
```
*Calculates view-weighted portfolio engagement rate safely using `DIVIDE`.*

```dax
Baseline Mean ER (%) =
CALCULATE(
    AVERAGE(fact_post_engagement[engagement_rate]),
    fact_post_engagement[is_deleted] = 0,
    fact_post_engagement[views] > 0,
    fact_post_engagement[is_viral_outlier] = 0
)
```
*Measures typical engagement rate excluding top 1% viral outlier posts.*

```dax
Viral Outlier Views Share (%) =
VAR ViralViews =
    CALCULATE(
        [Total Active Views],
        fact_post_engagement[is_viral_outlier] = 1
    )
RETURN
    DIVIDE(ViralViews, [Total Active Views], 0) * 100
```
*Quantifies the percentage of total views driven purely by viral outlier posts.*

```dax
MoM Views Growth (%) =
VAR PrevViews =
    CALCULATE([Total Active Views], DATEADD(dim_date[full_date], -1, MONTH))
RETURN
    DIVIDE([Total Active Views] - PrevViews, PrevViews, BLANK()) * 100
```
*Calculates month-over-month percentage change in total active views.*

---

## Part 2: 3-Page Report Layout, Slicers, Drill-Down & Colours (P13)

### Page 1: Executive Overview
- **KPI Cards (Top Row)**: `Active Posts`, `Total Active Views`, `Mean Engagement Rate (%)`, `Baseline Mean ER (%)`.
- **Visual 1 (Line and Clustered Column Chart)**: `dim_date[year_month]` on X-axis, `Total Active Views` as bars, `Mean Engagement Rate (%)` as line (with drill-down hierarchy: `year` -> `quarter` -> `month_name` -> `full_date`).
- **Visual 2 (Donut Chart)**: Interaction Mix (`SUM(likes)`, `SUM(comments)`, `SUM(shares)`, `SUM(saves)`).
- **Slicers**: `dim_creator[platform]`, `dim_creator[region]`, `dim_date[month_name]`, `fact_post_engagement[is_viral_outlier]`.

### Page 2: Platform, Region & Creator Drill-Through
- **Visual 1 (Clustered Bar Chart)**: `dim_creator[platform]` vs. `Mean Engagement Rate (%)` and `Total Active Views`.
- **Visual 2 (Filled Map / Horizontal Bar)**: `dim_creator[region]` vs. `Total Active Views` & `Mean Engagement Rate (%)`.
- **Visual 3 (Table with Drill-Through)**: Creator leaderboard (`creator_name`, `niche`, `follower_tier`, `Active Posts`, `Total Active Views`, `Mean Engagement Rate (%)`). Configure a **Drill-through** field on `dim_creator[creator_name]` so users can right-click any creator to inspect their individual posts.

### Page 3: Content Format, Posting Schedule & Outlier Skew
- **Visual 1 (Horizontal Bar Chart)**: `dim_content_type[content_type]` ranked by `Mean Engagement Rate (%)` (with drill-down from `format_category` -> `content_type`).
- **Visual 2 (Matrix Heatmap)**: Rows = `dim_date[day_of_week]`, Columns = `dim_time[time_slot]` (drill down to `dim_time[hour_label]`), Values = `Mean Engagement Rate (%)` with conditional background formatting (light yellow to deep teal).
- **Visual 3 (Clustered Column Chart)**: `fact_post_engagement[is_viral_outlier]` (`0 = Baseline`, `1 = Viral Outlier`) comparing average views vs. `Viral Outlier Views Share (%)`.

### Formatting Tips for Readability
- **Color Palette (Accessible & Clean)**: Primary Navy/Blue (`#1D4ED8`), Teal (`#0F766E`), Accent Coral/Orange (`#EA580C`) for trend lines & viral spikes, Slate Grey (`#64748B`) for baseline comparisons, and off-white canvas (`#F8FAFC`).
- **Typography & Spacing**: Card titles `11pt` muted grey, KPI values `26pt` bold dark slate (`#0F172A`), gridlines subtle dashed `#E2E8F0`, turn off redundant axis titles when chart headers already state units.
