import sqlite3
import random
import string
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "quickkart-secret-key-change-later"
DB_NAME = "store.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def make_referral_code(name):
    prefix = "".join(c for c in name.upper() if c.isalpha())[:4] or "QK"
    suffix = "".join(random.choices(string.digits, k=4))
    return f"{prefix}{suffix}"


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            phone TEXT DEFAULT '',
            address TEXT DEFAULT '',
            referral_code TEXT UNIQUE,
            referral_credits INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            unit TEXT NOT NULL,
            image_url TEXT NOT NULL,
            description TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            UNIQUE(user_id, product_id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subtotal REAL NOT NULL,
            discount REAL DEFAULT 0,
            total_amount REAL NOT NULL,
            payment_method TEXT NOT NULL,
            coupon_used TEXT DEFAULT '',
            address TEXT NOT NULL,
            status TEXT DEFAULT 'Placed',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("SELECT COUNT(*) FROM products")
    if cur.fetchone()[0] == 0:
        sample_products = [
            # Original 10
            ("Fresh Amul Milk", "Dairy", 34, "500 ml", "https://images.unsplash.com/photo-1550583724-b2692b85b150?w=500&h=500&fit=crop", "Pasteurized toned fresh milk rich in calcium and protein. Delivered chilled straight from the dairy."),
            ("Brown Bread", "Dairy", 45, "400 g", "https://images.unsplash.com/photo-1509440159596-0249088772ff?w=500&h=500&fit=crop", "Soft, freshly baked whole wheat brown bread packed with fiber for a healthy breakfast."),
            ("Farm Fresh Eggs", "Dairy", 65, "6 pcs", "https://images.unsplash.com/photo-1582722872445-44dc5f7e3c8f?w=500&h=500&fit=crop", "Clean, nutrient-rich farm fresh white eggs. High in protein and carefully packed to prevent breakage."),
            ("Salted Potato Chips", "Snacks", 20, "52 g", "https://images.unsplash.com/photo-1566478989037-eec170784d0b?w=500&h=500&fit=crop", "Crispy, thinly sliced golden potato chips lightly tossed with classic sea salt."),
            ("Chocolate Cookies", "Snacks", 35, "120 g", "https://images.unsplash.com/photo-1499636136210-6f4ee915583e?w=500&h=500&fit=crop", "Crunchy baked cookies loaded with rich chocolate chips—perfect with milk or evening tea."),
            ("Coca-Cola Can", "Drinks", 40, "300 ml", "https://images.unsplash.com/photo-1622483767028-3f66f32aef97?w=500&h=500&fit=crop", "Refreshing chilled sparkling cola beverage. Best served ice-cold."),
            ("Fresh Orange Juice", "Drinks", 95, "1 L", "https://images.unsplash.com/photo-1600271886742-f049cd451bba?w=500&h=500&fit=crop", "100% refreshing orange juice packed with Vitamin C and zero added preservatives."),
            ("Basmati Rice", "Groceries", 110, "1 kg", "https://images.unsplash.com/photo-1586201375761-83865001e31c?w=500&h=500&fit=crop", "Long-grain aromatic basmati rice ideal for biryani, pulao, and everyday steamed rice."),
            ("Toor Dal", "Groceries", 145, "1 kg", "https://images.unsplash.com/photo-1515543904379-3d757afe72e4?w=500&h=500&fit=crop", "Unpolished, protein-rich split pigeon peas sourced for everyday home-style dal."),
            ("Fresh Bananas", "Fruits", 50, "6 pcs", "https://images.unsplash.com/photo-1571771894821-ce9b6c11b08e?w=500&h=500&fit=crop", "Naturally ripened sweet yellow bananas packed with potassium and instant energy."),
            # 10 New Products
            ("Kurkure Masala Munch", "Snacks", 20, "82 g", "https://images.unsplash.com/photo-1621447504864-d8686e12698c?w=500&h=500&fit=crop", "Crunchy, spicy Indian masala puffs—your go-to evening tea-time snack."),
            ("Classic Cream & Onion Chips", "Snacks", 25, "55 g", "https://images.unsplash.com/photo-1599490659213-e2b9527bd087?w=500&h=500&fit=crop", "Crispy ridged potato chips coated in tangy sour cream and onion seasoning."),
            ("Fresh Red Tomatoes", "Vegetables", 40, "1 kg", "https://images.unsplash.com/photo-1592924357228-91a4daadcfea?w=500&h=500&fit=crop", "Farm-fresh juicy red tomatoes ideal for curries, salads, and chutneys."),
            ("Red Onions", "Vegetables", 45, "1 kg", "https://images.unsplash.com/photo-1508747703725-719777637510?w=500&h=500&fit=crop", "Essential kitchen staple red onions, handpicked for freshness and shelf life."),
            ("Fresh Potatoes", "Vegetables", 35, "1 kg", "https://images.unsplash.com/photo-1518977676601-b53f82aba655?w=500&h=500&fit=crop", "Clean, firm all-purpose potatoes great for fries, curries, and parathas."),
            ("Shimla Red Apples", "Fruits", 160, "4 pcs", "https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?w=500&h=500&fit=crop", "Crisp, sweet, and juicy Shimla apples packed with antioxidants and fiber."),
            ("Sweet Green Grapes", "Fruits", 90, "500 g", "https://images.unsplash.com/photo-1537640538966-79f369143f8f?w=500&h=500&fit=crop", "Seedless, refreshingly sweet green grapes washed and ready to eat."),
            ("Vanilla Ice Cream Tub", "Ice Cream", 150, "500 ml", "https://images.unsplash.com/photo-1570197788417-0e82375c9371?w=500&h=500&fit=crop", "Creamy classic Madagascar vanilla bean ice cream delivered frozen to your door."),
            ("Chocolate Ice Cream Cone", "Ice Cream", 45, "120 ml", "https://images.unsplash.com/photo-1563805042-7684c019e1cb?w=500&h=500&fit=crop", "Rich chocolate ice cream topped with crunchy roasted nuts in a waffle cone."),
            ("Mango Ice Cream Cup", "Ice Cream", 40, "100 ml", "https://images.unsplash.com/photo-1501443762994-82bd5dace89a?w=500&h=500&fit=crop", "Smooth Alphonso mango ice cream bursting with real tropical mango flavor."),
        ]
        cur.executemany(
            "INSERT INTO products (name, category, price, unit, image_url, description) VALUES (?, ?, ?, ?, ?, ?)",
            sample_products
        )

    conn.commit()
    conn.close()


init_db()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def get_cart_summary(user_id):
    conn = get_db()
    row = conn.execute("""
        SELECT COALESCE(SUM(c.quantity), 0) AS count,
               COALESCE(SUM(c.quantity * p.price), 0) AS total
        FROM cart c
        JOIN products p ON c.product_id = p.id
        WHERE c.user_id = ?
    """, (user_id,)).fetchone()
    conn.close()
    return {"count": row["count"], "total": row["total"]}


@app.route("/")
def index():
    category = request.args.get("category", "All")
    query = request.args.get("q", "").strip()
    conn = get_db()

    categories = [r["category"] for r in conn.execute("SELECT DISTINCT category FROM products").fetchall()]

    sql = "SELECT * FROM products WHERE 1=1"
    params = []
    if category and category != "All":
        sql += " AND category = ?"
        params.append(category)
    if query:
        sql += " AND name LIKE ?"
        params.append(f"%{query}%")

    products = conn.execute(sql, params).fetchall()

    cart_quantities = {}
    cart_summary = {"count": 0, "total": 0}
    if "user_id" in session:
        rows = conn.execute("SELECT product_id, quantity FROM cart WHERE user_id = ?", (session["user_id"],)).fetchall()
        cart_quantities = {r["product_id"]: r["quantity"] for r in rows}
        cart_summary = get_cart_summary(session["user_id"])

    conn.close()
    return render_template(
        "index.html",
        products=products,
        categories=categories,
        selected_category=category,
        query=query,
        cart_quantities=cart_quantities,
        cart_summary=cart_summary
    )


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not product:
        conn.close()
        flash("Product not found.")
        return redirect(url_for("index"))

    qty = 0
    cart_summary = {"count": 0, "total": 0}
    if "user_id" in session:
        row = conn.execute(
            "SELECT quantity FROM cart WHERE user_id = ? AND product_id = ?",
            (session["user_id"], product_id)
        ).fetchone()
        qty = row["quantity"] if row else 0
        cart_summary = get_cart_summary(session["user_id"])

    conn.close()
    return render_template("product.html", product=product, qty=qty, cart_summary=cart_summary)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        ref_input = request.form.get("referral_code", "").strip().upper()
        my_ref_code = make_referral_code(name)

        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (name, email, password_hash, referral_code) VALUES (?, ?, ?, ?)",
                (name, email, generate_password_hash(password), my_ref_code)
            )
            # Reward referrer with 1 credit (20% off next order)
            if ref_input:
                referrer = conn.execute("SELECT id FROM users WHERE referral_code = ?", (ref_input,)).fetchone()
                if referrer:
                    conn.execute(
                        "UPDATE users SET referral_credits = referral_credits + 1 WHERE id = ?",
                        (referrer["id"],)
                    )
            conn.commit()
            flash("Account created! Please log in.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That email is already registered.")
        finally:
            conn.close()
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("index"))
        flash("Invalid email or password.")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    conn = get_db()
    if request.method == "POST":
        name = request.form["name"].strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        conn.execute(
            "UPDATE users SET name = ?, phone = ?, address = ? WHERE id = ?",
            (name, phone, address, session["user_id"])
        )
        conn.commit()
        session["user_name"] = name
        flash("Profile settings updated!")

    user = conn.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    conn.close()
    return render_template("settings.html", user=user)


