
/* =========================================
   GENFIT - PREMIUM CONNECTED CART SYSTEM
   Multi-Colour + Size-wise Stock
   Right Side Drawer + Packing Animation
========================================= */

"use strict";

const GENFIT_CART_KEY = "genfitCart";

// =========================================
// CART STORAGE
// =========================================

function getCart() {
    try {
        const savedCart = JSON.parse(localStorage.getItem(GENFIT_CART_KEY));

        if (!Array.isArray(savedCart)) return [];

        return savedCart.filter(item =>
            item && item.id !== undefined && item.id !== null
        );
    } catch (error) {
        console.error("GenFit cart read error:", error);
        return [];
    }
}

function saveCart(cart) {
    try {
        localStorage.setItem(GENFIT_CART_KEY, JSON.stringify(cart));

        updateCartCount();
        renderMiniCart();

        window.dispatchEvent(new CustomEvent("genfit:cart-updated"));

        return true;
    } catch (error) {
        console.error("GenFit cart save error:", error);
        showToast("Unable to save your bag. Please check browser storage.");
        return false;
    }
}

// =========================================
// CART COUNT
// =========================================

function updateCartCount() {
    const cart = getCart();

    const count = cart.reduce((total, item) => {
        return total + Math.max(0, Number(item.quantity) || 0);
    }, 0);

    [
        document.getElementById("cart-count"),
        document.getElementById("floating-cart-count"),
        document.getElementById("gf-drawer-count"),
        document.getElementById("gf-floating-cart-count-pop")
    ].forEach(element => {
        if (!element) return;

        element.textContent =
            element.id === "gf-drawer-count"
                ? "(" + count + ")"
                : count;

        element.setAttribute("aria-label", count + " items in bag");
    });
}

// =========================================
// PREMIUM CART CSS
// =========================================

