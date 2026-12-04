-- Declare date range variables to filter data
DECLARE start_date DATE DEFAULT DATE '2024-01-01';
DECLARE end_date DATE DEFAULT DATE '2024-12-31';

SELECT
    -- Output grain is one row per combination of arrays on the same event.
    (SELECT ep.value.int_value
     FROM UNNEST(e.event_params) AS ep WITH OFFSET AS position
     WHERE ep.key = 'ga_session_id'
     ORDER BY position
     LIMIT 1) AS ga_session_id,
    e.* EXCEPT(event_params, user_properties, items),
    ep.key AS param_key,
    ep.value.string_value AS param_string_value,
    ep.value.int_value AS param_int_value,
    ep.value.float_value AS param_float_value,
    ep.value.double_value AS param_double_value,
    up.key AS user_property_key,
    up.value.string_value AS user_property_string_value,
    up.value.int_value AS user_property_int_value,
    up.value.float_value AS user_property_float_value,
    up.value.double_value AS user_property_double_value,
    up.value.set_timestamp_micros AS user_property_set_timestamp,
    item.item_id,
    item.item_name,
    item.item_brand,
    item.item_variant,
    item.item_category,
    item.item_category2,
    item.item_category3,
    item.item_category4,
    item.item_category5,
    item.price_in_usd,
    item.price,
    item.quantity,
    item.item_revenue_in_usd,
    item.item_revenue,
    item.item_refund_in_usd,
    item.item_refund,
    item.coupon,
    item.affiliation,
    item.location_id,
    item.item_list_id,
    item.item_list_name,
    item.item_list_index,
    item.promotion_id,
    item.promotion_name,
    item.creative_name,
    item.creative_slot
FROM `your_project_id.your_dataset_id.events_*` AS e
LEFT JOIN UNNEST(e.event_params) AS ep ON TRUE
LEFT JOIN UNNEST(e.user_properties) AS up ON TRUE
LEFT JOIN UNNEST(e.items) AS item ON TRUE
WHERE _TABLE_SUFFIX BETWEEN FORMAT_DATE('%Y%m%d', start_date)
                        AND FORMAT_DATE('%Y%m%d', end_date);
