# 📊 Bütçe Planlama ve Sapma Analizi Sistemi

**Orta ve büyük ölçekli şirketler için açık kaynaklı FP&A (Financial Planning & Analysis) platformu.**

Bütçe planlamasını takip edin, sapmaları analiz edin, trendleri görselleştirin — kendi Excel verinizi yükleyerek anında rapor alın.

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## ✨ Öne Çıkan Özellikler

| Özellik | Açıklama |
|---------|----------|
| 📤 **Excel Yükle → Anında Analiz** | Kendi bütçe verinizi yükleyin, grafikler otomatik oluşsun |
| 📊 **Sapma Analizi** | Favorable/Unfavorable variance, TL ve yüzde bazlı |
| 📈 **3 Yöntemli Tahmin** | Basit ortalama, doğrusal regresyon, hareketli ortalama |
| 🚦 **Traffic Light Uyarı** | Kritik aşımları anında tespit edin |
| 📋 **KPI Dashboard** | OPEX ratio, çalışan başına maliyet, bütçe doğruluğu |
| 📥 **Otomatik Rapor** | Excel ve metin raporlarını tek komutla üretin |

---

## 🎯 Hangi Sektörler İçin Uygundur?

Bu sistem **sektör-bağımsız** bir FP&A aracıdır. Excel dosyanızdaki departman ve kategori isimlerini değiştirerek herhangi bir sektöre uyarlayabilirsiniz:

| Sektör | Departman Örnekleri | Kategori Örnekleri |
|--------|--------------------|--------------------|
| 🏭 **Üretim** | Fabrika, Lojistik, Kalite Kontrol | Hammadde, Enerji, Bakım-Onarım |
| 🛒 **Perakende** | Mağazalar, E-ticaret, Depo | Kira, Stok Maliyeti, Lojistik |
| 💻 **Teknoloji** | Ürün, Mühendislik, DevOps | Cloud, Lisans, Ar-Ge |
| 🏥 **Sağlık** | Klinik, Eczane, Laboratuvar | Tıbbi Malzeme, Cihaz, İlaç |
| 🏦 **Finans / Bankacılık** | Risk, Hazine, Uyum | Regülasyon, Sigorta, Danışmanlık |
| 🎓 **Eğitim** | Akademik, İdari, Araştırma | Personel, Burs, Altyapı |

> **Not:** Mevcut simülasyon verileri orta ölçekli bir teknoloji/hizmet şirketi modeli kullanır. "Veri Yükle" sayfasından kendi sektörünüze ait veriyi yükleyebilirsiniz.

---

## 🖥️ Dashboard Sayfaları

### 📋 Yönetici Özeti
Üst yönetim için genel bütçe performansı — KPI kartları, aylık bütçe vs gerçekleşme grafiği, departman sapma dağılımı.

### 🏢 Departman Detayı
Filtrelenebilir departman analizi — her departmanın kategori bazlı bütçe performansı, aylık trend, en büyük sapmalar.

### 📈 Trendler
YoY (yıllık) karşılaştırma, departman büyüme heatmap'i, mevsimsellik analizi, gelir trendleri.

### 🚦 Uyarılar
Traffic light uyarı sistemi — kritik bütçe aşımlarını tespit edin, aylık trend ile sorunlu dönemleri belirleyin.

### 📤 Veri Yükle
Kendi Excel/CSV dosyanızı yükleyin — sistem otomatik olarak sapma analizi, KPI hesaplama ve grafik üretir. Analiz raporunu Excel olarak indirebilirsiniz.

---

## 🚀 Kurulum ve Çalıştırma

### Gereksinimler
- Python 3.9+
- pip

### 1. Repoyu Klonlayın

```bash
git clone https://github.com/KULLANICI_ADINIZ/budget-analysis-system.git
cd budget-analysis-system
```

### 2. Sanal Ortam ve Bağımlılıklar

```bash
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows

pip install -r requirements.txt
```

### 3. Demo Verisiyle Çalıştırma (Pipeline)

Simüle veri üretip tüm analizi çalıştırmak için:

```bash
python automation/pipeline.py --year 2025 --regenerate
```

Bu komut sırasıyla:
1. 3 yıllık gerçekçi bütçe verisi üretir (6 departman × 10 kategori × 12 ay)
2. SQLite veritabanını oluşturur ve doldurur
3. Sapma analizini çalıştırır
4. KPI'ları hesaplar
5. Excel ve metin raporlarını `outputs/reports/` klasörüne oluşturur

### 4. Dashboard'u Başlatın

```bash
streamlit run dashboard/app.py
```

Tarayıcınızda `http://localhost:8501` adresinde açılır.

