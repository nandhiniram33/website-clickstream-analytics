const products = window.SWEET_PARADISE_PRODUCTS || [];
const categories = window.SWEET_PARADISE_CATEGORIES || [];
const imageUrl = (name) => `/static/images/${name}`;

let userId = localStorage.getItem("sweet_paradise_user_id");
if (!userId) {
    userId = "U" + (crypto.randomUUID ? crypto.randomUUID() : Date.now());
    localStorage.setItem("sweet_paradise_user_id", userId);
}

let cart = JSON.parse(localStorage.getItem("sweet_paradise_cart_v1") || "[]");
let orders = JSON.parse(localStorage.getItem("sweet_paradise_orders_v1") || "[]");
let activeCategory = "All Sweets";
let searchTimer = null;
let checkoutDraft = {};
let demoPaymentMethod = "COD";
let couponCode = "";

function saveCart() {
    localStorage.setItem("sweet_paradise_cart_v1", JSON.stringify(cart));
    updateCartCount();
}

function updateCartCount() {
    const count = cart.reduce((sum, item) => sum + item.quantity, 0);
    document.getElementById("cartCount").textContent = count;
}

function sendEvent(eventType, details = {}, showMessage = false) {
    const eventData = {
        user_id: userId,
        event: eventType,
        page: location.pathname.replace("/", "") || "home",
        product: details.product || null,
        price: details.price ?? null,
        quantity: details.quantity ?? 1,
        order_id: details.order_id || null,
        search_term: details.search_term || null,
        category: details.category || null,
        payment_method: details.payment_method || null,
    };
    fetch("/track", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(eventData),
    }).catch(() => {
        if (showMessage) showToast("Activity could not reach Kafka.");
    });
}

function showToast(text) {
    const toast = document.getElementById("toast");
    toast.textContent = text;
    toast.classList.add("visible");
    clearTimeout(toast.timer);
    toast.timer = setTimeout(() => toast.classList.remove("visible"), 2800);
}

function formatPrice(value) {
    return `₹${Number(value).toLocaleString("en-IN")}`;
}

function goHome() {
    history.pushState({}, "", "/");
    renderHome();
}

function showOrders() {
    history.pushState({}, "", "/orders");
    renderOrders();
}

function openCart() {
    renderCart();
    document.getElementById("cartDrawer").classList.add("open");
    document.getElementById("cartDrawer").setAttribute("aria-hidden", "false");
}

function closeCart() {
    document.getElementById("cartDrawer").classList.remove("open");
    document.getElementById("cartDrawer").setAttribute("aria-hidden", "true");
}

function findProduct(productId) {
    return products.find((product) => product.id === productId);
}

function addToCart(productId, quantity = 1) {
    const product = findProduct(productId);
    if (!product) return;
    const existing = cart.find((item) => item.id === productId);
    if (existing) existing.quantity += quantity;
    else cart.push({...product, quantity});
    saveCart();
    sendEvent("add_to_cart", {product: product.name, price: product.price, quantity});
    showToast(`${product.name} added to cart`);
    if (document.getElementById("cartDrawer").classList.contains("open")) renderCart();
}

function removeFromCart(productId) {
    const product = findProduct(productId);
    cart = cart.filter((item) => item.id !== productId);
    saveCart();
    if (product) sendEvent("remove_from_cart", {product: product.name, price: product.price, quantity: 1});
    renderCart();
}

function changeQuantity(productId, change) {
    const item = cart.find((entry) => entry.id === productId);
    if (!item) return;
    item.quantity += change;
    if (item.quantity <= 0) {
        removeFromCart(productId);
        return;
    }
    saveCart();
    renderCart();
}

function getTotals() {
    const subtotal = cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
    const delivery = subtotal === 0 ? 0 : subtotal >= 1000 ? 0 : 60;
    let discount = 0;
    if (couponCode === "SWEET10") discount = subtotal * 0.10;
    if (couponCode === "WELCOME20") discount = subtotal * 0.20;
    discount = Math.round(discount);
    return {subtotal, delivery, discount, total: subtotal + delivery - discount};
}

