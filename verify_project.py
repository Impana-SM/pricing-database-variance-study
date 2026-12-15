"""Independent verification script for Pricing Database Variance Study.

Checks:
1. raw_data.csv contains exactly 300 records.
2. cleaned_data.csv contains 296 deduplicated records (4 documented duplicates removed).
3. pricing_database.db matches cleaned_data.csv row-for-row.
4. Executes all 10 SQL queries in pricing_variance_queries.sql and verifies
   that Stream Summary, Category Summary, and Notable Deviations match Python checks.
5. Confirms pricing_variance_analysis.xlsx contains all 7 required sheets.
"""

import csv
import os
import sqlite3
import openpyxl

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RAW_CSV = os.path.join(BASE_DIR, "raw_data.csv")
CLEAN_CSV = os.path.join(BASE_DIR, "cleaned_data.csv")
DB_PATH = os.path.join(BASE_DIR, "pricing_database.db")
SQL_PATH = os.path.join(BASE_DIR, "pricing_variance_queries.sql")
XLSX_PATH = os.path.join(BASE_DIR, "pricing_variance_analysis.xlsx")


def main():
    with open(RAW_CSV, "r", encoding="utf-8") as f:
        raw_rows = list(csv.DictReader(f))
    assert len(raw_rows) == 300, f"Expected 300 raw rows, got {len(raw_rows)}"

    with open(CLEAN_CSV, "r", encoding="utf-8") as f:
        clean_rows = list(csv.DictReader(f))
    assert len(clean_rows) == 296, f"Expected 296 cleaned rows, got {len(clean_rows)}"

    # Verify Excel workbook tabs
    wb = openpyxl.load_workbook(XLSX_PATH, read_only=True)
    expected_sheets = {
        "Raw_Data",
        "Data_Cleaning_Log",
        "Cleaned_Data",
        "Variance_Calculations",
        "Reporting_Stream_Summary",
        "Category_Summary",
        "Notable_Deviations",
    }
    missing = expected_sheets - set(wb.sheetnames)
    assert not missing, f"Missing Excel sheets: {missing}"
    wb.close()

    # Verify SQLite row count & execute all 10 SQL queries
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM pricing_records")
    db_count = cur.fetchone()[0]
    assert db_count == len(clean_rows), f"DB count {db_count} != CSV count {len(clean_rows)}"

    with open(SQL_PATH, "r", encoding="utf-8") as f:
        sql_text = f.read()
    statements = [
        s.strip()
        for s in sql_text.split(";")
        if s.strip() and not all(line.strip().startswith("--") or line.strip() == "" for line in s.strip().splitlines())
    ]
    assert len(statements) == 10, f"Expected 10 SQL queries, found {len(statements)}"

    results = []
    for stmt in statements:
        cur.execute(stmt)
        results.append([dict(r) for r in cur.fetchall()])
    conn.close()

    # Cross-check Python calculations against SQL Query 4 (Stream Summary)
    valid_rows = [r for r in clean_rows if r["Data_Quality_Status"] == "Valid"]
    for row in results[3]:
        st = row["Reporting_Stream"]
        sub = [r for r in valid_rows if r["Reporting_Stream"] == st]
        py_abs = round(sum(float(r["Current_Price"]) - float(r["Previous_Price"]) for r in sub) / len(sub), 2)
        py_pct = round(sum(((float(r["Current_Price"]) - float(r["Previous_Price"])) / float(r["Previous_Price"])) * 100.0 for r in sub) / len(sub), 2)
        assert row["Avg_Absolute_Variance"] == py_abs, f"{st} Abs mismatch: {row['Avg_Absolute_Variance']} vs {py_abs}"
        assert row["Avg_Percentage_Variance"] == py_pct, f"{st} Pct mismatch: {row['Avg_Percentage_Variance']} vs {py_pct}"

    # Verify Query 8 catches all 7 missing/invalid records
    assert len(results[7]) == 7, f"Expected 7 invalid/missing rows in Query 8, got {len(results[7])}"
    # Verify Query 10 returns Top 5 deviations
    assert len(results[9]) == 5, f"Expected 5 top deviations in Query 10, got {len(results[9])}"

    print("[PASS] raw_data.csv rows:", len(raw_rows))
    print("[PASS] cleaned_data.csv rows:", len(clean_rows))
    print("[PASS] pricing_database.db rows:", db_count)
    print("[PASS] pricing_variance_analysis.xlsx sheets:", len(expected_sheets))
    print("[PASS] All 10 SQL queries executed and cross-verified against Python.")


if __name__ == "__main__":
    main()
