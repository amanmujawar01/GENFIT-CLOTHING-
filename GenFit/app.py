from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify
)
import json
import re
import secrets
import time
from pathlib import Path
from functools import wraps
import uuid


# =========================================================
# APP CONFIGURATION
# =========================================================

app = Flask(__name__)
app.secret_key = "genfit-demo-secret-change-before-deployment"

BASE_DIR = Path(__file__).resolve().parent

PRODUCTS_FILE = BASE_DIR / "products.json"
SETTINGS_FILE = BASE_DIR / "site_settings.json"
CUSTOMERS_FILE = BASE_DIR / "customers.json"
ORDERS_FILE = BASE_DIR / "orders.json"

UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
ALLOWED_VIDEO_EXTENSIONS = {"mp4", "webm"}
REVIEWS_FILE = BASE_DIR / "reviews.json"
VIDEOS_FILE = BASE_DIR / "videos.json"
VIDEO_UPLOAD_FOLDER = UPLOAD_FOLDER / "videos"
VIDEO_UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
ALLOWED_SIZES = ["S", "M", "L", "XL", "XXL"]

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 125 * 1024 * 1024

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "GenFit@123"

OTP_EXPIRY_SECONDS = 300
OTP_MAX_ATTEMPTS = 5

ORDER_STATUSES = [
    "Payment Pending",
    "Confirmed",
    "Processing",
    "Shipped",
    "Out for Delivery",
    "Delivered",
    "Cancelled"
]

DEFAULT_CATEGORIES = [
    "Premium T-Shirts",
    "Bonkers Corner Men Relaxed Fit Cotton Track",
    "Baggy Slim Fit Pants",
    "Henley T-Shirts"
]


# =========================================================
# GENERAL HELPERS
# =========================================================

def safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def safe_float(value, default=0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def make_variant_id(color):
    value = re.sub(
        r"[^a-z0-9]+",
        "-",
        str(color).strip().lower()
    ).strip("-")

    return value or uuid.uuid4().hex[:10]


def allowed_file(filename):
    return (
        bool(filename)
        and "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def upload_banner_image(file, prefix):
    if not file or not file.filename:
        return None

    if not allowed_file(file.filename):
        return None

    extension = file.filename.rsplit(".", 1)[1].lower()
    filename = f"{prefix}-{uuid.uuid4().hex}.{extension}"

    file.save(UPLOAD_FOLDER / filename)
    return filename


def get_uploaded_images():
    files = request.files.getlist("images")

    return [
        file for file in files
        if file and file.filename.strip()
    ]


def get_next_product_id(products):
    if not products:
        return 1

    return max(
        safe_int(product.get("id", 0))
        for product in products
    ) + 1


def calculate_selling_price(mrp, discount):
    return round(mrp - (mrp * discount / 100), 2)


def calculate_discount(mrp, selling_price):
    if mrp <= 0:
        return 0

    discount = ((mrp - selling_price) / mrp) * 100
    return round(max(0, min(100, discount)), 2)


def get_stock_status(product):
    stock = safe_int(product.get("stock", 0))

    if stock == 0:
        return "Out of Stock"

    if stock <= 5:
        return "Low Stock"

    return "Available"


def get_size_stock_from_form(sizes):
    size_stock = {}

    for size in sizes:
        stock = request.form.get(f"stock_{size}", type=int)

        if stock is None or stock < 0:
            return None

        size_stock[size] = stock

    return size_stock


def save_json_file(file_path, data):
    """Save JSON safely using UTF-8."""
    with open(file_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


# =========================================================
# CUSTOMER STORAGE
# =========================================================

def get_customers():
    try:
        with open(CUSTOMERS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, dict):
            customers = data.get("customers", {})
            return customers if isinstance(customers, dict) else {}

        return {}

    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_customers(customers):
    save_json_file(CUSTOMERS_FILE, {"customers": customers})


def get_current_customer():
    mobile = session.get("customer_mobile")

    if not mobile:
        return None

    customers = get_customers()
    return customers.get(mobile)


def customer_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("customer_mobile"):
            flash("Please login to access your account.")
            return redirect(url_for("customer_login"))

        return function(*args, **kwargs)

    return wrapper


def normalize_mobile(mobile):
    mobile = re.sub(r"\D", "", str(mobile or ""))

    if len(mobile) == 12 and mobile.startswith("91"):
        mobile = mobile[2:]

    if len(mobile) != 10 or not mobile.isdigit():
        return None

    if mobile[0] not in "6789":
        return None

    return mobile


# =========================================================
# ORDER STORAGE
# =========================================================

def get_orders():
    try:
        with open(ORDERS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if isinstance(data, dict):
            orders = data.get("orders", [])
            return orders if isinstance(orders, list) else []

        if isinstance(data, list):
            return data

        return []

    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_orders(orders):
    save_json_file(ORDERS_FILE, {"orders": orders})


def generate_order_id():
    return "GF" + time.strftime("%y%m%d") + uuid.uuid4().hex[:6].upper()


def get_customer_orders(mobile):
    orders = [
        order for order in get_orders()
        if str(order.get("customer_mobile", "")) == str(mobile)
    ]

    return sorted(
        orders,
        key=lambda item: item.get("created_at", ""),
        reverse=True
    )


# =========================================================
# PRODUCT VARIANT HELPERS
# =========================================================

def normalize_product_variants(product):
    """
    Supports old single-colour products and new multi-colour products.
    """

    raw_variants = product.get("variants")

    if isinstance(raw_variants, list) and raw_variants:
        variants = []

        for original in raw_variants:
            if not isinstance(original, dict):
                continue

            variant = dict(original)

            color = str(
                variant.get("color", "")
            ).strip() or "Default"

            images = variant.get("images", [])

            if not isinstance(images, list):
                images = []

            images = [
                str(image).strip()
                for image in images
                if image and str(image).strip()
            ]

            if not images and variant.get("image"):
                images = [variant["image"]]

            sizes = variant.get("sizes", [])

            if not isinstance(sizes, list):
                sizes = []

            sizes = [
                str(size).strip().upper()
                for size in sizes
                if str(size).strip()
            ]

            old_size_stock = variant.get("size_stock", {})

            if not isinstance(old_size_stock, dict):
                old_size_stock = {}

            size_stock = {}

            for size in sizes:
                size_stock[size] = max(
                    0,
                    safe_int(old_size_stock.get(size, 0))
                )

            stock = sum(size_stock.values())

            if not sizes:
                stock = max(0, safe_int(variant.get("stock", 0)))

            variant["id"] = str(
                variant.get("id") or make_variant_id(color)
            )
            variant["color"] = color
            variant["color_hex"] = str(
                variant.get("color_hex", "#A4B99A")
            )
            variant["images"] = images
            variant["image"] = images[0] if images else ""
            variant["sizes"] = sizes
            variant["size_stock"] = size_stock
            variant["stock"] = stock

            variants.append(variant)

        if variants:
            return variants

    color = str(product.get("color", "")).strip() or "Default"

    images = product.get("images", [])

    if not isinstance(images, list):
        images = []

    images = [
        str(image).strip()
        for image in images
        if image and str(image).strip()
    ]

    if not images and product.get("image"):
        images = [product["image"]]

    sizes = product.get("sizes", [])

    if not isinstance(sizes, list):
        sizes = []

    sizes = [
        str(size).strip().upper()
        for size in sizes
        if str(size).strip()
    ]

    old_size_stock = product.get("size_stock", {})

    if not isinstance(old_size_stock, dict):
        old_size_stock = {}

    size_stock = {
        size: max(0, safe_int(old_size_stock.get(size, 0)))
        for size in sizes
    }

    stock = (
        sum(size_stock.values())
        if sizes
        else max(0, safe_int(product.get("stock", 0)))
    )

    return [{
        "id": make_variant_id(color),
        "color": color,
        "color_hex": "#A4B99A",
        "images": images,
        "image": images[0] if images else "",
        "sizes": sizes,
        "size_stock": size_stock,
        "stock": stock
    }]


def sync_product_from_variants(product, variants):
    """
    Stores variants and mirrors the first variant into old fields.
    """

    if not variants:
        return product

    product["variants"] = variants

    first = variants[0]

    product["color"] = first.get("color", "")
    product["images"] = list(first.get("images", []))
    product["image"] = (
        product["images"][0]
        if product["images"]
        else ""
    )
    product["sizes"] = list(first.get("sizes", []))
    product["size_stock"] = dict(first.get("size_stock", {}))

    product["stock"] = sum(
        safe_int(variant.get("stock", 0))
        for variant in variants
    )

    return product


def process_variant_form(raw_json, existing_variants=None):
    """Process multi-colour product form data and image ordering."""

    try:
        submitted = json.loads(raw_json)
    except (TypeError, json.JSONDecodeError):
        return None, "Invalid colour variant data."

    if not isinstance(submitted, list) or not submitted:
        return None, "Please add at least one colour variant."

    existing_variants = existing_variants or []

    existing_by_id = {
        str(variant.get("id", "")): variant
        for variant in existing_variants
    }

    existing_by_color = {
        str(variant.get("color", "")).casefold(): variant
        for variant in existing_variants
    }

    processed = []
    used_ids = set()

    for variant_index, item in enumerate(submitted):

        if not isinstance(item, dict):
            return None, "Invalid colour variant details."

        color = str(item.get("color", "")).strip()

        if not color:
            return None, "Every variant must have a colour name."

        color_hex = str(
            item.get("color_hex", "#A4B99A")
        ).strip()

        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color_hex):
            return None, f"Invalid colour code for {color}."

        sizes = item.get("sizes", [])

        if not isinstance(sizes, list) or not sizes:
            return None, f"Select at least one size for {color}."

        sizes = list(dict.fromkeys(
            str(size).strip().upper()
            for size in sizes
            if str(size).strip()
        ))

        if any(size not in ALLOWED_SIZES for size in sizes):
            return None, f"Invalid size selected for {color}."

        raw_stock = item.get("size_stock", {})

        if not isinstance(raw_stock, dict):
            return None, f"Invalid stock details for {color}."

        size_stock = {}

        for size in sizes:
            stock_value = raw_stock.get(size)

            if (
                isinstance(stock_value, bool)
                or not str(stock_value).isdigit()
            ):
                return None, f"Enter valid stock for {color} - {size}."

            size_stock[size] = int(stock_value)

        image_descriptors = item.get("images", [])

        if not isinstance(image_descriptors, list):
            return None, f"Invalid image list for {color}."

        if not image_descriptors:
            return None, f"Upload at least one image for {color}."

        variant_id = str(
            item.get("id") or make_variant_id(color)
        ).strip()

        if variant_id in used_ids:
            variant_id = f"{variant_id}-{uuid.uuid4().hex[:6]}"

        used_ids.add(variant_id)

        old_variant = (
            existing_by_id.get(variant_id)
            or existing_by_color.get(color.casefold())
        )

        old_images = (
            old_variant.get("images", [])
            if old_variant
            else []
        )

        if not isinstance(old_images, list):
            old_images = []

        processed.append({
            "id": variant_id,
            "color": color,
            "color_hex": color_hex,
            "sizes": sizes,
            "size_stock": size_stock,
            "stock": sum(size_stock.values()),
            "images": [],
            "_image_descriptors": image_descriptors,
            "_old_images": old_images,
            "_variant_index": variant_index
        })

    for variant in processed:

        variant_index = variant["_variant_index"]

        uploaded_files = request.files.getlist(
            f"variant_{variant_index}_images"
        )

        clean_files = [
            file for file in uploaded_files
            if file and file.filename.strip()
        ]

        if any(
            not allowed_file(file.filename)
            for file in clean_files
        ):
            return None, (
                f"Only PNG, JPG, JPEG and WEBP images are allowed "
                f"for {variant['color']}."
            )

        ordered_images = []

        for descriptor in variant["_image_descriptors"]:

            if not isinstance(descriptor, dict):
                return None, "Invalid image ordering data."

            image_type = descriptor.get("type")

            if image_type == "existing":

                filename = str(
                    descriptor.get("filename", "")
                ).strip()

                if filename not in variant["_old_images"]:
                    return None, "Invalid existing image reference."

                ordered_images.append(filename)

            elif image_type == "new":

                image_index = descriptor.get("index")

                if (
                    isinstance(image_index, bool)
                    or not isinstance(image_index, int)
                    or image_index < 0
                    or image_index >= len(clean_files)
                ):
                    return None, "Invalid new image reference."

                file = clean_files[image_index]
                filename = upload_banner_image(file, "product")

                if not filename:
                    return None, "Unable to upload product images."

                ordered_images.append(filename)

            else:
                return None, "Unknown image type in variant."

        if not ordered_images:
            return None, (
                f"At least one image is required for {variant['color']}."
            )

        variant["images"] = ordered_images
        variant["image"] = ordered_images[0]

        variant.pop("_image_descriptors", None)
        variant.pop("_old_images", None)
        variant.pop("_variant_index", None)

    return processed, None


# =========================================================
# PRODUCTS STORAGE
# =========================================================

def get_products():
    try:
        with open(PRODUCTS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        products = (
            data.get("products", [])
            if isinstance(data, dict)
            else []
        )

        if not isinstance(products, list):
            return []

        for product in products:

            if not isinstance(product, dict):
                continue

            old_price = safe_float(product.get("price", 0))

            product.setdefault("mrp", old_price)
            product.setdefault("discount", 0)

            mrp = safe_float(product.get("mrp", 0))
            discount = max(
                0,
                min(100, safe_float(product.get("discount", 0)))
            )

            product["mrp"] = mrp
            product["discount"] = discount

            selling_price = calculate_selling_price(
                mrp,
                discount
            )

            product["selling_price"] = selling_price
            product["price"] = selling_price

            product.setdefault("rating", 0)
            product.setdefault("review_count", 0)
            product.setdefault("is_new_arrival", False)
            product.setdefault("is_best_seller", False)
            product.setdefault("description", "")
            product.setdefault("gender", "")
            product.setdefault("brand", "")
            product.setdefault("color", "")
            product.setdefault("sizes", [])
            product.setdefault("size_stock", {})
            product.setdefault("images", [])

            variants = normalize_product_variants(product)
            sync_product_from_variants(product, variants)

        return [
            product for product in products
            if isinstance(product, dict)
        ]

    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_products(products):
    save_json_file(PRODUCTS_FILE, {"products": products})


# =========================================================
# WEBSITE SETTINGS
# =========================================================

def get_site_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
            settings = json.load(file)

        return settings if isinstance(settings, dict) else {}

    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_site_settings(settings):
    save_json_file(SETTINGS_FILE, settings)


def read_list_file(path, key):
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
        values = data.get(key, []) if isinstance(data, dict) else []
        return values if isinstance(values, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def get_reviews():
    return read_list_file(REVIEWS_FILE, "reviews")


def save_reviews(reviews):
    save_json_file(REVIEWS_FILE, {"reviews": reviews})


def get_videos():
    return read_list_file(VIDEOS_FILE, "videos")


def save_videos(videos):
    save_json_file(VIDEOS_FILE, {"videos": videos})


def get_hero_slides():
    settings = get_site_settings()
    slides = settings.get("hero_slides", [])
    if isinstance(slides, list) and slides:
        return slides[:4]
    old_banner = settings.get("banner")
    if old_banner:
        return [{"id": "legacy", "image": old_banner,
                 "heading": "WEAR YOUR OWN STYLE.",
                 "description": "Discover premium essentials and modern streetwear designed for everyday confidence and comfort.",
                 "button_text": "SHOP COLLECTION", "product_id": ""}]
    return []


def delete_uploaded_image(filename):
    if not filename:
        return
    safe_name = Path(str(filename)).name
    image_path = UPLOAD_FOLDER / safe_name
    if image_path.is_file():
        image_path.unlink()


def save_hero_slides(slides):
    settings = get_site_settings()
    settings["hero_slides"] = slides[:4]
    if slides:
        settings["banner"] = slides[0].get("image", settings.get("banner", ""))
    save_site_settings(settings)


# =========================================================
# CATEGORY MANAGEMENT
# =========================================================

def get_categories():
    settings = get_site_settings()
    categories = settings.get("categories")

    if not isinstance(categories, list):
        categories = DEFAULT_CATEGORIES.copy()
        settings["categories"] = categories
        save_site_settings(settings)

    clean_categories = []
    seen = set()

    for category_name in categories:

        if not isinstance(category_name, str):
            continue

        category_name = category_name.strip()
        key = category_name.casefold()

        if category_name and key not in seen:
            clean_categories.append(category_name)
            seen.add(key)

    if clean_categories != categories:
        settings["categories"] = clean_categories
        save_site_settings(settings)

    return clean_categories


def save_categories(categories):
    settings = get_site_settings()
    settings["categories"] = categories
    save_site_settings(settings)


def get_category_images():
    settings = get_site_settings()
    images = settings.get("category_images", {})
    return images if isinstance(images, dict) else {}


def save_category_images(images):
    settings = get_site_settings()
    settings["category_images"] = images
    save_site_settings(settings)


def delete_category_image_file(filename):
    if not filename:
        return

    images = get_category_images()

    if filename in images.values():
        return

    safe_filename = Path(filename).name

    if safe_filename != filename:
        return

    image_path = UPLOAD_FOLDER / safe_filename

    if image_path.is_file():
        image_path.unlink()


def category_exists(category_name, categories=None):
    if categories is None:
        categories = get_categories()

    return any(
        item.casefold() == category_name.casefold()
        for item in categories
    )


def get_banner():
    return get_site_settings().get("banner", "default-banner.jpg")


def save_banner(filename):
    settings = get_site_settings()
    settings["banner"] = filename
    save_site_settings(settings)


def get_brand_banner():
    return get_site_settings().get("brand_banner")


def save_brand_banner(filename):
    settings = get_site_settings()
    settings["brand_banner"] = filename
    save_site_settings(settings)


# =========================================================
# ADMIN SECURITY
# =========================================================

def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):

        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))

        return function(*args, **kwargs)

    return wrapper


# =========================================================
# CUSTOMER LOGIN - MOBILE OTP
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def customer_login():

    if session.get("customer_mobile"):
        return redirect(url_for("account"))

    error = None

    if request.method == "POST":

        mobile = normalize_mobile(
            request.form.get("mobile", "")
        )

        if not mobile:
            error = "Please enter a valid 10-digit Indian mobile number."

        else:
            otp = str(secrets.randbelow(900000) + 100000)

            session["pending_mobile"] = mobile
            session["customer_otp"] = otp
            session["otp_created_at"] = time.time()
            session["otp_attempts"] = 0

            flash(
                f"DEMO OTP: {otp} — Enter this code to verify your number."
            )

            return redirect(url_for("verify_otp"))

    return render_template(
        "customer_login.html",
        error=error
    )


@app.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():

    mobile = session.get("pending_mobile")

    if not mobile:
        flash("Please enter your mobile number first.")
        return redirect(url_for("customer_login"))

    if request.method == "POST":

        entered_otp = request.form.get("otp", "").strip()

        created_at = session.get("otp_created_at", 0)
        attempts = safe_int(session.get("otp_attempts", 0))

        if time.time() - created_at > OTP_EXPIRY_SECONDS:
            session.pop("customer_otp", None)
            session.pop("pending_mobile", None)
            session.pop("otp_created_at", None)
            session.pop("otp_attempts", None)

            flash("OTP expired. Please request a new OTP.")
            return redirect(url_for("customer_login"))

        if attempts >= OTP_MAX_ATTEMPTS:
            session.pop("customer_otp", None)
            session.pop("pending_mobile", None)
            session.pop("otp_created_at", None)
            session.pop("otp_attempts", None)

            flash("Too many incorrect attempts. Please login again.")
            return redirect(url_for("customer_login"))

        session["otp_attempts"] = attempts + 1

        if (
            not entered_otp.isdigit()
            or entered_otp != session.get("customer_otp")
        ):
            flash("Incorrect OTP. Please try again.")
            return redirect(url_for("verify_otp"))

        customers = get_customers()

        customer = customers.get(mobile, {
            "mobile": mobile,
            "first_name": "",
            "last_name": "",
            "email": "",
            "address": "",
            "city": "",
            "state": "",
            "pincode": "",
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
        })

        customers[mobile] = customer
        save_customers(customers)

        session.pop("customer_otp", None)
        session.pop("pending_mobile", None)
        session.pop("otp_created_at", None)
        session.pop("otp_attempts", None)

        session["customer_mobile"] = mobile

        flash("Mobile number verified successfully!")

        return redirect(url_for("account"))

    return render_template(
        "verify_otp.html",
        mobile=mobile
    )


@app.route("/resend-otp", methods=["POST"])
def resend_otp():

    mobile = session.get("pending_mobile")

    if not mobile:
        flash("Please enter your mobile number first.")
        return redirect(url_for("customer_login"))

    otp = str(secrets.randbelow(900000) + 100000)

    session["customer_otp"] = otp
    session["otp_created_at"] = time.time()
    session["otp_attempts"] = 0

    flash(
        f"DEMO OTP: {otp} — Enter this code to verify your number."
    )

    return redirect(url_for("verify_otp"))


# =========================================================
# CUSTOMER ACCOUNT / PROFILE
# =========================================================

@app.route("/account", methods=["GET", "POST"])
@customer_required
def account():

    mobile = session.get("customer_mobile")
    customers = get_customers()
    customer = customers.get(mobile)

    if not customer:
        customer = {
            "mobile": mobile,
            "first_name": "",
            "last_name": "",
            "email": "",
            "address": "",
            "city": "",
            "state": "",
            "pincode": ""
        }

    if request.method == "POST":

        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        city = request.form.get("city", "").strip()
        state = request.form.get("state", "").strip()
        pincode = request.form.get("pincode", "").strip()

        if not first_name or not last_name:
            flash("Please enter your first name and last name.")

        elif email and not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        ):
            flash("Please enter a valid email address.")

        elif pincode and not re.fullmatch(r"\d{6}", pincode):
            flash("Please enter a valid 6-digit PIN code.")

        else:
            customer.update({
                "mobile": mobile,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "address": address,
                "city": city,
                "state": state,
                "pincode": pincode
            })

            customers[mobile] = customer
            save_customers(customers)

            flash("Your profile has been updated successfully!")
            return redirect(url_for("account"))

    return render_template(
        "account.html",
        customer=customer,
        orders=get_customer_orders(mobile)
    )


@app.route("/account/logout")
def customer_logout():

    session.pop("customer_mobile", None)
    session.pop("customer_otp", None)
    session.pop("pending_mobile", None)
    session.pop("otp_created_at", None)
    session.pop("otp_attempts", None)

    flash("You have been logged out.")
    return redirect(url_for("home"))


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    products = get_products()

    new_arrivals = [
        product for product in products
        if product.get("is_new_arrival") is True
    ]

    new_arrivals = sorted(
        new_arrivals,
        key=lambda item: safe_int(item.get("id", 0)),
        reverse=True
    )[:6]

    best_sellers = [p for p in products if p.get("is_best_seller") is True][:8]
    reviews = [r for r in get_reviews() if r.get("active", True)]
    videos = get_videos()

    return render_template(
        "index.html",
        new_arrivals=new_arrivals,
        categories=get_categories(),
        category_images=get_category_images(),
        banner_image=get_banner(),
        hero_slides=get_hero_slides(),
        best_sellers=best_sellers,
        customer_reviews=reviews,
        product_videos=videos,
        brand_banner_image=get_brand_banner()
    )


# =========================================================
# CATEGORY
# =========================================================

@app.route("/category")
def category():

    products = get_products()

    gender = request.args.get("gender", "").strip()
    selected_category = request.args.get("type", "").strip()
    search_query = request.args.get("q", "").strip()

    if gender:
        products = [
            product for product in products
            if str(product.get("gender", "")).strip().casefold()
            == gender.casefold()
        ]

    if selected_category:
        products = [
            product for product in products
            if str(product.get("category", "")).strip().casefold()
            == selected_category.casefold()
        ]

    if search_query:
        search_fields = (
            "name", "category", "brand", "description",
            "gender", "color"
        )

        search_words = search_query.casefold().split()
        matching_products = []

        for product in products:

            searchable_text = " ".join(
                str(product.get(field, "") or "")
                for field in search_fields
            ).casefold()

            if all(word in searchable_text for word in search_words):
                matching_products.append(product)

        products = matching_products

    return render_template(
        "category.html",
        products=products,
        categories=get_categories(),
        selected_category=selected_category,
        selected_gender=gender,
        search_query=search_query
    )


# =========================================================
# PRODUCT DETAILS
# =========================================================

@app.route("/product/<int:product_id>")
def product(product_id):

    products = get_products()

    selected_product = next(
        (
            item for item in products
            if safe_int(item.get("id", 0)) == product_id
        ),
        None
    )

    if selected_product is None:
        return "Product Not Found", 404

    return render_template(
        "product.html",
        product=selected_product
    )


# =========================================================
# ABOUT
# =========================================================

@app.route("/about")
def about():
    return render_template("about.html")


# =========================================================
# CONTACT
# =========================================================

@app.route("/contact", methods=["GET", "POST"])
def contact():

    success = None
    error = None

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        subject = request.form.get("subject", "").strip()

        if not all([name, phone, subject]):
            error = "Please fill in all fields."

        elif not (phone.isdigit() and len(phone) == 10):
            error = "Please enter a valid 10-digit mobile number."

        else:
            success = "Thank you! Your message has been submitted."

    return render_template(
        "contact.html",
        success=success,
        error=error
    )


# =========================================================
# WISHLIST
# =========================================================

@app.route("/wishlist")
def wishlist():
    return render_template("wishlist.html")


# =========================================================
# CART
# =========================================================

@app.route("/cart")
def cart():
    return render_template("cart.html")


# =========================================================
# CHECKOUT
# =========================================================

@app.route("/checkout")
def checkout():

    customer = None
    customer_mobile = session.get("customer_mobile")

    if customer_mobile:
        customers = get_customers()
        customer = customers.get(customer_mobile)

    return render_template(
        "checkout.html",
        customer=customer
    )


# =========================================================
# SAVE CHECKOUT ADDRESS TO CUSTOMER PROFILE
# =========================================================

@app.route("/checkout/save-address", methods=["POST"])
def checkout_save_address():

    mobile = session.get("customer_mobile")

    if not mobile:
        return jsonify({
            "success": False,
            "message": "Please login again to save your address."
        }), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "success": False,
            "message": "Invalid address information."
        }), 400

    first_name = str(data.get("firstName", "")).strip()
    last_name = str(data.get("lastName", "")).strip()
    address = str(data.get("address", "")).strip()
    city = str(data.get("city", "")).strip()
    state = str(data.get("state", "")).strip()
    pincode = str(data.get("pincode", "")).strip()

    if not all([
        first_name,
        last_name,
        address,
        city,
        state,
        pincode
    ]):
        return jsonify({
            "success": False,
            "message": "Please fill in all delivery address fields."
        }), 400

    if not re.fullmatch(r"\d{6}", pincode):
        return jsonify({
            "success": False,
            "message": "Please enter a valid 6-digit PIN code."
        }), 400

    customers = get_customers()
    customer = customers.get(mobile)

    if not isinstance(customer, dict):
        return jsonify({
            "success": False,
            "message": "Customer profile not found. Please login again."
        }), 404

    customer.update({
        "mobile": mobile,
        "first_name": first_name,
        "last_name": last_name,
        "address": address,
        "city": city,
        "state": state,
        "pincode": pincode
    })

    customers[mobile] = customer

    try:
        save_customers(customers)
    except OSError:
        return jsonify({
            "success": False,
            "message": "Unable to save your address right now. Please try again."
        }), 500

    return jsonify({
        "success": True,
        "message": "Your delivery address has been saved to your account."
    }), 200



