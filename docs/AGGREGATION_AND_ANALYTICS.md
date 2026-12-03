# Aggregation and analytics

[Back to README](../README.md) · [Documentation index](README.md)

EcoCraft combines database-side processing with application calculations. The following diagrams distinguish these responsibilities.

### Product Catalog Insights

**Business question:** How many available products are in each category, and what is their average price?

![Catalog aggregation](../app/static/images/project/technical-diagrams/EcoCraft_Catalog_Aggregation.svg)

MongoDB matches approved, listed, eligible in-stock products, groups by category, calculates count and average price, sorts and limits to 30 categories. A separate materials pipeline unwinds and groups materials for the filter checklist.

Source: [`catalog.py`](../app/routes/shop/catalog.py) · `GET /api/analytics/categories` and `GET /api/analytics/materials`

### Artist Insights

**Business question:** How can artists understand their sales, estimated earnings, commissions and top products over a selected period?

![Artist Insights pipeline](../app/static/images/project/technical-diagrams/EcoCraft_Artist_Insights_Pipeline.svg)

MongoDB matches orders by creation date and artist, unwinds order items, retains the artist's items and projects the required data. Python groups by order, calculates monetary metrics from active shipped items and ranks products by gross sales.

Source: [`artist_insights.py`](../app/routes/shop/artist_insights.py) · `GET /api/orders/insights`

### MarketPulse

**Business question:** How can administrators understand marketplace growth and identify products and artists requiring attention?

![MarketPulse pipeline](../app/static/images/project/technical-diagrams/EcoCraft_MarketPulse_Pipeline.svg)

MarketPulse retrieves live database-backed results through the administrator analytics endpoints. It combines aggregations on `orders` and targeted queries across `products`, `reviews` and `users`, with final calculations and rankings in Python. This is not a single `$lookup` pipeline.

- Growth: sales revenue, commissions, distinct orders, cancellations, new customers and currently approved artists registered in the selected period.
- Performance: top artists, current product and review metrics, slow-moving products, products without recent sales, low-rated selling products and declining artists.
- Last-sale aggregation: `$match` valid dates, `$unwind` order items, `$match` active shipped items, `$group` by product with `$max` on `createdAt`. Python compares last-sale dates with current inventory to identify slow movers (60 days, including never sold).

Monetary metrics use order creation dates and current item status, not actual shipping dates. New artist counts use registration date, not approval date. Product availability rules differ between analytics and storefront queries.

Source: [`admin_insights.py`](../app/routes/admin/admin_insights.py) · `GET /api/admin/analytics/growth` and `GET /api/admin/analytics/performance`
