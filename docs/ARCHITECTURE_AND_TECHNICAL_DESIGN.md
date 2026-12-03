# Architecture and technical design

This document describes how EcoCraft is built. Business rules and scope are in [REQUIREMENTS.md](REQUIREMENTS.md). Endpoint paths, parameters, and error codes are in [API_CONTRACT.md](API_CONTRACT.md). UI standards are in the team design notes.

## Application boundaries

`app.create_app()` loads the project-root `.env`, applies optional test overrides, configures CORS for `/api/*`, sets a 16 KB default request body limit, and registers the blueprints. Unknown routes, wrong methods, and oversized bodies return JSON errors (404, 405, and 413). Importing the app does not open a database connection. `app/db.py` lazily creates one PyMongo client per Flask application and reuses it through `app.extensions`.

Routes are grouped by function under `app/routes/`:
- `health.py`: `/api/health` and `/api/health/db`.
- `auth.py`: registration, login, and the signed-in profile and address (`/api/auth/...`).
- `admin/`: `common.py` (blueprint and admin guard), `artists.py` (onboarding list), `moderation.py` (artist transitions, product review, sustainability), and `admin_insights.py` (MarketPulse Growth and Performance).
- `shop/`: `catalog.py` (public catalog and makers), `artist_products.py` (artist listings and uploads), `cart.py`, `orders.py` (checkout, history, shipping, cancellation), `reviews.py`, `artist_insights.py` (artist KPIs; category and material analytics are in `catalog.py`), and `common.py` (shared eligibility helpers).
- `app/image_uploads.py` holds the Cloudinary adapter used by the image upload route.
- The root `GET /` route is defined in `app/__init__.py`, outside the `/api` prefix.

The browser loads `marketplace.html` and its CSS and JavaScript. JavaScript sends same-origin `/api` requests to Flask. JWT access tokens are stored in browser session storage and sent as a `Bearer` authorization header. On refresh the app validates the token with `/auth/me` and restores the current top-level page. Sign-out removes the stored token but does not revoke it server-side; it remains usable until expiry. Session storage is accessible to scripts on the origin, so XSS prevention is important. The browser does not connect to Atlas and never receives database or Cloudinary secrets.

The marketplace template extends `base.html` and includes shared and page-specific sections. Styles are under `static/css/`, the shared marketplace script is under `static/js/pages/`, and branding images are under `static/images/`. The interface is a single-page shell rather than separate Flask routes.

## Validation, authentication, and authorization

- `app/domain/accounts.py` holds registration and profile allowlists plus name, email, and password length rules. Password hashes are created and checked server-side with Werkzeug.
- `app/domain/` validates product data, sustainability, addresses, prices, integers, and commission rates, and computes order money. `validation.py` holds shared primitives, `products.py` and `sustainability.py` hold product rules, and `orders.py` holds order math and status. These helpers have no Flask or database dependency.
- `security.py` verifies the HS256 JWT (issuer, signature, expiry, and required claims), reloads the account from MongoDB on every request, checks its current role, rejects disabled accounts, and denies artists who are not yet approved. The denial message depends on the artist's onboarding state.
- Write routes check both the configuration opt-in (`ENABLE_DEV_WRITES`, `ENABLE_TEAM_DEMO_WRITES`) and record eligibility and ownership. Enabling writes alone does not authorize a seeded-record mutation.
- In the shared `ecocraft` database, editable customer and artist records must have server-generated `WEB26-CUS-` or `WEB26-ART-` identifiers. `can_edit_user` fails closed for seeded records.

## Database

The application uses one MongoDB database. Collections and their relationships:
- `users` embeds personal and artist profile data, including the onboarding state.
- `products.artistId` references its artist.
- `cart` embeds item references and quantities, with at most one document per customer.
- `orders` embeds item-level financial and shipping data and a `productSnapshot` (title, image, artist), so historical purchases keep their original details.
- `reviews` references its customer, product, and purchased order.

