"""Offline regression fixtures. SQLGlot translates the GoogleSQL for DuckDB."""

import re
import unittest
from pathlib import Path

import duckdb
import sqlglot


ROOT = Path(__file__).resolve().parents[1]
SQL_FILES = (
    "Event Scope/flatten_events.sql",
    "eCommerce/item_stats.sql",
    "eCommerce/daily_transaction_metrics.sql",
    "Session Scope/bounce_rate.sql",
    "Session Scope/session_conversion_rate.sql",
)
EVENT = """STRUCT(
  '20240101' AS event_date, '20240101' AS _TABLE_SUFFIX,
  {timestamp} AS event_timestamp, {user} AS user_pseudo_id,
  '{name}' AS event_name,
  [{params}] AS event_params,
  ARRAY<STRUCT<key STRING, value STRUCT<string_value STRING, int_value INT64,
        float_value FLOAT64, double_value FLOAT64, set_timestamp_micros INT64>>>[] AS user_properties,
  ARRAY<STRUCT<{item_fields}>>[{items}] AS items,
  STRUCT({transaction} AS transaction_id, {revenue} AS purchase_revenue) AS ecommerce
)"""
ITEM_FIELDS = (
    "item_id STRING, item_brand STRING, item_name STRING, item_variant STRING, "
    "item_category STRING, item_category2 STRING, item_category3 STRING, item_category4 STRING, "
    "item_category5 STRING, price_in_usd FLOAT64, price FLOAT64, quantity INT64, "
    "item_revenue_in_usd FLOAT64, item_revenue FLOAT64, item_refund_in_usd FLOAT64, "
    "item_refund FLOAT64, coupon STRING, affiliation STRING, location_id STRING, item_list_id STRING, "
    "item_list_name STRING, item_list_index STRING, promotion_id STRING, promotion_name STRING, "
    "creative_name STRING, creative_slot STRING"
)


def param(key, string=None, integer=None):
    value = f"'{string}'" if string is not None else "CAST(NULL AS STRING)"
    number = "CAST(NULL AS INT64)" if integer is None else str(integer)
    return (
        f"STRUCT('{key}' AS key, STRUCT({value} AS string_value, {number} AS int_value, "
        "CAST(NULL AS FLOAT64) AS float_value, CAST(NULL AS FLOAT64) AS double_value) AS value)"
    )


def event(user, timestamp, name, params, transaction=None, revenue=None, item=None):
    items_sql = ""
    if item:
        item_overrides = {"item_id": f"'{item}'", "quantity": "2", "item_revenue": "12.5"}
        items_sql = "STRUCT(" + ", ".join(
            f"{item_overrides.get(field, f'CAST(NULL AS {kind})')} AS {field}"
            for field, kind in (column.split() for column in ITEM_FIELDS.split(", "))
        ) + ")"
    return EVENT.format(
        timestamp=timestamp, user=f"'{user}'" if user else "CAST(NULL AS STRING)",
        name=name, params=", ".join(params), item_fields=ITEM_FIELDS, items=items_sql,
        transaction=f"'{transaction}'" if transaction else "CAST(NULL AS STRING)",
        revenue=revenue if revenue is not None else "CAST(NULL AS FLOAT64)",
    )


def fixture_sql(events):
    return "SELECT * FROM UNNEST([\n" + ",\n".join(events) + "\n])"


def read_query(file):
    return (ROOT / file).read_text(encoding="utf-8")


