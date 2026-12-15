# Pricing Database Variance Study

A beginner-friendly, end-to-end data analytics portfolio project analyzing **300 simulated pricing records** across three reporting streams (`Stream A`, `Stream B`, `Stream C`) using **Microsoft Excel**, **SQLite (SQL)**, and **Python** (for independent validation).

> **Note:** All records in this project are 100% synthetic and created solely for academic portfolio demonstration.

---

## Project Objectives

1. Generate and audit **300 realistic raw pricing records** containing controlled data-quality issues.
2. Clean and standardize the dataset **without silently deleting records**, documenting every correction in an audit log.
3. Calculate **Absolute Variance** and **Percentage Variance** safely (preventing division-by-zero on missing/zero base prices).
4. Build a multi-tab **Excel workbook** with dynamic formulas, stream/category summaries, and a variance comparison chart.
5. Build a **SQLite database** and run **10 structured SQL queries** that match Excel results independently.
6. Deliver a business-ready **Final Report** and an interactive **Streamlit Dashboard**.

---

## Folder Structure

```text
pricing-database-variance-study/
├── raw_data.csv                     # 300 raw synthetic records with 27 controlled issues
├── cleaned_data.csv                 # 296 deduplicated, standardized records + Data_Quality_Status
├── pricing_database.db              # SQLite database containing table `pricing_records` (296 rows)
├── pricing_variance_analysis.xlsx   # 7-tab Excel workbook with live formulas & chart
├── pricing_variance_queries.sql     # 10 documented SQLite queries
├── dashboard.py                     # Interactive Streamlit dashboard (SQLite-backed)
├── verify_project.py                # Independent Python parity check across CSV, SQL, and Excel
├── requirements.txt                 # Python dependencies for dashboard & verification
├── .gitignore                       # Git ignore rules
├── FINAL_REPORT.md                  # Complete executive/business variance report
└── README.md                        # Project overview & instructions (this file)
```

---

## Key Verified Results

- **Raw Records:** 300 -> **Cleaned Records:** 296 (4 documented duplicates removed) -> **Valid Comparable Records:** 289 (7 missing/invalid records flagged & preserved).
- **Overall Average Variance (289 valid records):** **+\$1.66 (+2.02%)** (`$66.17` -> `$67.83`).
- **Stream Summary:**
  - **Stream A (Retail):** 97 valid records | Avg Variance **+\$3.90 (+4.28%)**
  - **Stream B (E-Commerce):** 99 valid records | Avg Variance **-\$0.34 (-0.50%)**
  - **Stream C (Wholesale):** 93 valid records | Avg Variance **+\$1.45 (+2.34%)**
- **Price Direction Counts (296 cleaned):** 143 Increased (48.31%), 74 Decreased (25.00%), 72 No Change (24.32%), 7 Invalid/Missing (2.36%).
- **Notable Deviations (`|Abs| >= $40` or `|Pct| >= 30%`):** Exactly 5 records (`REC-025`, `REC-089`, `REC-143`, `REC-206`, `REC-264`), matching SQL Top-5 absolute deviations 100%.

---

## How to Run and Review This Project

1. **Review the Excel Analysis:**
   Open `pricing_variance_analysis.xlsx` in Microsoft Excel (or LibreOffice Calc) to inspect `Raw_Data`, `Data_Cleaning_Log`, `Cleaned_Data`, `Variance_Calculations`, `Reporting_Stream_Summary`, `Category_Summary`, and `Notable_Deviations`.
2. **Run the SQLite Queries:**
   Open `pricing_database.db` in DB Browser for SQLite (or Python `sqlite3`) and execute the 10 queries in `pricing_variance_queries.sql`.
3. **Run the Automated Parity Check:**
   From inside `pricing-database-variance-study/`, run:
   ```bash
   python verify_project.py
   ```
   This verifies row counts (300 raw, 296 cleaned/DB), workbook tabs, all 10 SQL queries, and exact parity with Python calculations.
4. **Launch the Interactive Streamlit Dashboard:**
   From inside `pricing-database-variance-study/`, run:
   ```bash
   streamlit run dashboard.py
   ```
5. **Read the Final Report:**
   Open `FINAL_REPORT.md` for the complete executive summary, methodology, cleaning log, and recommendations.
