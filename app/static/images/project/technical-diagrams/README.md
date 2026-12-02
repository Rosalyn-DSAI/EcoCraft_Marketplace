# ECOCRAFT TECHNICAL DIAGRAMS

This folder contains six technical diagrams that illustrate EcoCraft's system architecture, marketplace workflow, MongoDB document relationships and analytical processes.

The diagrams are featured in two sections of the EcoCraft website:

## HOW IT CAME TOGETHER

**01. System Architecture**

Illustrates the connections between marketplace users, the web interface, Flask, Python, Jinja2, PyMongo, MongoDB Atlas and Cloudinary.

**02. Marketplace Workflow**

Illustrates the product journey from artist listing and approval through customer checkout, inventory updates, order fulfillment and marketplace analytics.

## FROM DOCUMENTS TO INSIGHTS

**03. Database Relationships**

Illustrates the logical document references and embedded structures across the five MongoDB collections: users, products, cart, orders and reviews.

**04. Catalog Aggregation**

Illustrates how MongoDB filters eligible products, groups them by category and calculates product counts and average prices.

**05. Artist Insights Pipeline**

Illustrates how MongoDB aggregation and Python calculations support individual artist performance analysis, sales, commissions and estimated payouts.

**06. MarketPulse Pipeline**

Illustrates the analytical processes supporting marketplace sales trends, commissions and the identification of slow-moving products.

## FILE FORMATS AND LOCATIONS

**SVG diagrams**

Location: `app/static/images/project/technical-diagrams/`

These files are used to display the technical diagrams on the EcoCraft website.

**Editable Draw.io source files**

Location: `docs/technical-diagrams/`

These files can be opened and edited using diagrams.net or the Draw.io extension in Visual Studio Code.

## DESIGN AND TECHNICAL ACCURACY

The diagrams follow EcoCraft's existing visual identity and represent the application's architecture, database structures and implemented analytical processes.

The database relationship diagram presents selected document fields and logical references rather than the complete database schema. The analytical diagrams distinguish operations performed by MongoDB from calculations performed in Python.

The diagrams do not contain database credentials or private account information.