@app.route("/api/cart/update", methods=["POST"])
def update_cart():
    if "user_id" not in session:
        return jsonify({"error": "login_required"}), 401

    data = request.get_json()
    product_id = int(data["product_id"])
    change = int(data["change"])
    user_id = session["user_id"]

    conn = get_db()
    row = conn.execute(
        "SELECT quantity FROM cart WHERE user_id = ? AND product_id = ?",
        (user_id, product_id)
    ).fetchone()

    new_qty = (row["quantity"] if row else 0) + change
    if new_qty <= 0:
        conn.execute("DELETE FROM cart WHERE user_id = ? AND product_id = ?", (user_id, product_id))
        new_qty = 0
    elif row:
        conn.execute(
            "UPDATE cart SET quantity = ? WHERE user_id = ? AND product_id = ?",
            (new_qty, user_id, product_id)
        )
    else:
        conn.execute(
            "INSERT INTO cart (user_id, product_id, quantity) VALUES (?, ?, ?)",
            (user_id, product_id, new_qty)
        )
    conn.commit()
    conn.close()

    summary = get_cart_summary(user_id)
    return jsonify({"quantity": new_qty, "count": summary["count"], "total": summary["total"]})


@app.route("/cart")
@login_required
def cart():
    conn = get_db()
    items = conn.execute("""
        SELECT p.id, p.name, p.unit, p.price, p.image_url, c.quantity,
               (p.price * c.quantity) AS subtotal
        FROM cart c
        JOIN products p ON c.product_id = p.id
        WHERE c.user_id = ?
    """, (session["user_id"],)).fetchall()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    conn.close()
    total = sum(item["subtotal"] for item in items)
    return render_template("cart.html", items=items, total=total, user=user)


