from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from datetime import datetime
import os
import jinja2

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

TEMPLATES = {
    "base.html": '''<!DOCTYPE html>
<html lang="tr" class="dark">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{% block title %}Collectible Market{% endblock %}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
      :root { color-scheme: dark; }
      body { font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background-image: radial-gradient(circle at top left, rgba(168,85,247,0.12), transparent 25%), radial-gradient(circle at bottom right, rgba(59,130,246,0.16), transparent 20%); }
      .input-field { border: 1px solid rgba(148,163,184,0.15); background: rgba(15,23,42,0.85); color: #e2e8f0; padding: 0.85rem 1rem; border-radius: 1rem; box-shadow: inset 0 0 0 1px rgba(148,163,184,0.05); }
      .input-field:focus { outline: none; border-color: rgba(232,121,249,0.65); box-shadow: 0 0 0 4px rgba(168,85,247,0.12); }
      .btn-primary, .btn-secondary { display: inline-flex; align-items: center; justify-content: center; border-radius: 999px; font-weight: 700; padding: 0.9rem 1.4rem; transition: transform 0.2s ease, box-shadow 0.2s ease; }
      .btn-primary { background: linear-gradient(135deg, #a855f7, #06b6d4); color: white; box-shadow: 0 20px 50px rgba(168,85,247,0.2); }
      .btn-secondary { background: rgba(51,65,85,0.9); color: #e2e8f0; border: 1px solid rgba(148,163,184,0.18); }
      .btn-primary:hover, .btn-secondary:hover { transform: translateY(-1px); }
      .nav-link { padding: 0.75rem 1rem; border-radius: 999px; transition: background-color 0.2s ease; }
      .nav-link:hover { background: rgba(124,58,237,0.12); color: white; }
      .badge { background: rgba(74,222,128,0.12); color: #a7f3d0; border: 1px solid rgba(74,222,128,0.18); border-radius: 999px; padding: 0.45rem 0.95rem; }
      ::selection { background: rgba(234,179,8,0.45); }
    </style>
  </head>
  <body class="bg-[#050816] text-slate-100 min-h-screen selection:bg-fuchsia-600 selection:text-white">
    <header class="border-b border-slate-800/80 px-6 py-4 backdrop-blur-xl sticky top-0 bg-[#04060d]/90 z-50">
      <div class="max-w-7xl mx-auto flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <a href="{{ url_for('index') }}" class="flex items-center gap-3 text-white/90 hover:text-white">
          <span class="inline-flex h-10 w-10 items-center justify-center rounded-2xl bg-gradient-to-br from-fuchsia-500 to-cyan-400 text-lg font-black shadow-lg shadow-fuchsia-500/20">K</span>
          <div>
            <p class="text-sm uppercase tracking-[0.3em] text-fuchsia-400/90">Koleksiyon Pazarı</p>
            <h1 class="text-2xl font-semibold">İkinci El Figür & Oyuncak</h1>
          </div>
        </a>
        <nav class="flex flex-wrap items-center gap-3 text-sm text-slate-300">
          <a href="{{ url_for('index') }}" class="nav-link">Anasayfa</a>
          <a href="{{ url_for('dashboard') }}" class="nav-link">Dashboard</a>
          {% if is_admin %}
          <a href="{{ url_for('admin_products') }}" class="nav-link">Admin Paneli</a>
          <a href="{{ url_for('admin_logout') }}" class="nav-link">Admin Çıkış</a>
          {% else %}
          <a href="{{ url_for('admin_login') }}" class="nav-link">Admin Girişi</a>
          {% endif %}
          {% if current_user %}
          <span class="px-3 py-2 rounded-xl bg-slate-900/80 text-slate-100">{{ current_user.name }}</span>
          <a href="{{ url_for('logout') }}" class="nav-link">Çıkış</a>
          {% else %}
          <a href="{{ url_for('login') }}" class="nav-link">Giriş</a>
          <a href="{{ url_for('register') }}" class="nav-link">Kayıt</a>
          {% endif %}
          <a href="{{ url_for('cart_page') }}" class="relative nav-link">
            Sepet
            <span id="cartCount" class="ml-2 inline-flex h-6 min-w-[1.5rem] items-center justify-center rounded-full bg-fuchsia-500 text-xs font-semibold text-slate-950">{{ cart_count }}</span>
          </a>
        </nav>
      </div>
    </header>
    <main class="max-w-7xl mx-auto px-6 py-8">
      {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
      <div class="space-y-3 mb-6">
        {% for category, message in messages %}
        <div class="rounded-3xl border border-slate-700 bg-[#111827] px-5 py-4 text-sm shadow-lg shadow-fuchsia-500/10 text-slate-100">
          <strong class="capitalize text-fuchsia-300">{{ category }}</strong>
          <span class="ml-2">{{ message }}</span>
        </div>
        {% endfor %}
      </div>
      {% endif %}
      {% endwith %}
      {% block content %}{% endblock %}
    </main>
    <script>
      const cartKey = "marketplaceCart";
      function getSavedCart() {
        try { return JSON.parse(localStorage.getItem(cartKey) || "[]"); } catch { return []; }
      }
      function saveCart(ids) { localStorage.setItem(cartKey, JSON.stringify(ids)); updateCartCount(ids.length); }
      function updateCartCount(count) { const badge = document.getElementById("cartCount"); if (badge) { badge.textContent = count; } }
      function syncCartToServer() {
        const saved = getSavedCart(); if (!saved.length) return;
        fetch("/sync-cart", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ cart: saved }) })
          .then((res) => res.json())
          .then((data) => { if (data.success) updateCartCount(data.cartCount); });
      }
      function addToCart(productId) {
        const saved = new Set(getSavedCart()); saved.add(productId);
        saveCart([...saved]);
        fetch(`/add-to-cart/${productId}`, { method: "POST" })
          .then((res) => res.json())
          .then((data) => {
            if (!data.success) { alert(data.message || "Sepete eklenirken hata oluştu."); } else { updateCartCount(data.cartCount); }
          })
          .catch(() => { alert("Sunucuya bağlanırken sorun oldu."); });
      }
      document.addEventListener("DOMContentLoaded", () => { updateCartCount(getSavedCart().length); syncCartToServer(); });
    </script>
  </body>
</html>''',
    "index.html": '''{% extends "base.html" %}
{% block title %}Market | Koleksiyon Figürleri{% endblock %}
{% block content %}
<div class="grid gap-6 lg:grid-cols-[300px_1fr]">
  <aside class="space-y-6 rounded-3xl border border-slate-800/90 bg-[#08101f]/80 p-6 shadow-[0_0_40px_rgba(79,70,229,0.08)]">
    <div>
      <h2 class="text-lg font-semibold text-white">Filtrele</h2>
      <p class="mt-2 text-sm text-slate-400">Kategori ve ürün kondisyonuna göre hızlıca ara.</p>
    </div>
    <form method="get" class="space-y-4">
      <label class="block text-sm text-slate-200">Kategori</label>
      <select name="category" class="input-field w-full">
        <option value="">Tüm Kategoriler</option>
        {% for category in categories %}
        <option value="{{ category.id }}" {% if selected_category == category.id %}selected{% endif %}>{{ category.name }}</option>
        {% endfor %}
      </select>
      <label class="block text-sm text-slate-200">Kondisyon</label>
      <select name="condition" class="input-field w-full">
        <option value="">Tüm Kondisyonlar</option>
        {% for condition in ["Sıfır", "Kutusu Açılmış", "Hasarlı"] %}
        <option value="{{ condition }}" {% if selected_condition == condition %}selected{% endif %}>{{ condition }}</option>
        {% endfor %}
      </select>
      <label class="block text-sm text-slate-200">Arama</label>
      <input type="search" name="search" value="{{ search }}" placeholder="Ürün veya marka ara" class="input-field w-full" />
      <button type="submit" class="btn-primary w-full">Filtrele</button>
    </form>
  </aside>
  <section class="space-y-6">
    <div class="rounded-3xl border border-slate-800/90 bg-[#08101f]/80 p-6 shadow-[0_0_40px_rgba(236,72,153,0.08)]">
      <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <p class="text-sm uppercase tracking-[0.35em] text-fuchsia-400">Neon Koleksiyon</p>
          <h2 class="text-3xl font-semibold text-white">Öne çıkan ikinci el figürler</h2>
          <p class="mt-2 text-slate-400">Sadece orijinal, stok fotoğraflı ürünler ve gerçek kullanıcı deneyimi ile yerel mağazanız.</p>
        </div>
        <div class="flex flex-wrap gap-2 text-xs text-slate-300">
          <span class="badge">Dinamİk Fotoğraf</span>
          <span class="badge">Bcrypt Güvenlik</span>
          <span class="badge">Session + LocalStorage</span>
          <span class="badge">Kondisyon Filtresi</span>
        </div>
      </div>
    </div>
    <div class="grid gap-6 md:grid-cols-2 xl:grid-cols-3">
      {% for product in products %}
      <article class="group overflow-hidden rounded-[2rem] border border-slate-800/90 bg-[#09101f]/90 shadow-[0_0_45px_rgba(79,70,229,0.1)]">
        <div class="relative overflow-hidden">
          <img src="{{ product.image_url }}" alt="{{ product.title }}" class="h-64 w-full object-cover transition duration-500 group-hover:scale-105" />
          <span class="absolute left-4 top-4 rounded-full bg-fuchsia-500/90 px-3 py-1 text-xs uppercase tracking-[0.24em] text-white">{{ product.category.name }}</span>
          {% if product.condition %}
          <span class="absolute right-4 top-4 rounded-full bg-slate-950/80 px-3 py-1 text-xs uppercase tracking-[0.24em] text-slate-100">{{ product.condition }}</span>
          {% endif %}
          {% if product.sold or product.stock < 1 %}
          <span class="absolute inset-x-0 bottom-4 mx-4 rounded-3xl bg-red-500/90 px-4 py-2 text-center text-sm uppercase tracking-[0.22em] text-white">Satıldı</span>
          {% endif %}
        </div>
        <div class="space-y-4 p-5">
          <div class="space-y-1">
            <h3 class="text-xl font-semibold text-white">{{ product.title }}</h3>
            <p class="text-sm text-slate-400">{{ product.brand }}</p>
          </div>
          <div class="flex items-center justify-between gap-4">
            <p class="text-2xl font-bold text-cyan-300">₺{{ '%.2f'|format(product.price) }}</p>
            <span class="rounded-full bg-slate-900/80 px-3 py-1 text-xs uppercase tracking-[0.20em] text-slate-300">Stok: {{ product.stock }}</span>
          </div>
          <div class="flex flex-wrap gap-3">
            {% if current_user and not product.sold and product.stock > 0 %}
            <button onclick="addToCart({{ product.id }})" class="btn-secondary">Sepete Ekle</button>
            <a href="{{ url_for('checkout') }}" class="btn-primary">Hemen Al</a>
            {% else %}
            <a href="{{ url_for('login') }}" class="btn-secondary">Giriş Yap</a>
            {% endif %}
          </div>
        </div>
      </article>
      {% else %}
      <div class="rounded-3xl border border-slate-800/90 bg-[#08101f]/80 p-10 text-center text-slate-400">Filtreleri değiştirerek yeni koleksiyonlar keşfedin.</div>
      {% endfor %}
    </div>
  </section>
</div>
{% endblock %}
''',
    "login.html": '''{% extends "base.html" %}
{% block title %}Giriş | Koleksiyon Pazarı{% endblock %}
{% block content %}
<div class="mx-auto max-w-2xl rounded-[2rem] border border-slate-800/90 bg-[#08101f]/90 p-10 shadow-[0_0_45px_rgba(79,70,229,0.12)]">
  <h2 class="text-3xl font-semibold text-white">Giriş Yap</h2>
  <p class="mt-2 text-slate-400">Hesabınıza giriş yaparak satın alma ve sepet işlemlerine devam edin.</p>
  <form action="{{ url_for('login') }}" method="post" class="mt-8 space-y-5">
    <label class="block text-sm text-slate-200">E-posta</label>
    <input type="email" name="email" required class="input-field w-full" />
    <label class="block text-sm text-slate-200">Şifre</label>
    <input type="password" name="password" required class="input-field w-full" />
    <button type="submit" class="btn-primary w-full">Giriş</button>
  </form>
  <p class="mt-4 text-sm text-slate-400">Henüz hesabın yok mu? <a href="{{ url_for('register') }}" class="text-fuchsia-300 hover:text-cyan-300">Kayıt ol</a></p>
</div>
{% endblock %}
''',
    "register.html": '''{% extends "base.html" %}
{% block title %}Kayıt | Koleksiyon Pazarı{% endblock %}
{% block content %}
<div class="mx-auto max-w-2xl rounded-[2rem] border border-slate-800/90 bg-[#08101f]/90 p-10 shadow-[0_0_45px_rgba(99,102,241,0.12)]">
  <h2 class="text-3xl font-semibold text-white">Yeni Hesap Oluştur</h2>
  <p class="mt-2 text-slate-400">Kayıt olarak güçlü neon temalı alışveriş deneyimine başlayın.</p>
  <form action="{{ url_for('register') }}" method="post" class="mt-8 space-y-5">
    <label class="block text-sm text-slate-200">İsim</label>
    <input type="text" name="name" required class="input-field w-full" />
    <label class="block text-sm text-slate-200">E-posta</label>
    <input type="email" name="email" required class="input-field w-full" />
    <label class="block text-sm text-slate-200">Şifre</label>
    <input type="password" name="password" required class="input-field w-full" />
    <button type="submit" class="btn-primary w-full">Kayıt Ol</button>
  </form>
  <p class="mt-4 text-sm text-slate-400">Zaten hesabın var mı? <a href="{{ url_for('login') }}" class="text-fuchsia-300 hover:text-cyan-300">Giriş yap</a></p>
</div>
{% endblock %}
''',
    "cart.html": '''{% extends "base.html" %}
{% block title %}Sepet | Koleksiyon Pazarı{% endblock %}
{% block content %}
<div class="mx-auto max-w-5xl space-y-6">
  <section class="rounded-[2rem] border border-slate-800/90 bg-[#08101f]/90 p-8 shadow-[0_0_45px_rgba(99,102,241,0.10)]">
    <div class="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
      <div>
        <h2 class="text-3xl font-semibold text-white">Sepetin</h2>
        <p class="mt-2 text-slate-400">Sipariş öncesi ürünleri burada kontrol edebilirsin.</p>
      </div>
      <div class="rounded-3xl bg-slate-900/80 px-4 py-3 text-sm text-slate-200">Toplam {{ items|length }} ürün</div>
    </div>
    {% if items %}
    <div class="mt-8 space-y-4">
      {% for item in items %}
      <div class="grid gap-4 rounded-3xl border border-slate-800/90 bg-[#09101f]/90 p-4 md:grid-cols-[120px_minmax(0,1fr)_auto]">
        <img src="{{ item.image_url }}" alt="{{ item.title }}" class="h-28 w-full rounded-3xl object-cover" />
        <div class="space-y-2">
          <h3 class="text-xl font-semibold text-white">{{ item.title }}</h3>
          <p class="text-sm text-slate-400">{{ item.brand }} · {{ item.category.name }}</p>
          <p class="text-sm uppercase tracking-[0.18em] text-slate-500">Kondisyon: {{ item.condition }}</p>
        </div>
        <div class="flex flex-col items-end justify-between gap-4">
          <p class="text-2xl font-bold text-cyan-300">₺{{ '%.2f'|format(item.price) }}</p>
          <form action="{{ url_for('remove_from_cart', product_id=item.id) }}" method="post">
            <button type="submit" class="btn-secondary">Sepetten Çıkar</button>
          </form>
        </div>
      </div>
      {% endfor %}
    </div>
    <div class="mt-8 flex flex-col gap-4 rounded-3xl border border-slate-800/90 bg-[#08101f]/90 p-6 md:flex-row md:items-center md:justify-between">
      <div>
        <p class="text-sm text-slate-400">Genel toplam</p>
        <p class="text-4xl font-semibold text-white">₺{{ '%.2f'|format(total) }}</p>
      </div>
      <a href="{{ url_for('checkout') }}" class="btn-primary w-full md:w-auto">Ödemeye Geç</a>
    </div>
    {% else %}
    <div class="rounded-3xl border border-slate-800/90 bg-[#08101f]/80 p-14 text-center text-slate-400">Sepetin şu an boş. Favori figürlerini ana sayfada keşfet.</div>
    {% endif %}
  </section>
</div>
{% endblock %}
''',
    "checkout.html": '''{% extends "base.html" %}
{% block title %}Ödeme | Koleksiyon Pazarı{% endblock %}
{% block content %}
<div class="mx-auto max-w-5xl space-y-6">
  <section class="rounded-[2rem] border border-slate-800/90 bg-[#08101f]/90 p-8 shadow-[0_0_45px_rgba(99,102,241,0.10)]">
    <div class="grid gap-6 lg:grid-cols-[1.5fr_1fr]">
      <div class="space-y-6">
        <div>
          <h2 class="text-3xl font-semibold text-white">Ödeme Bilgileri</h2>
          <p class="mt-2 text-slate-400">Dummy ödeme formu ile siparişinizi tamamlayın.</p>
        </div>
        <form action="{{ url_for('checkout') }}" method="post" class="space-y-5 rounded-3xl border border-slate-800/90 bg-[#0c1725]/90 p-6">
          <label class="block text-sm text-slate-200">Kart Numarası</label>
          <input type="text" name="card_number" placeholder="1234 5678 9012 3456" required class="input-field w-full" />
          <div class="grid gap-4 sm:grid-cols-2">
            <div>
              <label class="block text-sm text-slate-200">Son Kullanma Tarihi</label>
              <input type="text" name="expiry" placeholder="MM/YY" required class="input-field w-full" />
            </div>
            <div>
              <label class="block text-sm text-slate-200">CVV</label>
              <input type="text" name="cvv" placeholder="123" required class="input-field w-full" />
            </div>
          </div>
          <button type="submit" class="btn-primary w-full">Ödemeyi Tamamla</button>
        </form>
      </div>
      <div class="rounded-3xl border border-slate-800/90 bg-[#0c1725]/90 p-6">
        <h3 class="text-2xl font-semibold text-white">Sipariş Özeti</h3>
        <p class="mt-2 text-sm text-slate-400">Aşağıdaki ürünler satın alma işlemine dahil edilecek.</p>
        <div class="mt-6 space-y-4">
          {% for item in items %}
          <div class="rounded-3xl bg-[#09101f]/90 p-4">
            <div class="flex items-center justify-between gap-3">
              <div>
                <h4 class="font-semibold text-white">{{ item.title }}</h4>
                <p class="text-sm text-slate-400">{{ item.brand }} · {{ item.condition }}</p>
              </div>
              <p class="font-semibold text-cyan-300">₺{{ '%.2f'|format(item.price) }}</p>
            </div>
          </div>
          {% endfor %}
        </div>
        <div class="mt-6 rounded-3xl bg-slate-900/80 p-4 text-white">
          <div class="flex items-center justify-between text-sm text-slate-300">
            <span>Toplam</span>
            <strong class="text-xl text-cyan-300">₺{{ '%.2f'|format(total) }}</strong>
          </div>
        </div>
      </div>
    </div>
  </section>
</div>
{% endblock %}
''',
    "dashboard.html": '''{% extends "base.html" %}
{% block title %}Dashboard | Koleksiyon Pazarı{% endblock %}
{% block content %}
<div class="mx-auto max-w-6xl space-y-8">
  <div class="rounded-[2rem] border border-slate-800/90 bg-[#08101f]/90 p-8 shadow-[0_0_45px_rgba(139,92,246,0.10)]">
    <div class="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
      <div>
        <h2 class="text-3xl font-semibold text-white">{{ current_user.name }}’ın Paneli</h2>
        <p class="mt-2 text-slate-400">Geçmiş siparişlerin ve toplam harcaman burada listelenir.</p>
      </div>
      <div class="rounded-3xl bg-slate-900/80 px-5 py-4 text-right">
        <p class="text-xs uppercase tracking-[0.25em] text-slate-500">Toplam Harcama</p>
        <p class="mt-2 text-3xl font-semibold text-cyan-300">₺{{ '%.2f'|format(total_spent) }}</p>
      </div>
    </div>
  </div>
  <section class="rounded-[2rem] border border-slate-800/90 bg-[#08101f]/90 p-6 shadow-[0_0_45px_rgba(79,70,229,0.08)]">
    <h3 class="text-2xl font-semibold text-white">Sipariş Geçmişi</h3>
    <div class="mt-6 overflow-x-auto rounded-3xl border border-slate-800/90 bg-[#09101f]/90">
      <table class="min-w-full border-collapse text-left text-sm text-slate-300">
        <thead>
          <tr class="bg-slate-950/90 text-slate-400">
            <th class="px-5 py-4">Tarih</th>
            <th class="px-5 py-4">Ürün</th>
            <th class="px-5 py-4">Kategori</th>
            <th class="px-5 py-4">Kondisyon</th>
            <th class="px-5 py-4">Tutar</th>
          </tr>
        </thead>
        <tbody>
          {% for order in orders %}
          <tr class="border-t border-slate-800/90 hover:bg-slate-900/80">
            <td class="px-5 py-4">{{ order.formatted_date }}</td>
            <td class="px-5 py-4">{{ order.product.title }}</td>
            <td class="px-5 py-4">{{ order.product.category.name }}</td>
            <td class="px-5 py-4">{{ order.product.condition }}</td>
            <td class="px-5 py-4 text-cyan-300">₺{{ '%.2f'|format(order.price) }}</td>
          </tr>
          {% else %}
          <tr>
            <td colspan="5" class="px-5 py-8 text-center text-slate-400">Henüz siparişiniz yok.</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </section>
</div>
{% endblock %}
''',
    "order_success.html": '''{% extends "base.html" %}
{% block title %}Satın Alma Başarılı | Koleksiyon Pazarı{% endblock %}
{% block content %}
<div class="mx-auto max-w-3xl rounded-[2rem] border border-slate-800/90 bg-[#08101f]/90 p-12 text-center shadow-[0_0_45px_rgba(16,185,129,0.15)]">
  <h2 class="text-4xl font-semibold text-white">Satın Alma Tamamlandı!</h2>
  <p class="mt-4 text-slate-300">Tebrikler, ürünler başarıyla satıldı ve siparişiniz hazır.</p>
  <p class="mt-6 text-slate-400">Dashboard’ta geçmiş siparişlerin ve toplam harcamayı görüntüleyebilirsin.</p>
  <a href="{{ url_for('dashboard') }}" class="btn-primary mt-8 inline-block">Dashboard'a Git</a>
</div>
{% endblock %}
''',
    "admin_login.html": '''{% extends "base.html" %}
{% block title %}Admin Girişi | Koleksiyon Pazarı{% endblock %}
{% block content %}
<div class="mx-auto max-w-xl rounded-[2rem] border border-slate-800/90 bg-[#08101f]/90 p-10 shadow-[0_0_45px_rgba(79,70,229,0.14)]">
  <h2 class="text-3xl font-semibold text-white">Admin Paneli Girişi</h2>
  <p class="mt-2 text-slate-400">Bu bölüme erişmek için admin anahtarınızı girin.</p>
  <form action="{{ url_for('admin_login') }}" method="post" class="mt-8 space-y-5">
    <label class="block text-sm text-slate-200">Admin Anahtarı</label>
    <input type="password" name="secret" required class="input-field w-full" />
    <button type="submit" class="btn-primary w-full">Giriş Yap</button>
  </form>
</div>
{% endblock %}
''',
    "admin_products.html": '''{% extends "base.html" %}
{% block title %}Admin Ürün Yönetimi | Koleksiyon Pazarı{% endblock %}
{% block content %}
<div class="space-y-6">
  <div class="rounded-[2rem] border border-slate-800/90 bg-[#08101f]/90 p-8 shadow-[0_0_45px_rgba(79,70,229,0.10)]">
    <div class="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
      <div>
        <h2 class="text-3xl font-semibold text-white">Admin Ürün Yönetimi</h2>
        <p class="mt-2 text-slate-400">Buradan ürün ekleyebilir, düzenleyebilir veya arşivleyebilirsiniz.</p>
      </div>
      <a href="{{ url_for('admin_new_product') }}" class="btn-primary">Yeni Ürün Ekle</a>
    </div>
  </div>
  <div class="rounded-[2rem] border border-slate-800/90 bg-[#09101f]/90 p-6 shadow-[0_0_45px_rgba(99,102,241,0.12)]">
    <div class="overflow-x-auto">
      <table class="min-w-full text-left text-sm text-slate-300">
        <thead class="bg-slate-950/90 text-slate-400">
          <tr>
            <th class="px-5 py-4">ID</th>
            <th class="px-5 py-4">Ürün</th>
            <th class="px-5 py-4">Kategori</th>
            <th class="px-5 py-4">Kondisyon</th>
            <th class="px-5 py-4">Fiyat</th>
            <th class="px-5 py-4">Stok</th>
            <th class="px-5 py-4">Durum</th>
            <th class="px-5 py-4">İşlemler</th>
          </tr>
        </thead>
        <tbody>
          {% for product in products %}
          <tr class="border-t border-slate-800/90 hover:bg-slate-900/80">
            <td class="px-5 py-4">{{ product.id }}</td>
            <td class="px-5 py-4">{{ product.title }}</td>
            <td class="px-5 py-4">{{ product.category.name }}</td>
            <td class="px-5 py-4">{{ product.condition }}</td>
            <td class="px-5 py-4">₺{{ '%.2f'|format(product.price) }}</td>
            <td class="px-5 py-4">{{ product.stock }}</td>
            <td class="px-5 py-4 text-slate-200">{{ 'Arşivli' if product.sold else 'Aktif' }}</td>
            <td class="px-5 py-4 space-y-2">
              <a href="{{ url_for('admin_edit_product', product_id=product.id) }}" class="btn-secondary inline-flex">Düzenle</a>
              <form action="{{ url_for('admin_archive_product', product_id=product.id) }}" method="post" class="inline">
                <button type="submit" class="btn-secondary">{{ 'Geri Al' if product.sold else 'Arşivle' }}</button>
              </form>
              <form action="{{ url_for('admin_delete_product', product_id=product.id) }}" method="post" class="inline">
                <button type="submit" class="btn-secondary text-red-300">Sil</button>
              </form>
            </td>
          </tr>
          {% else %}
          <tr>
            <td colspan="8" class="px-5 py-8 text-center text-slate-400">Henüz eklenmiş ürün yok.</td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </div>
</div>
{% endblock %}
''',
    "admin_product_form.html": '''{% extends "base.html" %}
{% block title %}{{ title }} | Koleksiyon Pazarı{% endblock %}
{% block content %}
<div class="mx-auto max-w-3xl rounded-[2rem] border border-slate-800/90 bg-[#08101F]/90 p-10 shadow-[0_0_45px_rgba(79,70,229,0.14)]">
  <h2 class="text-3xl font-semibold text-white">{{ title }}</h2>
  <p class="mt-2 text-slate-400">Ürün bilgilerini girin ve koleksiyon pazarına ekleyin.</p>
  <form action="{{ action }}" method="post" class="mt-8 space-y-5">
    <label class="block text-sm text-slate-200">Ürün Başlığı</label>
    <input name="title" value="{{ product.title if product else '' }}" required class="input-field w-full" />
    <label class="block text-sm text-slate-200">Marka</label>
    <input name="brand" value="{{ product.brand if product else '' }}" required class="input-field w-full" />
    <label class="block text-sm text-slate-200">Kondisyon</label>
    <select name="condition" required class="input-field w-full">
      {% for condition in ["Sıfır", "Kutusu Açılmış", "Hasarlı"] %}
      <option value="{{ condition }}" {% if product and product.condition == condition %}selected{% endif %}>{{ condition }}</option>
      {% endfor %}
    </select>
    <label class="block text-sm text-slate-200">Kategori</label>
    <select name="category_id" required class="input-field w-full">
      {% for category in categories %}
      <option value="{{ category.id }}" {% if product and product.category_id == category.id %}selected{% endif %}>{{ category.name }}</option>
      {% endfor %}
    </select>
    <div class="grid gap-4 sm:grid-cols-2">
      <div>
        <label class="block text-sm text-slate-200">Fiyat</label>
        <input type="number" step="0.01" min="0" name="price" value="{{ product.price if product else '' }}" required class="input-field w-full" />
      </div>
      <div>
        <label class="block text-sm text-slate-200">Stok</label>
        <input type="number" min="0" name="stock" value="{{ product.stock if product else '1' }}" required class="input-field w-full" />
      </div>
    </div>
    <label class="block text-sm text-slate-200">Resim Anahtar Kelimesi</label>
    <input name="image_query" value="{{ product.image_query if product else 'toy' }}" class="input-field w-full" />
    <button type="submit" class="btn-primary w-full">Kaydet</button>
  </form>
</div>
{% endblock %}
''',
}