(function addCartStyles() {
    if (document.getElementById("gf-cart-styles")) return;

    const style = document.createElement("style");
    style.id = "gf-cart-styles";

    style.textContent = `

    @keyframes gf-pop {
        0% { transform: scale(1); }
        35% { transform: scale(1.22); }
        65% { transform: scale(.92); }
        100% { transform: scale(1); }
    }

    @keyframes gf-float-bounce {
        0%, 100% { transform: translateY(0); }
        35% { transform: translateY(-9px); }
        65% { transform: translateY(2px); }
    }

    @keyframes gf-toast-in {
        from { opacity: 0; transform: translate(-50%, 15px); }
        to { opacity: 1; transform: translate(-50%, 0); }
    }

    @keyframes gf-spin {
        to { transform: rotate(360deg); }
    }

    .gf-cart-animated { animation: gf-pop .55s ease; }
    .gf-floating-animated { animation: gf-float-bounce .55s ease; }

    .gf-success-animation {
        background: #465B45 !important;
        color: white !important;
        transform: scale(1.04);
    }

    .gf-buy-loading {
        opacity: .75;
        pointer-events: none;
    }

    .gf-spinner {
        display: inline-block;
        width: 14px;
        height: 14px;
        border: 2px solid #ffffff80;
        border-top-color: white;
        border-radius: 50%;
        animation: gf-spin .7s linear infinite;
        vertical-align: middle;
        margin-right: 8px;
    }

    #gf-toast {
        position: fixed;
        bottom: 90px;
        left: 50%;
        transform: translateX(-50%);
        background: #465B45;
        color: white;
        padding: 14px 22px;
        border-radius: 30px;
        z-index: 999999;
        font-size: 14px;
        box-shadow: 0 5px 20px #0003;
        display: none;
        max-width: 90%;
        text-align: center;
    }

    #gf-toast.show {
        display: block;
        animation: gf-toast-in .3s ease;
    }

    .gf-cart-backdrop {
        position: fixed;
        inset: 0;
        background: rgba(20, 28, 20, .48);
        backdrop-filter: blur(3px);
        z-index: 99990;
        opacity: 0;
        visibility: hidden;
        transition: opacity .35s ease, visibility .35s ease;
    }

    .gf-cart-backdrop.is-visible {
        opacity: 1;
        visibility: visible;
    }

    .gf-cart-drawer {
        position: fixed;
        top: 0;
        right: 0;
        width: min(460px, 100%);
        height: 100dvh;
        background: #FAF9F3;
        z-index: 99991;
        display: flex;
        flex-direction: column;
        box-shadow: -15px 0 55px rgba(0,0,0,.15);
        transform: translateX(105%);
        visibility: hidden;
        transition: transform .45s cubic-bezier(.22,1,.36,1),
                    visibility .45s;
        overflow: hidden;
        color: #465B45;
    }

    .gf-cart-drawer.is-open {
        transform: translateX(0);
        visibility: visible;
    }

    body.gf-cart-open { overflow: hidden; }

    .gf-cart-drawer-header {
        padding: 27px 27px 21px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        border-bottom: 1px solid #E3EBDD;
        flex-shrink: 0;
    }

    .gf-cart-drawer-header .eyebrow {
        font-size: 10px;
        letter-spacing: 2px;
        margin-bottom: 7px;
        color: #8A9C83;
    }

    .gf-cart-drawer-header h2 {
        font-size: 25px;
        font-family: 'Playfair Display', Georgia, serif;
        color: #465B45;
        margin: 0;
    }

    #gf-drawer-count {
        font-size: 15px;
        font-family: 'DM Sans', sans-serif;
        color: #8A9C83;
    }

    .gf-cart-close {
        width: 42px;
        height: 42px;
        border: 1px solid #DCE6D7;
        border-radius: 50%;
        background: transparent;
        color: #465B45;
        font-size: 27px;
        cursor: pointer;
        transition: .25s ease;
    }

    .gf-cart-close:hover {
        background: #465B45;
        color: white;
        transform: rotate(90deg);
    }

    .gf-cart-drawer-items {
        flex: 1;
        overflow-y: auto;
        padding: 15px 25px;
        min-height: 0;
    }

    .gf-drawer-item {
        display: grid;
        grid-template-columns: 88px 1fr;
        gap: 15px;
        padding: 17px 0;
        border-bottom: 1px solid #E3EBDD;
        animation: gf-item-in .35s ease;
    }

    @keyframes gf-item-in {
        from { opacity: 0; transform: translateX(20px); }
        to { opacity: 1; transform: translateX(0); }
    }

    .gf-drawer-item img {
        width: 88px;
        height: 110px;
        object-fit: cover;
        border-radius: 8px;
        background: #E3EBDD;
    }

    .gf-drawer-item-info {
        min-width: 0;
        display: flex;
        flex-direction: column;
        align-items: flex-start;
    }

    .gf-drawer-item-info h3 {
        font-size: 14px;
        font-weight: 700;
        line-height: 1.4;
        margin: 2px 0 6px;
        color: #465B45;
    }

    .gf-drawer-item-info .gf-item-size {
        font-size: 12px;
        color: #899783;
        margin-bottom: 6px;
    }

    .gf-drawer-item-info .gf-item-price {
        font-size: 14px;
        font-weight: 700;
        color: #465B45;
    }

    .gf-drawer-item-bottom {
        width: 100%;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-top: auto;
        padding-top: 9px;
        gap: 8px;
    }

    .gf-quantity-control {
        display: flex;
        align-items: center;
        border: 1px solid #DCE6D7;
        border-radius: 30px;
        overflow: hidden;
    }

    .gf-quantity-control button {
        border: 0;
        background: transparent;
        color: #465B45;
        width: 29px;
        height: 27px;
        cursor: pointer;
        font-size: 16px;
    }

    .gf-quantity-control button:hover { background: #E3EBDD; }

    .gf-quantity-control button:disabled {
        opacity: .35;
        cursor: not-allowed;
    }

    .gf-quantity-control span {
        min-width: 22px;
        text-align: center;
        font-size: 12px;
        font-weight: 700;
    }

    .gf-drawer-remove {
        background: transparent;
        border: 0;
        color: #A17B70;
        font-size: 11px;
        text-decoration: underline;
        cursor: pointer;
    }

    .gf-drawer-empty {
        min-height: 320px;
        height: 100%;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 25px;
    }

    .gf-empty-bag-icon {
        width: 75px;
        height: 75px;
        border: 1px solid #C5D8C0;
        border-radius: 50%;
        display: grid;
        place-items: center;
        font-size: 38px;
        color: #71876B;
        margin-bottom: 20px;
    }

    .gf-drawer-empty h3 {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 23px;
        margin-bottom: 8px;
    }

    .gf-drawer-empty p {
        font-size: 13px;
        color: #899783;
        margin-bottom: 20px;
    }

    .gf-drawer-empty button {
        padding: 13px 23px;
        border: 0;
        background: #465B45;
        color: white;
        border-radius: 30px;
        cursor: pointer;
    }

    .gf-cart-drawer-footer {
        padding: 20px 27px 24px;
        border-top: 1px solid #E3EBDD;
        background: #FAF9F3;
        flex-shrink: 0;
    }

    .gf-drawer-subtotal {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 15px;
        font-weight: 600;
    }

    .gf-drawer-subtotal strong {
        font-size: 21px;
        color: #465B45;
    }

    .gf-cart-drawer-footer > p {
        color: #929B8D;
        font-size: 11px;
        margin: 8px 0 17px;
    }

    .gf-drawer-checkout {
        width: 100%;
        min-height: 52px;
        padding: 15px 18px;
        background: #465B45;
        color: white !important;
        display: flex;
        justify-content: space-between;
        align-items: center;
        text-decoration: none;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 1px;
        border-radius: 5px;
        transition: .25s ease;
    }

    .gf-drawer-checkout:hover {
        background: #344833;
        transform: translateY(-2px);
    }

    .gf-view-full-cart {
        display: block;
        text-align: center;
        margin-top: 14px;
        color: #647B60 !important;
        font-size: 12px;
        text-decoration: underline;
    }

    .gf-packing-animation {
        display: none;
        position: fixed;
        inset: 0;
        z-index: 99995;
        background: rgba(250,249,243,.97);
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
    }

    .gf-packing-animation.is-active { display: flex; }

    .gf-packing-box {
        width: 155px;
        height: 125px;
        position: relative;
        margin-bottom: 32px;
        animation: gf-box-bounce 1.2s ease-in-out infinite;
    }

    .gf-packing-box::before {
        content: "";
        position: absolute;
        left: 8px;
        bottom: 0;
        width: 139px;
        height: 92px;
        background: #A4B99A;
        border-radius: 5px 5px 12px 12px;
        box-shadow: 0 16px 30px #465B4520;
    }

    .gf-packing-box::after {
        content: "";
        position: absolute;
        top: 25px;
        left: 8px;
        width: 139px;
        height: 20px;
        background: #C5D8C0;
        border-radius: 5px;
        transform-origin: top;
        animation: gf-box-close 1.5s ease-in-out infinite;
    }

    .gf-packing-tissue {
        position: absolute;
        z-index: 2;
        left: 38px;
        top: 8px;
        width: 80px;
        height: 70px;
        background: #FAF9F3;
        clip-path: polygon(0 0,100% 0,85% 100%,50% 72%,15% 100%);
        animation: gf-tissue-move 1.5s ease-in-out infinite;
    }

    .gf-packing-product {
        position: absolute;
        z-index: 3;
        left: 54px;
        top: 20px;
        width: 48px;
        height: 50px;
        background: #465B45;
        border-radius: 6px;
        animation: gf-product-pack 1.5s ease-in-out infinite;
    }

    .gf-packing-flap {
        position: absolute;
        z-index: 4;
        left: 8px;
        top: 26px;
        width: 139px;
        height: 16px;
        background: #71876B;
        border-radius: 4px;
        transform-origin: top;
        animation: gf-flap-close 1.5s ease-in-out infinite;
    }

    @keyframes gf-box-bounce {
        0%, 100% { transform: translateY(0) rotate(0); }
        50% { transform: translateY(-9px) rotate(-2deg); }
    }

    @keyframes gf-box-close {
        0%, 35% { transform: rotateX(0); }
        65%, 100% { transform: rotateX(65deg); }
    }

    @keyframes gf-tissue-move {
        0%, 30% { transform: translateY(-12px); opacity: 0; }
        55%, 100% { transform: translateY(0); opacity: 1; }
    }

    @keyframes gf-product-pack {
        0% { transform: translateY(-42px) scale(.7); opacity: 0; }
        40% { transform: translateY(-15px) scale(1); opacity: 1; }
        70%, 100% { transform: translateY(20px) scale(.85); opacity: .2; }
    }

    @keyframes gf-flap-close {
        0%, 60% { transform: rotateX(0); }
        85%, 100% { transform: rotateX(65deg); }
    }

    .gf-packing-title {
        font-family: 'Playfair Display', Georgia, serif;
        color: #465B45;
        font-size: 25px;
        margin-bottom: 8px;
    }

    .gf-packing-animation > span {
        color: #899783;
        font-size: 13px;
    }

    .gf-floating-cart { display: none !important; }

    #gf-floating-cart-pop {
        position: fixed;
        right: 25px;
        bottom: 115px;
        width: 76px;
        height: 76px;
        border: none;
        border-radius: 24px;
        background: #465B45;
        color: #FFFFFF;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        z-index: 99980;
        opacity: 0;
        visibility: hidden;
        transform: scale(.5);
        box-shadow: 0 12px 30px rgba(36, 58, 35, .25);
        transition: opacity .3s ease, visibility .3s ease;
    }

    #gf-floating-cart-pop.is-visible {
        opacity: 1;
        visibility: visible;
        transform: scale(1);
        animation: gf-bag-appear .65s cubic-bezier(.18,.89,.32,1.28);
    }

    #gf-floating-cart-pop:hover,
    #gf-floating-cart-pop:focus,
    #gf-floating-cart-pop:active {
        background: #465B45;
        color: #FFFFFF;
    }

    #gf-floating-cart-pop svg {
        width: 37px;
        height: 37px;
        stroke: #FFFFFF;
        fill: none;
        stroke-width: 1.8;
        stroke-linecap: round;
        stroke-linejoin: round;
    }

    #gf-floating-cart-count-pop {
        position: absolute;
        top: -7px;
        right: -7px;
        min-width: 27px;
        height: 27px;
        padding: 0 6px;
        border-radius: 50px;
        background: #C5D8C0;
        color: #263B28;
        border: 2px solid #FAF9F3;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        font-weight: 800;
    }

    @keyframes gf-bag-appear {
        0% { transform: scale(.3) translateX(50px); opacity: 0; }
        65% { transform: scale(1.15) translateX(0); opacity: 1; }
        85% { transform: scale(.94); }
        100% { transform: scale(1); opacity: 1; }
    }

    @media(max-width: 600px) {
        #gf-floating-cart-pop {
            width: 68px;
            height: 68px;
            right: 17px;
            bottom: 95px;
            border-radius: 21px;
        }

        #gf-floating-cart-pop svg {
            width: 33px;
            height: 33px;
        }

        .gf-cart-drawer { width: 100%; }

        .gf-cart-drawer-header { padding: 20px; }
        .gf-cart-drawer-items { padding: 10px 18px; }
        .gf-cart-drawer-footer { padding: 17px 20px 20px; }

        .gf-drawer-item {
            grid-template-columns: 78px 1fr;
        }

        .gf-drawer-item img {
            width: 78px;
            height: 100px;
        }
    }

    @media(prefers-reduced-motion: reduce) {
        .gf-cart-drawer,
        .gf-cart-backdrop,
        .gf-cart-animated,
        .gf-floating-animated,
        .gf-packing-box,
        .gf-packing-product,
        .gf-packing-tissue,
        .gf-packing-flap,
        .gf-packing-box::after {
            animation: none !important;
            transition: none !important;
        }
    }

    `;

    document.head.appendChild(style);
})();

