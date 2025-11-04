Designing a FastMCP Server for SAP Commerce with ASM (Assisted Service Module)

Overview

Building an MCP (Model Context Protocol) server for SAP Commerce (Hybris) will allow AI assistants or other applications to interact with e-commerce functionality in a standardized way. FastMCP is a Python framework that simplifies creating such MCP servers, exposing resources (for retrieving data) and tools (for performing actions) to clients. In this design, the MCP server will wrap SAP Commerce’s OCC (Omni Commerce Connect) REST API and ASM (Assisted Service Module) APIs. The goal is to act on behalf of customers using ASM (i.e. an agent can emulate a user session) and ultimately support end-to-end checkout flow (product search to order placement) with a Stripe payment integration (payment will be a future enhancement). This MCP server will hide the complexity of SAP Commerce’s APIs behind simple endpoints, combining multiple underlying calls and masking sensitive details (like credentials) from the consumers of the MCP server.

Architectural Approach

We will use FastMCP 2.0 in Python to implement the server. FastMCP provides an easy way to define an MCP server with minimal boilerplate, turning Python functions into API endpoints (it even auto-generates a FastAPI/OpenAPI interface behind the scenes). The MCP server will run as a standalone service that communicates with SAP Commerce Cloud via REST calls. Internally, we’ll have a module (e.g. sap_commerce_client.py) responsible for making HTTP requests to the OCC and ASM webservices endpoints. The FastMCP server will orchestrate these calls to implement higher-level operations.

Assisted Service Module (ASM): SAP’s ASM allows a support agent to emulate a customer and perform actions on their behalf. We will leverage ASM by having the MCP server log in as an ASM agent and use special endpoints to search for customers and assume their context. This means our server can switch between acting as an anonymous shopper or impersonating a logged-in customer as needed. Only one context is active at a time – when the agent “impersonates” a user, the session behaves as that customer.

OCC (Omni Commerce Connect): This is the REST API for SAP Commerce Cloud which provides all e-commerce operations (product info, cart, checkout, etc.). The MCP server will use OCC endpoints under the hood (e.g. product search, add to cart, etc.), but expose a simplified interface to clients.

Project Structure

We propose organizing the project with clear separation of concerns:

server.py: Initializes the FastMCP server and defines all MCP endpoints (tools/resources). For example, we create a FastMCP("SapCommerceASMServer") instance and decorate functions with @mcp.tool or @mcp.resource as needed.

sap_commerce_client.py: Contains a class or set of functions to call the SAP Commerce OCC and ASM APIs (using requests or an HTTP client). This will handle constructing URLs, adding auth headers (e.g. Basic auth or OAuth token), and parsing responses into Python objects or JSON.

config.py or environment variables: Stores configuration like the base OCC URL, ASM agent credentials (username/password), client IDs for OAuth if needed, etc. This keeps credentials out of code. For security, the ASM agent password will be kept secret and not exposed by the MCP server.

models.py (optional): Define data classes or Pydantic models to represent key data (Product, Cart, Order, etc.), if we want to structure responses.


We will take advantage of FastMCP’s ability to generate an OpenAPI schema for our MCP server, which makes the endpoints discoverable for other apps. The MCP endpoints will be designed to be intuitive and task-oriented (e.g. add_to_cart, place_order), even if they internally call multiple OCC/ASM endpoints. This hides the complexity from the client side.

Authentication and Session Management

SAP Commerce Authentication: The MCP server will authenticate to SAP Commerce using the ASM agent account. This can be done via Basic Auth on each request or by obtaining an OAuth token (the OCC supports OAuth2 password or client-credentials flow). For simplicity, we might start with Basic authentication (sending the agent’s credentials in the header) since the ASM webservices allow Basic auth. In a production scenario, we could use OAuth2: for example, obtaining a token with the “asagent” user’s credentials and reusing it until expiry.