app.jinja_loader = jinja2.DictLoader(TEMPLATES)

def init_db():
    db.create_all()
    if not Category.query.first():
        categories = ["LEGO", "Funko", "Action Figure", "Anime", "Retro Toy"]
        for name in categories:
            db.session.add(Category(name=name))
        db.session.commit()

    if not Product.query.first():
        product_rows = [
            {"title": "Star Warriors X-2000", "brand": "Kinetic Toys", "condition": "Sıfır", "price": 145.00, "image_query": "toy action figure", "category_name": "Action Figure"},
            {"title": "Ninja Clan Collectible", "brand": "Funko", "condition": "Kutusu Açılmış", "price": 72.50, "image_query": "funko pop toy", "category_name": "Funko"},
            {"title": "Galactic Cruiser Set", "brand": "LEGO", "condition": "Sıfır", "price": 220.00, "image_query": "lego spaceship", "category_name": "LEGO"},
            {"title": "Samurai Hero Figure", "brand": "Collector's Vault", "condition": "Hasarlı", "price": 35.00, "image_query": "anime figure damaged", "category_name": "Anime"},
            {"title": "Retro Robot Defender", "brand": "Vintage Lane", "condition": "Kutusu Açılmış", "price": 89.99, "image_query": "retro toy robot", "category_name": "Retro Toy"},
        ]
        for data in product_rows:
            category = Category.query.filter_by(name=data["category_name"]).first()
            db.session.add(Product(title=data["title"], brand=data["brand"], condition=data["condition"], price=data["price"], image_query=data["image_query"], category=category, stock=1))
        db.session.commit()

@app.before_first_request
def ensure_database():
    init_db()

def current_user():
    user_id = session.get("user_id")
    return User.query.get(user_id) if user_id else None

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
        product = Product(title=title, brand=brand, condition=condition, price=price, stock=max(stock, 1), image_query=image_query, category=category, sold=False)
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
