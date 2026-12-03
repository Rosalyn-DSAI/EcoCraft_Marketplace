# EcoCraft Technical Diagrams

This folder contains six technical diagrams illustrating EcoCraft's system architecture, marketplace workflow, MongoDB document relationships and analytical processes.

The diagrams are featured in two sections of the EcoCraft website.

## How It Came Together

| Diagram | Description |
| --- | --- |
| [01. System Architecture](EcoCraft_System_Architecture.svg) | Connections between marketplace users, the web interface, Flask, Python, Jinja2, PyMongo, MongoDB Atlas and Cloudinary. |
| [02. Marketplace Workflow](EcoCraft_Marketplace_Workflow.svg) | Product listing, approval, checkout, inventory updates, order fulfillment and marketplace analytics. |

## From Documents to Insights

| Diagram | Description |
| --- | --- |
| [03. Database Relationships](EcoCraft_Database_Relationships.svg) | Logical document references and embedded structures across the five MongoDB collections: users, products, cart, orders and reviews. |
| [04. Catalog Aggregation](EcoCraft_Catalog_Aggregation.svg) | Product eligibility filtering, category grouping, product counts and average prices. |
| [05. Artist Insights Pipeline](EcoCraft_Artist_Insights_Pipeline.svg) | MongoDB aggregation and Python calculations for artist performance, sales, commissions and estimated payouts. |
| [06. MarketPulse Pipeline](EcoCraft_MarketPulse_Pipeline.svg) | Analytical processes supporting marketplace sales trends, commissions and the identification of slow-moving products. |

## File formats and locations

| Format | Location | Purpose |
| --- | --- | --- |
| SVG | [`app/static/images/project/technical-diagrams/`](./) | Diagrams displayed on the website. |
| Draw.io | [`docs/technical-diagrams/`](../../../../../docs/technical-diagrams/) | Editable diagram source files. |

The editable files can be opened using [diagrams.net](https://app.diagrams.net/) or the Draw.io extension in Visual Studio Code.

## Design and technical accuracy

The diagrams follow EcoCraft's existing visual identity and represent the application's architecture, database structures and implemented analytical processes.

The database relationship diagram presents selected document fields and logical references rather than the complete database schema. The analytical diagrams distinguish operations performed by MongoDB from calculations performed in Python.

The diagrams do not contain database credentials or private account information.