# =========================================================
# PLACE ORDER - COD CHECKOUT
# =========================================================

@app.route("/checkout/place-order", methods=["POST"])
def place_order():

    mobile = session.get("customer_mobile")

    if not mobile:
        return jsonify({
            "success": False,
            "message": "Please login before placing your order."
        }), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        data = request.form.to_dict()

    customers = get_customers()
    customer = customers.get(mobile)

    if not isinstance(customer, dict):
        return jsonify({
            "success": False,
            "message": "Customer profile not found. Please login again."
        }), 404

    # Support both nested address and older top-level formats.
    address_data = data.get("address", {})

    if not isinstance(address_data, dict):
        address_data = {}

    first_name = str(
        address_data.get(
            "firstName",
            data.get("firstName", customer.get("first_name", ""))
        )
    ).strip()

    last_name = str(
        address_data.get(
            "lastName",
            data.get("lastName", customer.get("last_name", ""))
        )
    ).strip()

    address = str(
        address_data.get(
            "address",
            data.get("address", customer.get("address", ""))
            if not isinstance(data.get("address"), dict)
            else customer.get("address", "")
        )
    ).strip()

    city = str(
        address_data.get(
            "city",
            data.get("city", customer.get("city", ""))
        )
    ).strip()

    state = str(
        address_data.get(
            "state",
            data.get("state", customer.get("state", ""))
        )
    ).strip()

    pincode = str(
        address_data.get(
            "pincode",
            data.get("pincode", customer.get("pincode", ""))
        )
    ).strip()

    # Mobile number always comes from the verified login session.
    payment_method = str(
        data.get(
            "payment_method",
            data.get("paymentMethod", "COD")
        )
    ).strip().upper()

    if not all([
        first_name,
        last_name,
        address,
        city,
        state,
        pincode
    ]):
        return jsonify({
            "success": False,
            "message": "Please complete all delivery address fields."
        }), 400

    if not re.fullmatch(r"\d{6}", pincode):
        return jsonify({
            "success": False,
            "message": "Please enter a valid 6-digit PIN code."
        }), 400

    # Only COD is active until Razorpay is integrated.
    if payment_method not in ["COD", "CASH ON DELIVERY"]:
        return jsonify({
            "success": False,
            "message": (
                "Cash on Delivery is currently available. "
                "Online payments will be activated after payment gateway setup."
            )
        }), 400

    payment_method = "Cash on Delivery"

    # Support both current checkout format and older cart format.
    items = data.get("items")

    if items is None:
        items = data.get("cart", [])

    if isinstance(items, str):
        try:
            items = json.loads(items)
        except json.JSONDecodeError:
            items = []

    if not isinstance(items, list) or not items:
        return jsonify({
            "success": False,
            "message": "Your cart is empty."
        }), 400

    products = get_products()

    # Keep a backup so products can be restored if order saving fails.
    original_products = json.loads(json.dumps(products))

    order_items = []
    subtotal = 0

    # Track reserved quantities to prevent duplicate cart lines
    # from exceeding available stock.
    reserved_stock = {}

    for cart_item in items:

        if not isinstance(cart_item, dict):
            return jsonify({
                "success": False,
                "message": "Invalid cart item."
            }), 400

        product_id = safe_int(
            cart_item.get("product_id", cart_item.get("id", 0))
        )

        variant_id = str(
            cart_item.get("variant_id", "")
        ).strip()

        size = str(
            cart_item.get("size", "")
        ).strip().upper()

        quantity = safe_int(
            cart_item.get("quantity", 0)
        )

        if product_id <= 0 or quantity <= 0:
            return jsonify({
                "success": False,
                "message": "Invalid product or quantity in your cart."
            }), 400

        if quantity > 20:
            return jsonify({
                "success": False,
                "message": "Maximum 20 units are allowed per cart item."
            }), 400

        selected_product = next(
            (
                item for item in products
                if safe_int(item.get("id", 0)) == product_id
            ),
            None
        )

        if not selected_product:
            return jsonify({
                "success": False,
                "message": "A product in your cart is no longer available."
            }), 400

        variants = normalize_product_variants(selected_product)

        selected_variant = next(
            (
                variant for variant in variants
                if str(variant.get("id", "")) == variant_id
            ),
            None
        )

        if selected_variant is None and not variant_id and len(variants) == 1:
            selected_variant = variants[0]

        if not selected_variant:
            return jsonify({
                "success": False,
                "message": "A selected product colour is no longer available."
            }), 400

        if size not in selected_variant.get("sizes", []):
            return jsonify({
                "success": False,
                "message": "A selected product size is unavailable."
            }), 400

        stock_key = (product_id, str(selected_variant.get("id")), size)

        available_stock = safe_int(
            selected_variant.get("size_stock", {}).get(size, 0)
        )

        already_reserved = reserved_stock.get(stock_key, 0)

        if quantity > available_stock - already_reserved:
            remaining_stock = max(
                0,
                available_stock - already_reserved
            )

            return jsonify({
                "success": False,
                "message": (
                    f"Only {remaining_stock} item(s) available for "
                    f"{selected_product.get('name', 'this product')} "
                    f"({selected_variant.get('color')} / {size})."
                )
            }), 400

        reserved_stock[stock_key] = already_reserved + quantity

        # Always calculate price from the server-side product record.
        price = safe_float(
            selected_product.get("selling_price", 0)
        )

        mrp = safe_float(
            selected_product.get("mrp", price)
        )

        if price <= 0:
            return jsonify({
                "success": False,
                "message": "Invalid product price."
            }), 400

        line_total = round(price * quantity, 2)
        subtotal += line_total

        images = selected_variant.get("images", [])
        image_name = images[0] if images else ""

        order_items.append({
            "product_id": product_id,
            "variant_id": selected_variant.get("id"),
            "name": selected_product.get("name", ""),
            "color": selected_variant.get("color", ""),
            "color_hex": selected_variant.get("color_hex", ""),
            "size": size,
            "image": image_name,
            "price": price,
            "mrp": mrp,
            "quantity": quantity,
            "line_total": line_total
        })

    # Free shipping to match the current checkout page.
    shipping = 0
    subtotal = round(subtotal, 2)
    total = round(subtotal + shipping, 2)

    # Deduct stock only after every cart item has passed validation.
    for (product_id, variant_id, size), quantity in reserved_stock.items():

        selected_product = next(
            item for item in products
            if safe_int(item.get("id", 0)) == product_id
        )

        variants = normalize_product_variants(selected_product)

        selected_variant = next(
            variant for variant in variants
            if str(variant.get("id", "")) == variant_id
        )

        selected_variant["size_stock"][size] = (
            safe_int(selected_variant["size_stock"].get(size, 0))
            - quantity
        )

        selected_variant["stock"] = sum(
            safe_int(value)
            for value in selected_variant["size_stock"].values()
        )

        sync_product_from_variants(
            selected_product,
            variants
        )

    order = {
        "order_id": generate_order_id(),
        "customer_mobile": mobile,
        "mobile": mobile,
        "customer_name": f"{first_name} {last_name}".strip(),

        "delivery_address": {
            "first_name": first_name,
            "last_name": last_name,
            "address": address,
            "city": city,
            "state": state,
            "pincode": pincode,
            "mobile": mobile
        },

        "items": order_items,

        "item_count": sum(
            item["quantity"] for item in order_items
        ),

        "subtotal": subtotal,
        "shipping": shipping,
        "total": total,

        "payment_method": payment_method,
        "payment_status": "Pending",
        "order_status": "Confirmed",

        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),

        "stock_reserved": True
    }

    orders = get_orders()
    orders.append(order)

    try:
        # Save updated stock first.
        save_products(products)

        # Then save the order.
        save_orders(orders)

    except (OSError, TypeError, ValueError):

        # Restore the original product stock if saving fails.
        try:
            save_products(original_products)
        except Exception:
            pass

        return jsonify({
            "success": False,
            "message": (
                "Unable to complete your order right now. "
                "Please try again."
            )
        }), 500

    return jsonify({
        "success": True,
        "message": "Your order has been placed successfully!",
        "order": order,
        "order_id": order["order_id"],
        "total": total,
        "payment_method": payment_method,
        "payment_status": order["payment_status"],
        "order_status": order["order_status"]
    }), 200



