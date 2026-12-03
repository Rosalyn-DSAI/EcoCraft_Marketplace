# Business and functional requirements

This document states what EcoCraft must do and the business rules it follows. It does not describe how the code is structured (see [ARCHITECTURE_AND_TECHNICAL_DESIGN.md](ARCHITECTURE_AND_TECHNICAL_DESIGN.md)) or list endpoints (see [API_CONTRACT.md](API_CONTRACT.md)).

## Goal and scope

EcoCraft is a coursework marketplace for sustainable, handmade craft. Visitors browse approved products, customers buy them, and artists sell their own work. Admins approve artists and products.

In scope:
- Public catalog, makers page, and product reviews.
- Customer accounts, profile management, cart, checkout, order history, cancellation of unshipped items, and verified reviews.
- Artist onboarding, product listing, image upload, order fulfilment, and sales insights.
- Admin onboarding review, product moderation, commission management, sustainability verification, and MarketPulse analytics.

Out of scope:
- Real payment processing. Checkout records an order without taking payment.
- Automated carrier integration. Artists enter a tracking ID manually.
- Production hosting.

## Roles

| Role | Who | Main capabilities |
|------|-----|-------------------|
| Visitor | Not signed in | Browse the catalog, view products, reviews, and the public makers directory. Sign-in is required to browse a specific maker's products. |
| Customer | Registered buyer | Manage personal information and cart, check out, view own orders, cancel unshipped items, and review purchased products. |
| Artist | Registered maker | After approval, manage own products, fulfil own order items, and view sales insights. |
| Admin | Team administrator | Review artist onboarding, moderate products, set commission rates and sustainability verification, and view MarketPulse analytics. |

## Artist onboarding

Artists register and then move through these onboarding states. The names match the stored values.

1. `request_received`: registration is complete. Admin requests documents.
2. `waiting_for_documents`: the artist must send the requested documents.
3. `received_documents`: documents are in and under admin review. Admin can request additional information, which returns the artist to `waiting_for_documents`, or approve or reject.
4. `approved`: the artist can sign in and sell.
5. `rejected`: the artist cannot sign in.

Only approved artists can sign in. Any other artist who tries to sign in sees a message that says which onboarding state they are in.

## Functional requirements

### Visitors and customers

- Visitors can browse approved, listed, active products with stock available from approved, active artists. Sold-out products stay hidden.
- Catalog filters: search, category (multiple at once), material, sustainability practice (multiple at once), artist, price range, and sort. Multiple values in one filter match any of them. Category, Materials and Sustainability sections in Shop by can be expanded or collapsed.
- Public registration is restricted to customers and artists. Administrator accounts are created directly in MongoDB through a controlled process.
- Customers can manage their personal information and return to the marketplace using Back to shop.
- Customers add items to a cart with a quantity from 1 to 100 per product.
- Checkout requires a complete shipping address. Totals, artist payout, and commission are calculated by the server.
- Customers can see their order history and cancel an item that the artist has not yet shipped.
- Customers can review a product only after an active item from that product has shipped. Only one active review is allowed per customer, product and order combination. A partial compound unique index enforces uniqueness for documents that meet its filter condition. Only the reviewer can edit or delete their eligible review, subject to record protection rules. Deleting a review removes it from public view.

### Artists

- Artists create products with title, description, price, category, materials, quantity, and optional details, photos, and sustainability information.
- New products wait for admin review before they are listed. A rejected product can be edited and resubmitted.
- Artists cannot change sustainability on a listed product. Admins verify sustainability.
- Artists mark their own order items as shipped by entering a tracking ID. They see only their own items.
- Artists see sales KPIs (sales, commission, payout, and order status) for their own products over a chosen date window.

### Admins

- Admins see the artist onboarding list, filter it by state, and move artists through the states above.
- Admins approve or reject pending products. Approval requires a commission rate. Rejection does not.
- Admins set sustainability verification on a product. This does not change its listing or commission.

- Admins use MarketPulse Growth and Performance to monitor sales, commissions, product and artist performance, and products that may need attention.

## Business rules

- **Commission:** a calculated percentage of each sale allocated to EcoCraft. New products default to 10%. The admin sets the rate when approving a product. Estimated payouts are the item total minus commission. No actual payments or payouts are processed.
- **Shipping-only flow:** there is no payment step. An order is placed when checkout succeeds, and inventory is deducted at successful checkout.
- **Stock:** checkout reduces stock. Cancelling an unshipped item restores it.
- **Order status:** `pending` until items ship, then `partially_shipped` or `shipped`. `cancelled` when every item is cancelled.
- **Reviews:** verified only. The purchase must have shipped.
- **Seed data:** records identified as protected original seed data remain read-only through the application. Moderation and other write operations must respect the existing record protection rules.
