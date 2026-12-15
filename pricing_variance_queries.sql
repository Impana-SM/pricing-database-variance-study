-- ============================================================================
-- Pricing Database Variance Study - SQLite Analysis Queries
-- Database: pricing_database.db
-- Table:    pricing_records (296 cleaned records from 300 raw records)
-- Author:   Senior Data Analyst Portfolio Project
-- ============================================================================

-- ----------------------------------------------------------------------------
-- QUERY 1: Display all pricing records
-- Purpose: Inspect the complete cleaned dataset sorted by Record_ID.
-- ----------------------------------------------------------------------------
SELECT
    Record_ID,
    Product_ID,
    Product_Name,
    Category,
    Reporting_Stream,
    Previous_Price,
    Current_Price,
    Reporting_Date,
    Region,
    Data_Quality_Status
FROM pricing_records
ORDER BY Record_ID;

-- ----------------------------------------------------------------------------
-- QUERY 2: Calculate absolute variance
-- Formula: Absolute Variance = Current_Price - Previous_Price
-- Safety:  Returns NULL if either price is missing (NULL) or invalid (<= 0).
-- ----------------------------------------------------------------------------
SELECT
    Record_ID,
    Product_ID,
    Product_Name,
    Reporting_Stream,
    Previous_Price,
    Current_Price,
    CASE
        WHEN Previous_Price IS NOT NULL
         AND Current_Price IS NOT NULL
         AND Previous_Price > 0
         AND Current_Price > 0
        THEN ROUND(Current_Price - Previous_Price, 2)
        ELSE NULL
    END AS Absolute_Variance
FROM pricing_records
ORDER BY Record_ID;

-- ----------------------------------------------------------------------------
-- QUERY 3: Calculate percentage variance safely (avoid division by zero)
-- Formula: Percentage Variance = ((Current_Price - Previous_Price) / Previous_Price) * 100
-- Safety:  Checks Previous_Price > 0 before dividing so SQLite never divides by zero.
-- ----------------------------------------------------------------------------
SELECT
    Record_ID,
    Product_ID,
    Product_Name,
    Reporting_Stream,
    Previous_Price,
    Current_Price,
    CASE
        WHEN Previous_Price IS NOT NULL AND Current_Price IS NOT NULL AND Previous_Price > 0 AND Current_Price > 0
        THEN ROUND(Current_Price - Previous_Price, 2)
        ELSE NULL
    END AS Absolute_Variance,
    CASE
        WHEN Previous_Price IS NOT NULL AND Current_Price IS NOT NULL AND Previous_Price > 0 AND Current_Price > 0
        THEN ROUND(((Current_Price - Previous_Price) / Previous_Price) * 100.0, 2)
        ELSE NULL
    END AS Percentage_Variance,
    CASE
        WHEN Previous_Price IS NULL OR Current_Price IS NULL OR Previous_Price <= 0 OR Current_Price <= 0
        THEN 'Invalid/Missing Price'
        WHEN Current_Price > Previous_Price THEN 'Price Increased'
        WHEN Current_Price < Previous_Price THEN 'Price Decreased'
        ELSE 'No Change'
    END AS Price_Change_Status
FROM pricing_records
ORDER BY Record_ID;

-- ----------------------------------------------------------------------------
-- QUERY 4: Summarise average variance by reporting stream
-- Purpose: Compare price movement across Stream A, Stream B, and Stream C.
-- ----------------------------------------------------------------------------
SELECT
    Reporting_Stream,
    COUNT(*) AS Total_Cleaned_Records,
    COUNT(CASE WHEN Previous_Price > 0 AND Current_Price > 0 THEN 1 END) AS Valid_Comparable_Records,
    COUNT(CASE WHEN Previous_Price IS NULL OR Current_Price IS NULL OR Previous_Price <= 0 OR Current_Price <= 0 THEN 1 END) AS Invalid_Missing_Records,
    ROUND(AVG(CASE WHEN Previous_Price > 0 AND Current_Price > 0 THEN Previous_Price END), 2) AS Avg_Previous_Price,
    ROUND(AVG(CASE WHEN Previous_Price > 0 AND Current_Price > 0 THEN Current_Price END), 2) AS Avg_Current_Price,
    ROUND(AVG(CASE WHEN Previous_Price > 0 AND Current_Price > 0 THEN Current_Price - Previous_Price END), 2) AS Avg_Absolute_Variance,
    ROUND(AVG(CASE WHEN Previous_Price > 0 AND Current_Price > 0 THEN ((Current_Price - Previous_Price) / Previous_Price) * 100.0 END), 2) AS Avg_Percentage_Variance
FROM pricing_records
GROUP BY Reporting_Stream
ORDER BY Reporting_Stream;

-- ----------------------------------------------------------------------------
-- QUERY 5: Find the highest price increases (Top 10)
-- Purpose: Identify the largest upward price movements in dollar terms.
-- ----------------------------------------------------------------------------
SELECT
    Record_ID,
    Product_ID,
    Product_Name,
    Category,
    Reporting_Stream,
    Previous_Price,
    Current_Price,
    ROUND(Current_Price - Previous_Price, 2) AS Absolute_Variance,
    ROUND(((Current_Price - Previous_Price) / Previous_Price) * 100.0, 2) AS Percentage_Variance,
    Reporting_Date,
    Region