# =========================================================
# ADMIN LOGIN
# =========================================================

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "GET" and session.get("admin_logged_in"):
        return redirect(url_for("admin"))

    error = None

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:

            session["admin_logged_in"] = True
            session["admin_username"] = username

            return redirect(url_for("admin"))

        error = "Invalid username or password!"

    return render_template(
        "admin_login.html",
        error=error
    )


# =========================================================
# CATEGORY ADMIN ROUTES
# =========================================================

@app.route("/admin/add-category", methods=["POST"])
@admin_required
def admin_add_category():

    category_name = request.form.get("category_name", "").strip()
    file = request.files.get("category_image")

    if not category_name:
        flash("Please enter a category name.")
        return redirect(url_for("admin"))

    if not file or not file.filename:
        flash("Please select a category image.")
        return redirect(url_for("admin"))

    if not allowed_file(file.filename):
        flash("Only PNG, JPG, JPEG, and WEBP images are allowed.")
        return redirect(url_for("admin"))

    categories = get_categories()

    if category_exists(category_name, categories):
        flash("This category already exists.")
        return redirect(url_for("admin"))

    filename = upload_banner_image(file, "category")

    if not filename:
        flash("Unable to upload category image.")
        return redirect(url_for("admin"))

    categories.append(category_name)
    save_categories(categories)

    images = get_category_images()
    images[category_name] = filename
    save_category_images(images)

    flash(f'"{category_name}" category added successfully!')
    return redirect(url_for("admin"))