// =========================================
// TOAST
// =========================================

let toastTimer = null;

function showToast(message) {
    let toast = document.getElementById("gf-toast");

    if (!toast) {
        toast = document.createElement("div");
        toast.id = "gf-toast";
        toast.setAttribute("role", "status");
        toast.setAttribute("aria-live", "polite");
        document.body.appendChild(toast);
    }

    toast.textContent = message;
    toast.classList.remove("show");

    void toast.offsetWidth;
    toast.classList.add("show");

    clearTimeout(toastTimer);

    toastTimer = setTimeout(() => {
        toast.classList.remove("show");
    }, 2500);
}

// =========================================
// CART ICON ANIMATION
// =========================================

function animateCartIcon() {
    [
        document.querySelector(".gf-cart-link"),
        document.querySelector(".gf-floating-cart")
    ].forEach(element => {
        if (!element) return;

        element.classList.remove(
            "gf-cart-animated",
            "gf-floating-animated"
        );

        void element.offsetWidth;

        element.classList.add("gf-cart-animated");

        if (element.classList.contains("gf-floating-cart")) {
            element.classList.add("gf-floating-animated");
        }
    });
}

// =========================================
// ADD BUTTON ANIMATION
// =========================================

function animateAddButton(button) {
    if (!button) return;

    clearTimeout(button._resetTimer);

    if (!button.dataset.originalHTML) {
        button.dataset.originalHTML = button.innerHTML;
    }

    button.classList.remove("gf-success-animation");

    void button.offsetWidth;

    button.classList.add("gf-success-animation");
    button.innerHTML = "✓ Added to Bag";

    button._resetTimer = setTimeout(() => {
        button.classList.remove("gf-success-animation");
        button.innerHTML = button.dataset.originalHTML;
    }, 1600);
}

// =========================================
// PRODUCT SIZE AND STOCK HELPERS
// =========================================

function hasProductSizes(product) {
    return Array.isArray(product.sizes) && product.sizes.length > 0;
}

function getAvailableStock(product, size = "") {
    if (!product) return 0;

    const sizeStock = product.size_stock || {};

    if (hasProductSizes(product)) {
        if (!size) return 0;

        if (Object.prototype.hasOwnProperty.call(sizeStock, size)) {
            const stock = Number(sizeStock[size]);
            return Number.isFinite(stock) ? Math.max(0, stock) : 0;
        }

        return 0;
    }

    if (
        product.stock !== undefined &&
        product.stock !== null &&
        product.stock !== ""
    ) {
        const stock = Number(product.stock);
        return Number.isFinite(stock) ? Math.max(0, stock) : 0;
    }

    return 999;
}

