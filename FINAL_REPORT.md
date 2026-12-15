# Pricing Database Variance Study — Final Business Review Report

**Project Type:** Simulated Academic Data Analytics Portfolio Project (No Real Company Data)  
**Tools Used:** Microsoft Excel (`pricing_variance_analysis.xlsx`), SQLite (`pricing_database.db`), SQL (`pricing_variance_queries.sql`), Python 3 (independent validation)  
**Dataset Scope:** 300 raw synthetic pricing records (Q4 2026: `2026-10-01` to `2026-11-15`) across 3 reporting streams, 5 product categories, and 4 regions.

---

## 1. Project Objective

The objective of this study is to audit **300 simulated pricing records** across three independent reporting streams (`Stream A`, `Stream B`, and `Stream C`), resolve controlled data-quality issues with a full audit trail, calculate **Absolute Variance** and **Percentage Variance** safely, identify **five notable price deviations** using transparent business rules, and compare pricing behavior across streams and product categories for business review.

---

## 2. Dataset Description

The raw dataset ([raw_data.csv](raw_data.csv)) contains **300 synthetic records** spanning 51 fictional SKUs across 5 categories (`Apparel & Footwear`, `Electronics`, `Home & Kitchen`, `Office Supplies`, `Sports & Outdoors`) and 4 geographic regions (`North`, `South`, `East`, `West`).

| Column Name | Data Type | Business Meaning |
| :--- | :--- | :--- |
| `Record_ID` | Text (Primary Key) | Unique identifier for each pricing observation (`REC-001` to `REC-298` after deduplicating 2 exact ID repeats). |
| `Product_ID` | Text | Catalog SKU identifier (`PRD-101` to `PRD-510`, plus `PRD-111`). |
| `Product_Name` | Text | Human-readable product description. |
| `Category` | Text | Standardized product group (5 categories). |
| `Reporting_Stream` | Text | Pricing feed source: `Stream A` (Retail Storefront), `Stream B` (E-Commerce Web), `Stream C` (Wholesale B2B). |
| `Previous_Price` | Decimal (Numeric) | Prior period price in USD before the reporting date. |
| `Current_Price` | Decimal (Numeric) | Current period price in USD as of the reporting date. |
| `Reporting_Date` | Date (`YYYY-MM-DD`) | Date the price update was recorded. |
| `Region` | Text | Sales region (`North`, `South`, `East`, `West`). |
| `Data_Quality_Status` | Text (Added in Cleaning) | Audit classification: `Valid`, `Missing Price`, or `Invalid Price`. |

---

## 3. Data-Cleaning Steps & Audit Summary

Following best practices, **no records were silently deleted**. All **27 controlled data-quality issues** in `raw_data.csv` were logged in the `Data_Cleaning_Log` tab of `pricing_variance_analysis.xlsx`:

1. **Deduplication (4 duplicate rows removed -> 296 unique records retained):**
   - **2 exact system duplicates** (`REC-045` and `REC-176` appeared twice identically). First occurrences were kept; duplicate rows were removed and logged.
   - **2 duplicate business submissions** (`REC-297` duplicated `REC-110`, and `REC-298` duplicated `REC-231` across Product, Stream, Date, Region, and Prices). First submissions were kept; duplicate entries were removed and logged.
2. **Inconsistent Category Labels (6 records standardized):**
   - Corrected casing, whitespace, hyphenation, and singular/plural variants: `"electronics"` and `"ELECTRONICS "` -> `Electronics`; `"Home and Kitchen"` and `"home & kitchen"` -> `Home & Kitchen`; `"Office-Supplies"` -> `Office Supplies`; `"Sports & Outdoor"` -> `Sports & Outdoors`.
3. **Numeric Price Formatting (4 records normalized):**
   - Stripped currency symbols, commas, spaces, and text suffixes so Excel/SQLite treat prices as decimals: `"$82.71"` -> `82.71`, `"  35.93  "` -> `35.93`, `"$1,050.00 / $1,085.00"` -> `1050.00 / 1085.00`, `"33.12 USD"` -> `33.12`.
4. **Inconsistent Reporting Dates (4 records standardized to `YYYY-MM-DD`):**
   - Converted `"09/11/2026"` -> `2026-11-09`, `"2026/10/20"` -> `2026-10-20`, `"Nov 13, 2026"` -> `2026-11-13`, and `"2026.10.13"` -> `2026-10-13`.
