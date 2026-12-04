DECLARE start_date STRING DEFAULT '2024-01-01';
DECLARE end_date STRING DEFAULT '2024-12-31';

WITH events AS (
  SELECT
    PARSE_DATE('%Y%m%d', event_date) AS event_date,
    user_pseudo_id,
    (SELECT ep.value.int_value FROM UNNEST(event_params) AS ep WHERE ep.key = 'ga_session_id') AS ga_session_id,
    event_name
  FROM `project.dataset.events_*`
  WHERE _TABLE_SUFFIX BETWEEN REPLACE(start_date, '-', '') AND REPLACE(end_date, '-', '')
),
session_days AS (
  SELECT
    event_date,
    user_pseudo_id,
    ga_session_id,
    COUNTIF(event_name = 'purchase') > 0 AS purchased
  FROM events
  GROUP BY event_date, user_pseudo_id, ga_session_id
)
SELECT
  event_date,
  ROUND(SAFE_DIVIDE(
    COUNTIF(purchased AND user_pseudo_id IS NOT NULL AND ga_session_id IS NOT NULL),
    COUNTIF(user_pseudo_id IS NOT NULL AND ga_session_id IS NOT NULL)
  ) * 100, 3) AS session_conversion_rate
FROM session_days
GROUP BY event_date
ORDER BY event_date;