@app.route("/admin/edit-category/<int:category_index>", methods=["POST"])
@admin_required
def admin_edit_category(category_index):

    categories = get_categories()

    if category_index < 0 or category_index >= len(categories):
        flash("Category not found.")
        return redirect(url_for("admin"))

    new_name = request.form.get("new_name", "").strip()

    if not new_name:
        flash("Category name cannot be empty.")
        return redirect(url_for("admin"))

    old_name = categories[category_index]

    if new_name.casefold() != old_name.casefold():
        if category_exists(new_name, categories):
            flash("A category with this name already exists.")
            return redirect(url_for("admin"))

    categories[category_index] = new_name
    save_categories(categories)

    images = get_category_images()

    if old_name in images:
        images[new_name] = images.pop(old_name)
        save_category_images(images)

    products = get_products()
    updated_count = 0

    for product in products:

        current_category = str(product.get("category", "")).strip()

        if current_category.casefold() == old_name.casefold():
            product["category"] = new_name
            updated_count += 1

    save_products(products)

    flash(
        f'Category renamed to "{new_name}". '
        f'{updated_count} existing product(s) updated.'
    )

    return redirect(url_for("admin"))


@app.route("/admin/delete-category/<int:category_index>", methods=["POST"])
@admin_required
def admin_delete_category(category_index):

    categories = get_categories()

    if category_index < 0 or category_index >= len(categories):
        flash("Category not found.")
        return redirect(url_for("admin"))

    category_name = categories[category_index]
    products = get_products()

    assigned_products = [
        product for product in products
        if str(product.get("category", "")).strip().casefold()
        == category_name.casefold()
    ]

    if assigned_products:
        flash(
            f'Cannot delete "{category_name}". '
            f'{len(assigned_products)} product(s) are using this category. '
            'Move those products to another category first.'
        )
        return redirect(url_for("admin"))

    images = get_category_images()
    old_image = images.pop(category_name, None)

    categories.pop(category_index)

    save_categories(categories)
    save_category_images(images)

    delete_category_image_file(old_image)

    flash(f'"{category_name}" category deleted successfully!')
    return redirect(url_for("admin"))


@app.route("/admin/update-category-image/<int:category_index>", methods=["POST"])
@admin_required
def admin_update_category_image(category_index):

    categories = get_categories()

    if category_index < 0 or category_index >= len(categories):
        flash("Category not found.")
        return redirect(url_for("admin"))

    category_name = categories[category_index]
    file = request.files.get("category_image")

    if not file or not file.filename:
        flash("Please select a category image.")
        return redirect(url_for("admin"))

    if not allowed_file(file.filename):
        flash("Only PNG, JPG, JPEG, and WEBP images are allowed.")
        return redirect(url_for("admin"))

    filename = upload_banner_image(file, "category")

    if not filename:
        flash("Unable to upload category image.")
        return redirect(url_for("admin"))

    images = get_category_images()
    old_image = images.get(category_name)

    images[category_name] = filename
    save_category_images(images)

    delete_category_image_file(old_image)

    flash(f'"{category_name}" image updated successfully!')
    return redirect(url_for("admin"))