function getFirstAvailableSize(product) {
    if (!hasProductSizes(product)) return "";

    for (const size of product.sizes) {
        if (getAvailableStock(product, size) > 0) {
            return size;
        }
    }

    return "";
}

// =========================================
// VARIANT IDENTITY
// =========================================

function getVariantKey(product) {
    if (
        product.variant_id !== undefined &&
        product.variant_id !== null &&
        product.variant_id !== ""
    ) {
        return String(product.variant_id);
    }

    return String(product.color || "").trim().toLowerCase();
}

function getCartItemVariantKey(item) {
    if (
        item.variant_id !== undefined &&
        item.variant_id !== null &&
        item.variant_id !== ""
    ) {
        return String(item.variant_id);
    }

    return String(item.color || "").trim().toLowerCase();
}

// =========================================
// PRODUCT PAGE OPTIONS
// =========================================

function getProductOptions() {
    const sizeElement = document.getElementById("product-size");
    const quantityElement = document.getElementById("product-quantity");

    const rawQuantity = quantityElement
        ? Number(quantityElement.value)
        : 1;

    return {
        size: sizeElement ? sizeElement.value : "",
        quantity: Number.isFinite(rawQuantity)
            ? Math.floor(rawQuantity)
            : 1
    };
}

// =========================================
// GET CURRENT PRODUCT DATA
// =========================================

function getCurrentProductData() {
    const addButton = document.querySelector(".add-to-cart");
    const buyButton = document.querySelector(".buy-now");

    try {
        return JSON.parse(
            addButton?.dataset.product ||
            buyButton?.dataset.product ||
            "{}"
        );
    } catch (error) {
        console.error("Product data error:", error);
        return {};
    }
}

// =========================================
// PRODUCT PAGE STOCK MESSAGE
// =========================================

function updateSelectedSizeStock() {
    const sizeElement = document.getElementById("product-size");
    const stockMessage = document.getElementById("stock-message");
    const quantityInput = document.getElementById("product-quantity");

    const addButton = document.querySelector(".add-to-cart");
    const buyButton = document.querySelector(".buy-now");

    if (!sizeElement) return;

    const product = getCurrentProductData();
    const size = sizeElement.value;

    if (!size) {
        if (stockMessage) {
            stockMessage.textContent = "Please select your size.";
            stockMessage.classList.remove("out-stock");
        }

        if (quantityInput) {
            quantityInput.value = 1;
            quantityInput.max = 1;
        }

        if (addButton) addButton.disabled = true;
        if (buyButton) buyButton.disabled = true;

        return;
    }

    const stock = getAvailableStock(product, size);

    if (quantityInput) {
        quantityInput.value = 1;
        quantityInput.max = Math.max(1, stock);
    }

    if (stockMessage) {
        stockMessage.textContent = stock > 0
            ? "✓ " + stock + " pieces available in size " + size
            : "Sorry! Size " + size + " is out of stock.";

        stockMessage.classList.toggle("out-stock", stock < 1);
    }

    if (addButton) addButton.disabled = stock < 1;
    if (buyButton) buyButton.disabled = stock < 1;
}

// =========================================
// PACKING ANIMATION + FLOATING CART
// =========================================

let packingTimer = null;

function showFloatingCartIcon() {
    const floatingButton = document.getElementById(
        "gf-floating-cart-pop"
    );

    if (!floatingButton) return;

    floatingButton.classList.remove("is-visible");

    void floatingButton.offsetWidth;

    floatingButton.classList.add("is-visible");
}

function playPackingAnimation() {
    const animation = document.getElementById(
        "gf-packing-animation"
    );

    if (!animation) {
        showFloatingCartIcon();
        return;
    }

    clearTimeout(packingTimer);

    animation.classList.add("is-active");

    packingTimer = setTimeout(() => {
        animation.classList.remove("is-active");
        showFloatingCartIcon();
    }, 1900);
}

// =========================================
// OPEN / CLOSE MINI CART
// =========================================

function openMiniCart() {
    const drawer = document.getElementById("gf-cart-drawer");
    const backdrop = document.getElementById("gf-cart-backdrop");

    if (!drawer || !backdrop) {
        showToast("Shopping bag is unavailable. Please refresh.");
        return;
    }

    renderMiniCart();

    drawer.classList.add("is-open");
    backdrop.classList.add("is-visible");

    drawer.setAttribute("aria-hidden", "false");
    document.body.classList.add("gf-cart-open");

    const closeButton = document.getElementById("gf-cart-close");

    if (closeButton) {
        setTimeout(() => closeButton.focus(), 100);
    }
}

function closeMiniCart() {
    const drawer = document.getElementById("gf-cart-drawer");
    const backdrop = document.getElementById("gf-cart-backdrop");
    const animation = document.getElementById("gf-packing-animation");

    if (!drawer || !backdrop) return;

    drawer.classList.remove("is-open");
    backdrop.classList.remove("is-visible");

    drawer.setAttribute("aria-hidden", "true");
    document.body.classList.remove("gf-cart-open");

    if (animation) {
        animation.classList.remove("is-active");
    }
}

// =========================================
// CART ITEM DETAILS
// =========================================

function getCartItemDescription(item) {
    const details = [];

    if (item.color) {
        details.push("Colour: " + item.color);
    }

    if (item.size) {
        details.push("Size: " + item.size);
    }

    return details.length ? details.join(" | ") : "Standard";
}

// =========================================
// CART IMAGE PATH
// =========================================

function getCartImageUrl(image) {
    if (!image) {
        return "https://placehold.co/150x180/F5F2EA/465B45?text=GenFit";
    }

    const path = String(image).trim();

    if (/^(https?:\/\/|data:|\/)/i.test(path)) {
        return path;
    }

    if (path.startsWith("static/")) {
        return "/" + path;
    }

    if (path.startsWith("uploads/")) {
        return "/static/" + path;
    }

    return "/static/uploads/" + encodeURIComponent(path);
}