### 5. Kendi Verinizi Yükleyin

Dashboard açıldıktan sonra sol menüden **"Veri Yükle"** sayfasına gidin:
1. Excel şablonunu indirin
2. Kendi verilerinizle doldurun
3. Dosyayı sürükleyip bırakın
4. Anında analiz ve grafikler oluşur

---

## 📁 Proje Yapısı

```
budget-analysis-system/
├── data/
│   └── generate_data.py          # 3 yıllık gerçekçi simüle veri üretici
├── database/
│   ├── schema.sql                # 5 tablo, FK, index
│   ├── queries.sql               # 7 analitik SQL sorgusu
│   └── seed_data.py              # CSV → SQLite yükleyici
├── analysis/
│   ├── variance_analysis.py      # Sapma analizi (Favorable/Unfavorable)
│   ├── trend_analysis.py         # Mevsimsellik, YoY büyüme
│   ├── forecast.py               # 3 yöntemli tahmin motoru
│   └── kpi.py                    # OPEX ratio, maliyet KPI'ları
├── dashboard/
│   ├── app.py                    # Ana Streamlit uygulaması
│   ├── utils.py                  # Yardımcı fonksiyonlar
│   └── pages/
│       ├── 1_📋_Yönetici_Özeti.py
│       ├── 2_🏢_Departman_Detayı.py
│       ├── 3_📈_Trendler.py
│       ├── 4_🚦_Uyarılar.py
│       └── 5_📤_Veri_Yükle.py    # Excel upload & anında analiz
├── automation/
│   ├── monthly_report.py         # Otomatik Excel/metin rapor
│   └── pipeline.py               # Uçtan uca CLI pipeline
├── outputs/reports/              # Üretilen raporlar
├── requirements.txt
└── README.md
```

---

## 📊 Excel Şablon Formatı

Kendi verinizi yüklemek için aşağıdaki sütunları kullanın:

### Bütçe Sayfası (Zorunlu)

| Sütun | Açıklama | Örnek |
|-------|----------|-------|
| `departman` | Departman adı | Satış |
| `kategori` | Harcama kalemi | Personel Giderleri |
| `ay` | Ay numarası (1-12) | 3 |
| `yil` | Yıl | 2025 |
| `planlanan` | Planlanan tutar (TL) | 500000 |
| `gerceklesen` | Gerçekleşen tutar (TL) | 528000 |
| `tip` | Sabit / Değişken (opsiyonel) | Sabit |

### Gelir Sayfası (Opsiyonel)

| Sütun | Açıklama | Örnek |
|-------|----------|-------|
| `urun` | Ürün/Hizmet adı | Ürün A |
| `bolge` | Satış bölgesi | İstanbul |
| `ay` | Ay numarası (1-12) | 3 |
| `yil` | Yıl | 2025 |
| `planlanan_gelir` | Planlanan gelir (TL) | 1200000 |
| `gerceklesen_gelir` | Gerçekleşen gelir (TL) | 1150000 |

---

## 🛠️ Teknoloji Stack

| Teknoloji | Kullanım Alanı |
|-----------|---------------|
| **Python** | Ana programlama dili |
| **Pandas / NumPy** | Veri manipülasyonu ve hesaplama |
| **SciPy** | İstatistiksel analiz ve regresyon |
| **Streamlit** | İnteraktif web dashboard |
| **Plotly** | Grafik ve veri görselleştirme |
| **SQLite** | Hafif veritabanı (PostgreSQL'e taşınabilir) |
| **openpyxl** | Excel rapor üretimi |

---

## 📎 Tek Tek Çalıştırma

```bash
# Sadece veri üret
python data/generate_data.py

# Sadece veritabanı oluştur
python database/seed_data.py

# Analiz modülleri
python analysis/variance_analysis.py
python analysis/trend_analysis.py
python analysis/forecast.py
python analysis/kpi.py

# Rapor üret
python automation/monthly_report.py

# Dashboard
streamlit run dashboard/app.py
```

---

## 🤝 Katkıda Bulunma

1. Bu repoyu fork edin
2. Feature branch oluşturun (`git checkout -b feature/yeni-ozellik`)
3. Değişikliklerinizi commit edin (`git commit -m 'feat: yeni özellik eklendi'`)
4. Branch'i push edin (`git push origin feature/yeni-ozellik`)
5. Pull Request açın

---

## 📄 Lisans

Bu proje [MIT License](LICENSE) altında lisanslanmıştır.

---

## 👩‍💻 Geliştirici

Meryem — [GitHub](https://github.com/KULLANICI_ADINIZ)

> Bu proje, FP&A ve kurumsal finans alanında portfolio projesi olarak geliştirilmiştir.