function applyCoupon(code) {
    couponCode = ["SWEET10", "WELCOME20"].includes(code.trim().toUpperCase())
        ? code.trim().toUpperCase()
        : "";
    showToast(couponCode ? `${couponCode} coupon applied` : "Invalid demo coupon");
    renderCart();
}

function buyNow(productId) {
    addToCart(productId, 1);
    closeProductModal();
    startCheckout();
}

function openProduct(productId) {
    const product = findProduct(productId);
    if (!product) return;
    sendEvent("product_view", {product: product.name, price: product.price});
    const related = products.filter((item) => item.category === product.category && item.id !== product.id).slice(0, 4);
    document.getElementById("productModalContent").innerHTML = `
        <div class="product-detail">
            <div class="detail-image"><img src="${imageUrl(product.image)}" alt="${product.name}"></div>
            <div class="detail-copy">
                <p class="detail-category">${product.category}</p>
                <h2>${product.name}</h2>
                <p class="detail-price">${formatPrice(product.price)}</p>
                <p>${product.description}</p>
                <div class="quantity-row">
                    <span>Quantity</span>
                    <div class="quantity-control">
                        <button type="button" onclick="changeDetailQuantity(-1)">−</button>
                        <span id="detailQuantity">1</span>
                        <button type="button" onclick="changeDetailQuantity(1)">+</button>
                    </div>
                </div>
                <div class="detail-actions">
                    <button class="button secondary-button" type="button" onclick="addDetailToCart('${product.id}')">Add to Cart</button>
                    <button class="button primary-button" type="button" onclick="buyDetailNow('${product.id}')">Buy Now</button>
                </div>
            </div>
        </div>
        ${related.length ? `<div class="related"><h3>Related sweets</h3><div class="related-grid">${related.map(productCard).join("")}</div></div>` : ""}
    `;
    document.getElementById("productModal").classList.add("open");
    document.getElementById("productModal").setAttribute("aria-hidden", "false");
}

function closeProductModal() {
    document.getElementById("productModal").classList.remove("open");
    document.getElementById("productModal").setAttribute("aria-hidden", "true");
}

function changeDetailQuantity(change) {
    const quantity = document.getElementById("detailQuantity");
    quantity.textContent = Math.max(1, Number(quantity.textContent) + change);
}

function addDetailToCart(productId) {
    addToCart(productId, Number(document.getElementById("detailQuantity").textContent));
}

function buyDetailNow(productId) {
    const quantity = Number(document.getElementById("detailQuantity").textContent);
    addToCart(productId, quantity);
    closeProductModal();
    startCheckout();
}

function productCard(product) {
    return `
        <article class="product-card">
            <button class="product-image" type="button" onclick="openProduct('${product.id}')">
                <img src="${imageUrl(product.image)}" alt="${product.name}">
            </button>
            <div class="product-info">
                <p class="product-category">${product.category}</p>
                <button class="product-name" type="button" onclick="openProduct('${product.id}')">${product.name}</button>
                <p class="product-description">${product.description}</p>
                <div class="product-bottom">
                    <strong>${formatPrice(product.price)}</strong>
                    <div class="card-actions">
                        <button class="icon-button" type="button" onclick="openProduct('${product.id}')" title="View product">View</button>
                        <button class="add-button" type="button" onclick="addToCart('${product.id}')">Add</button>
                    </div>
                </div>
            </div>
        </article>
    `;
}

function renderHome() {
    const app = document.getElementById("app");
    app.innerHTML = `
        <section class="hero-banner">
            <div class="hero-copy">
                <p class="hero-kicker">Celebrations begin with sweetness</p>
                <h1>India’s finest sweets,<br><em>made for every moment</em></h1>
                <p>Discover traditional favourites and premium mithai, thoughtfully packed for you.</p>
                <button class="button primary-button" type="button" onclick="document.getElementById('collection').scrollIntoView({behavior:'smooth'})">Explore collection</button>
            </div>
            <div class="hero-visual">
                <div class="hero-plate">
                    <img src="${imageUrl("gulab-jamun.svg")}" alt="Gulab Jamun">
                    <span class="hero-badge">Freshly<br>prepared</span>
                </div>
            </div>
        </section>
        <section id="collection" class="collection">
            <div class="collection-heading">
                <div><p class="eyebrow">Handpicked for you</p><h2>Explore our sweets</h2></div>
                <span id="resultCount">${products.length} sweets</span>
            </div>
            <div id="categoryFilters" class="category-filters">
                ${categories.map((category) => `<button type="button" class="${category === activeCategory ? "active" : ""}" onclick="filterCategory('${category}')">${category}</button>`).join("")}
            </div>
            <div id="productGrid" class="product-grid"></div>
        </section>
    `;
    filterCategory(activeCategory, false);
}

