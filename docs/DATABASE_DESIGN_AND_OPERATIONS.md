# Database design and operations

[Back to README](../README.md) · [Documentation index](README.md)

## Database design

EcoCraft uses five collections:

| Collection | Main attributes and structures |
| --- | --- |
| `users` | `userID`, `email`, `passwordHash`, `role`, embedded `personalInfo` and artist-specific `artistProfile` |
| `products` | `artistId`, `title`, `price`, `category`, `images`, `materials`, `approvalStatus`, `listProduct`, `active`, `commissionRate`, embedded `inventory` and `sustainability` |
| `cart` | `customerId`, embedded `items` with `productId` and `quantity` |
| `orders` | `customerId`, `orderStatus`, embedded `items`, `productSnapshot`, `shippingAddress` and `totals` |
| `reviews` | `customerId`, `productId`, `orderId`, `rating`, `comment`, `active` |

![Database relationships](../app/static/images/project/technical-diagrams/EcoCraft_Database_Relationships.svg)

- **Embedding:** sustainability, inventory, cart items and order snapshots keep related information together.
- **Referencing:** ObjectId values connect artists, customers, products, orders and reviews. These are logical references, not relational foreign-key constraints.
- **Flexible documents:** role-specific user fields accommodate different account types while application validation and Atlas validators maintain consistency.
- **Historical accuracy:** order items preserve purchase-time product details, unit price, commission and payout amounts, even when the listing changes.
- **Cardinality:** a customer can have zero or one cart and multiple orders; an artist can have multiple products. Orders and products have a many-to-many logical relationship through embedded items.

## Dataset

The initial seeded dataset was replaced with synthetic records created manually through the web application to test marketplace workflows and database interactions.

Administrator accounts were provisioned directly in MongoDB; public registration is restricted to customers and artists.

As of December 3, 2026, the database contains 203 documents across five collections, as verified through MongoDB Atlas.

| users | products | cart | orders | reviews | Total |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 76 | 54 | 1 | 49 | 23 | **203** |

Document counts may change as users interact with the application.

Because the database changes as demo workflows run, obtain a fresh count in `mongosh` connected to the intended database before reporting current totals:

```javascript
for (const name of ["users", "products", "cart", "orders", "reviews"]) {
    print(name + ": " + db.getCollection(name).countDocuments({}));
}
```

## Database operations and integrity

| Operation | Application example | MongoDB method / operator |
| --- | --- | --- |
| Create | Register accounts, submit products, place orders and add reviews | `insert_one()` |
| Read | Retrieve catalog products, carts and order history | `find()`, `find_one()` |
| Update | Change product details, cart quantities, inventory and shipping | `update_one()`, `find_one_and_update()`, `$set`, `$inc` |
| Delete | Remove cart items, clear cart on checkout; retire products and reviews | `$pull`, `delete_one()`, soft deletion using `active: false` |

### Transactional checkout

The checkout route in [`app/routes/shop/orders.py`](../app/routes/shop/orders.py) checks stock and eligibility, conditionally decrements inventory, inserts an order with purchase-time snapshots and clears the cart within one MongoDB transaction. Errors abort the transaction; there is no non-transactional fallback. Eligible cancellations restore stock and recalculate totals. Shipping updates tracking, item and order status without reducing stock again.

Cart updates use optimistic concurrency checks against the cart snapshot. Conflicting updates are rejected rather than silently overwriting newer changes.

### Validation and indexes

Application checks enforce ownership, roles, artist approval, valid prices, quantities and ratings. Monetary fields are stored as BSON Decimal128; commission rates are integer percentages. Atlas-side validators and indexes supplement the application checks and are configured separately in Atlas.

Selected index definitions recorded in the audit snapshot:

| Collection | Index keys | Purpose |
| --- | --- | --- |
| `users` | `userID` (unique), `email` (unique) | Prevent duplicate account identifiers |
| `products` | `artistId`; `listProduct`, `category` | Artist listings and catalog queries |
| `cart` | `customerId` (unique) | At most one cart per customer |
| `orders` | `customerId`; `items.productSnapshot.artistId` | Customer history and artist fulfillment |
| `reviews` | `productId`; `orderId`; `customerId`, `orderId`, `productId` (unique compound) | Related review retrieval and review-per-purchase uniqueness |

The review uniqueness index `uq_review_purchase` was previously observed as partial in Atlas; uniqueness applies only to documents satisfying its filter. The included audit snapshot does not record the partial filter expression. Verify the current index configuration in Atlas rather than assuming this snapshot is exhaustive.
