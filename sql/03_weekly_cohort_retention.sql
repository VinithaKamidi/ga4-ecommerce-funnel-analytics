-- Weekly retention by first-visit cohort: share of each cohort active again in week 1, 2, 3 ...
WITH activity AS (
  SELECT DISTINCT
    user_pseudo_id,
    DATE_TRUNC(PARSE_DATE('%Y%m%d', event_date), WEEK(MONDAY)) AS activity_week
  FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
),
cohorts AS (
  SELECT user_pseudo_id, MIN(activity_week) AS cohort_week
  FROM activity
  GROUP BY user_pseudo_id
)
SELECT
  c.cohort_week,
  DATE_DIFF(a.activity_week, c.cohort_week, WEEK) AS week_number,
  COUNT(DISTINCT a.user_pseudo_id) AS active_users,
  ROUND(SAFE_DIVIDE(COUNT(DISTINCT a.user_pseudo_id),
        MAX(COUNT(DISTINCT a.user_pseudo_id)) OVER (PARTITION BY c.cohort_week)), 4) AS retention_rate
FROM cohorts c
JOIN activity a USING (user_pseudo_id)
GROUP BY 1, 2
ORDER BY 1, 2;
-- Later cohorts have fewer weeks of history: compare cohorts only on the weeks they all have.