function filterCategory(category, track = true) {
    activeCategory = category;
    document.querySelectorAll("#categoryFilters button").forEach((button) => {
        button.classList.toggle("active", button.textContent === category);
    });
    if (track) sendEvent("category_filter", {category});
    applyFilters();
}

function applyFilters() {
    const search = (document.getElementById("searchInput")?.value || "").trim().toLowerCase();
    const filtered = products.filter((product) => {
        const categoryMatch = activeCategory === "All Sweets" || product.category === activeCategory;
        const searchMatch = !search || `${product.name} ${product.description} ${product.category}`.toLowerCase().includes(search);
        return categoryMatch && searchMatch;
    });
    document.getElementById("resultCount").textContent = `${filtered.length} sweet${filtered.length === 1 ? "" : "s"}`;
    document.getElementById("productGrid").innerHTML = filtered.length
        ? filtered.map(productCard).join("")
        : `<div class="empty-results"><h3>No sweets found</h3><p>Try another name or category.</p></div>`;
}

function renderCart() {
    const content = document.getElementById("cartContent");
    if (!cart.length) {
        content.innerHTML = `
            <div class="drawer-header"><h2>Your Cart</h2><button type="button" onclick="closeCart()">×</button></div>
            <div class="empty-cart"><div class="empty-bag">Bag</div><h3>Your cart is empty</h3><p>Add some delicious sweets to begin.</p><button class="button primary-button" type="button" onclick="closeCart();goHome()">Continue Shopping</button></div>
        `;
        return;
    }
    const totals = getTotals();
    content.innerHTML = `
        <div class="drawer-header"><h2>Your Cart <span>(${cart.reduce((sum,item)=>sum+item.quantity,0)} items)</span></h2><button type="button" onclick="closeCart()">×</button></div>
        <div class="cart-items">
            ${cart.map((item) => `
                <article class="cart-item">
                    <img src="${imageUrl(item.image)}" alt="${item.name}">
                    <div class="cart-item-copy"><h3>${item.name}</h3><p>${formatPrice(item.price)}</p>
                        <div class="quantity-control small"><button type="button" onclick="changeQuantity('${item.id}',-1)">−</button><span>${item.quantity}</span><button type="button" onclick="changeQuantity('${item.id}',1)">+</button></div>
                    </div>
                    <button class="remove-button" type="button" onclick="removeFromCart('${item.id}')">Remove</button>
                </article>
            `).join("")}
        </div>
        <div class="cart-footer">
            <div class="coupon-row"><input id="couponInput" value="${couponCode}" placeholder="Demo coupon"><button type="button" onclick="applyCoupon(document.getElementById('couponInput').value)">Apply</button></div>
            <div class="totals"><p><span>Subtotal</span><strong>${formatPrice(totals.subtotal)}</strong></p><p><span>Delivery</span><strong>${totals.delivery ? formatPrice(totals.delivery) : "Free"}</strong></p><p><span>Discount</span><strong>${formatPrice(totals.discount)}</strong></p><p class="grand-total"><span>Total</span><strong>${formatPrice(totals.total)}</strong></p></div>
            <button class="button primary-button full-button" type="button" onclick="closeCart();startCheckout()">Proceed to Checkout</button>
            <button class="text-button" type="button" onclick="closeCart();goHome()">Continue Shopping</button>
        </div>
    `;
}

function startCheckout() {
    if (!cart.length) {
        openCart();
        return;
    }
    history.pushState({}, "", "/checkout");
    sendEvent("checkout_started", {});
    renderCheckout();
}