5. **Stream & Region Casing/Whitespace (2 records standardized):**
   - Corrected `" north "` -> `North` (`REC-077`) and `"stream b"` -> `Stream B` (`REC-222`).
6. **Missing & Invalid Prices (7 records retained and flagged, never imputed):**
   - **4 Missing Prices:** `REC-013` (blank `Previous_Price`), `REC-068` (`"N/A"` -> `NULL`), `REC-132` (blank `Current_Price`), `REC-219` (`"NULL"` text -> `NULL`).
   - **2 Zero Base Prices:** `REC-039` (`0.00`) and `REC-191` (`0` -> `0.00`), both flagged to prevent division-by-zero errors.
   - **1 Negative Price:** `REC-252` (`Current_Price = -18.50`), flagged as invalid for source-team investigation rather than guessed or dropped.

**Final Record Funnel:** `300 Raw Records` -> `-4 Documented Duplicates` = `296 Cleaned Records` (`289 Valid Comparable` + `7 Missing/Invalid Flagged`).

---

## 4. Variance Calculation Methodology

All variance metrics are computed exclusively on the **289 Valid Comparable Records** (where both `Previous_Price > 0` and `Current_Price > 0`):

$$\text{Absolute Variance} = \text{Current Price} - \text{Previous Price}$$

$$\text{Percentage Variance (\%)} = \left(\frac{\text{Absolute Variance}}{\text{Previous Price}}\right) \times 100$$

- **Zero & Missing Price Protection:** Both Excel (`IF(AND(ISNUMBER(...), F2>0, G2>0), ..., "")`) and SQL (`CASE WHEN Previous_Price IS NOT NULL AND Current_Price IS NOT NULL AND Previous_Price > 0 AND Current_Price > 0 ... ELSE NULL END`) explicitly block division by zero and return blank/`NULL` for the 7 flagged rows.
- **Direction Classification (`Price_Change_Status`):**
  - `Price Increased`: `Current_Price > Previous_Price` -> **143 records (48.31%)**
  - `Price Decreased`: `Current_Price < Previous_Price` -> **74 records (25.00%)**
  - `No Change`: `Current_Price = Previous_Price` -> **72 records (24.32%)**
  - `Invalid/Missing Price`: Missing or `<= 0` -> **7 records (2.36%)**

---

## 5. Five Notable Deviations (Transparent Rule & Business Review)

**Flagging Rule:** A valid comparable record is flagged for review if **`|Absolute_Variance| >= $40.00`** OR **`|Percentage_Variance| >= 30.00%`**.  
Exactly **5 records** meet this threshold, and independent SQL sorting (`ORDER BY ABS(Current_Price - Previous_Price) DESC LIMIT 5`) returns the exact same 5 records:

| Rank | Record_ID | Product (SKU) | Stream | Prev Price | Curr Price | Abs Variance | Pct Variance | Business Reason Worth Reviewing |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | `REC-025` | 27-Inch 4K IPS Monitor (`PRD-105`) | Stream A | \$280.00 | \$392.00 | +\$112.00 | +40.00% | Largest dollar spike in the dataset on a flagship Electronics SKU. Needs verification to distinguish supplier cost pass-through from a price-tier misentry that could hurt retail demand. |
| 2 | `REC-089` | Ergonomic Mesh Desk Chair (`PRD-301`) | Stream B | \$240.00 | \$144.00 | -\$96.00 | -40.00% | Steep markdown on a high-ticket Office item in E-Commerce. Confirm whether this is an intentional clearance promo or accidental double-discounting eroding gross margin. |
| 3 | `REC-143` | Countertop High-Speed Blender (`PRD-207`) | Stream C | \$150.00 | \$225.00 | +\$75.00 | +50.00% | Major B2B wholesale price jump (+50%). Sudden contract hikes risk violating partner rate cards and triggering order cancellations if uncommunicated. |
| 4 | `REC-206` | Noise-Canceling Headphones (`PRD-106`) | Stream B | \$180.00 | \$117.00 | -\$63.00 | -35.00% | Large online markdown on a core Electronics product. Audit promotional coupon stacking or feed upload rules to ensure profitability wasn't unintentionally undercut. |
| 5 | `REC-264` | Portable SSD 1TB (`PRD-107`) | Stream A | \$95.00 | \$142.50 | +\$47.50 | +50.00% | Sharp +50% retail jump on a fast-moving storage SKU. Review whether component/tariff increases justify the jump or if a catalog pricing typo occurred. |

---

## 6. Reporting-Stream Comparison

