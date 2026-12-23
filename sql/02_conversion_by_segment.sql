-- Visitor-to-purchaser conversion and revenue by device and traffic medium.
-- Order value is not reported: many transaction_id values are '(not set)'.
-- Note: the dataset is obfuscated, so some values appear as '<Other>' or '(data deleted)'; keep them, but label them.
WITH users AS (
  SELECT
    user_pseudo_id,
    ARRAY_AGG(device.category ORDER BY event_timestamp, device.category LIMIT 1)[OFFSET(0)] AS device_category,
    ARRAY_AGG(IFNULL(traffic_source.medium, '(null)') ORDER BY event_timestamp, traffic_source.medium LIMIT 1)[OFFSET(0)] AS first_medium,
    MAX(IF(event_name = 'purchase', 1, 0)) AS purchased,
    SUM(IF(event_name = 'purchase', ecommerce.purchase_revenue_in_usd, 0)) AS revenue_usd
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
  GROUP BY user_pseudo_id
)
SELECT
  device_category,
  first_medium,
  COUNT(*) AS users,
  SUM(purchased) AS purchasers,
  ROUND(SAFE_DIVIDE(SUM(purchased), COUNT(*)), 4) AS conversion_rate,
  ROUND(SUM(revenue_usd), 2) AS revenue_usd,
  ROUND(SAFE_DIVIDE(SUM(revenue_usd), NULLIF(SUM(purchased), 0)), 2) AS revenue_per_purchaser_usd
FROM users
GROUP BY 1, 2
HAVING users >= 500   -- skip tiny segments
ORDER BY users DESC, device_category, first_medium;