function orderSummaryHtml() {
    const totals = getTotals();
    return `
        <div class="order-summary">
            <h3>Order Summary</h3>
            ${cart.map((item) => `
                <div class="summary-item"><img src="${imageUrl(item.image)}" alt="${item.name}"><div><strong>${item.name}</strong><span>Qty ${item.quantity}</span></div><strong>${formatPrice(item.price * item.quantity)}</strong></div>
            `).join("")}
            <div class="totals"><p><span>Subtotal</span><strong>${formatPrice(totals.subtotal)}</strong></p><p><span>Delivery</span><strong>${totals.delivery ? formatPrice(totals.delivery) : "Free"}</strong></p><p><span>Discount</span><strong>−${formatPrice(totals.discount)}</strong></p><p class="grand-total"><span>Payable</span><strong>${formatPrice(totals.total)}</strong></p></div>
        </div>
    `;
}

function renderCheckout() {
    if (!cart.length) {
        history.pushState({}, "", "/");
        renderHome();
        return;
    }
    const app = document.getElementById("app");
    app.innerHTML = `
        <section class="page-shell">
            <div class="stepper"><span class="active">1. Cart</span><span class="active">2. Delivery</span><span>3. Payment</span></div>
            <div class="checkout-layout">
                <form id="checkoutForm" class="checkout-form" novalidate>
                    <div class="form-heading"><p>Delivery details</p><h2>Where should we deliver?</h2></div>
                    <div class="form-grid">
                        <label>Full name<input name="name" required minlength="2" placeholder="Demo Customer" value="${checkoutDraft.name || ""}"></label>
                        <label>Email address<input name="email" type="email" required placeholder="demo@example.com" value="${checkoutDraft.email || ""}"></label>
                        <label>Phone number<input name="phone" type="tel" required pattern="[0-9]{10}" placeholder="9876543210" value="${checkoutDraft.phone || ""}"></label>
                        <label>PIN code<input name="pin" required pattern="[0-9]{6}" placeholder="600001" value="${checkoutDraft.pin || ""}"></label>
                        <label class="full-field">Delivery address<textarea name="address" required minlength="8" placeholder="Sample address, building and street">${checkoutDraft.address || ""}</textarea></label>
                        <label>City<input name="city" required placeholder="Chennai" value="${checkoutDraft.city || ""}"></label>
                        <label>State<input name="state" required placeholder="Tamil Nadu" value="${checkoutDraft.state || ""}"></label>
                    </div>
                    <p class="demo-note">Use sample/demo information only. These details are saved only in this browser.</p>
                    <button class="button primary-button full-button" type="submit">Continue to Payment</button>
                </form>
                ${orderSummaryHtml()}
            </div>
        </section>
    `;
    document.getElementById("checkoutForm").addEventListener("submit", submitCheckout);
}

function submitCheckout(event) {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.checkValidity()) {
        form.reportValidity();
        showToast("Please complete the required delivery fields.");
        return;
    }
    const data = new FormData(form);
    checkoutDraft = Object.fromEntries(data.entries());
    history.pushState({}, "", "/payment");
    renderPayment();
}

function renderPayment() {
    if (!cart.length) {
        goHome();
        return;
    }
    const app = document.getElementById("app");
    app.innerHTML = `
        <section class="page-shell">
            <div class="stepper"><span class="active">1. Cart</span><span class="active">2. Delivery</span><span class="active">3. Payment</span></div>
            <div class="checkout-layout">
                <section class="payment-panel">
                    <div class="form-heading"><p>Demo payment</p><h2>Select a payment option</h2></div>
                    <div class="payment-options">
                        ${[
                            ["COD","Cash on Delivery","Pay the demo order amount at delivery"],
                            ["UPI","UPI demo","Scan a clearly labelled demo QR"],
                            ["CARD","Debit/Credit Card demo","Use dummy details only"],
                            ["NETBANKING","Net Banking demo","Choose a simulated bank screen"],
                        ].map(([value,title,description]) => `
                            <label class="payment-option ${demoPaymentMethod === value ? "active" : ""}">
                                <input type="radio" name="paymentMethod" value="${value}" ${demoPaymentMethod === value ? "checked" : ""} onchange="selectPaymentMethod('${value}')">
                                <span><strong>${title}</strong><small>${description}</small></span>
                            </label>
                        `).join("")}
                    </div>
                    <div id="paymentInterface"></div>
                    <button id="simulatePaymentButton" class="button primary-button full-button" type="button" onclick="simulatePayment()">Simulate Payment</button>
                    <p class="demo-note">This is a simulation only. No real payment is processed and no actual card or bank credentials are stored or transmitted.</p>
                </section>
                ${orderSummaryHtml()}
            </div>
        </section>
    `;
    renderPaymentInterface();
}