// =========================================
// MINI CART RENDERER
// =========================================

function renderMiniCart() {
    const container = document.getElementById("gf-cart-drawer-items");
    const subtotalElement = document.getElementById("gf-drawer-subtotal");
    const footer = document.querySelector(".gf-cart-drawer-footer");

    if (!container) {
        updateCartCount();
        return;
    }

    const cart = getCart();

    updateCartCount();
    container.innerHTML = "";

    if (cart.length === 0) {
        container.innerHTML = `
            <div class="gf-drawer-empty">
                <span class="gf-empty-bag-icon">♧</span>
                <h3>Your bag is waiting</h3>
                <p>Looks like you haven't added anything yet.</p>
                <button type="button" id="gf-continue-shopping">
                    Continue Shopping
                </button>
            </div>
        `;

        if (subtotalElement) subtotalElement.textContent = "₹0";
        if (footer) footer.style.display = "none";

        return;
    }

    if (footer) footer.style.display = "";

    let total = 0;

    cart.forEach((item, index) => {
        const price = Number(item.price) || 0;
        const quantity = Math.max(1, Number(item.quantity) || 1);
        const itemTotal = price * quantity;
        const stock = Number(item.stock);

        total += itemTotal;

        const row = document.createElement("article");
        row.className = "gf-drawer-item";

        const image = document.createElement("img");
        image.src = getCartImageUrl(item.image);
        image.alt = item.name || "GenFit product";

        image.onerror = function() {
            this.onerror = null;
            this.src = "https://placehold.co/150x180/F5F2EA/465B45?text=GenFit";
        };

        const info = document.createElement("div");
        info.className = "gf-drawer-item-info";

        const name = document.createElement("h3");
        name.textContent = item.name || "GenFit Product";

        const details = document.createElement("p");
        details.className = "gf-item-size";
        details.textContent = getCartItemDescription(item);

        const priceText = document.createElement("p");
        priceText.className = "gf-item-price";
        priceText.textContent = "₹" + itemTotal.toFixed(2);

        const bottom = document.createElement("div");
        bottom.className = "gf-drawer-item-bottom";

        const quantityControl = document.createElement("div");
        quantityControl.className = "gf-quantity-control";

        const minus = document.createElement("button");
        minus.type = "button";
        minus.textContent = "−";
        minus.dataset.cartAction = "decrease";
        minus.dataset.index = index;
        minus.setAttribute("aria-label", "Decrease quantity");

        const quantityText = document.createElement("span");
        quantityText.textContent = quantity;

        const plus = document.createElement("button");
        plus.type = "button";
        plus.textContent = "+";
        plus.dataset.cartAction = "increase";
        plus.dataset.index = index;
        plus.setAttribute("aria-label", "Increase quantity");

        if (Number.isFinite(stock) && quantity >= stock) {
            plus.disabled = true;
        }

        quantityControl.append(minus, quantityText, plus);

        const remove = document.createElement("button");
        remove.type = "button";
        remove.className = "gf-drawer-remove";
        remove.textContent = "Remove";
        remove.dataset.cartAction = "remove";
        remove.dataset.index = index;

        bottom.append(quantityControl, remove);

        info.append(name, details, priceText, bottom);
        row.append(image, info);

        container.appendChild(row);
    });

    if (subtotalElement) {
        subtotalElement.textContent = "₹" + total.toFixed(2);
    }
}

// =========================================
// MINI CART QUANTITY AND REMOVE
// =========================================

function updateMiniCartItem(index, action) {
    const cart = getCart();
    const item = cart[index];

    if (!item) return;

    const quantity = Math.max(1, Number(item.quantity) || 1);
    const stock = Number(item.stock);

    if (action === "increase") {
        if (Number.isFinite(stock) && quantity >= stock) {
            showToast("Available stock limit reached!");
            return;
        }

        item.quantity = quantity + 1;
    }

    if (action === "decrease") {
        if (quantity <= 1) {
            cart.splice(index, 1);
        } else {
            item.quantity = quantity - 1;
        }
    }

    if (action === "remove") {
        cart.splice(index, 1);
        showToast("Product removed from your bag.");
    }

    saveCart(cart);
}

// =========================================
// ADD PRODUCT TO CART
// =========================================

function addToCart(product, button, quantity = 1, size = "") {
    if (!product || product.id === undefined || product.id === null) {
        showToast("Product information is missing.");
        return false;
    }

    quantity = Math.floor(Number(quantity));

    if (!Number.isFinite(quantity) || quantity < 1) {
        showToast("Please select a valid quantity.");
        return false;
    }

    if (hasProductSizes(product) && !size) {
        showToast("Please select a size first.");
        return false;
    }

    const stock = getAvailableStock(product, size);

    if (stock < 1) {
        showToast("Sorry! Selected colour or size is out of stock.");
        return false;
    }

    if (quantity > stock) {
        showToast("Only " + stock + " pieces available.");
        return false;
    }

    const cart = getCart();
    const variantKey = getVariantKey(product);

    // Same product + same colour + same size = same cart item.
    // Different colour or size = separate cart item.

    const existing = cart.find(item =>
        String(item.id) === String(product.id) &&
        getCartItemVariantKey(item) === variantKey &&
        String(item.size || "") === String(size || "")
    );

    if (existing) {
        const currentQuantity = Math.max(
            0,
            Number(existing.quantity) || 0
        );

        if (currentQuantity + quantity > stock) {
            showToast("Only " + stock + " pieces available in this selection.");
            return false;
        }

        existing.quantity = currentQuantity + quantity;
        existing.stock = stock;
        existing.size_stock = product.size_stock || existing.size_stock || {};
        existing.image = product.image || existing.image;
        existing.color = product.color || existing.color || "";
        existing.color_hex = product.color_hex || existing.color_hex || "";
        existing.variant_id = product.variant_id ?? existing.variant_id ?? "";

    } else {
        cart.push({
            id: product.id,

            variant_id: product.variant_id ?? "",

            name: product.name || "GenFit Product",

            price: Number(
                product.selling_price ??
                product.price ??
                0
            ),

            mrp: Number(
                product.mrp ??
                product.original_price ??
                product.price ??
                0
            ),

            discount: Number(product.discount || 0),

            image: product.image || "",

            color: product.color || "",
            color_hex: product.color_hex || "",

            stock: stock,
            quantity: quantity,
            size: size || "",

            sizes: Array.isArray(product.sizes)
                ? product.sizes
                : [],

            size_stock: product.size_stock || {}
        });
    }

    if (!saveCart(cart)) return false;

    updateCartCount();
    animateCartIcon();
    animateAddButton(button);

    showToast("✓ " + (product.name || "Product") + " added to your bag!");

    playPackingAnimation();

    return true;
}