When the MCP server starts, it can perform a login (if using OAuth) or simply be ready to attach Basic auth on every call. We will encapsulate this in our sap_commerce_client. All subsequent calls to OCC or ASM endpoints will include the necessary auth header (Basic or Bearer token). The agent user must be part of the asagentgroup in SAP Commerce to have permissions for ASM actions (search customers, bind cart, etc.).

MCP Server Authentication (External): We must also protect our MCP server’s endpoints since they allow powerful operations (like impersonating customers). FastMCP supports enterprise authentication integrations (Google, Auth0, etc.) out-of-the-box. We can require that clients (external applications) supply an API key or JWT to connect. For example, we might integrate Auth0 or use FastMCP’s built-in token auth so only authorized services (like our front-end or AI agent) can call the MCP endpoints. This ensures the MCP server isn’t publicly open.

The MCP server will maintain state such as the current cart and whether a customer is being impersonated. This could be done by storing a session object in memory keyed per client connection (if multiple clients connect, each could have their own session/cart). FastMCP is async and can handle multiple sessions; we might use context or an in-memory store for carts. Initially, we can also simplify by allowing one session at a time (assuming a single client) – but designing for multiple sessions (each with their own cart and context) would be better if this MCP will serve many users.

Customer Impersonation via ASM

One of the core features is enabling Assisted Service Mode to act on behalf of users. The MCP server will provide tools to search and select a customer for impersonation:

Customer Search Endpoint: A tool like search_customer(query: str) -> List[Customer] will let the agent find a user by email or name. Under the hood, this will call the ASM customers search API. For example, it can GET the /customers/search endpoint with the email as a query parameter. The ASM API returns a paginated list of matching customers. We’ll extract the relevant fields (e.g. customer ID/UID, name, email) and return them. If we want auto-complete suggestions as the user types, ASM also has /customers/autocomplete – but for our server, a simple search that requires a full email might suffice.

Select/Impersonate Customer Endpoint: Once the correct customer is identified (say by their unique ID or email), the MCP server can impersonate that customer’s session. We will implement a tool impersonate_customer(customer_id: str) -> str (or use email as input, performing search then impersonation). Internally, this uses the ASM bind cart functionality. If we already have an anonymous cart in progress, we bind it to the given customer. The ASM webservice provides a POST /bind-cart for this purpose. We will call /assistedservicewebservices/bind-cart?cartId={guid}&customerId={customer_id}&baseSite={siteId}. On success, the anonymous cart is now attached to the customer’s account (meaning the user becomes the owner of that cart). The endpoint returns 200 OK with a response (the Swagger spec suggests it returns a string, possibly a cart identifier). After this, our session in MCP is effectively “logged in as” that user – subsequent OCC calls can be made under the context of the customer.

Implementation detail: After binding, some OCC calls might require using the customer’s identifier. For example, when adding items to cart or placing order, we may need to call the endpoints as /users/{customerId}/... instead of anonymous. Since our agent credentials are still used for auth, we assume the ASM agent is allowed to perform those calls now that the cart is bound (ASM likely elevates permissions for that cart). If needed, another approach could be generating an OAuth token for the user, but SAP’s ASM is meant to avoid needing the user’s password. We will rely on the agent session to continue performing actions on the now-customer cart.

Reverting to Anonymous: We should also consider an endpoint to end impersonation (stop acting as the user). This could simply mean clearing the current customer context in our MCP server (and possibly letting the agent resume or start a new anonymous cart). The ASM UI allows the agent to “End Session” for the customer. In our case, we might implement end_impersonation() to drop the customer context (the agent remains logged in, but without an active customer). Any new actions would then apply to an anonymous session or a new cart.


Product Catalog Resources

The MCP server will expose read-only resources for product info, so that clients (or an AI assistant) can retrieve product details or search the catalog:

Product Search: A resource endpoint like search_products(query: str) -> List[Product] can call OCC’s product search API. SAP Commerce OCC typically provides an API such as GET /{baseSite}/products/search?query={keywords} to search products. We could support simple keyword search and return a list of products (with fields like code, name, price). For a more guided approach (since an AI might not browse arbitrary product lists), we could also allow searching by product code or retrieving products by category if needed. Initially, focusing on basic search by name or code is fine.