# =========================================================
# UPDATE HERO BANNER
# =========================================================

@app.route("/admin/update-banner", methods=["POST"])
@admin_required
def update_banner():

    file = request.files.get("banner")

    if not file or not file.filename:
        flash("Please choose a homepage banner image.")
        return redirect(url_for("admin"))

    if not allowed_file(file.filename):
        flash("Only PNG, JPG, JPEG, and WEBP images are allowed.")
        return redirect(url_for("admin"))

    filename = upload_banner_image(file, "homepage-banner")

    if not filename:
        flash("Unable to upload homepage banner.")
        return redirect(url_for("admin"))

    save_banner(filename)
    slides = get_hero_slides()
    if slides:
        slides[0]["image"] = filename
        save_hero_slides(slides)
    flash("Homepage hero banner updated successfully!")

    return redirect(url_for("admin"))


# =========================================================
# UPDATE BRAND BANNER
# =========================================================

@app.route("/admin/update-brand-banner", methods=["POST"])
@admin_required
def update_brand_banner():

    file = request.files.get("brand_banner")

    if not file or not file.filename:
        flash("Please choose a brand banner image.")
        return redirect(url_for("admin"))

    if not allowed_file(file.filename):
        flash("Only PNG, JPG, JPEG, and WEBP images are allowed.")
        return redirect(url_for("admin"))

    filename = upload_banner_image(file, "brand-banner")

    if not filename:
        flash("Unable to upload brand banner.")
        return redirect(url_for("admin"))

    save_brand_banner(filename)
    flash("Brand banner updated successfully!")

    return redirect(url_for("admin"))


# =========================================================
# GENFIT HOMEPAGE CONTENT MANAGEMENT
# =========================================================

@app.route("/admin/add-hero-slide", methods=["POST"])
@admin_required
def admin_add_hero_slide():
    slides = get_hero_slides()
    if len(slides) >= 4:
        flash("You can keep a maximum of 4 hero banners.")
        return redirect(url_for("admin", _anchor="banners"))
    file = request.files.get("slide_image")
    if not file or not file.filename or not allowed_file(file.filename):
        flash("Choose a valid JPG, PNG or WEBP banner image.")
        return redirect(url_for("admin", _anchor="banners"))
    filename = upload_banner_image(file, "hero-slide")
    if not filename:
        flash("Banner upload failed.")
        return redirect(url_for("admin", _anchor="banners"))
    slides.append({
        "id": uuid.uuid4().hex,
        "image": filename,
        "heading": request.form.get("heading", "WEAR YOUR OWN STYLE.").strip()[:120],
        "description": request.form.get("description", "Discover your everyday style with GENFIT.").strip()[:300],
        "button_text": request.form.get("button_text", "SHOP NOW").strip()[:40] or "SHOP NOW",
        "product_id": request.form.get("product_id", "").strip()
    })
    save_hero_slides(slides)
    flash("Hero slide added successfully!")
    return redirect(url_for("admin", _anchor="banners"))


@app.route("/admin/delete-hero-slide/<slide_id>", methods=["POST"])
@admin_required
def admin_delete_hero_slide(slide_id):
    slides = get_hero_slides()
    remaining = [slide for slide in slides if str(slide.get("id")) != slide_id]
    if len(remaining) != len(slides):
        removed = next((x for x in slides if str(x.get("id")) == slide_id), {})
        save_hero_slides(remaining)
        delete_uploaded_image(removed.get("image"))
        flash("Hero slide deleted.")
    return redirect(url_for("admin", _anchor="banners"))


@app.route("/admin/toggle-best-seller/<int:product_id>", methods=["POST"])
@admin_required
def admin_toggle_best_seller(product_id):
    products = get_products()
    for product in products:
        if safe_int(product.get("id")) == product_id:
            product["is_best_seller"] = request.form.get("is_best_seller") == "1"
            save_products(products)
            flash("Best Seller status updated.")
            break
    return redirect(url_for("admin", _anchor="best-sellers"))


@app.route("/admin/add-review", methods=["POST"])
@admin_required
def admin_add_review():
    name = request.form.get("customer_name", "").strip()
    review_text = request.form.get("review_text", "").strip()
    rating = safe_int(request.form.get("rating"), 5)
    if not name or not review_text or rating < 1 or rating > 5:
        flash("Enter customer name, review and a rating from 1 to 5.")
        return redirect(url_for("admin", _anchor="reviews"))
    reviews = get_reviews()
    reviews.append({"id": uuid.uuid4().hex, "customer_name": name[:80],
                    "rating": rating, "review_text": review_text[:600], "active": True})
    save_reviews(reviews)
    flash("Customer review added.")
    return redirect(url_for("admin", _anchor="reviews"))


@app.route("/admin/delete-review/<review_id>", methods=["POST"])
@admin_required
def admin_delete_review(review_id):
    reviews = get_reviews()
    save_reviews([r for r in reviews if str(r.get("id")) != review_id])
    flash("Review deleted.")
    return redirect(url_for("admin", _anchor="reviews"))


@app.route("/admin/update-review/<review_id>", methods=["POST"])
@admin_required
def admin_update_review(review_id):
    reviews = get_reviews()
    for review in reviews:
        if str(review.get("id")) == review_id:
            review["customer_name"] = request.form.get("customer_name", "").strip()[:80]
            review["review_text"] = request.form.get("review_text", "").strip()[:600]
            review["rating"] = max(1, min(5, safe_int(request.form.get("rating"), 5)))
            break
    save_reviews(reviews)
    flash("Review updated.")
    return redirect(url_for("admin", _anchor="reviews"))


@app.route("/admin/add-video", methods=["POST"])
@admin_required
def admin_add_video():
    file = request.files.get("video_file")
    product_id = request.form.get("product_id", "").strip()
    valid_extension = bool(file and file.filename and "." in file.filename and file.filename.rsplit(".", 1)[1].lower() in ALLOWED_VIDEO_EXTENSIONS)
    valid_mimetype = bool(file and file.mimetype in {"video/mp4", "video/webm", "application/octet-stream"})
    if not valid_extension or not valid_mimetype:
        flash("Only valid MP4 and WebM video files are allowed.")
        return redirect(url_for("admin", _anchor="videos"))
    products = get_products()
    product = next((p for p in products if str(p.get("id")) == product_id), None)
    if not product:
        flash("Select a valid product for this video.")
        return redirect(url_for("admin", _anchor="videos"))
    extension = file.filename.rsplit(".", 1)[1].lower()
    filename = f"product-video-{uuid.uuid4().hex}.{extension}"
    file.save(VIDEO_UPLOAD_FOLDER / filename)
    videos = get_videos()
    videos.append({"id": uuid.uuid4().hex, "filename": filename,
                   "product_id": product.get("id"), "product_name": product.get("name", "Product"),
                   "created_at": time.strftime("%Y-%m-%d %H:%M:%S")})
    save_videos(videos)
    flash("Product video uploaded successfully.")
    return redirect(url_for("admin", _anchor="videos"))


