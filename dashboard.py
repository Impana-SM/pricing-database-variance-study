"""Interactive Streamlit Dashboard for the Pricing Database Variance Study.

Reads directly from pricing_database.db, raw_data.csv, pricing_variance_analysis.xlsx,
and pricing_variance_queries.sql so all metrics match Excel and SQLite 100%.
"""

import os
import sqlite3
import openpyxl
import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "pricing_database.db")
RAW_CSV = os.path.join(BASE_DIR, "raw_data.csv")
XLSX_PATH = os.path.join(BASE_DIR, "pricing_variance_analysis.xlsx")
SQL_PATH = os.path.join(BASE_DIR, "pricing_variance_queries.sql")

st.set_page_config(
    page_title="Pricing Database Variance Study",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data
def load_data():
    """Load cleaned pricing records from SQLite, raw count from CSV, and cleaning log from Excel."""
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM pricing_records ORDER BY Record_ID", conn)
    conn.close()

    raw_df = pd.read_csv(RAW_CSV)

    # Compute exact Excel/SQL parity variance columns safely (no divide by zero)
    valid_mask = (
        df["Previous_Price"].notna()
        & df["Current_Price"].notna()
        & (df["Previous_Price"] > 0)
        & (df["Current_Price"] > 0)
    )
    df["Absolute_Variance"] = None
    df["Percentage_Variance"] = None
    df.loc[valid_mask, "Absolute_Variance"] = (
        df.loc[valid_mask, "Current_Price"] - df.loc[valid_mask, "Previous_Price"]
    ).round(2)
    df.loc[valid_mask, "Percentage_Variance"] = (
        (df.loc[valid_mask, "Absolute_Variance"] / df.loc[valid_mask, "Previous_Price"]) * 100.0
    ).round(2)

    df["Absolute_Variance"] = pd.to_numeric(df["Absolute_Variance"], errors="coerce")
    df["Percentage_Variance"] = pd.to_numeric(df["Percentage_Variance"], errors="coerce")
    df["Abs_Variance_Magnitude"] = df["Absolute_Variance"].abs()

    def classify_change(row):
        if pd.isna(row["Previous_Price"]) or pd.isna(row["Current_Price"]) or row["Previous_Price"] <= 0 or row["Current_Price"] <= 0:
            return "Invalid/Missing Price"
        if row["Current_Price"] > row["Previous_Price"]:
            return "Price Increased"
        if row["Current_Price"] < row["Previous_Price"]:
            return "Price Decreased"
        return "No Change"

    df["Price_Change_Status"] = df.apply(classify_change, axis=1)

    # Load Data_Cleaning_Log from Excel workbook
    wb = openpyxl.load_workbook(XLSX_PATH, data_only=True, read_only=True)
    ws_log = wb["Data_Cleaning_Log"]
    log_rows = list(ws_log.iter_rows(min_row=4, values_only=True))
    wb.close()
    log_df = pd.DataFrame(log_rows[1:], columns=log_rows[0])

    return df, len(raw_df), log_df


@st.cache_data
def load_sql_queries():
    """Parse the 10 documented queries from pricing_variance_queries.sql."""
    with open(SQL_PATH, "r", encoding="utf-8") as f:
        text = f.read()
    blocks = []
    for chunk in text.split(";"):
        stripped = chunk.strip()
        if not stripped:
            continue
        lines = stripped.splitlines()
        if all(l.strip().startswith("--") or l.strip() == "" for l in lines):
            continue
        title = "SQL Query"
        for l in lines:
            if "-- QUERY " in l:
                title = l.replace("--", "").strip()
                break
        blocks.append((title, stripped + ";"))
    return blocks


df, raw_count, cleaning_log_df = load_data()
sql_queries = load_sql_queries()

# -----------------------------------------------------------------------------
# Sidebar Filters
# -----------------------------------------------------------------------------
st.sidebar.title("Filters & Thresholds")
st.sidebar.caption("Filter across streams, categories, regions, and deviation rules.")

selected_streams = st.sidebar.multiselect(
    "Reporting Stream",
    options=sorted(df["Reporting_Stream"].unique()),
    default=sorted(df["Reporting_Stream"].unique()),
)
selected_categories = st.sidebar.multiselect(
    "Category",
    options=sorted(df["Category"].unique()),
    default=sorted(df["Category"].unique()),
)
selected_regions = st.sidebar.multiselect(
    "Region",
    options=sorted(df["Region"].unique()),
    default=sorted(df["Region"].unique()),
)
selected_statuses = st.sidebar.multiselect(
    "Price Change Status",
    options=["Price Increased", "Price Decreased", "No Change", "Invalid/Missing Price"],
    default=["Price Increased", "Price Decreased", "No Change", "Invalid/Missing Price"],
)

st.sidebar.divider()
st.sidebar.subheader("Notable Deviation Rule")
abs_threshold = st.sidebar.number_input("Min |Absolute Variance| ($)", min_value=5.0, max_value=200.0, value=40.0, step=5.0)
pct_threshold = st.sidebar.number_input("Min |Percentage Variance| (%)", min_value=5.0, max_value=100.0, value=30.0, step=5.0)

filtered_df = df[
    df["Reporting_Stream"].isin(selected_streams)
    & df["Category"].isin(selected_categories)
    & df["Region"].isin(selected_regions)
    & df["Price_Change_Status"].isin(selected_statuses)
].copy()

filtered_df["Notable_Deviation"] = (
    filtered_df["Absolute_Variance"].notna()
    & (
        (filtered_df["Abs_Variance_Magnitude"] >= abs_threshold)
        | (filtered_df["Percentage_Variance"].abs() >= pct_threshold)
    )
)

valid_filtered = filtered_df[filtered_df["Data_Quality_Status"] == "Valid"]
notable_df = filtered_df[filtered_df["Notable_Deviation"]].sort_values("Abs_Variance_Magnitude", ascending=False)

# -----------------------------------------------------------------------------
# Header & Top KPI Row
# -----------------------------------------------------------------------------
st.title("Pricing Database Variance Study")
st.markdown(
    "Interactive business review dashboard backed by **SQLite (`pricing_database.db`)** and validated against **Excel (`pricing_variance_analysis.xlsx`)**. "
    "*All records are 100% synthetic academic data.*"
)

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Raw CSV Records", f"{raw_count}")
k2.metric("Filtered Cleaned Rows", f"{len(filtered_df)}", f"of {len(df)} total")
k3.metric("Valid Comparable", f"{len(valid_filtered)}", f"{len(filtered_df) - len(valid_filtered)} invalid/missing")
avg_abs = valid_filtered["Absolute_Variance"].mean() if len(valid_filtered) else 0.0
avg_pct = valid_filtered["Percentage_Variance"].mean() if len(valid_filtered) else 0.0
k4.metric("Avg Absolute Variance", f"+${avg_abs:,.2f}" if avg_abs >= 0 else f"-${abs(avg_abs):,.2f}")
k5.metric("Avg Percentage Variance", f"{avg_pct:+.2f}%")
k6.metric("Notable Deviations", f"{len(notable_df)}", f"|Abs|>={abs_threshold:.0f} or |Pct|>={pct_threshold:.0f}%")

st.divider()

# -----------------------------------------------------------------------------
# Main Navigation Tabs
# -----------------------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs([
    "Stream & Category Comparison",
    "Price Direction & Spread",
    "Notable Deviations & Top Swings",
    "Data Quality Audit & SQL Explorer",
])