def fixture_query(file):
    source = read_query(file)
    # Bind an explicit day for local query execution.
    source = re.sub(r"^DECLARE .*?;\n", "", source, flags=re.MULTILINE)
    for variable in ("start_date", "end_date"):
        date_expression = "DATE '2024-01-01'" if "DECLARE " + variable + " DATE" in read_query(file) else "'2024-01-01'"
        source = re.sub(rf"\b{variable}\b", date_expression, source)
    return re.sub(r"`[^\n`]+\.events_\*`", "fixture_events", source)


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)

    def evaluate(self, file, events):
        setup, = sqlglot.transpile(fixture_sql(events), read="bigquery", write="duckdb")
        self.db.execute("CREATE OR REPLACE TEMP TABLE fixture_events AS " + setup)
        statement = next(query for query in sqlglot.parse(fixture_query(file), dialect="bigquery")
                         if isinstance(query, sqlglot.exp.Select))
        query = statement.sql(dialect="duckdb")
        result = self.db.execute(query)
        columns = [column[0] for column in result.description]
        return [dict(zip(columns, row)) for row in result.fetchall()]

    def test_all_changed_queries_parse_as_googlesql(self):
        for file in SQL_FILES:
            with self.subTest(file=file):
                statements = sqlglot.parse(read_query(file), dialect="bigquery")
                self.assertEqual(sum(isinstance(item, sqlglot.exp.Declare) for item in statements), 2)
                self.assertEqual(sum(isinstance(item, sqlglot.exp.Select) for item in statements), 1)

    def test_flatten_keeps_tied_events_and_missing_user_ids_separate(self):
        rows = self.evaluate(SQL_FILES[0], [
            event("same", 123, "purchase", [param("first", string="A")], item="item-A"),
            event("same", 123, "purchase", [param("second", string="B")], item="item-B"),
            event(None, 123, "page_view", [param("third", string="C")]),
        ])
        self.assertEqual(
            {(row["param_key"], row["item_id"], row["user_pseudo_id"]) for row in rows},
            {("first", "item-A", "same"), ("second", "item-B", "same"), ("third", None, None)},
        )
        self.assertEqual(len(rows), 3)

    def test_purchase_revenue_excludes_refund_and_counts_one_transaction(self):
        rows = self.evaluate(SQL_FILES[2], [
            event("u", 1, "purchase", [param("ga_session_id", integer=5)], "order-1", 12.5),
            event("u", 2, "refund", [param("ga_session_id", integer=5)], "order-2", 99.0),
        ])
        self.assertEqual(rows[0]["transactions"], 1)
        self.assertEqual(rows[0]["purchase_revenue"], 12.5)

    def test_typed_item_query_has_expected_grain(self):
        rows = self.evaluate(SQL_FILES[1], [
            event("u", 1, "purchase", [param("ga_session_id", integer=5)], item="item-A"),
            event("u", 2, "purchase", [param("ga_session_id", integer=5)], item="item-A"),
        ])
        self.assertEqual(rows[0]["total_purchases"], 2)
        self.assertEqual(rows[0]["total_quantity_sold"], 4)

    def test_bounce_uses_session_marker_across_pages_and_counts_zero(self):
        rows = self.evaluate(SQL_FILES[3], [
            event("u", 1, "page_view", [param("ga_session_id", integer=5), param("page_location", string="/home")]),
            event("u", 2, "page_view", [param("ga_session_id", integer=5), param("page_location", string="/second"),
                                      param("session_engaged", string="1")]),
            event("v", 3, "page_view", [param("ga_session_id", integer=5), param("page_location", string="/bounce")]),
        ])
        pages = {row["page_location"]: row["bounce_rate"] for row in rows}
        self.assertEqual(pages, {"/home": 0.0, "/second": 0.0, "/bounce": 1.0})

    def test_session_purchase_rate_zero_and_deduplicates_repeat_purchases(self):
        visit = event("u", 1, "page_view", [param("ga_session_id", integer=5)])
        other = event("v", 2, "page_view", [param("ga_session_id", integer=5)])
        purchases = [event("u", n, "purchase", [param("ga_session_id", integer=5)]) for n in (3, 4)]
        self.assertEqual(self.evaluate(SQL_FILES[4], [visit, other])[0]["session_conversion_rate"], 0)
        self.assertEqual(self.evaluate(SQL_FILES[4], [visit, other, *purchases])[0]["session_conversion_rate"], 50)


if __name__ == "__main__":
    unittest.main()