Get Product Details: A resource get_product(product_code: str) -> Product will fetch a specific product’s details (name, description, price, stock, etc.). This would call GET /{baseSite}/products/{product_code} (OCC provides product detail by code). The returned data can be pared down to what's necessary. This helps the agent or AI confirm item details before adding to cart.


These resources are read-only and can be used by the MCP client (e.g. an AI) to decide what to add to the cart or present options to a user. By defining them as FastMCP resources, they could be pre-loaded into the LLM’s context if needed for reasoning.

Cart Management Tools

The MCP server will manage a shopping cart for each session. We will create tools to manipulate the cart:

Create or Retrieve Cart: We might have an implicit creation of a cart when needed. For example, when the first item is added, if no cart exists yet, we call OCC to create one. OCC allows creating an anonymous cart with POST /users/anonymous/carts (for guest) or POST /users/{customerId}/carts for a logged-in user. We can also simply use the “latest cart” concept: OCC lets you use cartId = current for the currently active cart in session. We might simplify by maintaining a current_cart_id in our session state instead of calling create explicitly; calling add_to_cart could check if current_cart_id exists, otherwise create a new cart via the API.

Add to Cart: A tool add_to_cart(product_code: str, quantity: int) -> Cart will add a given product to the cart. Under the hood:

If we are in anonymous mode (no user selected), we call POST /{baseSite}/users/anonymous/carts/{cartId}/entries with the product and quantity. The {cartId} for an anonymous cart is the cart’s GUID (returned when the cart was created). OCC requires special handling for anonymous cart entries: typically, you include a prettyPrint=false and perhaps an X-Anonymous header. However, using Basic auth as an ASM agent might implicitly create a session that can hold an anonymous cart. We will parse the response (which returns details of the cart or the new entry).

If we are impersonating a customer, we call POST /{baseSite}/users/{customerId}/carts/{cartId}/entries. Here, {cartId} could be the cart code (for logged in users, carts have a code) or current if the customer has an active cart in session. Since we bound an anonymous cart to the user via ASM, we might continue using the GUID or get a new cart ID. We’ll handle this accordingly (for example, after bind, do a GET on /users/{customerId}/carts/current to fetch the now-associated cart and use its id).


This function will return an updated cart summary (e.g. total items, total price) to the caller.

Remove from Cart / Update Quantity: We can provide a tool update_cart_entry(entry_number: int, quantity: int) -> Cart (setting quantity to 0 would effectively remove the item). OCC provides PUT /users/{uid}/carts/{cartId}/entries/{entryNumber} to update quantity, or DELETE .../entries/{entryNumber} to remove. We’ll use those as needed. The client may not need to specify cartId if we track the current cart in session.

View Cart: A resource get_cart() -> Cart can retrieve the current cart’s details. This calls GET /{baseSite}/users/{userId}/carts/{cartId}. We can use userId = anonymous and cartId = GUID for guest, or userId = customer’s id and cartId = current for logged-in. The response gives line items, totals, etc. (We might simplify the output for the AI or client by including only relevant info like item names, quantities, total price.)


Throughout cart operations, the MCP server ensures the ASM agent credentials are used for authorization, so the underlying calls are permitted. The ASM agent (in asagentgroup) should have rights to manage carts and products.

Checkout and Order Placement Tools

After building the cart, the MCP server provides tools to complete the checkout process:

Set Delivery Address: We’ll offer a tool like set_delivery_address(address: Address) -> Cart to assign a shipping address to the current cart. The Address can include fields like first name, last name, line1, city, postal code, country, etc. Under the hood, we call the OCC endpoint to create/assign an address to the cart. OCC defines POST /{baseSite}/users/{userId}/carts/{cartId}/addresses/delivery which *“Creates an address and assigns it to the cart as the delivery address.”*. We will POST the provided address data in JSON. On success, the cart now has a delivery address.