Excel `AVERAGEIFS`/`COUNTIFS` and SQLite Query #4 produce identical results:

| Reporting Stream | Cleaned Records | Valid Records | Invalid / Missing | Increased | Decreased | No Change | Avg Prev Price | Avg Curr Price | Avg Abs Variance | Avg Pct Variance |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Stream A** (Retail) | 99 | 97 | 2 | 57 | 23 | 17 | \$65.71 | \$69.60 | +\$3.90 | +4.28% |
| **Stream B** (E-Commerce) | 99 | 99 | 0 | 41 | 38 | 20 | \$73.19 | \$72.85 | -\$0.34 | -0.50% |
| **Stream C** (Wholesale) | 98 | 93 | 5 | 45 | 13 | 35 | \$59.19 | \$60.63 | +\$1.45 | +2.34% |
| **All Streams (Overall)** | **296** | **289** | **7** | **143** | **74** | **72** | **\$66.17** | **\$67.83** | **+\$1.66** | **+2.02%** |

### Category-Wise Summary (Verified Across Excel & SQL Query #9)

| Category | Cleaned Records | Valid Records | Avg Prev Price | Avg Curr Price | Avg Abs Variance | Avg Pct Variance |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Apparel & Footwear** | 60 | 58 | \$47.23 | \$48.78 | +\$1.56 | +3.11% |
| **Electronics** | 62 | 62 | \$110.60 | \$113.95 | +\$3.35 | +1.88% |
| **Home & Kitchen** | 63 | 60 | \$58.76 | \$60.73 | +\$1.97 | +2.56% |
| **Office Supplies** | 61 | 60 | \$60.08 | \$60.26 | +\$0.18 | +0.60% |
| **Sports & Outdoors** | 50 | 49 | \$48.92 | \$49.97 | +\$1.05 | +1.97% |

---

## 7. Key Observations

1. **Overall Upward Drift:** Across all 289 valid records, average prices rose modestly by **+\$1.66 (+2.02%)**, driven primarily by `Stream A` (+\$3.90 / +4.28%) where 57 of 97 valid records increased.
2. **Stream Divergence (Retail vs. E-Commerce vs. Wholesale):**
   - `Stream A` showed the strongest price inflation and included 2 of the top upward outliers (`REC-025` Monitor, `REC-264` SSD).
   - `Stream B` was the **only stream with negative average variance** (-\$0.34 / -0.50%), reflecting nearly balanced increases (41) and decreases (38) plus two deep promotional drops (`REC-089` Chair, `REC-206` Headphones), alongside **100% valid price completeness** (0 missing/invalid records).
   - `Stream C` exhibited the highest price stability (**35 `No Change` records**, 37.6% of its valid records) consistent with fixed wholesale contracts, **but suffered the worst data quality** (5 of the 7 missing/invalid records).
3. **Category Dynamics:** `Electronics` carries the highest average price point (\$113.95 current) and largest average dollar gain (+\$3.35), while `Apparel & Footwear` posted the highest average percentage increase (+3.11%). `Office Supplies` remained nearly flat overall (+\$0.18 / +0.60%) because `REC-089`'s -\$96.00 drop offset routine small increases.

---

## 8. Limitations & Recommendations

### Limitations
- **Unweighted Averages:** All averages treat each pricing record equally regardless of unit sales volume or revenue weight. A +50% jump on a low-volume SKU weighs the same in an unweighted average as a high-volume core SKU.
- **Point-in-Time Snapshot:** Comparing only `Previous_Price` and `Current_Price` across a 45-day window does not reveal multi-period volatility or seasonal baseline trends.
- **Simulated Data:** Synthetic data illustrates analytical methodology and should not be used to infer real-world retail inflation.

### Business Recommendations
1. **Audit the 5 Notable Deviations Immediately:** Confirm cost/promotion approvals with Retail (`Stream A`), E-Commerce (`Stream B`), and Wholesale (`Stream C`) category managers before downstream billing or catalog sync.
2. **Remediate Stream C Feed Validation:** Require non-null, strictly positive numeric price checks at ingestion for Wholesale (`Stream C`), which accounted for 5 of the 7 missing/invalid price records.
3. **Standardize Upstream Taxonomy & Dates:** Enforce dropdown validation for `Category` and ISO `YYYY-MM-DD` date formatting across all feeds to prevent manual cleaning overhead.
4. **Add Unit Volume in Phase 2:** Join pricing records with units sold so future reviews measure **revenue-weighted price impact**, not just unweighted SKU averages.
