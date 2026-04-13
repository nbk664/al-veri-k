# Koleksiyon Figür Pazarı

Yerel olarak çalışan, kurulum gerektirmeyen bir ikinci el figür/oyuncak pazarı uygulaması.

## Özellikler

- SQLite + SQLAlchemy temel veritabanı mimarisi
- Users, Products, Categories, Orders tabloları
- Ürünler ile kategoriler arasında Many-to-One ilişkisi
- Bcrypt ile parola hashleme
- Oturum bazlı sepet ve localStorage uyumu
- Dinamik ürün görselleri için Unsplash kaynaklı stok fotoğraflar
- Dummy ödeme akışı, stok kontrolü, "Satıldı" işaretleme
- Kullanıcı dashboard'u: sipariş geçmişi + toplam harcama
- Kondisyon filtreleri: Sıfır, Kutusu Açılmış, Hasarlı
- Dark mode neon tasarım
- Admin ürün ekleme/arşivleme paneli

## Kurulum

1. Python ortamı oluşturun ve etkinleştirin.
2. Bağımlılıkları yükleyin:

```bash
pip install -r requirements.txt
```

3. Uygulamayı çalıştırın:

```bash
python app.py
```

4. Tarayıcıda `http://127.0.0.1:5000` adresini açın.

## Admin Paneli

- Admin paneline `http://127.0.0.1:5000/admin-login` adresinden erişin.
- Varsayılan admin anahtarı: `toy-admin`
- Admin girişi sonrası ürün ekleyebilir, düzenleyebilir veya arşivleyebilirsiniz.

## Notlar

- İlk çalıştırmada veritabanı `marketplace.db` dosyası otomatik oluşturulur.
- Ürün görselleri dinamik olarak `https://source.unsplash.com` üzerinden yüklenir.
- Giriş yapmadan satın alma ve sepet erişimi engellenir.