function selectPaymentMethod(method) {
    demoPaymentMethod = method;
    document.querySelectorAll(".payment-option").forEach((option) => {
        option.classList.toggle("active", option.querySelector("input").value === method);
    });
    sendEvent("payment_method_selected", {payment_method: method});
    renderPaymentInterface();
}

function renderPaymentInterface() {
    const interface = document.getElementById("paymentInterface");
    if (!interface) return;
    if (demoPaymentMethod === "COD") {
        interface.innerHTML = `<div class="payment-interface cod"><strong>Cash on Delivery Selected</strong><p>Illustrative order only; no cash or payment is collected now.</p></div>`;
    } else if (demoPaymentMethod === "UPI") {
        interface.innerHTML = `<div class="payment-interface upi"><div class="demo-qr"><span>DEMO QR</span></div><div><strong>UPI Demo QR</strong><p>Sample UPI ID: demo@sample</p><small>Do not enter or scan real payment details.</small></div></div>`;
    } else if (demoPaymentMethod === "CARD") {
        interface.innerHTML = `<div class="payment-interface card-form"><label>Dummy card number<input inputmode="numeric" value="4111 1111 1111 1111" readonly></label><div><label>Dummy expiry<input value="12/30" readonly></label><label>Dummy CVV<input value="123" readonly></label></div></div>`;
    } else {
        interface.innerHTML = `<div class="payment-interface netbanking"><strong>Demo Net Banking</strong><button type="button">Bank A (Demo)</button><button type="button">Bank B (Demo)</button></div>`;
    }
}

function simulatePayment() {
    const totals = getTotals();
    if (demoPaymentMethod === "COD") {
        completeDemoOrder("Cash on Delivery Selected");
        return;
    }
    const forceFailure = new URLSearchParams(location.search).get("payment") === "fail";
    if (forceFailure || Math.random() < 0.12) {
        showToast("Demo payment failed. Please try again.");
        const interface = document.getElementById("paymentInterface");
        if (interface) interface.insertAdjacentHTML("beforeend", `<p class="payment-error">Demo Payment Failed — no real payment was attempted.</p>`);
        return;
    }
    completeDemoOrder("Demo Payment Successful");
}

function generateOrderId() {
    const random = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now())).replace(/-/g,"").slice(0,8).toUpperCase();
    return `SP${random}`;
}

function completeDemoOrder(paymentStatus) {
    const totals = getTotals();
    const orderId = generateOrderId();
    const order = {
        id: orderId,
        date: new Date().toISOString(),
        items: cart.map((item) => ({id:item.id,name:item.name,price:item.price,quantity:item.quantity,image:item.image})),
        subtotal: totals.subtotal,
        delivery: totals.delivery,
        discount: totals.discount,
        total: totals.total,
        paymentMethod: demoPaymentMethod === "COD" ? "Cash on Delivery" : demoPaymentMethod === "UPI" ? "UPI Demo" : demoPaymentMethod === "CARD" ? "Debit/Credit Card Demo" : "Net Banking Demo",
        paymentStatus,
        address: {...checkoutDraft},
        status: "Confirmed",
    };
    orders.unshift(order);
    localStorage.setItem("sweet_paradise_orders_v1", JSON.stringify(orders));

    order.items.forEach((item) => {
        sendEvent("purchase", {product:item.name, price:item.price, quantity:item.quantity, order_id:orderId});
    });
    sendEvent("order_confirmed", {order_id:orderId, price:order.total, quantity:order.items.reduce((sum,item)=>sum+item.quantity,0)});

    cart = [];
    saveCart();
    couponCode = "";
    history.pushState({}, "", "/confirmation");
    renderConfirmation(order);
}

