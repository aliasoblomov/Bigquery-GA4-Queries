DECLARE start_date STRING DEFAULT '2024-01-01';
DECLARE end_date STRING DEFAULT '2024-12-31';

WITH events AS (
  SELECT
    PARSE_DATE('%Y%m%d', event_date) AS event_date,
    user_pseudo_id,
    (SELECT ep.value.int_value FROM UNNEST(event_params) AS ep WHERE ep.key = 'ga_session_id') AS ga_session_id,
    (SELECT ep.value.string_value FROM UNNEST(event_params) AS ep WHERE ep.key = 'page_location') AS page_location,
    EXISTS (
      SELECT 1
      FROM UNNEST(event_params) AS ep
      WHERE ep.key IN ('session_engaged', 'is_engaged_session_event')
        AND (ep.value.int_value = 1 OR ep.value.string_value = '1')
    ) AS engagement_seen
  FROM `project.dataset.events_*`
  WHERE _TABLE_SUFFIX BETWEEN REPLACE(start_date, '-', '') AND REPLACE(end_date, '-', '')
),
session_events AS (
  -- An engagement marker on any scanned event applies to the whole session.
  SELECT *,
    LOGICAL_OR(engagement_seen) OVER (PARTITION BY user_pseudo_id, ga_session_id) AS engaged
  FROM events
  WHERE user_pseudo_id IS NOT NULL AND ga_session_id IS NOT NULL
),
page_sessions AS (
  SELECT DISTINCT event_date, page_location, user_pseudo_id, ga_session_id, engaged
  FROM session_events
)
SELECT
  event_date,
  page_location,
  COUNT(*) AS total_sessions,
  COUNTIF(engaged) AS session_engaged,
  ROUND(1 - SAFE_DIVIDE(COUNTIF(engaged), COUNT(*)), 2) AS bounce_rate
FROM page_sessions
GROUP BY event_date, page_location
ORDER BY event_date, page_location;
