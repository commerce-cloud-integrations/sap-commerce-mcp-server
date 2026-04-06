# MCP Server Workflows

This document shows the current tool-call sequences for the SAP Commerce MCP server. The primary use case is **an ASM employee acting on behalf of a customer** through OCC-backed MCP tools.

## Session orientation
Before doing commerce work, inspect the session state:

```text
Tool: get_session_status
Returns: base site, current cart, current user, impersonation state
```

This is the fastest way to confirm whether you are operating as anonymous or impersonating a customer.

---

## Workflow 1: Local viability check

Use this when validating a local SAP Commerce runtime.

1. **List base sites**
   ```text
   Tool: basesites.list
   ```

2. **Check OAuth locally**
   Confirm the `.env` OAuth values are correct for the local sample-data setup, then probe the token endpoint directly if needed:
   ```bash
   curl -k -sS \
     -u "$OAUTH_CLIENT_ID:$OAUTH_CLIENT_SECRET" \
     -H 'Content-Type: application/x-www-form-urlencoded' \
     -d "grant_type=password" \
     -d "username=$OAUTH_USERNAME" \
     -d "password=$OAUTH_PASSWORD" \
     -d "scope=${OAUTH_SCOPE:-basic}" \
     "$SAP_BASE_URL/authorizationserver/oauth/token"
   ```

3. **Confirm session state**
   ```text
   Tool: get_session_status
   ```

4. **Search for a customer**
   ```text
   Tool: search_customer
   Parameters:
     - email_or_name: "customer@example.com"
   ```

If any of these fail, treat it as a localhost configuration or SAP data issue first, not a broad product-scope issue.

---

## Workflow 2: ASM employee-assisted shopping

This is the core contract for the repo.

1. **Search for a customer**
   ```text
   Tool: search_customer
   Parameters:
     - email_or_name: "customer@example.com"
   ```

2. **Impersonate the customer**
   ```text
   Tool: impersonate_customer
   Parameters:
     - customer_id: "customer@example.com"
   ```

3. **Check the session**
   ```text
   Tool: get_session_status
   ```

4. **Add products to the cart**
   ```text
   Tool: add_to_cart
   Parameters:
     - product_code: "872912"
     - quantity: 1
   ```

5. **Inspect the cart**
   ```text
   Tool: get_cart
   ```

6. **Set the delivery address**
   ```text
   Tool: set_delivery_address
   ```

7. **Set the delivery mode**
   ```text
   Tool: set_delivery_mode
   ```

8. **Place the order**
   ```text
   Tool: place_order
   ```

9. **End impersonation when done**
   ```text
   Tool: end_impersonation
   ```

### Notes
- The repo should hide cart/user IDs from the caller when possible.
- `search_customer` + `impersonate_customer` are the key ASM steps.
- If the cart already exists, the session should preserve it across the workflow.

---

## Workflow 3: Anonymous checkout

Use this when no customer is being impersonated.

1. **Search products**
   ```text
   Tool: search_products
   ```

2. **Inspect a product**
   ```text
   Tool: get_product
   ```

3. **Create or reuse the cart implicitly**
   ```text
   Tool: add_to_cart
   ```

4. **Set guest email**
   ```text
   Tool: set_guest_email
   ```

5. **Set delivery address and delivery mode**
   ```text
   Tool: set_delivery_address
   Tool: set_delivery_mode
   ```

6. **Place the order**
   ```text
   Tool: place_order
   ```

---

## Workflow 4: Cart management only

1. Add items with `add_to_cart`
2. Inspect with `get_cart`
3. Modify quantities with `update_cart_entry`
4. Remove items with `remove_from_cart`
5. Clear the cart with `clear_cart`

---

## Workflow 5: Discovery / browsing

1. `basesites.list`
2. `catalogs.list`
3. `catalogs.get`
4. `catalogVersions.get`
5. `categories.products`
6. `products.get`
7. `products.stock`
8. `products.stockCount`

Use the low-level discovery tools when the agent needs exact OCC data instead of the higher-level shopping workflow.

---

## Error handling

Common recovery patterns:
- If a customer search fails, confirm the local OAuth / ASM setup first.
- If cart operations fail, inspect `get_session_status` and `get_cart`.
- If a live discovery path fails on a category, choose a stable base site/category instead of assuming the first result will always be valid.
- If `search_customer` or `impersonate_customer` fails locally, probe the OAuth token endpoint with the configured `.env` values to distinguish auth failure from data/state failure.

---

## Tips

1. Use `get_session_status` frequently when the agent may be confused.
2. Prefer high-level tools first; drop to low-level tools only when needed.
3. Keep the base site explicit during first-contact flows if the session is not yet initialized.
4. Treat localhost as the canonical validation target unless a remote tenant is explicitly being tested.
