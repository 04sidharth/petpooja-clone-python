from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user
from ..models import db, User, Restaurant, UserRole
import uuid

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email    = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email, active=True).first()
        if user and user.check_password(password):
            login_user(user, remember=True)
            return redirect(url_for("dashboard.index"))
        flash("Invalid email or password.", "error")

    return render_template("auth/login.html")


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        f = request.form
        # Create restaurant
        restaurant = Restaurant(
            id=uuid.uuid4().hex,
            name=f.get("restaurant_name", "").strip(),
            gst_number=f.get("gst_number", "").strip() or None,
            email=f.get("email", "").strip().lower(),
            phone=f.get("phone", "").strip() or None,
            city=f.get("city", "").strip() or None,
            state=f.get("state", "").strip() or None,
        )
        db.session.add(restaurant)
        db.session.flush()  # get restaurant.id

        # Create owner user
        user = User(
            id=uuid.uuid4().hex,
            restaurant_id=restaurant.id,
            email=f.get("email", "").strip().lower(),
            name=f.get("owner_name", "").strip(),
            phone=f.get("phone", "").strip() or None,
            role=UserRole.OWNER,
        )
        user.set_password(f.get("password", ""))
        db.session.add(user)
        db.session.commit()

        login_user(user, remember=True)
        flash("Restaurant account created! Welcome.", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("auth/signup.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("auth.login"))


@auth_bp.route("/demo-login")
def demo_login():
    """One-click demo login — creates demo data if needed."""
    from ..models import Category, MenuItem, Section, Table, Customer, StockItem, FoodType, TableStatus

    DEMO_EMAIL = "demo@restaurant.com"

    # Find or create demo user
    user = User.query.filter_by(email=DEMO_EMAIL).first()

    if not user:
        # Create demo restaurant
        rest = Restaurant(
            id=uuid.uuid4().hex,
            name="Spice Garden",
            gst_number="27AABCU9603R1ZX",
            email=DEMO_EMAIL,
            phone="9876543210",
            city="Mumbai",
            state="Maharashtra",
            invoice_prefix="SGR",
        )
        db.session.add(rest)
        db.session.flush()

        # Create owner
        user = User(
            id=uuid.uuid4().hex,
            restaurant_id=rest.id,
            email=DEMO_EMAIL,
            name="Demo Owner",
            role=UserRole.OWNER,
        )
        user.set_password("demo123")
        db.session.add(user)
        db.session.flush()

        # Seed categories
        cats = {}
        for name in ["Starters", "Main Course", "Breads", "Beverages", "Desserts"]:
            c = Category(id=uuid.uuid4().hex, restaurant_id=rest.id, name=name)
            db.session.add(c)
            cats[name] = c
        db.session.flush()

        # Seed menu items
        menu_data = [
            ("Paneer Tikka",         "Starters",     320, FoodType.VEG),
            ("Chicken 65",           "Starters",     280, FoodType.NONVEG),
            ("Dal Makhani",          "Main Course",  260, FoodType.VEG),
            ("Butter Chicken",       "Main Course",  340, FoodType.NONVEG),
            ("Paneer Butter Masala", "Main Course",  300, FoodType.VEG),
            ("Biryani (Veg)",        "Main Course",  280, FoodType.VEG),
            ("Biryani (Chicken)",    "Main Course",  320, FoodType.NONVEG),
            ("Garlic Naan",          "Breads",        60, FoodType.VEG),
            ("Butter Roti",          "Breads",        40, FoodType.VEG),
            ("Mango Lassi",          "Beverages",     90, FoodType.VEG),
            ("Masala Chai",          "Beverages",     40, FoodType.VEG),
            ("Cold Coffee",          "Beverages",    110, FoodType.VEG),
            ("Gulab Jamun",          "Desserts",      80, FoodType.VEG),
            ("Ice Cream",            "Desserts",     120, FoodType.VEG),
        ]
        for name, cat_name, price, food_type in menu_data:
            item = MenuItem(
                id=uuid.uuid4().hex,
                restaurant_id=rest.id,
                category_id=cats[cat_name].id,
                name=name,
                base_price=price,
                tax_rate=5,
                food_type=food_type,
            )
            db.session.add(item)

        # Seed sections + tables
        for sec_name, table_names in [("Indoor", ["T1","T2","T3","T4","T5","T6"]),
                                       ("Outdoor", ["OT1","OT2","OT3"]),
                                       ("Private", ["VIP1","VIP2"])]:
            sec = Section(id=uuid.uuid4().hex, restaurant_id=rest.id, name=sec_name)
            db.session.add(sec)
            db.session.flush()
            for i, tname in enumerate(table_names):
                status = TableStatus.OCCUPIED if i < 2 else TableStatus.FREE
                t = Table(id=uuid.uuid4().hex, restaurant_id=rest.id,
                          section_id=sec.id, name=tname, capacity=4, status=status)
                db.session.add(t)

        # Seed customers
        customer_data = [
            ("Rahul Sharma", "9876543210", 42, 28400, 284),
            ("Priya Mehta",  "9988776655", 28, 18200, 182),
            ("Arjun Singh",  "9123456780", 15, 8900,  89),
            ("Kavya Reddy",  "9000011122", 8,  4200,  42),
            ("Amit Kumar",   "9111222333", 3,  1800,  18),
        ]
        for name, phone, orders, spend, pts in customer_data:
            c = Customer(id=uuid.uuid4().hex, restaurant_id=rest.id,
                         phone=phone, name=name, total_orders=orders,
                         total_spend=spend, loyalty_points=pts)
            db.session.add(c)

        # Seed inventory
        stock_data = [
            ("Chicken",  "KG",     8.5,  5.0,  320),
            ("Paneer",   "KG",     2.1,  3.0,  280),   # low stock
            ("Rice",     "KG",    25.0,  10.0, 60),
            ("Tomatoes", "KG",     4.0,  2.0,  40),
            ("Cream",    "LITRE",  1.2,  2.0,  180),   # low stock
            ("Naan Flour","KG",   12.0,  5.0,  50),
        ]
        for name, unit, qty, min_qty, cost in stock_data:
            si = StockItem(id=uuid.uuid4().hex, restaurant_id=rest.id,
                           name=name, unit=unit, current_qty=qty,
                           min_qty=min_qty, cost_per_unit=cost)
            db.session.add(si)

        db.session.commit()
        flash("Demo account ready! Explore Spice Garden Restaurant.", "success")
    else:
        flash("Welcome back to the demo!", "success")

    login_user(user, remember=True)
    return redirect(url_for("dashboard.index"))
