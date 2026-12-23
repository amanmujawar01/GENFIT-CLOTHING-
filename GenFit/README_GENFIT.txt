GENFIT E-COMMERCE WEBSITE

TECH STACK
- Python + Flask backend
- HTML, CSS and JavaScript frontend
- JSON file storage (existing project storage preserved)

RUN ON WINDOWS
1. Extract the ZIP.
2. Open the GenFit folder in VS Code.
3. Open Terminal in this folder.
4. Run: py -m venv venv
5. Run: venv\Scripts\activate
6. Run: pip install -r requirements.txt
7. Run: py app.py
8. Open the local URL printed in the terminal (usually http://127.0.0.1:5000).

ADMIN
Open /admin-login and use your existing admin credentials from app.py.
For public deployment, change the Flask secret key and admin credentials, disable debug mode, and use production hosting.

NEW ADMIN SECTIONS
- Home Banners: add up to 4 hero slides, each with text and optional product link.
- Best Sellers: mark/unmark products.
- Reviews: add, edit and delete customer reviews.
- Product Videos: upload MP4/WebM and link each video to a product.

DATA
Existing products.json, customers.json, orders.json and site_settings.json are retained. New reviews.json and videos.json store homepage content.