@app.route("/admin/delete-video/<video_id>", methods=["POST"])
@admin_required
def admin_delete_video(video_id):
    videos = get_videos()
    removed = next((v for v in videos if str(v.get("id")) == video_id), None)
    save_videos([v for v in videos if str(v.get("id")) != video_id])
    if removed:
        safe_name = Path(str(removed.get("filename", ""))).name
        video_path = VIDEO_UPLOAD_FOLDER / safe_name
        if video_path.is_file():
            video_path.unlink()
        flash("Product video deleted.")
    return redirect(url_for("admin", _anchor="videos"))


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@app.route("/admin")
@admin_required
def admin():

    products = get_products()
    orders = get_orders()

    total_products = len(products)

    available_products = sum(
        1 for product in products
        if safe_int(product.get("stock", 0)) > 5
    )

    low_stock_products = sum(
        1 for product in products
        if 0 < safe_int(product.get("stock", 0)) <= 5
    )

    out_of_stock_products = sum(
        1 for product in products
        if safe_int(product.get("stock", 0)) == 0
    )

    orders = sorted(
        orders,
        key=lambda item: item.get("created_at", ""),
        reverse=True
    )

    total_orders = len(orders)

    pending_orders = sum(
        1 for order in orders
        if order.get("order_status") in [
            "Payment Pending", "Confirmed", "Processing"
        ]
    )

    completed_orders = sum(
        1 for order in orders
        if order.get("order_status") == "Delivered"
    )

    return render_template(
        "admin.html",
        products=products,
        categories=get_categories(),
        category_images=get_category_images(),
        total_products=total_products,
        available_products=available_products,
        low_stock_products=low_stock_products,
        out_of_stock_products=out_of_stock_products,
        banner_image=get_banner(),
        hero_slides=get_hero_slides(),
        brand_banner_image=get_brand_banner(),
        reviews=get_reviews(),
        videos=get_videos(),
        orders=orders,
        total_orders=total_orders,
        pending_orders=pending_orders,
        completed_orders=completed_orders,
        order_statuses=ORDER_STATUSES
    )


# =========================================================
# ADD NEW PRODUCT
# =========================================================

@app.route("/admin/add-product", methods=["GET", "POST"])
@admin_required
def admin_add_product():

    categories = get_categories()

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        category_name = request.form.get("category", "").strip()
        gender = request.form.get("gender", "").strip()
        brand = request.form.get("brand", "").strip()
        description = request.form.get("description", "").strip()

        mrp = request.form.get("mrp", type=float)
        selling_price = request.form.get("selling_price", type=float)

        rating = request.form.get("rating", type=float)
        review_count = request.form.get("review_count", type=int)

        if (
            not name
            or not category_name
            or mrp is None
            or selling_price is None
        ):
            flash("Please fill in all required fields.")
            return redirect(url_for("admin_add_product"))

        if not category_exists(category_name, categories):
            flash("Please select a valid category.")
            return redirect(url_for("admin_add_product"))

        if (
            mrp <= 0
            or selling_price <= 0
            or selling_price > mrp
        ):
            flash(
                "Selling Price must be greater than 0 "
                "and cannot exceed MRP."
            )
            return redirect(url_for("admin_add_product"))

        if rating is None or not 0 <= rating <= 5:
            flash("Rating must be between 0 and 5.")
            return redirect(url_for("admin_add_product"))

        if review_count is None or review_count < 0:
            flash("Please enter a valid review count.")
            return redirect(url_for("admin_add_product"))

        if "variants_json" in request.form:

            variants, error = process_variant_form(
                request.form.get("variants_json", "")
            )

            if error:
                flash(error)
                return redirect(url_for("admin_add_product"))

        else:

            color = request.form.get("color", "").strip()
            sizes = request.form.getlist("sizes")
            image_files = get_uploaded_images()

            if not sizes:
                flash("Please select at least one product size.")
                return redirect(url_for("admin_add_product"))

            if not image_files:
                flash("Please upload at least one product image.")
                return redirect(url_for("admin_add_product"))

            if any(
                not allowed_file(file.filename)
                for file in image_files
            ):
                flash(
                    "Only PNG, JPG, JPEG, and WEBP images are allowed."
                )
                return redirect(url_for("admin_add_product"))

            size_stock = get_size_stock_from_form(sizes)

            if size_stock is None:
                flash(
                    "Please enter valid stock for every selected size."
                )
                return redirect(url_for("admin_add_product"))

            uploaded_images = []

            for file in image_files:

                filename = upload_banner_image(file, "product")

                if not filename:
                    flash("Unable to upload product images.")
                    return redirect(url_for("admin_add_product"))

                uploaded_images.append(filename)

            variants = [{
                "id": make_variant_id(color),
                "color": color or "Default",
                "color_hex": "#A4B99A",
                "images": uploaded_images,
                "image": uploaded_images[0],
                "sizes": sizes,
                "size_stock": size_stock,
                "stock": sum(size_stock.values())
            }]

        discount = calculate_discount(mrp, selling_price)
        products = get_products()

        new_product = {
            "id": get_next_product_id(products),
            "name": name,
            "category": category_name,
            "gender": gender,
            "brand": brand,
            "description": description,
            "mrp": mrp,
            "discount": discount,
            "selling_price": selling_price,
            "price": selling_price,
            "rating": rating,
            "review_count": review_count,
            "is_new_arrival": (
                request.form.get("is_new_arrival") == "true"
            )
        }

        sync_product_from_variants(new_product, variants)

        products.append(new_product)
        save_products(products)

        flash("New product added successfully!")

        return redirect(url_for("admin"))

    return render_template(
        "admin_add_product.html",
        categories=categories
    )


# =========================================================
# EDIT PRODUCT
# =========================================================

