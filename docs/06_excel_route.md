# Excel Power Query & Pivot Dashboard Route (Prompt P14)

If you need an Excel-only companion workbook alongside Python/SQL/Power BI, follow these exact steps on `data/raw/raw_posts.csv` and `data/raw/raw_creators.csv`.

---

## Step 1: Clean Data with Excel Power Query
1. Open **Excel** -> **Data** -> **Get Data** -> **From File** -> **From Text/CSV** -> select `data/raw/raw_posts.csv` -> click **Transform Data**.
2. **Remove Duplicates**: Select `post_id` column -> **Home** -> **Remove Rows** -> **Remove Duplicates**.
3. **Standardize Text**:
   - Select `platform` -> **Transform** -> **Format** -> **Trim** & **Clean** -> **lowercase**, then **Replace Values**: `"ig"` -> `"Instagram"`, `"tik tok"` -> `"TikTok"`, `"twitter"` -> `"X"`, `"youtube"` -> `"YouTube"`, `"instagram"` -> `"Instagram"`, `"x"` -> `"X"`.
   - Repeat **Trim** + **Replace Values** on `content_type` (`"short-video"` -> `"Short Video"`, `"carousel"` -> `"Carousel Post"`, `"long form video"` -> `"Long-Form Video"`).
4. **Flag Deleted Posts**: **Add Column** -> **Conditional Column**: `is_deleted = if Text.Lower(Text.Trim([post_status])) = "active" then 0 else 1`.
5. **Fix Negative Numbers & Replace Errors**:
   - Select `views` and `duration_sec` -> **Transform** -> **Scientific** -> **Absolute Value**.
   - Right-click `published_at` -> **Change Type** -> **Date/Time** -> right-click column -> **Replace Errors** with `2025-07-01 12:00:00`.
6. **Add Engagement Rate (%) Column**:
   - **Add Column** -> **Custom Column** named `engagement_rate`:
     ```powerquery
     if [is_deleted] = 0 and [views] > 0
     then Number.Round(([likes] + [comments] + [shares] + [saves]) / [views] * 100, 4)
     else null
     ```
7. **Load**: **Home** -> **Close & Load To...** -> **Only Create Connection** + **Add this data to the Data Model** (or load to sheet `Clean_Posts`). Repeat for `raw_creators.csv` (`Clean_Creators`).

---

## Step 2: Pivot Tables for Business Questions
Insert 4 PivotTables onto a `Pivots` sheet (filter every PivotTable with `is_deleted = 0` and `views > 0`):
1. **PT1 (Content Type Ranking)**: Rows = `content_type`; Values = `Count of post_id`, `Sum of views`, `Average of engagement_rate` (sorted descending).
2. **PT2 (Best Posting Day & Hour)**: Rows = `Day of Week`, Columns = `Hour Bucket`; Values = `Average of engagement_rate` (apply **Conditional Formatting -> Color Scales**).
3. **PT3 (Platform & Region)**: Rows = `platform`, Columns = `region`; Values = `Sum of views`, `Average of engagement_rate`.
4. **PT4 (Monthly Trend)**: Rows = `Year-Month`; Values = `Sum of views`, `Average of engagement_rate`.

---

## Step 3: Dashboard Sheet with Slicers
1. Create a `Dashboard` sheet and insert **PivotCharts** linked to PT1–PT4.
2. Select any PivotChart -> **PivotChart Analyze** -> **Insert Slicer** -> check `platform`, `region`, `content_type`, and `is_viral_outlier`.
3. Right-click each Slicer -> **Report Connections** -> check all 4 PivotTables so every slicer updates the entire sheet simultaneously.

---

## Step 4: Cross-Check Formulas (Verify Against `reports/kpis.json`)
Assuming `Clean_Posts` columns `I` (`views`), `N` (`is_deleted`), `P` (`engagement_rate`):
- **Total Active Views** (should equal `358,255,383`):
  ```excel
  =SUMIFS(Clean_Posts!I:I, Clean_Posts!N:N, 0)
  ```
- **Mean Engagement Rate (%)** (should equal `6.6430`):
  ```excel
  =AVERAGEIFS(Clean_Posts!P:P, Clean_Posts!N:N, 0, Clean_Posts!I:I, ">0")
  ```
- **Active Post Count** (should equal `3,535`):
  ```excel
  =COUNTIFS(Clean_Posts!N:N, 0)
  ```
