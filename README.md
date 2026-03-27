# 👟 SY Traders — Kids Shoes Selling Website

A full-stack e-commerce web application built with **Python Flask**, **SQLite**, and **Chart.js** for college evaluation.

---

## 📋 Project Description

SY Traders is a Kids Shoes Selling Website — an e-commerce platform designed to provide a convenient and user-friendly online shopping experience for purchasing children's footwear. The website allows customers to browse a wide variety of kids' shoes categorized by age, size, brand, color, and price. It aims to simplify the process of selecting and buying comfortable, stylish, and durable footwear for children.

---

## 🛠️ Technology Stack

| Layer      | Technology          |
|------------|---------------------|
| Backend    | Python Flask 3.0    |
| Database   | SQLite (auto-init)  |
| Frontend   | HTML5, CSS3, JS     |
| Charts     | Chart.js 4.4        |
| Auth       | Werkzeug (bcrypt)   |
| Deployment | Render / Gunicorn   |

---

## 📁 Project Structure

```
sy_traders/
│
├── app.py                        # Main Flask application
├── requirements.txt              # Python dependencies
├── render.yaml                   # Render deployment config
│
├── templates/
│   ├── base.html                 # Shared layout (navbar, footer)
│   ├── index.html                # Public shop / home page
│   ├── login.html                # User login
│   ├── register.html             # User registration
│   ├── dashboard.html            # User order dashboard
│   ├── user_dashboard.html       # User order dashboard (same)
│   ├── admin.html                # Admin analytics panel
│   ├── admin_products.html       # Admin product management
│   ├── add_product.html          # Add new shoe listing
│   ├── my_products.html          # User's listed products
│   ├── edit_product.html         # Edit product form
│   └── product_detail.html       # Single product view + buy
│
└── static/
    └── style.css                 # Full responsive stylesheet
```

---

## ✅ Features

### Public
- Browse all kids' shoes with search, filter by category/brand, sort
- View individual product details with related products
- Responsive, modern UI with dark-themed admin panel

### User (after login)
- Register / Login / Logout with hashed passwords
- Place orders for shoes directly from the product page
- View personal order history with status tracking
- List new shoes for sale (Add / Edit / Delete own products)
- Dashboard with order stats (total orders, spent, pending, delivered)

### Admin (hidden panel)
- Access via `/syadmin` — no public link
- View all users and delete accounts
- View all orders and update their status (Pending → Shipped → Delivered → Cancelled)
- Manage all product listings (edit / delete any)
- Analytics dashboard with:
  - Orders by Month (Bar Chart)
  - Products by Category (Doughnut Chart)
  - Revenue, user count, product count cards

---

## 🔐 Default Admin Credentials

> **Keep these private — the admin panel URL is hidden from all public pages.**

| Field    | Value               |
|----------|---------------------|
| URL      | `/syadmin`          |
| Username | `syadmin`           |
| Password | `Admin@123`         |

---

## 🚀 Running Locally

### 1. Clone / download the project
```bash
cd sy_traders
```

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Mac/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the app
```bash
python app.py
```

### 5. Open in browser
```
http://127.0.0.1:5000
```

The SQLite database (`sy_traders.db`) is **created automatically** on first run with sample data (8 products, 4 orders, admin account).

---

## ☁️ Deploying on Render

### Option A — Automatic (render.yaml)
1. Push this project to a **GitHub repository**
2. Go to [render.com](https://render.com) → **New** → **Blueprint**
3. Connect your GitHub repo — Render reads `render.yaml` automatically
4. Click **Apply** — deployment starts instantly

### Option B — Manual
1. Push to GitHub
2. Go to [render.com](https://render.com) → **New Web Service**
3. Connect your repo
4. Fill in settings:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 8`
5. Add environment variable:
   - `SECRET_KEY` → any long random string (e.g. `sy_traders_super_secret_2024_xyz`)
6. Click **Create Web Service**

> ⚠️ **Note on SQLite on Render:** Render's free tier uses an ephemeral filesystem — the database resets on redeploy. For persistent data, upgrade to a paid plan with a disk, or migrate to PostgreSQL.

---

## 🗄️ Database Schema

```sql
-- Users
CREATE TABLE users (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    email    TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,          -- bcrypt hashed
    role     TEXT DEFAULT 'user',    -- 'user' or 'admin'
    created  TEXT NOT NULL
);

-- Products (shoes)
CREATE TABLE products (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL,
    brand    TEXT NOT NULL,
    category TEXT NOT NULL,
    size     TEXT NOT NULL,
    color    TEXT NOT NULL,
    price    REAL NOT NULL,
    stock    INTEGER DEFAULT 0,
    added_by INTEGER REFERENCES users(id),
    added_on TEXT NOT NULL
);

-- Orders
CREATE TABLE orders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER REFERENCES users(id),
    product_id  INTEGER REFERENCES products(id),
    quantity    INTEGER DEFAULT 1,
    total_price REAL NOT NULL,
    status      TEXT DEFAULT 'Pending',
    order_date  TEXT NOT NULL
);
```

---

## 🔒 Security Features

- Passwords hashed using **Werkzeug's PBKDF2-SHA256**
- Session-based authentication with Flask's signed cookies
- Role-based access control (`@login_required`, `@admin_required`)
- Input validation on both client-side (JS) and server-side (Python)
- Admin panel URL is **not linked anywhere** in the public UI
- Users can only edit/delete their own products (admin can edit all)

---

## 📊 Analytics

The admin dashboard includes real-time Chart.js visualizations:
- **Bar Chart** — Monthly order volume
- **Doughnut Chart** — Product distribution by category
- **Stat Cards** — Total users, products, orders, and revenue

---

*Built for college evaluation — SY Traders, 2024*