FROM pricing_records
WHERE Previous_Price IS NOT NULL
  AND Current_Price IS NOT NULL
  AND Previous_Price > 0
  AND Current_Price > 0
  AND Current_Price > Previous_Price
ORDER BY (Current_Price - Previous_Price) DESC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- QUERY 6: Find the highest price decreases (Top 10)
-- Purpose: Identify the largest downward price movements (most negative first).
-- ----------------------------------------------------------------------------
SELECT
    Record_ID,
    Product_ID,
    Product_Name,
    Category,
    Reporting_Stream,
    Previous_Price,
    Current_Price,
    ROUND(Current_Price - Previous_Price, 2) AS Absolute_Variance,
    ROUND(((Current_Price - Previous_Price) / Previous_Price) * 100.0, 2) AS Percentage_Variance,
    Reporting_Date,
    Region
FROM pricing_records
WHERE Previous_Price IS NOT NULL
  AND Current_Price IS NOT NULL
  AND Previous_Price > 0
  AND Current_Price > 0
  AND Current_Price < Previous_Price
ORDER BY (Current_Price - Previous_Price) ASC
LIMIT 10;

-- ----------------------------------------------------------------------------
-- QUERY 7: Count increased, decreased, and unchanged records
-- Purpose: Quantify overall price direction distribution across the dataset.
-- ----------------------------------------------------------------------------
SELECT
    CASE
        WHEN Previous_Price IS NULL OR Current_Price IS NULL OR Previous_Price <= 0 OR Current_Price <= 0
        THEN 'Invalid/Missing Price'
        WHEN Current_Price > Previous_Price THEN 'Price Increased'
        WHEN Current_Price < Previous_Price THEN 'Price Decreased'
        ELSE 'No Change'
    END AS Price_Change_Status,
    COUNT(*) AS Record_Count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM pricing_records), 2) AS Share_Of_Total_Pct
FROM pricing_records
GROUP BY Price_Change_Status
ORDER BY Record_Count DESC;

-- ----------------------------------------------------------------------------
-- QUERY 8: Identify records with missing or invalid prices
-- Purpose: Audit records that cannot be used in standard variance analysis.
-- ----------------------------------------------------------------------------
SELECT
    Record_ID,
    Product_ID,
    Product_Name,
    Category,
    Reporting_Stream,
    Previous_Price,
    Current_Price,
    Reporting_Date,
    Region,
    CASE
        WHEN Previous_Price IS NULL THEN 'Missing Previous_Price'
        WHEN Current_Price IS NULL THEN 'Missing Current_Price'
        WHEN Previous_Price <= 0 THEN 'Zero or Negative Previous_Price (Divide-by-Zero Risk)'
        WHEN Current_Price <= 0 THEN 'Zero or Negative Current_Price'
        ELSE 'Other Price Issue'
    END AS Issue_Reason
FROM pricing_records
WHERE Previous_Price IS NULL
   OR Current_Price IS NULL
   OR Previous_Price <= 0
   OR Current_Price <= 0
ORDER BY Record_ID;

-- ----------------------------------------------------------------------------
-- QUERY 9: Calculate category-wise average prices and variances
-- Purpose: Compare pricing levels and average changes across product categories.
-- ----------------------------------------------------------------------------
SELECT
    Category,
    COUNT(*) AS Total_Cleaned_Records,
    COUNT(CASE WHEN Previous_Price > 0 AND Current_Price > 0 THEN 1 END) AS Valid_Comparable_Records,
    ROUND(AVG(CASE WHEN Previous_Price > 0 AND Current_Price > 0 THEN Previous_Price END), 2) AS Avg_Previous_Price,
    ROUND(AVG(CASE WHEN Previous_Price > 0 AND Current_Price > 0 THEN Current_Price END), 2) AS Avg_Current_Price,
    ROUND(AVG(CASE WHEN Previous_Price > 0 AND Current_Price > 0 THEN Current_Price - Previous_Price END), 2) AS Avg_Absolute_Variance,
    ROUND(AVG(CASE WHEN Previous_Price > 0 AND Current_Price > 0 THEN ((Current_Price - Previous_Price) / Previous_Price) * 100.0 END), 2) AS Avg_Percentage_Variance
FROM pricing_records
GROUP BY Category
ORDER BY Category;

-- ----------------------------------------------------------------------------
-- QUERY 10: Identify the five largest absolute deviations
-- Purpose: Surface the Top 5 biggest absolute dollar price swings for review.
-- ----------------------------------------------------------------------------
SELECT
    Record_ID,
    Product_ID,
    Product_Name,
    Category,
    Reporting_Stream,
    Previous_Price,
    Current_Price,
    ROUND(Current_Price - Previous_Price, 2) AS Absolute_Variance,
    ROUND(ABS(Current_Price - Previous_Price), 2) AS Magnitude_Abs_Variance,
    ROUND(((Current_Price - Previous_Price) / Previous_Price) * 100.0, 2) AS Percentage_Variance,
    Reporting_Date,
    Region
FROM pricing_records
WHERE Previous_Price IS NOT NULL
  AND Current_Price IS NOT NULL
  AND Previous_Price > 0
  AND Current_Price > 0
ORDER BY ABS(Current_Price - Previous_Price) DESC
LIMIT 5;
