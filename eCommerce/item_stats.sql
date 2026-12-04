DECLARE start_date DATE DEFAULT DATE '2024-01-01';
DECLARE end_date DATE DEFAULT DATE '2024-12-31';


WITH PurchaseItems AS (
    -- Extract purchase-related item data with date range filter
    SELECT
        item.item_id AS item_id,
        item.quantity AS item_quantity,
        item.item_revenue AS item_revenue
    FROM
        `your-project-id.analytics_1234567890.events_*`, -- Replace with your actual project and dataset
        UNNEST(items) AS item
    WHERE
        event_name = 'purchase' -- Filter for purchase events
          AND _TABLE_SUFFIX BETWEEN FORMAT_DATE('%Y%m%d', start_date) AND FORMAT_DATE('%Y%m%d', end_date) -- Dynamic date filtering
)

SELECT
    item_id,
    SUM(item_quantity) AS total_quantity_sold, -- Total quantity sold
    COUNT(*) AS total_purchases, -- Number of purchase item rows
    SUM(item_revenue) AS total_revenue -- Total revenue from the item
FROM 
    PurchaseItems
GROUP BY 
    item_id
ORDER BY 
    total_revenue DESC; -- Sort by total revenue in descending order