function renderConfirmation(order) {
    if (!order) {
        order = orders[0];
    }
    if (!order) {
        goHome();
        return;
    }
    const address = order.address || {};
    document.getElementById("app").innerHTML = `
        <section class="page-shell confirmation-page">
            <div class="success-mark">✓</div>
            <p class="eyebrow">Demo order confirmed</p>
            <h1>Thank you for your order!</h1>
            <p class="confirmation-status">${order.paymentStatus}</p>
            <div class="confirmation-card">
                <div class="confirmation-top"><div><span>Order ID</span><strong>${order.id}</strong></div><div><span>Illustrative delivery</span><strong>3–5 working days</strong></div></div>
                ${order.items.map((item) => `<div class="summary-item"><img src="${imageUrl(item.image)}" alt="${item.name}"><div><strong>${item.name}</strong><span>Qty ${item.quantity}</span></div><strong>${formatPrice(item.price * item.quantity)}</strong></div>`).join("")}
                <div class="confirmation-details"><div><strong>Deliver to</strong><p>${address.name || "Demo Customer"}<br>${address.address || "Sample address"}<br>${address.city || ""}, ${address.state || ""} ${address.pin || ""}</p></div><div><strong>Payment</strong><p>${order.paymentMethod}<br>${order.paymentStatus}</p></div><div><strong>Order total</strong><p class="confirmation-total">${formatPrice(order.total)}</p></div></div>
            </div>
            <div class="confirmation-actions"><button class="button secondary-button" type="button" onclick="goHome()">Continue Shopping</button><button class="button primary-button" type="button" onclick="showOrders()">View My Orders</button></div>
        </section>
    `;
}

function renderOrders() {
    const app = document.getElementById("app");
    app.innerHTML = `
        <section class="page-shell orders-page">
            <div class="form-heading"><p>Order history</p><h2>My Orders</h2></div>
            ${orders.length ? orders.map((order) => `
                <article class="order-card">
                    <div class="order-card-header"><div><span>Order ID</span><strong>${order.id}</strong></div><div><span>Order date</span><strong>${new Date(order.date).toLocaleDateString("en-IN",{day:"2-digit",month:"short",year:"numeric"})}</strong></div><div><span>Payment</span><strong>${order.paymentMethod}</strong></div><div><span>Total</span><strong>${formatPrice(order.total)}</strong></div></div>
                    <div class="order-products">${order.items.map((item)=>`<div><img src="${imageUrl(item.image)}" alt="${item.name}"><span>${item.name}<small>Qty ${item.quantity}</small></span></div>`).join("")}</div>
                    <div class="order-status"><span>${order.status}</span><strong>${order.paymentStatus}</strong></div>
                </article>
            `).join("") : `<div class="empty-orders"><h3>No demo orders yet</h3><p>Your confirmed demo orders will appear here.</p><button class="button primary-button" type="button" onclick="goHome()">Start Shopping</button></div>`}
        </section>
    `;
}

document.getElementById("searchInput").addEventListener("input", (event) => {
    clearTimeout(searchTimer);
    const term = event.target.value.trim();
    if (location.pathname !== "/") goHome();
    searchTimer = setTimeout(() => {
        applyFilters();
        if (term) sendEvent("search", {search_term: term});
    }, 350);
});

window.addEventListener("popstate", () => {
    routeFromLocation();
});

function routeFromLocation() {
    closeCart();
    closeProductModal();
    const path = location.pathname;
    if (path === "/checkout") renderCheckout();
    else if (path === "/payment") renderPayment();
    else if (path === "/confirmation") renderConfirmation();
    else if (path === "/orders") renderOrders();
    else if (path === "/cart") openCart();
    else renderHome();
}

sendEvent("page_view", {});
updateCartCount();
routeFromLocation();
