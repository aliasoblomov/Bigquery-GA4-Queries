# Changelog

## Unreleased · Query correctness and compatibility

- Replaced the custom repository license with standard MIT after review of the tracked tree and history.
- Fixed date declarations and wildcard filters in event and ecommerce examples. The date fixes incorporate [borng's PR #2](https://github.com/aliasoblomov/Bigquery-GA4-Queries/pull/2) and [Paolo's PR #3](https://github.com/aliasoblomov/Bigquery-GA4-Queries/pull/3).
- Flattened arrays within each source event, preserving events with missing user IDs and preventing events with tied timestamps from borrowing each other's values.
- Fixed bounce rate for sessions with no engagement and session purchase rate for dates with no purchases. Purchase revenue is restricted to purchase events.
- Added runnable setup, verified BigFunctions attribution, fixture tests, and CI.

### Migration and verification

Existing query paths and output column names are preserved. Fixes can change results where prior logic miscounted rows. Date declarations in the flattened event and item examples use `DATE` values. Event flattening retains the combination grain within each event. Use one raw event row for event counts. Compare bounce or purchase rates at their documented grain before updating a dashboard.

Local tests parsed the changed GoogleSQL and executed translated versions against synthetic DuckDB fixtures. A live BigQuery dry run and execution on a short authorized export period are pending.
