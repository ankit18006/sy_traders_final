"""
SY TRADERS - Kids Shoes Selling Website
Flask Web Application for College Evaluation
"""

import sqlite3
import os
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g
)
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime

# ──────────────────────────────────────────────
# App Configuration
# ──────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "sy_traders_secret_2024")

DATABASE = "sy_traders.db"

# ──────────────────────────────────────────────
# Database Helpers
# ──────────────────────────────────────────────
def get_db():
    """Open a database connection for the current request."""
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row   # access columns by name
    return db


@app.teardown_appcontext
def close_db(exception):
    """Close DB connection at end of request."""
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()


def query_db(query, args=(), one=False):
    """Run a SELECT query and return rows."""
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def execute_db(query, args=()):
    """Run INSERT / UPDATE / DELETE and commit."""
    db = get_db()
    db.execute(query, args)
    db.commit()


# ──────────────────────────────────────────────
# Database Initialisation
# ──────────────────────────────────────────────
def init_db():
    """Create tables and seed default admin + sample data."""
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    cur = db.cursor()

    # Users table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            username  TEXT    NOT NULL UNIQUE,
            email     TEXT    NOT NULL UNIQUE,
            password  TEXT    NOT NULL,
            role      TEXT    NOT NULL DEFAULT 'user',
            created   TEXT    NOT NULL
        )
    """)

    # Products (shoes) table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            brand       TEXT    NOT NULL,
            category    TEXT    NOT NULL,
            size        TEXT    NOT NULL,
            color       TEXT    NOT NULL,
            price       REAL    NOT NULL,
            stock       INTEGER NOT NULL DEFAULT 0,
            added_by    INTEGER,
            added_on    TEXT    NOT NULL,
            FOREIGN KEY (added_by) REFERENCES users(id)
        )
    """)

    # Orders table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            product_id  INTEGER NOT NULL,
            quantity    INTEGER NOT NULL DEFAULT 1,
            total_price REAL    NOT NULL,
            status      TEXT    NOT NULL DEFAULT 'Pending',
            order_date  TEXT    NOT NULL,
            FOREIGN KEY (user_id)    REFERENCES users(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    # ── Seed hidden admin account ──────────────────
    existing_admin = db.execute(
        "SELECT id FROM users WHERE role='admin' LIMIT 1"
    ).fetchone()

    if not existing_admin:
        db.execute(
            "INSERT INTO users (username, email, password, role, created) VALUES (?,?,?,?,?)",
            (
                "sycontrol",
                "admin@sytraders.com",
                generate_password_hash("Admin@123"),
                "admin",
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )

    # ── Seed sample products ───────────────────────
    count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        sample_products = [
            ("Nike Air Max Kids",    "Nike",    "Sports",  "UK 3", "White/Red",  1299.00, 15),
            ("Bata Bubblegummers",   "Bata",    "Casual",  "UK 4", "Pink",        599.00, 22),
            ("Adidas Tensaur Run",   "Adidas",  "Sports",  "UK 5", "Blue/White", 1099.00, 10),
            ("Puma Softride Infant", "Puma",    "Infant",  "UK 2", "Yellow",      749.00, 18),
            ("Skechers Bounder",     "Skechers","School",  "UK 6", "Black",       899.00, 30),
            ("Action School Shoes",  "Action",  "School",  "UK 5", "Black/White", 449.00, 40),
            ("Liberty Prefect Boys", "Liberty", "School",  "UK 4", "Black",       499.00, 25),
            ("Crocs Baya Clog Kids", "Crocs",   "Casual",  "UK 3", "Turquoise",   999.00, 12),
        ]
        for p in sample_products:
            db.execute(
                """INSERT INTO products
                   (name, brand, category, size, color, price, stock, added_by, added_on)
                   VALUES (?,?,?,?,?,?,?,1,?)""",
                (*p, datetime.now().strftime("%Y-%m-%d")),
            )

        # Seed sample orders
        sample_orders = [
            (2, 1, 1, 1299.00, "Delivered", "2024-11-01"),
            (2, 3, 2, 2198.00, "Shipped",   "2024-11-15"),
            (2, 5, 1,  899.00, "Pending",   "2024-12-01"),
            (2, 2, 3, 1797.00, "Delivered", "2024-12-10"),
        ]
        for o in sample_orders:
            db.execute(
                """INSERT INTO orders
                   (user_id, product_id, quantity, total_price, status, order_date)
                   VALUES (?,?,?,?,?,?)""",
                o,
            )

    db.commit()
    db.close()


# ──────────────────────────────────────────────
# Auth Decorators
# ──────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in.", "warning")
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            flash("Access denied.", "danger")
            return redirect(url_for("home"))
        return f(*args, **kwargs)
    return decorated


# ──────────────────────────────────────────────
# Public Routes
# ──────────────────────────────────────────────
@app.route("/")
def home():
    """Public product listing page."""
    search  = request.args.get("search", "").strip()
    cat     = request.args.get("category", "").strip()
    brand   = request.args.get("brand", "").strip()
    sort    = request.args.get("sort", "name")

    query = "SELECT * FROM products WHERE 1=1"
    args  = []

    if search:
        query += " AND (name LIKE ? OR brand LIKE ? OR color LIKE ?)"
        args  += [f"%{search}%", f"%{search}%", f"%{search}%"]
    if cat:
        query += " AND category = ?"
        args.append(cat)
    if brand:
        query += " AND brand = ?"
        args.append(brand)

    allowed_sorts = {"name", "price", "brand"}
    sort = sort if sort in allowed_sorts else "name"
    query += f" ORDER BY {sort}"

    products    = query_db(query, args)
    categories  = [r[0] for r in query_db("SELECT DISTINCT category FROM products ORDER BY category")]
    brands      = [r[0] for r in query_db("SELECT DISTINCT brand FROM products ORDER BY brand")]

    return render_template(
        "index.html",
        products=products,
        categories=categories,
        brands=brands,
        search=search,
        selected_cat=cat,
        selected_brand=brand,
        selected_sort=sort,
    )


@app.route("/product/<int:pid>")
def product_detail(pid):
    """Single product detail page."""
    product = query_db("SELECT * FROM products WHERE id=?", [pid], one=True)
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for("home"))
    related = query_db(
        "SELECT * FROM products WHERE category=? AND id!=? LIMIT 4",
        [product["category"], pid],
    )
    return render_template("product_detail.html", product=product, related=related)


# ──────────────────────────────────────────────
# Auth Routes
# ──────────────────────────────────────────────
@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm", "")

        # Validation
        errors = []
        if not username or len(username) < 3:
            errors.append("Username must be at least 3 characters.")
        if not email or "@" not in email:
            errors.append("Enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if password != confirm:
            errors.append("Passwords do not match.")
        if query_db("SELECT id FROM users WHERE username=?", [username], one=True):
            errors.append("Username already taken.")
        if query_db("SELECT id FROM users WHERE email=?", [email], one=True):
            errors.append("Email already registered.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("register.html")

        execute_db(
            "INSERT INTO users (username, email, password, role, created) VALUES (?,?,?,?,?)",
            (username, email, generate_password_hash(password), "user",
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = query_db("SELECT * FROM users WHERE username=?", [username], one=True)

        if user and check_password_hash(user["password"], password):
            session["user_id"]  = user["id"]
            session["username"] = user["username"]
            session["role"]     = user["role"]

            if user["role"] == "admin":
                return redirect(url_for('admin_panel'))
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for("user_dashboard"))
        else:
            flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


# ──────────────────────────────────────────────
# User Dashboard Routes
# ──────────────────────────────────────────────
@app.route("/dashboard")
@login_required
def user_dashboard():
    uid = session["user_id"]

    orders = query_db(
        """SELECT o.*, p.name AS pname, p.brand, p.color
           FROM orders o JOIN products p ON o.product_id=p.id
           WHERE o.user_id=? ORDER BY o.order_date DESC""",
        [uid],
    )
    total_spent = sum(o["total_price"] for o in orders)
    pending     = sum(1 for o in orders if o["status"] == "Pending")
    delivered   = sum(1 for o in orders if o["status"] == "Delivered")

    return render_template(
        "user_dashboard.html",
        orders=orders,
        total_spent=total_spent,
        pending=pending,
        delivered=delivered,
    )


@app.route("/add_product", methods=["GET", "POST"])
@login_required
def add_product():
    """Any logged-in user can list a product (e.g. seller flow)."""
    if request.method == "POST":
        name     = request.form.get("name", "").strip()
        brand    = request.form.get("brand", "").strip()
        category = request.form.get("category", "").strip()
        size     = request.form.get("size", "").strip()
        color    = request.form.get("color", "").strip()
        price    = request.form.get("price", 0)
        stock    = request.form.get("stock", 0)

        errors = []
        try:
            price = float(price)
            stock = int(stock)
        except ValueError:
            errors.append("Price and stock must be numbers.")

        if not all([name, brand, category, size, color]):
            errors.append("All fields are required.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("add_product.html")

        execute_db(
            """INSERT INTO products
               (name, brand, category, size, color, price, stock, added_by, added_on)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (name, brand, category, size, color, price, stock,
             session["user_id"], datetime.now().strftime("%Y-%m-%d")),
        )
        flash("Product added successfully!", "success")
        return redirect(url_for("my_products"))

    return render_template("add_product.html")


@app.route("/my_products")
@login_required
def my_products():
    products = query_db(
        "SELECT * FROM products WHERE added_by=? ORDER BY added_on DESC",
        [session["user_id"]],
    )
    return render_template("my_products.html", products=products)


@app.route("/edit_product/<int:pid>", methods=["GET", "POST"])
@login_required
def edit_product(pid):
    product = query_db("SELECT * FROM products WHERE id=?", [pid], one=True)

    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for("my_products"))

    # Only owner or admin can edit
    if product["added_by"] != session["user_id"] and session.get("role") != "admin":
        flash("You don't have permission to edit this product.", "danger")
        return redirect(url_for("my_products"))

    if request.method == "POST":
        name     = request.form.get("name", "").strip()
        brand    = request.form.get("brand", "").strip()
        category = request.form.get("category", "").strip()
        size     = request.form.get("size", "").strip()
        color    = request.form.get("color", "").strip()
        price    = request.form.get("price", 0)
        stock    = request.form.get("stock", 0)

        try:
            price = float(price)
            stock = int(stock)
        except ValueError:
            flash("Price and stock must be valid numbers.", "danger")
            return render_template("edit_product.html", product=product)

        execute_db(
            """UPDATE products
               SET name=?, brand=?, category=?, size=?, color=?, price=?, stock=?
               WHERE id=?""",
            (name, brand, category, size, color, price, stock, pid),
        )
        flash("Product updated successfully!", "success")
        return redirect(url_for("my_products"))

    return render_template("edit_product.html", product=product)


@app.route("/delete_product/<int:pid>", methods=["POST"])
@login_required
def delete_product(pid):
    product = query_db("SELECT * FROM products WHERE id=?", [pid], one=True)

    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for("my_products"))

    if product["added_by"] != session["user_id"] and session.get("role") != "admin":
        flash("Permission denied.", "danger")
        return redirect(url_for("my_products"))

    execute_db("DELETE FROM orders WHERE product_id=?", [pid])
    execute_db("DELETE FROM products WHERE id=?", [pid])
    flash("Product deleted.", "success")

    if session.get("role") == "admin":
        return redirect(url_for("admin_products"))
    return redirect(url_for("my_products"))


@app.route("/order/<int:pid>", methods=["POST"])
@login_required
def place_order(pid):
    """Place an order for a product."""
    product = query_db("SELECT * FROM products WHERE id=?", [pid], one=True)
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for("home"))

    qty = int(request.form.get("quantity", 1))
    if qty < 1:
        qty = 1
    if qty > product["stock"]:
        flash("Not enough stock available.", "danger")
        return redirect(url_for("product_detail", pid=pid))

    total = round(product["price"] * qty, 2)
    execute_db(
        """INSERT INTO orders (user_id, product_id, quantity, total_price, status, order_date)
           VALUES (?,?,?,?,?,?)""",
        (session["user_id"], pid, qty, total, "Pending",
         datetime.now().strftime("%Y-%m-%d")),
    )
    execute_db("UPDATE products SET stock=stock-? WHERE id=?", [qty, pid])
    flash("Order placed successfully!", "success")
    return redirect(url_for("user_dashboard"))


# ──────────────────────────────────────────────
# Admin Routes  (hidden – no link in public nav)
# ──────────────────────────────────────────────
@app.route("/manage-sy-x9k2")
@admin_required
def admin_panel():
    total_users    = query_db("SELECT COUNT(*) FROM users WHERE role='user'", one=True)[0]
    total_products = query_db("SELECT COUNT(*) FROM products", one=True)[0]
    total_orders   = query_db("SELECT COUNT(*) FROM orders", one=True)[0]
    revenue        = query_db(
        "SELECT COALESCE(SUM(total_price),0) FROM orders WHERE status='Delivered'", one=True
    )[0]

    # Chart data – orders per month
    monthly = query_db(
        """SELECT strftime('%Y-%m', order_date) AS month, COUNT(*) AS cnt
           FROM orders GROUP BY month ORDER BY month LIMIT 12"""
    )
    months        = [r["month"] for r in monthly]
    monthly_count = [r["cnt"]   for r in monthly]

    # Category breakdown
    cat_data = query_db(
        "SELECT category, COUNT(*) AS cnt FROM products GROUP BY category"
    )
    cat_labels  = [r["category"] for r in cat_data]
    cat_counts  = [r["cnt"]      for r in cat_data]

    users   = query_db("SELECT * FROM users ORDER BY created DESC")
    orders  = query_db(
        """SELECT o.*, u.username, p.name AS pname
           FROM orders o
           JOIN users    u ON o.user_id=u.id
           JOIN products p ON o.product_id=p.id
           ORDER BY o.order_date DESC"""
    )

    return render_template(
        "admin.html",
        total_users=total_users,
        total_products=total_products,
        total_orders=total_orders,
        revenue=revenue,
        users=users,
        orders=orders,
        months=months,
        monthly_count=monthly_count,
        cat_labels=cat_labels,
        cat_counts=cat_counts,
    )


@app.route("/manage-sy-x9k2/products")
@admin_required
def admin_products():
    products = query_db(
        """SELECT p.*, u.username AS owner
           FROM products p LEFT JOIN users u ON p.added_by=u.id
           ORDER BY p.added_on DESC"""
    )
    return render_template("admin_products.html", products=products)


@app.route("/manage-sy-x9k2/delete_user/<int:uid>", methods=["POST"])
@admin_required
def admin_delete_user(uid):
    if uid == session["user_id"]:
        flash("You cannot delete your own account.", "warning")
        return redirect(url_for('admin_panel'))
    execute_db("DELETE FROM orders  WHERE user_id=?",    [uid])
    execute_db("DELETE FROM products WHERE added_by=?",  [uid])
    execute_db("DELETE FROM users   WHERE id=?",          [uid])
    flash("User deleted.", "success")
    return redirect(url_for('admin_panel'))


@app.route("/manage-sy-x9k2/update_order_status/<int:oid>", methods=["POST"])
@admin_required
def update_order_status(oid):
    status = request.form.get("status", "Pending")
    execute_db("UPDATE orders SET status=? WHERE id=?", [status, oid])
    flash("Order status updated.", "success")
    return redirect(url_for('admin_panel'))


# ──────────────────────────────────────────────
# Run
# ──────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
else:
    # Called by gunicorn
    with app.app_context():
        init_db()