Atlas collection validators and unique indexes (including the unique review-per-purchase index) are applied manually in Atlas. They are not defined in this repository, so they cannot be verified from code. They supplement the application checks rather than replacing authorization.

Every collection (`users`, `products`, `cart`, `orders`, `reviews`) stores `createdAt` and `updatedAt` as dates. The application sets both on insert, and sets `updatedAt` on every update. `createdAt` is never rewritten; the write helpers in `app/db.py` strip it from updates. The database validators require both fields, so every write must go through these helpers.
`parse_product()` returns Python `Decimal` values for validation and calculation. Product routes store prices as BSON `Decimal128`. Currency calculations use explicit two-decimal rounding. JSON responses serialize BSON IDs as strings, money as two-decimal strings, and datetimes as ISO strings.

Product `sustainability` is `{practices, summary, certifications}`. Artists write practices, summary, and certifications, but every stored `verified` flag is `false` on artist writes. Admins replace the whole object through `PATCH /admin/products/<id>/sustainability`, which never changes listing or commission.

## Product and image lifecycle

Artist creation sets `active: true`, `approvalStatus: pending_review` and `listProduct: false`. Editing a rejected product resubmits it for review. Editing a listed product saves directly, but sustainability is admin-managed and cannot be changed by the artist. Admin approval lists the product. Deleting a product is a soft delete: it sets `active: false` without modifying carts, so existing orders and reviews keep their references. Cart lines remain visible as unavailable until removed by the customer. Ordered products also reject direct inventory replacement.

File uploads use a protected artist endpoint with the same write and seed guards. The endpoint raises the multipart body limit independently of the 16 KB JSON limit. The adapter checks a 4 MB file-size limit and PNG, JPEG, or WebP signatures, then sends a server-authenticated request to Cloudinary. Only the resulting HTTPS URL is stored on the product. Signature checks do not fully decode an image. Existing HTTPS URLs bypass uploading. Unchanged image arrays are preserved during edits. Unused uploaded images are not deleted automatically.

## Orders and transactions

Checkout runs in one MongoDB session and transaction. It reads the cart, rechecks product availability and artist eligibility, conditionally decrements stock, inserts the order with server-calculated totals, and clears the cart. Insufficient stock or any other error aborts the transaction. There is no non-transactional fallback.

Checkout returns **201** with the full order, including `createdAt` (UTC) and each item's `productSnapshot.image` (the product's first image, or `null`). Shipping changes the artist's own item from `pending` to `shipped`. It does not decrement stock again. The order status is `shipped` when all active items are shipped and `partially_shipped` when only some are. Artist responses expose only that artist's item details and keep the original item indices.

Cancellation and shipping each run their checks and writes in a transaction. Cancellation restores stock, marks the item cancelled, and recalculates totals and status together. Rejected requests return before any write, so they leave no partial change. Order status and totals are computed by `app/domain/orders.py`.

Cart add, quantity and remove operations use optimistic concurrency checks against the stored cart snapshot. Conflicts return an error rather than silently overwriting newer changes. Checkout also checks the cart revision and conditionally deletes the matching snapshot within its transaction. Live concurrent-request behavior still requires integration testing.

## Aggregation

`GET /api/analytics/categories` runs a MongoDB `$match` on approved, listed, non-inactive products with positive inventory and eligible artists, then `$group` by category (count and average price), `$sort`, and `$limit` to 30 groups. `GET /api/analytics/materials` uses the same match, `$unwind`s `materials`, groups distinct values, sorts by use, and limits to 40. Grouping happens in MongoDB, not in browser or Python code.

### Artist Insights and MarketPulse

`GET /api/orders/insights` uses `$match`, `$unwind`, `$match`, `$project` on `orders` to retrieve the selected artist's items by order creation date. Python groups order items, computes gross sales, stored commission and estimated payout for active shipped items, and ranks products. An equal-length previous period is calculated for comparison.