If the user being impersonated already has saved addresses, an enhancement could be to allow selecting an existing address. For now, we can assume the agent will input the necessary address info (perhaps the customer provides it or it's on file). The OCC call will accept a one-time address for checkout.


Set Delivery Method: A tool set_delivery_mode(mode_code: str) -> Cart will set the shipping method (e.g. standard, express). OCC uses PUT /{baseSite}/users/{userId}/carts/{cartId}/deliverymode to set the mode by code. We might first retrieve available delivery modes via GET .../deliverymodes to know the code (we can provide a resource get_delivery_modes() if needed, or accept a known code from the client).

Assign Email for Guest Checkout: If no user was impersonated (guest checkout scenario), one critical step is to assign the purchaser’s email to the cart. OCC requires that an email is set on an anonymous cart for checkout, which is done via PUT /users/anonymous/carts/{cartId}/email. We can call this if we are checking out as a guest. Our MCP tool might integrate this into place_order for guests, or provide a separate set_guest_email(email) tool. Given our design, we do ask the client for an email (UID) at some point. If the email belongs to a registered user and they didn’t want to log in, we could still just set it as guest email (so they get confirmation). Note: If the user email was provided but not found in customer search, we might proceed with guest checkout using that email (not creating an account).

Place Order: Finally, the MCP server will expose a place_order(payment_token: str = None) -> Order tool. This is the culmination of the process: it will call the OCC place order endpoint, and return order details (like an order code/number). In OCC, placing an order is done by POSTing to /{baseSite}/users/{userId}/orders with a cart reference. According to SAP’s API, this call *“authorizes the cart and places the order”*. We will call POST /.../orders?cartId={cartId} (with userId = actual user or ‘anonymous’ as appropriate) and expect a 201 Created with an Order DTO. The MCP server will extract key order info (order ID, status, etc.) and return it.

Payment Integration: In a real scenario, before placing the order, we must handle payment. If integrating Stripe, the typical flow would be: our front-end or client uses Stripe’s API to get a payment token or Payment Intent confirmation for the cart total, then our MCP server would take that token and either (a) call a custom OCC payment endpoint or (b) use it to create a PaymentInfo on the cart. SAP Commerce has the concept of PaymentDetails on a cart (credit card info, etc.), which would normally be created via OCC before placing order. For now, we will leave payment as a TODO – possibly we mark the order as COD (cash on delivery) or use a dummy payment method to allow order creation. The payment_token parameter in place_order is a placeholder for later integration. When we design the Stripe integration, we might add a tool like create_stripe_payment(cart_total) -> payment_token that interacts with Stripe’s API, or expect the client to provide a Stripe PaymentIntent ID that we verify. This part will be refined in the future.

Once place_order succeeds, the order confirmation (order code and summary) is returned. The cart is emptied or converted to an order, and the shopping process can start anew if needed.


Endpoint Summary for the MCP Server

To clarify, here are the key endpoints (MCP tools/resources) the server will expose and their functions:

Authentication/Session (internal): (If needed) login_agent() – logs in the ASM agent (could be done at startup, not an exposed API). Ensures we have auth to call SAP.

Customer/ASM:

search_customer(email_or_name: str) -> List[CustomerSummary] – Tool: Find customers by email/name via ASM.

impersonate_customer(customer_id: str) -> str – Tool: Impersonate a customer (bind current cart to this user). Returns confirmation or new cart ID.

end_impersonation() -> str – Tool: End customer impersonation (revert to anonymous context).


Products:

search_products(query: str) -> List[Product] – Resource: Search products by keyword (using OCC product search).

get_product(code: str) -> Product – Resource: Get details of a specific product by code.


Cart:

add_to_cart(product_code: str, qty: int) -> Cart – Tool: Add an item to cart (creates cart if none).

update_cart_entry(entry_number: int, qty: int) -> Cart – Tool: Update quantity (or remove if qty=0) of a cart entry.

get_cart() -> Cart – Resource: View current cart (items, totals, etc.).


Checkout:

set_delivery_address(address: Address) -> Cart – Tool: Add shipping address to cart.

set_delivery_mode(mode: str) -> Cart – Tool: Select shipping method.

set_guest_email(email: str) -> Cart – Tool: Assign email to cart for guest checkout. (May be called if no user account was selected.)

place_order(payment_token: str = None) -> OrderConfirmation – Tool: Place the order (finalize checkout).



(We will document that certain sequences of calls are expected: e.g. address must be set before placing order, etc. FastMCP allows defining prompt templates or guidance, which we could use to guide an AI agent through these steps.)

Security and Considerations

All interactions with SAP Commerce happen server-side within our MCP service, so the client never sees the ASM credentials or directly calls OCC. This protects sensitive data and complexity. The MCP endpoints will ensure any required parameters are provided (validations on inputs using FastMCP’s schema from type hints). We also must ensure that an impersonation action is audited or controlled – acting on behalf of a user is powerful. Only certain roles should be allowed to call impersonate_customer, hence securing the MCP server with authentication is critical. The ASM functionality itself will ensure the agent can only impersonate if they have asagentgroup rights.

Error handling: The MCP server should handle common errors from SAP Commerce gracefully. For example, if a product code is invalid or out of stock, or if an email is not found during search, the MCP tool should return a friendly error message or code (which could be relayed to the user or handled by the client app). FastMCP tools can raise exceptions that get conveyed to the LLM or caller in a controlled manner.

Combine and Mask: The design combines multiple SAP calls into singular operations. For instance, place_order may implicitly call the email assignment for guest, or do the final authorization. The MCP server might also combine customer search + bind into a single higher-level tool if desired (e.g. one call that takes an email and handles finding or creating user then binding cart). We will likely keep them separate for flexibility, but an AI agent could be instructed to call them in order. All low-level details (cart GUIDs, customer IDs, etc.) are masked from the client; the client deals with simple identifiers or none at all. For example, the client doesn’t need to know the cart GUID – the MCP server can track it internally.

Future Integration: Stripe Payment

We have left the payment integration as a TODO, but here’s how we plan to integrate Stripe later: We will introduce a new tool like initiate_payment() that creates a Stripe Payment Intent for the current cart total. This could return a client secret that a front-end can use to authenticate the payment. After the user completes payment on the Stripe side (e.g. 3DS authentication), Stripe will return a confirmation token, which our client can pass into place_order(payment_token). The MCP server would then verify the payment (possibly via Stripe webhook or API call to ensure the PaymentIntent is succeeded) and then place the order in SAP Commerce. Alternatively, if we want SAP Commerce to directly handle payment info, we might use Stripe just to tokenize card data and then create a PaymentDetails on the cart (via OCC endpoint) before placing order. SAP Commerce has APIs for adding credit card details to a cart (often requiring a PCI compliant setup or integration with payment service providers). Given that a full payment integration can be complex, we will design it later; the current MCP server will assume either a pay-later scenario or use a dummy payment method to allow order placement.


---

By following this design, we leverage SAP Commerce’s robust OCC and ASM capabilities while presenting a simplified, secure interface through FastMCP. The MCP server will enable other applications or AI agents to carry out end-to-end e-commerce transactions (from product discovery to order placement) on SAP Commerce Cloud, without exposing them to the intricacies of the underlying APIs. This design ensures a clear separation of concerns, security of user data, and flexibility for future enhancements like Stripe payment integration.

Sources:

SAP Commerce Assisted Service Module overview and features

ASM Webservices endpoint to bind an anonymous cart to a customer (for impersonation)

ASM Webservices endpoint for customer search by query (email/name)

OCC endpoint for assigning an email to an anonymous cart (guest checkout)

OCC endpoint for placing an order from a cart (order creation)

OCC endpoint for adding a delivery address to cart

FastMCP documentation on MCP servers for tools and resources