@app.route("/checkout", methods=["POST"])
@login_required
def checkout():
    address = request.form.get("address", "").strip()
    payment_method = request.form.get("payment_method", "Cash on Delivery")
    coupon_code = request.form.get("coupon_code", "").strip().upper()

    if not address:
        flash("Please enter a delivery address.")
        return redirect(url_for("cart"))

    user_id = session["user_id"]
    summary = get_cart_summary(user_id)
    if summary["count"] == 0:
        flash("Your cart is empty.")
        return redirect(url_for("index"))

    subtotal = summary["total"]
    discount = 0
    applied_coupon = ""

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    if coupon_code == "NEWYEAR10":
        discount = round(subtotal * 0.10, 2)
        applied_coupon = "NEWYEAR10 (10% off)"
    elif coupon_code == "REFER20" and user["referral_credits"] > 0:
        discount = round(subtotal * 0.20, 2)
        applied_coupon = "REFER20 (20% off)"
        conn.execute(
            "UPDATE users SET referral_credits = referral_credits - 1 WHERE id = ?",
            (user_id,)
        )

    final_total = max(0, subtotal - discount)
    status = "Paid Online" if "Online" in payment_method else "Placed (COD)"

    conn.execute(
        """INSERT INTO orders (user_id, subtotal, discount, total_amount, payment_method, coupon_used, address, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, subtotal, discount, final_total, payment_method, applied_coupon, address, status)
    )
    conn.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

    flash(f"Order placed successfully! Paid via {payment_method}.")
    return redirect(url_for("orders"))


@app.route("/orders")
@login_required
def orders():
    conn = get_db()
    user_orders = conn.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC",
        (session["user_id"],)
    ).fetchall()
    conn.close()
    return render_template("orders.html", orders=user_orders)


if __name__ == "__main__":
    app.run(debug=True)
    
@app.route("/admin", methods=["GET", "POST"])
def admin():
    conn = get_db()
    if request.method == "POST":
        name = request.form["name"].strip()
        category = request.form["category"].strip()
        price = float(request.form["price"])
        unit = request.form["unit"].strip()
        image_url = request.form.get("image_url", "").strip() or "https://images.unsplash.com/photo-1542838132-92c53300491e?w=500&h=500&fit=crop"
        description = request.form.get("description", "").strip() or "Freshly stocked quality product delivered in 10 minutes."

        conn.execute(
            "INSERT INTO products (name, category, price, unit, image_url, description) VALUES (?, ?, ?, ?, ?, ?)",
            (name, category, price, unit, image_url, description)
        )
        conn.commit()
        flash(f"Added '{name}' to the store!")
        return redirect(url_for("admin"))

    products = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("admin.html", products=products)


@app.route("/admin/delete/<int:product_id>", methods=["POST"])
def admin_delete(product_id):
    conn = get_db()
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.execute("DELETE FROM cart WHERE product_id = ?", (product_id,))
    conn.commit()
    conn.close()
    flash("Product deleted.")
    return redirect(url_for("admin"))