# --- TAB 1: Stream & Category Comparison ---
with tab1:
    st.subheader("Reporting Stream Performance")
    if len(valid_filtered) == 0:
        st.warning("No valid comparable records match the current filters.")
    else:
        stream_summary = (
            filtered_df.groupby("Reporting_Stream", as_index=False)
            .agg(
                Total_Cleaned=("Record_ID", "count"),
                Valid_Comparable=("Data_Quality_Status", lambda s: (s == "Valid").sum()),
                Invalid_Missing=("Data_Quality_Status", lambda s: (s != "Valid").sum()),
                Increased=("Price_Change_Status", lambda s: (s == "Price Increased").sum()),
                Decreased=("Price_Change_Status", lambda s: (s == "Price Decreased").sum()),
                No_Change=("Price_Change_Status", lambda s: (s == "No Change").sum()),
            )
        )
        stream_avgs = (
            valid_filtered.groupby("Reporting_Stream", as_index=False)
            .agg(
                Avg_Previous_Price=("Previous_Price", "mean"),
                Avg_Current_Price=("Current_Price", "mean"),
                Avg_Absolute_Variance=("Absolute_Variance", "mean"),
                Avg_Percentage_Variance=("Percentage_Variance", "mean"),
            )
        )
        stream_tbl = stream_summary.merge(stream_avgs, on="Reporting_Stream", how="left").round(2)

        c1, c2 = st.columns(2)
        with c1:
            fig_stream_abs = px.bar(
                stream_tbl,
                x="Reporting_Stream",
                y="Avg_Absolute_Variance",
                color="Reporting_Stream",
                text="Avg_Absolute_Variance",
                title="Average Absolute Variance ($) by Reporting Stream",
                labels={"Reporting_Stream": "Stream", "Avg_Absolute_Variance": "Avg Absolute Variance ($)"},
                color_discrete_sequence=["#1F4E78", "#C0392B", "#2E7D32"],
            )
            fig_stream_abs.update_traces(texttemplate="$%{text:+.2f}", textposition="outside")
            fig_stream_abs.update_layout(showlegend=False, yaxis_zeroline=True, yaxis_zerolinecolor="#888")
            st.plotly_chart(fig_stream_abs, width="stretch")

        with c2:
            fig_stream_pct = px.bar(
                stream_tbl,
                x="Reporting_Stream",
                y="Avg_Percentage_Variance",
                color="Reporting_Stream",
                text="Avg_Percentage_Variance",
                title="Average Percentage Variance (%) by Reporting Stream",
                labels={"Reporting_Stream": "Stream", "Avg_Percentage_Variance": "Avg Percentage Variance (%)"},
                color_discrete_sequence=["#1F4E78", "#C0392B", "#2E7D32"],
            )
            fig_stream_pct.update_traces(texttemplate="%{text:+.2f}%", textposition="outside")
            fig_stream_pct.update_layout(showlegend=False, yaxis_zeroline=True, yaxis_zerolinecolor="#888")
            st.plotly_chart(fig_stream_pct, width="stretch")

        st.dataframe(stream_tbl, width="stretch", hide_index=True)

        st.divider()
        st.subheader("Category-Wise Pricing & Variance Summary")
        cat_tbl = (
            valid_filtered.groupby("Category", as_index=False)
            .agg(
                Valid_Records=("Record_ID", "count"),
                Avg_Previous_Price=("Previous_Price", "mean"),
                Avg_Current_Price=("Current_Price", "mean"),
                Avg_Absolute_Variance=("Absolute_Variance", "mean"),
                Avg_Percentage_Variance=("Percentage_Variance", "mean"),
            )
            .round(2)
            .sort_values("Avg_Absolute_Variance", ascending=False)
        )
        fig_cat = px.bar(
            cat_tbl,
            x="Category",
            y="Avg_Percentage_Variance",
            color="Avg_Absolute_Variance",
            text="Avg_Percentage_Variance",
            title="Average Percentage Variance (%) by Category (Colored by Avg Dollar Change)",
            color_continuous_scale="Tealgrn",
        )
        fig_cat.update_traces(texttemplate="%{text:+.2f}%", textposition="outside")
        st.plotly_chart(fig_cat, width="stretch")
        st.dataframe(cat_tbl, width="stretch", hide_index=True)