@app.route("/admin/edit-product/<int:product_id>", methods=["GET", "POST"])
@admin_required
def admin_edit_product(product_id):

    products = get_products()
    categories = get_categories()

    selected_product = next(
        (
            product for product in products
            if safe_int(product.get("id", 0)) == product_id
        ),
        None
    )

    if selected_product is None:
        flash("Product not found.")
        return redirect(url_for("admin"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        category_name = request.form.get("category", "").strip()
        gender = request.form.get("gender", "").strip()
        brand = request.form.get("brand", "").strip()
        description = request.form.get("description", "").strip()

        mrp = request.form.get("mrp", type=float)
        selling_price = request.form.get("selling_price", type=float)

        if selling_price is None:

            discount_input = request.form.get(
                "discount",
                type=float
            )

            if mrp is None:
                mrp = request.form.get("price", type=float)
                discount_input = 0

            if discount_input is None:
                discount_input = 0

            if mrp is not None:
                selling_price = calculate_selling_price(
                    mrp,
                    discount_input
                )

        rating = request.form.get(
            "rating",
            type=float,
            default=selected_product.get("rating", 0)
        )

        review_count = request.form.get(
            "review_count",
            type=int,
            default=selected_product.get("review_count", 0)
        )

        if (
            not name
            or not category_name
            or mrp is None
            or selling_price is None
        ):
            flash("Please fill in all required fields.")
            return redirect(
                url_for(
                    "admin_edit_product",
                    product_id=product_id
                )
            )

        if not category_exists(category_name, categories):
            flash("Please select a valid category.")
            return redirect(
                url_for(
                    "admin_edit_product",
                    product_id=product_id
                )
            )

        if (
            mrp <= 0
            or selling_price <= 0
            or selling_price > mrp
        ):
            flash("Please enter a valid MRP and Selling Price.")
            return redirect(
                url_for(
                    "admin_edit_product",
                    product_id=product_id
                )
            )

        if rating is None or not 0 <= rating <= 5:
            flash("Rating must be between 0 and 5.")
            return redirect(
                url_for(
                    "admin_edit_product",
                    product_id=product_id
                )
            )

        if review_count is None or review_count < 0:
            flash("Please enter a valid review count.")
            return redirect(
                url_for(
                    "admin_edit_product",
                    product_id=product_id
                )
            )

        existing_variants = normalize_product_variants(
            selected_product
        )

        if "variants_json" in request.form:

            variants, error = process_variant_form(
                request.form.get("variants_json", ""),
                existing_variants=existing_variants
            )

            if error:
                flash(error)
                return redirect(
                    url_for(
                        "admin_edit_product",
                        product_id=product_id
                    )
                )

        else:

            color = request.form.get(
                "color",
                selected_product.get("color", "")
            ).strip()

            submitted_sizes = request.form.getlist("sizes")

            first_variant = dict(existing_variants[0])

            sizes = (
                submitted_sizes
                if submitted_sizes
                else first_variant.get("sizes", [])
            )

            size_stock = first_variant.get("size_stock", {})

            if submitted_sizes:

                size_stock = get_size_stock_from_form(sizes)

                if size_stock is None:
                    flash(
                        "Please enter valid stock for every selected size."
                    )
                    return redirect(
                        url_for(
                            "admin_edit_product",
                            product_id=product_id
                        )
                    )

            image_files = get_uploaded_images()
            images = list(first_variant.get("images", []))

            if image_files:

                if any(
                    not allowed_file(file.filename)
                    for file in image_files
                ):
                    flash(
                        "Only PNG, JPG, JPEG, and WEBP images are allowed."
                    )
                    return redirect(
                        url_for(
                            "admin_edit_product",
                            product_id=product_id
                        )
                    )

                uploaded_images = []

                for file in image_files:

                    filename = upload_banner_image(file, "product")

                    if not filename:
                        flash("Unable to upload product images.")
                        return redirect(
                            url_for(
                                "admin_edit_product",
                                product_id=product_id
                            )
                        )

                    uploaded_images.append(filename)

                images = uploaded_images

            first_variant.update({
                "id": first_variant.get("id")
                or make_variant_id(color),
                "color": color or "Default",
                "images": images,
                "image": images[0] if images else "",
                "sizes": sizes,
                "size_stock": size_stock,
                "stock": sum(
                    safe_int(value)
                    for value in size_stock.values()
                )
            })

            variants = [first_variant] + existing_variants[1:]

        discount = calculate_discount(mrp, selling_price)

        selected_product.update({
            "name": name,
            "category": category_name,
            "gender": gender,
            "brand": brand,
            "description": description,
            "mrp": mrp,
            "discount": discount,
            "selling_price": selling_price,
            "price": selling_price,
            "rating": rating,
            "review_count": review_count,
            "is_new_arrival": (
                request.form.get("is_new_arrival") == "true"
                if "is_new_arrival" in request.form
                else selected_product.get("is_new_arrival", False)
            )
        })

        sync_product_from_variants(
            selected_product,
            variants
        )

        save_products(products)

        flash("Product updated successfully!")

        return redirect(url_for("admin"))

    return render_template(
        "admin_edit_product.html",
        product=selected_product,
        categories=categories
    )


# =========================================================
# DELETE PRODUCT
# =========================================================

@app.route("/admin/delete-product/<int:product_id>", methods=["POST"])
@admin_required
def admin_delete_product(product_id):

    products = get_products()

    updated_products = [
        product for product in products
        if safe_int(product.get("id", 0)) != product_id
    ]

    if len(updated_products) == len(products):
        flash("Product not found.")

    else:
        save_products(updated_products)
        flash("Product deleted successfully!")

    return redirect(url_for("admin"))


# =========================================================
# UPDATE PRODUCT STOCK - OLD AGGREGATE ROUTE
# =========================================================

@app.route("/admin/update-stock", methods=["POST"])
@admin_required
def update_stock():

    product_id = request.form.get("product_id", type=int)
    new_stock = request.form.get("stock", type=int)

    if (
        product_id is None
        or new_stock is None
        or new_stock < 0
    ):
        flash("Please enter a valid stock quantity.")
        return redirect(url_for("admin"))

    products = get_products()

    for product in products:

        if safe_int(product.get("id", 0)) != product_id:
            continue

        variants = normalize_product_variants(product)

        current_stock = sum(
            safe_int(variant.get("stock", 0))
            for variant in variants
        )

        difference = new_stock - current_stock

        if difference > 0:

            first = variants[0]

            if first.get("sizes"):
                first_size = first["sizes"][0]
                first["size_stock"][first_size] = (
                    safe_int(first["size_stock"].get(first_size, 0))
                    + difference
                )
            else:
                first["stock"] = (
                    safe_int(first.get("stock", 0))
                    + difference
                )

        elif difference < 0:

            remaining = abs(difference)

            for variant in variants:

                for size in variant.get("sizes", []):

                    available = safe_int(
                        variant.get("size_stock", {}).get(size, 0)
                    )

                    reduction = min(available, remaining)

                    variant["size_stock"][size] = (
                        available - reduction
                    )

                    remaining -= reduction

                    if remaining == 0:
                        break

                if remaining == 0:
                    break

                if not variant.get("sizes"):

                    available = safe_int(
                        variant.get("stock", 0)
                    )

                    reduction = min(available, remaining)

                    variant["stock"] = available - reduction
                    remaining -= reduction

                if remaining == 0:
                    break

        for variant in variants:

            if variant.get("sizes"):
                variant["stock"] = sum(
                    safe_int(value)
                    for value in variant.get("size_stock", {}).values()
                )

        sync_product_from_variants(product, variants)

        save_products(products)

        flash("Product stock updated successfully!")
        break

    else:
        flash("Product not found.")

    return redirect(url_for("admin"))


# =========================================================
# UPDATE STOCK - COLOUR AND SIZE WISE
# =========================================================

@app.route("/admin/update-variant-stock", methods=["POST"])
@admin_required
def update_variant_stock():

    product_id = request.form.get("product_id", type=int)
    variant_id = request.form.get("variant_id", "").strip()
    size = request.form.get("size", "").strip().upper()
    new_stock = request.form.get("stock", type=int)

    if (
        product_id is None
        or not variant_id
        or size not in ALLOWED_SIZES
        or new_stock is None
        or new_stock < 0
    ):
        flash("Please enter valid variant stock details.")
        return redirect(url_for("admin"))

    products = get_products()

    selected_product = next(
        (
            item for item in products
            if safe_int(item.get("id", 0)) == product_id
        ),
        None
    )

    if not selected_product:
        flash("Product not found.")
        return redirect(url_for("admin"))

    variants = normalize_product_variants(selected_product)

    selected_variant = next(
        (
            variant for variant in variants
            if str(variant.get("id", "")) == variant_id
        ),
        None
    )

    if not selected_variant:
        flash("Colour variant not found.")
        return redirect(url_for("admin"))

    if size not in selected_variant.get("sizes", []):
        flash("This size is not available for the selected colour.")
        return redirect(url_for("admin"))

    selected_variant.setdefault("size_stock", {})
    selected_variant["size_stock"][size] = new_stock

    selected_variant["stock"] = sum(
        safe_int(value)
        for value in selected_variant["size_stock"].values()
    )

    sync_product_from_variants(selected_product, variants)
    save_products(products)

    flash(
        f"Stock updated: {selected_product.get('name')} - "
        f"{selected_variant.get('color')} - {size}."
    )

    return redirect(url_for("admin"))


# =========================================================
# UPDATE ORDER STATUS
# =========================================================

@app.route("/admin/update-order-status", methods=["POST"])
@admin_required
def admin_update_order_status():

    order_id = request.form.get("order_id", "").strip()
    new_status = request.form.get("order_status", "").strip()

    if not order_id or new_status not in ORDER_STATUSES:
        flash("Please select a valid order status.")
        return redirect(url_for("admin"))

    orders = get_orders()

    selected_order = next(
        (
            order for order in orders
            if str(order.get("order_id", "")) == order_id
        ),
        None
    )

    if not selected_order:
        flash("Order not found.")
        return redirect(url_for("admin"))

    selected_order["order_status"] = new_status
    selected_order["status_updated_at"] = time.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    # Payment status is intentionally not changed here.
    save_orders(orders)

    flash(f"Order {order_id} status updated to {new_status}.")

    return redirect(url_for("admin"))


# =========================================================
# ADMIN LOGOUT
# =========================================================

@app.route("/admin-logout")
@admin_required
def admin_logout():

    session.pop("admin_logged_in", None)
    session.pop("admin_username", None)

    return redirect(url_for("home"))


# =========================================================
# PREVENT ADMIN PAGE CACHING
# =========================================================

@app.after_request
def prevent_admin_cache(response):

    if request.path.startswith("/admin"):
        response.headers["Cache-Control"] = (
            "no-store, no-cache, must-revalidate"
        )
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

    return response


# =========================================================
# FILE SIZE ERROR
# =========================================================

@app.errorhandler(413)
def file_too_large(error):

    flash(
        "Uploaded files are too large. "
        "Maximum total upload size is 25 MB."
    )

    return redirect(url_for("admin"))


# =========================================================
# 404 ERROR
# =========================================================

@app.errorhandler(404)
def page_not_found(error):

    return """
    <h1>404 - Page Not Found</h1>
    <a href="/">Go to Home Page</a>
    """, 404


# =========================================================
# RUN APP
# =========================================================

if __name__ == "__main__":
    app.run(debug=True, port=5000)