// =========================================
// ADD TO CART BUTTON HANDLER
// =========================================

function handleAddToCart(button) {
    try {
        const product = JSON.parse(button.dataset.product || "{}");
        const options = getProductOptions();

        let selectedSize = options.size;

        const isProductDetailPage =
            Boolean(document.getElementById("product-size"));

        if (
            !isProductDetailPage &&
            hasProductSizes(product) &&
            !selectedSize
        ) {
            selectedSize = getFirstAvailableSize(product);

            if (!selectedSize) {
                showToast("Sorry! This product is out of stock.");
                return;
            }
        }

        addToCart(
            product,
            button,
            options.quantity,
            selectedSize
        );

    } catch (error) {
        console.error("Add to cart error:", error);
        showToast("Unable to add product. Please try again.");
    }
}

// =========================================
// BUY NOW
// =========================================

function handleBuyNow(button) {
    try {
        const product = JSON.parse(button.dataset.product || "{}");
        const options = getProductOptions();

        const added = addToCart(
            product,
            null,
            options.quantity,
            options.size
        );

        if (!added) return;

        const originalHTML = button.innerHTML;

        button.disabled = true;
        button.classList.add("gf-buy-loading");
        button.innerHTML =
            '<span class="gf-spinner"></span> Processing...';

        setTimeout(() => {
            window.location.href = "/cart";
            button.innerHTML = originalHTML;
        }, 650);

    } catch (error) {
        console.error("Buy now error:", error);
        showToast("Unable to process your order.");
    }
}

// =========================================
// CART PAGE DISPLAY SUPPORT
// =========================================

function displayCart() {
    const container = document.getElementById("cart-items");
    const totalElement = document.getElementById("cart-total");

    updateCartCount();

    if (!container || !totalElement) return;

    const cart = getCart();
    let total = 0;

    container.innerHTML = "";

    if (cart.length === 0) {
        container.textContent = "Your shopping cart is empty.";
        totalElement.textContent = "Total: ₹0";
        return;
    }

    cart.forEach((item, index) => {
        const priceValue = Number(item.price) || 0;
        const quantityValue = Number(item.quantity) || 0;
        const subtotal = priceValue * quantityValue;

        total += subtotal;

        const div = document.createElement("div");
        div.className = "cart-item";

        const image = document.createElement("img");
        image.src = getCartImageUrl(item.image);
        image.alt = item.name || "GenFit product";

        image.onerror = function() {
            this.onerror = null;
            this.src = "https://placehold.co/150x180/F5F2EA/465B45?text=GenFit";
        };

        const info = document.createElement("div");
        info.className = "cart-product-info";

        const name = document.createElement("h3");
        name.textContent = item.name || "GenFit Product";

        const price = document.createElement("p");
        price.textContent = "₹" + priceValue + " × " + quantityValue;

        const details = document.createElement("p");
        details.textContent = getCartItemDescription(item);

        const subtotalText = document.createElement("p");
        subtotalText.textContent = "Subtotal: ₹" + subtotal.toFixed(2);

        info.append(name, price, details, subtotalText);

        const minus = document.createElement("button");
        minus.textContent = "-";
        minus.type = "button";
        minus.addEventListener("click", () => changeQuantity(index, -1));

        const plus = document.createElement("button");
        plus.textContent = "+";
        plus.type = "button";
        plus.addEventListener("click", () => changeQuantity(index, 1));

        const stock = Number(item.stock);

        if (Number.isFinite(stock) && quantityValue >= stock) {
            plus.disabled = true;
        }

        const remove = document.createElement("button");
        remove.textContent = "Remove";
        remove.type = "button";
        remove.addEventListener("click", () => removeItem(index));

        div.append(image, info, minus, plus, remove);
        container.appendChild(div);
    });

    totalElement.textContent = "Total: ₹" + total.toFixed(2);
}

// =========================================
// CART PAGE QUANTITY
// =========================================

function changeQuantity(index, change) {
    const cart = getCart();

    if (!cart[index]) return;

    const currentQuantity = Math.max(
        1,
        Number(cart[index].quantity) || 1
    );

    const newQuantity = currentQuantity + change;
    const stock = Number(cart[index].stock);

    if (newQuantity < 1) {
        cart.splice(index, 1);

    } else if (Number.isFinite(stock) && newQuantity > stock) {
        showToast("Available stock limit reached!");
        return;

    } else {
        cart[index].quantity = newQuantity;
    }

    saveCart(cart);
    displayCart();
}

// =========================================
// REMOVE CART ITEM
// =========================================

function removeItem(index) {
    const cart = getCart();

    if (!cart[index]) return;

    cart.splice(index, 1);

    saveCart(cart);
    displayCart();

    showToast("Product removed from your bag.");
}

// =========================================
// CLEAR CART
// =========================================

function clearCart() {
    if (!confirm("Are you sure you want to clear your cart?")) {
        return;
    }

    localStorage.removeItem(GENFIT_CART_KEY);

    displayCart();
    updateCartCount();
    renderMiniCart();

    window.dispatchEvent(new CustomEvent("genfit:cart-updated"));

    showToast("Your bag is now empty.");
}

// =========================================
// CREATE CART DRAWER + FLOATING ICON
// =========================================