# --- TAB 2: Price Direction & Spread ---
with tab2:
    c_left, c_right = st.columns(2)
    with c_left:
        dir_counts = (
            filtered_df["Price_Change_Status"]
            .value_counts()
            .rename_axis("Price_Change_Status")
            .reset_index(name="Record_Count")
        )
        fig_donut = px.pie(
            dir_counts,
            names="Price_Change_Status",
            values="Record_Count",
            hole=0.45,
            title="Price Change Direction Breakdown",
            color="Price_Change_Status",
            color_discrete_map={
                "Price Increased": "#2E7D32",
                "Price Decreased": "#C0392B",
                "No Change": "#5D6D7E",
                "Invalid/Missing Price": "#F39C12",
            },
        )
        st.plotly_chart(fig_donut, width="stretch")

    with c_right:
        if len(valid_filtered) > 0:
            fig_scatter = px.scatter(
                valid_filtered,
                x="Previous_Price",
                y="Current_Price",
                color="Reporting_Stream",
                symbol="Notable_Deviation",
                hover_data=["Record_ID", "Product_Name", "Absolute_Variance", "Percentage_Variance"],
                title="Previous Price vs. Current Price (Stars = Notable Deviations)",
                labels={"Previous_Price": "Previous Price ($)", "Current_Price": "Current Price ($)"},
            )
            max_p = max(valid_filtered["Previous_Price"].max(), valid_filtered["Current_Price"].max())
            fig_scatter.add_shape(
                type="line", x0=0, y0=0, x1=max_p, y1=max_p,
                line=dict(color="gray", dash="dash"),
            )
            st.plotly_chart(fig_scatter, width="stretch")

    if len(valid_filtered) > 0:
        fig_hist = px.histogram(
            valid_filtered,
            x="Percentage_Variance",
            color="Reporting_Stream",
            nbins=30,
            barmode="overlay",
            opacity=0.7,
            title="Distribution of Percentage Variances (%) Across Streams",
            labels={"Percentage_Variance": "Percentage Variance (%)"},
        )
        st.plotly_chart(fig_hist, width="stretch")

