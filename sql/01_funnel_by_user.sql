-- Purchase funnel per user (Nov 2020 - Jan 2021), GA4 obfuscated sample e-commerce dataset.
-- Each step counts only users who also reached the previous step, so drop-off is meaningful.
-- Free to run in the BigQuery sandbox (well under the 1 TB/month free query limit).
WITH user_steps AS (
  SELECT
    user_pseudo_id,
    MIN(IF(event_name = 'session_start',  event_timestamp, NULL)) AS t_session,
    MIN(IF(event_name = 'view_item',      event_timestamp, NULL)) AS t_view,
    MIN(IF(event_name = 'add_to_cart',    event_timestamp, NULL)) AS t_cart,
    MIN(IF(event_name = 'begin_checkout', event_timestamp, NULL)) AS t_checkout,
    MIN(IF(event_name = 'purchase',       event_timestamp, NULL)) AS t_purchase
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
  GROUP BY user_pseudo_id
),
flags AS (
  SELECT
    t_session IS NOT NULL AS s1,
    t_session IS NOT NULL AND t_view IS NOT NULL AS s2,
    t_session IS NOT NULL AND t_view IS NOT NULL AND t_cart IS NOT NULL AS s3,
    t_session IS NOT NULL AND t_view IS NOT NULL AND t_cart IS NOT NULL AND t_checkout IS NOT NULL AS s4,
    t_session IS NOT NULL AND t_view IS NOT NULL AND t_cart IS NOT NULL AND t_checkout IS NOT NULL
      AND t_purchase IS NOT NULL AS s5
  FROM user_steps
)
SELECT step, stage, users,
       ROUND(SAFE_DIVIDE(users, LAG(users) OVER (ORDER BY step)), 4) AS conversion_from_previous,
       ROUND(SAFE_DIVIDE(users, FIRST_VALUE(users) OVER (ORDER BY step)), 4) AS conversion_from_start
FROM (
  SELECT 1 AS step, '1 session_start' AS stage, COUNTIF(s1) AS users FROM flags UNION ALL
  SELECT 2, '2 view_item',      COUNTIF(s2) FROM flags UNION ALL
  SELECT 3, '3 add_to_cart',    COUNTIF(s3) FROM flags UNION ALL
  SELECT 4, '4 begin_checkout', COUNTIF(s4) FROM flags UNION ALL
  SELECT 5, '5 purchase',       COUNTIF(s5) FROM flags
)
ORDER BY step;