function createMiniCartMarkup() {
    if (document.getElementById("gf-cart-drawer")) return;

    const markup = `
        <div class="gf-cart-backdrop" id="gf-cart-backdrop"></div>

        <aside class="gf-cart-drawer"
               id="gf-cart-drawer"
               aria-label="Shopping bag"
               aria-hidden="true">

            <div class="gf-cart-drawer-header">
                <div>
                    <p class="eyebrow">GENFIT COLLECTION</p>
                    <h2>Your Bag <span id="gf-drawer-count">(0)</span></h2>
                </div>

                <button type="button"
                        class="gf-cart-close"
                        id="gf-cart-close"
                        aria-label="Close cart">×</button>
            </div>

            <div class="gf-cart-drawer-items"
                 id="gf-cart-drawer-items">
            </div>

            <div class="gf-cart-drawer-footer">

                <div class="gf-drawer-subtotal">
                    <span>Subtotal</span>
                    <strong id="gf-drawer-subtotal">₹0</strong>
                </div>

                <p>Shipping and taxes calculated at checkout.</p>

                <a href="/checkout" class="gf-drawer-checkout">
                    <span>PROCEED TO CHECKOUT</span>
                    <span>→</span>
                </a>

                <a href="/cart" class="gf-view-full-cart">
                    View Full Shopping Bag
                </a>
            </div>

        </aside>

        <div class="gf-packing-animation"
             id="gf-packing-animation">

            <div class="gf-packing-box">
                <div class="gf-packing-product"></div>
                <div class="gf-packing-tissue"></div>
                <div class="gf-packing-flap"></div>
            </div>

            <h3 class="gf-packing-title">
                Packed with care!
            </h3>

            <span>Your new favourite is in your bag.</span>
        </div>

        <button type="button"
                id="gf-floating-cart-pop"
                aria-label="Open shopping bag"
                title="Your Shopping Bag">

            <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M5 8h14l1 13H4L5 8Z"></path>
                <path d="M9 9V6a3 3 0 0 1 6 0v3"></path>
            </svg>

            <span id="gf-floating-cart-count-pop">0</span>

        </button>
    `;

    document.body.insertAdjacentHTML("beforeend", markup);
}

// =========================================
// INITIALIZE CART DRAWER EVENTS
// =========================================

function initializeMiniCart() {
    const closeButton = document.getElementById("gf-cart-close");
    const backdrop = document.getElementById("gf-cart-backdrop");

    if (closeButton) {
        closeButton.addEventListener("click", closeMiniCart);
    }

    if (backdrop) {
        backdrop.addEventListener("click", closeMiniCart);
    }

    document.querySelectorAll(".gf-cart-link").forEach(link => {
        link.addEventListener("click", function(event) {
            if (!document.getElementById("gf-cart-drawer")) return;

            event.preventDefault();
            openMiniCart();
        });
    });

    const floatingCart = document.getElementById(
        "gf-floating-cart-pop"
    );

    if (floatingCart) {
        floatingCart.addEventListener("click", openMiniCart);
    }

    const container = document.getElementById("gf-cart-drawer-items");

    if (container) {
        container.addEventListener("click", function(event) {
            const actionButton = event.target.closest("[data-cart-action]");

            if (actionButton) {
                const index = Number(actionButton.dataset.index);
                const action = actionButton.dataset.cartAction;

                updateMiniCartItem(index, action);
                return;
            }

            if (event.target.closest("#gf-continue-shopping")) {
                closeMiniCart();
            }
        });
    }

    document.addEventListener("keydown", function(event) {
        if (event.key === "Escape") {
            closeMiniCart();
        }
    });

    renderMiniCart();
}

// =========================================
// INITIALIZE GENFIT CART
// =========================================

function initializeGenFitCart() {
    updateCartCount();
    displayCart();

    createMiniCartMarkup();
    initializeMiniCart();

    if (getCart().length > 0) {
        showFloatingCartIcon();
    }

    // Add to Cart.
    document.addEventListener("click", function(event) {
        const button = event.target.closest(".add-to-cart");

        if (!button) return;

        event.preventDefault();

        if (button.disabled) return;

        handleAddToCart(button);
    });

    // Buy Now.
    document.addEventListener("click", function(event) {
        const button = event.target.closest(".buy-now");

        if (!button) return;

        event.preventDefault();

        if (button.disabled) return;

        handleBuyNow(button);
    });

    // Product details size selection.
    const sizeSelect = document.getElementById("product-size");

    if (sizeSelect) {
        sizeSelect.addEventListener("change", updateSelectedSizeStock);
        updateSelectedSizeStock();
    }

    // Quantity input validation.
    const quantityInput = document.getElementById("product-quantity");

    if (quantityInput) {
        quantityInput.addEventListener("change", function() {
            const product = getCurrentProductData();
            const size = document.getElementById("product-size")?.value || "";
            const stock = getAvailableStock(product, size);

            let quantity = Math.floor(Number(this.value));

            if (!Number.isFinite(quantity) || quantity < 1) {
                quantity = 1;
            }

            if (quantity > stock) {
                quantity = Math.max(1, stock);
                showToast("Only " + stock + " pieces available.");
            }

            this.value = quantity;
        });
    }

    // Clear cart button.
    const clearButton = document.getElementById("clear-cart");

    if (clearButton) {
        clearButton.addEventListener("click", clearCart);
    }

    // Mobile menu.
    const menuToggle = document.querySelector(".gf-menu-toggle");
    const mainNav = document.querySelector(".gf-nav");

    if (menuToggle && mainNav) {
        menuToggle.addEventListener("click", function() {
            const isOpen = mainNav.classList.toggle("is-open");

            menuToggle.setAttribute(
                "aria-expanded",
                String(isOpen)
            );
        });
    }

    // Mobile dropdown.
    document.querySelectorAll(".gf-dropdown-trigger").forEach(trigger => {
        trigger.addEventListener("click", function(event) {
            if (window.matchMedia("(max-width: 700px)").matches) {
                event.preventDefault();

                const dropdown = trigger.closest(".gf-dropdown");

                if (dropdown) dropdown.classList.toggle("open");
            }
        });
    });

    // Sync across browser tabs.
    window.addEventListener("storage", function(event) {
        if (event.key === GENFIT_CART_KEY || event.key === null) {
            updateCartCount();
            displayCart();
            renderMiniCart();
        }
    });

    window.addEventListener("genfit:cart-updated", function() {
        updateCartCount();
        renderMiniCart();
    });

    window.addEventListener("pageshow", function() {
        updateCartCount();
        renderMiniCart();
    });
}

