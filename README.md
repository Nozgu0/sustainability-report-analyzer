# Greenwashing Avcısı

PDF sürdürülebilirlik raporlarında çevresel iddiaları bulup kanıt unsurlarını tarayan basit bir Streamlit web uygulaması.

## Özellikler
- PDF yükleme ve PyMuPDF ile metin çıkarma
- Çevresel iddiaları anahtar kelime tabanlı tarama
- Her iddia için sayısal hedef, tarih, bütçe, doğrulama, baz yıl ve emisyon kapsamı kontrolü
- 0–100 arası açıklanabilir risk sinyali
- Risk düzeyine göre filtreleme
- Excel analiz raporu indirme
- Yeşil, mavi ve beyaz arayüz

## Kurulum

Python 3.10 veya üzeri önerilir.

```bash
# Proje klasörüne gir
cd greenwashing-avcisi

# Sanal ortam oluştur (önerilir)
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# Paketleri yükle
pip install -r requirements.txt

# Uygulamayı başlat
streamlit run app.py
```

Tarayıcıda genellikle `http://localhost:8501` adresi açılır.

## Kullanım
1. PDF raporunu yükle.
2. Analiz tamamlanınca risk metriklerini incele.
3. İddia kartlarını açarak eksik kanıtları kontrol et.
4. Excel raporunu indir.

## Bilinen sınırlamalar
- Bu sürüm OCR içermez; taranmış/görüntü tabanlı PDF'lerden metin çıkaramayabilir.
- İddia tespiti anahtar kelime tabanlıdır; eş anlamlıları veya farklı dillerdeki tüm ifadeleri yakalayamaz.
- Kontroller cümle bazındadır. Bir hedefin tarihi veya bütçesi raporun başka bölümünde açıklanmışsa ilişkilendirilemeyebilir.
- Risk puanı bir doğruluk/aldatma kararı değildir; rapordaki kanıt görünürlüğüne ilişkin ön tarama sinyalidir.
- Üretim sürümünde NLP modeli, OCR, sayfa/cümle kaynak gösterimi, hedef eşleştirme ve insan denetimi eklenmelidir.