# --- TAB 3: Notable Deviations & Top Swings ---
with tab3:
    st.subheader(f"Notable Deviations Flagged ({len(notable_df)} records)")
    st.caption(
        f"Transparent Rule: Valid record where |Absolute_Variance| >= ${abs_threshold:.2f} OR |Percentage_Variance| >= {pct_threshold:.2f}%."
    )
    if len(notable_df) == 0:
        st.info("No records exceed the selected thresholds.")
    else:
        notable_cols = [
            "Record_ID", "Product_ID", "Product_Name", "Category", "Reporting_Stream",
            "Previous_Price", "Current_Price", "Absolute_Variance", "Percentage_Variance",
            "Reporting_Date", "Region",
        ]
        st.dataframe(notable_df[notable_cols], width="stretch", hide_index=True)

    st.divider()
    col_inc, col_dec = st.columns(2)
    with col_inc:
        st.subheader("Top 5 Price Increases ($)")
        top_inc = valid_filtered[valid_filtered["Absolute_Variance"] > 0].sort_values("Absolute_Variance", ascending=False).head(5)
        st.dataframe(
            top_inc[["Record_ID", "Product_Name", "Reporting_Stream", "Previous_Price", "Current_Price", "Absolute_Variance", "Percentage_Variance"]],
            width="stretch",
            hide_index=True,
        )
    with col_dec:
        st.subheader("Top 5 Price Decreases ($)")
        top_dec = valid_filtered[valid_filtered["Absolute_Variance"] < 0].sort_values("Absolute_Variance", ascending=True).head(5)
        st.dataframe(
            top_dec[["Record_ID", "Product_Name", "Reporting_Stream", "Previous_Price", "Current_Price", "Absolute_Variance", "Percentage_Variance"]],
            width="stretch",
            hide_index=True,
        )

# --- TAB 4: Data Quality Audit & SQL Explorer ---
with tab4:
    st.subheader("Missing & Invalid Price Records (SQL Query #8 Audit)")
    invalid_df = filtered_df[filtered_df["Data_Quality_Status"] != "Valid"]
    st.dataframe(
        invalid_df[["Record_ID", "Product_ID", "Product_Name", "Reporting_Stream", "Previous_Price", "Current_Price", "Reporting_Date", "Region", "Data_Quality_Status"]],
        width="stretch",
        hide_index=True,
    )

    st.divider()
    st.subheader(f"Data Cleaning Audit Log ({len(cleaning_log_df)} Documented Corrections)")
    st.dataframe(cleaning_log_df, width="stretch", hide_index=True)

    st.divider()
    st.subheader("Interactive SQLite Query Explorer (10 Project Queries)")
    query_titles = [q[0] for q in sql_queries]
    chosen_title = st.selectbox("Select a query from pricing_variance_queries.sql", query_titles)
    chosen_sql = dict(sql_queries)[chosen_title]
    st.code(chosen_sql, language="sql")

    conn = sqlite3.connect(DB_PATH)
    q_result = pd.read_sql_query(chosen_sql, conn)
    conn.close()
    st.caption(f"Returned {len(q_result)} row(s) directly from pricing_database.db")
    st.dataframe(q_result, width="stretch", hide_index=True)
