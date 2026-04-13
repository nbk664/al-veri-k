from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from datetime import datetime
import os

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "local-marketplace-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///marketplace.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_PERMANENT"] = False
app.config["ADMIN_SECRET"] = os.environ.get("ADMIN_SECRET", "toy-admin")

bcrypt = Bcrypt(app)
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    email = db.Column(db.String(128), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    orders = db.relationship("Order", backref="buyer", lazy=True)

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    products = db.relationship("Product", backref="category", lazy=True)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    brand = db.Column(db.String(80), nullable=False)
    condition = db.Column(db.String(32), nullable=False)
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=1)
    sold = db.Column(db.Boolean, default=False)
    image_query = db.Column(db.String(120), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("category.id"), nullable=False)
    orders = db.relationship("Order", backref="product", lazy=True)

    @property
    def image_url(self):
        return f"https://source.unsplash.com/featured/640x480/?{self.image_query}"

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    price = db.Column(db.Float, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    note = db.Column(db.String(140), default="Online purchase")

    @property
    def formatted_date(self):
        return self.created_at.strftime("%Y-%m-%d %H:%M")

def init_db():
    db.create_all()
    if not Category.query.first():
        categories = ["LEGO", "Funko", "Action Figure", "Anime", "Retro Toy"]
        for name in categories:
            db.session.add(Category(name=name))
        db.session.commit()

    if not Product.query.first():
        product_rows = [
            {
                "title": "Star Warriors X-2000",
                "brand": "Kinetic Toys",
                "condition": "Sıfır",
                "price": 145.00,
                "image_query": "toy action figure",
                "category_name": "Action Figure",
            },
            {
                "title": "Ninja Clan Collectible",
                "brand": "Funko",
                "condition": "Kutusu Açılmış",
                "price": 72.50,
                "image_query": "funko pop toy",
                "category_name": "Funko",
            },
            {
                "title": "Galactic Cruiser Set",
                "brand": "LEGO",
                "condition": "Sıfır",
                "price": 220.00,
                "image_query": "lego spaceship",
                "category_name": "LEGO",
            },
            {
                "title": "Samurai Hero Figure",
                "brand": "Collector's Vault",
                "condition": "Hasarlı",
                "price": 35.00,
                "image_query": "anime figure damaged",
                "category_name": "Anime",
            },
            {
                "title": "Retro Robot Defender",
                "brand": "Vintage Lane",
                "condition": "Kutusu Açılmış",
                "price": 89.99,
                "image_query": "retro toy robot",
                "category_name": "Retro Toy",
            },
        ]
        for data in product_rows:
            category = Category.query.filter_by(name=data["category_name"]).first()
            db.session.add(Product(
                title=data["title"],
                brand=data["brand"],
                condition=data["condition"],
                price=data["price"],
                image_query=data["image_query"],
                category=category,
                stock=1,
            ))
        db.session.commit()

@app.before_first_request
def ensure_database():
    init_db()

def current_user():
    user_id = session.get("user_id")
    if user_id:
        return User.query.get(user_id)
    return None

def cart_items():
    cart = session.get("cart", {})
    items = []
    for product_id in list(cart.keys()):
        product = Product.query.get(int(product_id))
        if product and not product.sold and product.stock > 0:
            items.append(product)
        else:
            cart.pop(product_id, None)
    session["cart"] = cart
    return items

@app.context_processor
def inject_globals():
    return {
        "current_user": current_user(),
        "cart_count": len(session.get("cart", {})),
        "is_admin": session.get("is_admin", False),
        "categories": Category.query.order_by(Category.name).all(),
    }

@app.route("/")
def index():
    category_id = request.args.get("category", type=int)
    condition = request.args.get("condition", "")
    search = request.args.get("search", "")
    products = Product.query.filter(Product.sold.is_(False), Product.stock > 0)

    if category_id:
        products = products.filter_by(category_id=category_id)
    if condition:
        products = products.filter_by(condition=condition)
    if search:
        products = products.filter(Product.title.ilike(f"%{search}%"))

    products = products.order_by(Product.id.desc()).all()
    return render_template("index.html", products=products, selected_category=category_id, selected_condition=condition, search=search)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or not password:
            flash("Lütfen tüm alanları doldurun.", "danger")
            return redirect(url_for("register"))
        if User.query.filter_by(email=email).first():
            flash("Bu e-posta zaten kayıtlı.", "danger")
            return redirect(url_for("register"))
        hashed = bcrypt.generate_password_hash(password).decode("utf-8")
        user = User(name=name, email=email, password_hash=hashed)
        db.session.add(user)
        db.session.commit()
        session["user_id"] = user.id
        flash("Kayıt başarılı. Hoş geldiniz!", "success")
        return redirect(url_for("index"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session["user_id"] = user.id
            flash("Başarılı giriş.", "success")
            return redirect(url_for("index"))
        flash("E-posta veya şifre hatalı.", "danger")
        return redirect(url_for("login"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("cart", None)
    session.pop("is_admin", None)
    flash("Oturum kapatıldı.", "info")
    return redirect(url_for("index"))

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        secret = request.form.get("secret", "").strip()
        if secret == app.config["ADMIN_SECRET"]:
            session["is_admin"] = True
            flash("Admin paneline giriş yaptı.", "success")
            return redirect(url_for("admin_products"))
        flash("Admin anahtarı hatalı.", "danger")
        return redirect(url_for("admin_login"))
    return render_template("admin_login.html")

@app.route("/admin-logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("Admin oturumu kapatıldı.", "info")
    return redirect(url_for("index"))

@app.route("/admin/products")
def admin_products():
    if not session.get("is_admin"):
        flash("Admin paneline erişim için yetki gerekli.", "warning")
        return redirect(url_for("admin_login"))
    products = Product.query.order_by(Product.id.desc()).all()
    return render_template("admin_products.html", products=products)

@app.route("/admin/products/new", methods=["GET", "POST"])
def admin_new_product():
    if not session.get("is_admin"):
        flash("Admin paneline erişim için yetki gerekli.", "warning")
        return redirect(url_for("admin_login"))
    categories = Category.query.order_by(Category.name).all()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        brand = request.form.get("brand", "").strip()
        condition = request.form.get("condition", "").strip()
        price = request.form.get("price", "0").strip()
        stock = request.form.get("stock", "1").strip()
        image_query = request.form.get("image_query", "toy").strip() or "toy"
        category_id = request.form.get("category_id", type=int)
        if not title or not brand or not condition or not price or not category_id:
            flash("Lütfen tüm alanları eksiksiz doldurun.", "danger")
            return redirect(url_for("admin_new_product"))
        try:
            price = float(price)
            stock = int(stock)
        except ValueError:
            flash("Fiyat ve stok sayısı geçerli olmalı.", "danger")
            return redirect(url_for("admin_new_product"))
        category = Category.query.get(category_id)
        if not category:
            flash("Geçersiz kategori seçimi.", "danger")
            return redirect(url_for("admin_new_product"))
        product = Product(
            title=title,
            brand=brand,
            condition=condition,
            price=price,
            stock=max(stock, 1),
            image_query=image_query,
            category=category,
            sold=False,
        )
        db.session.add(product)
        db.session.commit()
        flash("Yeni ürün başarıyla eklendi.", "success")
        return redirect(url_for("admin_products"))
    return render_template("admin_product_form.html", categories=categories, product=None, action=url_for("admin_new_product"), title="Yeni Ürün Ekle")

@app.route("/admin/products/<int:product_id>/edit", methods=["GET", "POST"])
def admin_edit_product(product_id):
    if not session.get("is_admin"):
        flash("Admin paneline erişim için yetki gerekli.", "warning")
        return redirect(url_for("admin_login"))
    product = Product.query.get_or_404(product_id)
    categories = Category.query.order_by(Category.name).all()
    if request.method == "POST":
        product.title = request.form.get("title", product.title).strip()
        product.brand = request.form.get("brand", product.brand).strip()
        product.condition = request.form.get("condition", product.condition).strip()
        product.image_query = request.form.get("image_query", product.image_query).strip() or product.image_query
        try:
            product.price = float(request.form.get("price", product.price))
            product.stock = int(request.form.get("stock", product.stock))
        except ValueError:
            flash("Fiyat ve stok sayısı geçerli olmalı.", "danger")
            return redirect(url_for("admin_edit_product", product_id=product.id))
        category_id = request.form.get("category_id", type=int)
        category = Category.query.get(category_id)
        if category:
            product.category = category
        db.session.commit()
        flash("Ürün bilgileri güncellendi.", "success")
        return redirect(url_for("admin_products"))
    return render_template("admin_product_form.html", categories=categories, product=product, action=url_for("admin_edit_product", product_id=product.id), title="Ürünü Düzenle")

@app.route("/admin/products/<int:product_id>/archive", methods=["POST"])
def admin_archive_product(product_id):
    if not session.get("is_admin"):
        flash("Admin paneline erişim için yetki gerekli.", "warning")
        return redirect(url_for("admin_login"))
    product = Product.query.get_or_404(product_id)
    if product.sold:
        product.sold = False
        product.stock = max(product.stock, 1)
        flash("Ürün arşivden çıkarıldı.", "success")
    else:
        product.sold = True
        product.stock = 0
        flash("Ürün arşivlendi.", "success")
    db.session.commit()
    return redirect(url_for("admin_products"))

@app.route("/admin/products/<int:product_id>/delete", methods=["POST"])
def admin_delete_product(product_id):
    if not session.get("is_admin"):
        flash("Admin paneline erişim için yetki gerekli.", "warning")
        return redirect(url_for("admin_login"))
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash("Ürün silindi.", "success")
    return redirect(url_for("admin_products"))

@app.route("/cart")
def cart_page():
    if not current_user():
        flash("Sepetinize erişmek için giriş yapın.", "warning")
        return redirect(url_for("login"))
    items = cart_items()
    total = sum(item.price for item in items)
    return render_template("cart.html", items=items, total=total)

@app.route("/add-to-cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    if not current_user():
        return jsonify({"success": False, "message": "Lütfen satın almak için giriş yapın."}), 401
    product = Product.query.get_or_404(product_id)
    if product.sold or product.stock < 1:
        return jsonify({"success": False, "message": "Ürün artık mevcut değil."}), 400
    cart = session.get("cart", {})
    cart[str(product_id)] = 1
    session["cart"] = cart
    return jsonify({"success": True, "cartCount": len(cart)})

@app.route("/sync-cart", methods=["POST"])
def sync_cart():
    payload = request.get_json() or {}
    cart_ids = payload.get("cart", [])
    if current_user() and isinstance(cart_ids, list):
        cart = session.get("cart", {})
        for raw_id in cart_ids:
            try:
                product_id = int(raw_id)
                product = Product.query.get(product_id)
                if product and not product.sold and product.stock > 0:
                    cart[str(product_id)] = 1
            except ValueError:
                continue
        session["cart"] = cart
        return jsonify({"success": True, "cartCount": len(cart)})
    return jsonify({"success": False, "cartCount": len(session.get("cart", {}))})

@app.route("/remove-from-cart/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart
    return redirect(url_for("cart_page"))

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    user = current_user()
    if not user:
        flash("Ödeme yapabilmek için giriş yapın.", "warning")
        return redirect(url_for("login"))
    items = cart_items()
    if not items:
        flash("Sepetiniz boş.", "warning")
        return redirect(url_for("index"))
    if request.method == "POST":
        card_number = request.form.get("card_number", "").strip()
        expiry = request.form.get("expiry", "").strip()
        cvv = request.form.get("cvv", "").strip()
        if not card_number or not expiry or not cvv:
            flash("Lütfen kart bilgilerini eksiksiz doldurun.", "danger")
            return redirect(url_for("checkout"))
        unavailable = [p for p in items if p.sold or p.stock < 1]
        if unavailable:
            flash("Sepetinizde artık bulunmayan ürünler var. Lütfen sepetinizi güncelleyin.", "danger")
            return redirect(url_for("cart_page"))
        for item in items:
            item.stock = 0
            item.sold = True
            order = Order(price=item.price, buyer=user, product=item, note="Kredi kartı ödemesi tamamlandı")
            db.session.add(order)
        db.session.commit()
        session["cart"] = {}
        flash("Ödemeniz başarıyla alındı. Ürünler satıldı.", "success")
        return redirect(url_for("order_success"))
    total = sum(item.price for item in items)
    return render_template("checkout.html", items=items, total=total)

@app.route("/order-success")
def order_success():
    return render_template("order_success.html")

@app.route("/dashboard")
def dashboard():
    user = current_user()
    if not user:
        flash("Dashboard için giriş yapın.", "warning")
        return redirect(url_for("login"))
    orders = Order.query.filter_by(user_id=user.id).order_by(Order.created_at.desc()).all()
    total_spent = sum(order.price for order in orders)
    return render_template("dashboard.html", orders=orders, total_spent=total_spent)

if __name__ == "__main__":
    app.run(debug=True)