`GET /api/admin/analytics/growth` and `/api/admin/analytics/performance` retrieve database-backed analytics. Growth uses `$match` and `$project` with `$dateToString` to obtain local calendar dates. Python calculates sales and commission from active shipped items. Performance combines order aggregations with targeted queries against `products`, `reviews` and `users`; it is not a single `$lookup` pipeline. The last-sale aggregation groups qualifying shipped items by product and takes `$max` of order `createdAt`. Python identifies slow movers using current inventory and a 60-day threshold, including never-sold products. See [API reference](API_CONTRACT.md#marketpulse-analytics) for reporting rules and limitations.

New artist counts reflect currently approved artists registered within the reporting period, not approval timestamps. MarketPulse current product counts do not apply all storefront eligibility rules. Current-state metrics cannot reconstruct past approval, listing or item states.

### Technical diagrams and storytelling pages

The six [SVG diagrams](../app/static/images/project/technical-diagrams/) are displayed on How It Came Together and From Documents to Insights; their [editable sources](technical-diagrams/) are maintained in Draw.io. The latter page also explains document modeling, CRUD, checkout and the cross-collection MarketPulse processing flow. The Hands Behind EcoCraft contains four team profiles. The customer Account page includes Back to shop, and the Shop by filters use independent collapsible sections.

## Test and utility boundaries

No automated suite is tracked in the supplied repository. The local December 1 regression report records 29 passing mocked tests and fixture-based browser checks. These results apply to the earlier tested version; repeat the local suite and authorized integration checks for the current version. Mocked tests do not establish live transaction behavior.

The shared-admin utility (`scripts_admin/create_shared_admin.py`) performs one confirmed insert into `ecocraft`. Do not run it during routine checks.


## Architecture and workflow diagrams

![EcoCraft system architecture](../app/static/images/project/technical-diagrams/EcoCraft_System_Architecture.svg)

| Technology | Purpose |
| --- | --- |
| HTML, CSS and JavaScript | Browser interface, interaction and API requests |
| Jinja2 | Server-side HTML template rendering within Flask |
| Python and Flask | Routes, validation, authorization, business logic and analytics |
| PyMongo | Programmatic database queries, aggregation and transactions |
| MongoDB Atlas | Hosted document database |
| JWT | Signed access tokens with role and account checks on protected requests |
| Cloudinary | Optional product photo hosting; MongoDB stores HTTPS image URLs |

The browser communicates with Flask using same-origin API requests. Flask connects to MongoDB through PyMongo; database and Cloudinary credentials remain server-side.

### Marketplace workflow

![Marketplace workflow](../app/static/images/project/technical-diagrams/EcoCraft_Marketplace_Workflow.svg)

Approved artists submit products for moderation. Administrators approve and list eligible products with a commission rate. Customers discover products and place demo orders; artists fulfill their own order items. Shipped sales feed Artist Insights and MarketPulse.

## Repository structure

```text
app/
  __init__.py              Flask factory and blueprint registration
  db.py                    MongoDB client and database helpers
  security.py              JWT, role checks and write safeguards
  image_uploads.py         Cloudinary image adapter
  domain/                  Validation and business rules
  routes/
    auth.py                Registration, login and profile API
    health.py              Service and database health checks
    shop/                  Catalog, cart, orders, reviews, artist insights
    admin/                 Onboarding, moderation and MarketPulse
  static/                  CSS, JavaScript, images and SVG diagrams
  templates/               Jinja2 pages and shared components
docs/
  screenshots/             Application showcase
  technical-diagrams/      Editable Draw.io sources
  API_CONTRACT.md          Endpoint and request documentation
  ARCHITECTURE_AND_TECHNICAL_DESIGN.md
  REQUIREMENTS.md
  PRODUCT_IMAGE_UPLOAD.md
reports/                   Atlas audit snapshot
scripts_admin/             Opt-in shared admin utility
.env.example               Configuration template
requirements.txt           Runtime dependencies
requirements-dev.txt       Development dependencies
```