// =========================================
// START CART SYSTEM
// =========================================

if (document.readyState === "loading") {
    document.addEventListener(
        "DOMContentLoaded",
        initializeGenFitCart
    );
} else {
    initializeGenFitCart();
}

// =========================================
// GENFIT WISHLIST SYSTEM
// Guest storage for now; account sync will be
// connected when customer login/backend is ready.
// =========================================

const GENFIT_WISHLIST_KEY = "genfitWishlist";

function getGenFitWishlist() {
    try {
        const saved = JSON.parse(localStorage.getItem(GENFIT_WISHLIST_KEY));
        if (!Array.isArray(saved)) return [];
        return saved.filter(item =>
            item && item.id !== undefined && item.id !== null
        );
    } catch (error) {
        console.error("GenFit wishlist read error:", error);
        return [];
    }
}

function saveGenFitWishlist(wishlist) {
    try {
        localStorage.setItem(GENFIT_WISHLIST_KEY, JSON.stringify(wishlist));
        window.dispatchEvent(new CustomEvent("genfit:wishlist-updated", {
            detail: { wishlist: wishlist }
        }));
        return true;
    } catch (error) {
        console.error("GenFit wishlist save error:", error);
        if (typeof showToast === "function") {
            showToast("Wishlist save nahi ho payi. Browser storage check karein.");
        }
        return false;
    }
}

function getGenFitProductId(product) {
    if (!product || product.id === undefined || product.id === null) return "";
    return String(product.id);
}

function isGenFitProductWishlisted(product) {
    const productId = getGenFitProductId(product);
    if (!productId) return false;
    return getGenFitWishlist().some(item => getGenFitProductId(item) === productId);
}

function getGenFitHeartIcon(isActive) {
    return `
        <svg viewBox="0 0 24 24" width="21" height="21"
             aria-hidden="true" focusable="false"
             fill="${isActive ? '#465B45' : 'none'}"
             stroke="${isActive ? '#465B45' : 'currentColor'}"
             stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
            <path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8l1.1 1.1L12 21l7.8-7.5 1.1-1.1a5.5 5.5 0 0 0-.1-7.8Z"></path>
        </svg>`;
}

function updateGenFitWishlistButtons() {
    document.querySelectorAll(".gf-wishlist-btn").forEach(button => {
        let product;
        try {
            product = JSON.parse(button.getAttribute("data-product") || "{}");
        } catch (error) {
            button.disabled = true;
            console.error("Invalid wishlist product data:", error);
            return;
        }

        const active = isGenFitProductWishlisted(product);
        button.classList.toggle("is-active", active);
        button.setAttribute("aria-pressed", String(active));
        button.setAttribute("aria-label", active ? "Remove from wishlist" : "Add to wishlist");
        button.setAttribute("title", active ? "Remove from wishlist" : "Add to wishlist");
        button.innerHTML = getGenFitHeartIcon(active);
    });
}

function toggleGenFitWishlist(product) {
    const productId = getGenFitProductId(product);
    if (!productId) {
        if (typeof showToast === "function") showToast("Product wishlist mein add nahi ho saka.");
        return;
    }

    const wishlist = getGenFitWishlist();
    const existingIndex = wishlist.findIndex(item => getGenFitProductId(item) === productId);

    if (existingIndex >= 0) {
        wishlist.splice(existingIndex, 1);
        if (!saveGenFitWishlist(wishlist)) return;
        if (typeof showToast === "function") showToast("Removed from wishlist");
    } else {
        wishlist.push(product);
        if (!saveGenFitWishlist(wishlist)) return;
        if (typeof showToast === "function") showToast("Added to wishlist 💚");
    }

    updateGenFitWishlistButtons();
}

(function addGenFitWishlistStyles() {
    if (document.getElementById("gf-wishlist-styles")) return;

    const style = document.createElement("style");
    style.id = "gf-wishlist-styles";
    style.textContent = `
        .gf-wishlist-btn {
            width: 44px;
            min-width: 44px;
            height: 44px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            padding: 0;
            border: 1px solid #A4B99A;
            border-radius: 12px;
            color: #465B45;
            background: #FAF9F3;
            cursor: pointer;
            transition: background-color .18s ease, border-color .18s ease;
            flex: 0 0 auto;
        }
        .gf-wishlist-btn:hover {
            background: #E3EBDD;
            border-color: #465B45;
        }
        .gf-wishlist-btn.is-active {
            color: #465B45;
            background: #E3EBDD;
            border-color: #A4B99A;
        }
        .gf-wishlist-btn svg { display: block; }
        .gf-wishlist-btn:focus-visible {
            outline: 2px solid #465B45;
            outline-offset: 3px;
        }
        @media (prefers-reduced-motion: reduce) {
            .gf-wishlist-btn { transition: none; }
        }
    `;
    document.head.appendChild(style);
})();

function initializeGenFitWishlist() {
    updateGenFitWishlistButtons();

    // Event delegation supports product cards rendered after page load.
    document.addEventListener("click", function(event) {
        const button = event.target.closest(".gf-wishlist-btn");
        if (!button) return;

        event.preventDefault();
        event.stopPropagation();

        let product;
        try {
            product = JSON.parse(button.getAttribute("data-product") || "{}");
        } catch (error) {
            console.error("Invalid wishlist product data:", error);
            if (typeof showToast === "function") showToast("Product details load nahi ho paye.");
            return;
        }

        toggleGenFitWishlist(product);
    });

    // Keep the heart state in sync if the same site is open in another tab.
    window.addEventListener("storage", function(event) {
        if (event.key === GENFIT_WISHLIST_KEY || event.key === null) {
            updateGenFitWishlistButtons();
        }
    });

    window.addEventListener("genfit:wishlist-updated", updateGenFitWishlistButtons);
    window.addEventListener("pageshow", updateGenFitWishlistButtons);
}

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initializeGenFitWishlist);
} else {
    initializeGenFitWishlist();
}

