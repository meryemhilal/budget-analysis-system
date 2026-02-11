"""
Şirket İçi Bütçe Planlama Sistemi — Veri Üretici
=================================================
Orta ölçekli bir şirket için 3 yıllık (2024-2026) gerçekçi bütçe verisi üretir.
Her departman için aylık planlanan ve gerçekleşen tutarlar oluşturulur.

Gerçekçi kalıplar:
- Maaşlar yıllık %5-8 enflasyon artışı
- Pazarlama harcamaları Q4'te zirve yapar
- Enerji maliyetleri kış aylarında artar (mevsimsellik)
- Primler Q1 ve Q3'te yoğunlaşır
- Plan vs gerçekleşme arasında kontrollü sapma (±5-20%)
"""

import pandas as pd
import numpy as np
from pathlib import Path
import os

# Tekrarlanabilir sonuçlar için seed
np.random.seed(42)

# ============================================================
# SABİTLER
# ============================================================

YEARS = [2024, 2025, 2026]
MONTHS = list(range(1, 13))

DEPARTMENTS = [
    {"id": 1, "name": "Satış",            "manager": "Ahmet Yılmaz",  "cost_center": "CC-100", "headcount": 45},
    {"id": 2, "name": "Pazarlama",         "manager": "Elif Demir",   "cost_center": "CC-200", "headcount": 20},
    {"id": 3, "name": "İnsan Kaynakları",  "manager": "Mehmet Kaya",  "cost_center": "CC-300", "headcount": 12},
    {"id": 4, "name": "IT",               "manager": "Zeynep Arslan", "cost_center": "CC-400", "headcount": 30},
    {"id": 5, "name": "Operasyon",         "manager": "Can Öztürk",   "cost_center": "CC-500", "headcount": 55},
    {"id": 6, "name": "Ar-Ge",            "manager": "Ayşe Çelik",   "cost_center": "CC-600", "headcount": 25},
]

BUDGET_CATEGORIES = [
    {"id": 1,  "name": "Personel Giderleri (Maaş)",   "type": "Sabit",     "parent": "Personel Giderleri"},
    {"id": 2,  "name": "Personel Giderleri (Prim)",    "type": "Değişken",  "parent": "Personel Giderleri"},
    {"id": 3,  "name": "Personel Giderleri (SGK)",     "type": "Sabit",     "parent": "Personel Giderleri"},
    {"id": 4,  "name": "Operasyonel Giderler (Kira)",  "type": "Sabit",     "parent": "Operasyonel Giderler"},
    {"id": 5,  "name": "Operasyonel Giderler (Enerji)","type": "Değişken",  "parent": "Operasyonel Giderler"},
    {"id": 6,  "name": "Operasyonel Giderler (Ulaşım)","type": "Değişken",  "parent": "Operasyonel Giderler"},
    {"id": 7,  "name": "Pazarlama ve Reklam",          "type": "Değişken",  "parent": "Pazarlama"},
    {"id": 8,  "name": "Teknoloji ve Yazılım",         "type": "Sabit",     "parent": "Teknoloji"},
    {"id": 9,  "name": "Eğitim ve Danışmanlık",        "type": "Değişken",  "parent": "Eğitim"},
    {"id": 10, "name": "Seyahat ve Temsil",            "type": "Değişken",  "parent": "Seyahat"},
]

PRODUCT_LINES = ["Kurumsal Yazılım", "Danışmanlık Hizmetleri", "Eğitim Programları"]
REGIONS = ["Marmara", "Ege", "İç Anadolu", "Akdeniz"]

# Departman bazında aylık baz harcama tutarları (TL, 2024 yılı için)
# Her departmanın her kategoride farklı harcama profili var
BASE_SPENDING = {
    # dept_id: {category_id: monthly_base_amount}
    1: {1: 450000, 2: 60000, 3: 90000, 4: 35000, 5: 12000, 6: 25000, 7: 80000,  8: 15000, 9: 10000, 10: 30000},  # Satış
    2: {1: 200000, 2: 30000, 3: 40000, 4: 25000, 5: 8000,  6: 10000, 7: 250000, 8: 20000, 9: 15000, 10: 20000},  # Pazarlama
    3: {1: 120000, 2: 15000, 3: 24000, 4: 15000, 5: 5000,  6: 5000,  7: 5000,   8: 10000, 9: 25000, 10: 8000},   # İK
    4: {1: 300000, 2: 40000, 3: 60000, 4: 20000, 5: 15000, 6: 8000,  7: 10000,  8: 80000, 9: 20000, 10: 12000},  # IT
    5: {1: 500000, 2: 50000, 3: 100000,4: 60000, 5: 30000, 6: 40000, 7: 15000,  8: 25000, 9: 12000, 10: 15000},  # Operasyon
    6: {1: 250000, 2: 35000, 3: 50000, 4: 20000, 5: 10000, 6: 8000,  7: 8000,   8: 60000, 9: 30000, 10: 10000},  # Ar-Ge
}

# Gelir baz tutarları (aylık, 2024 yılı)
BASE_REVENUE = {
    "Kurumsal Yazılım":       {"Marmara": 800000, "Ege": 350000, "İç Anadolu": 500000, "Akdeniz": 280000},
    "Danışmanlık Hizmetleri":  {"Marmara": 400000, "Ege": 180000, "İç Anadolu": 250000, "Akdeniz": 150000},
    "Eğitim Programları":      {"Marmara": 200000, "Ege": 100000, "İç Anadolu": 150000, "Akdeniz": 80000},
}


# ============================================================
# MEVSİMSELLİK & KALIPLAR
# ============================================================

def get_seasonality_factor(month: int, category_id: int) -> float:
    """Ay ve kategoriye göre mevsimsellik çarpanı döndürür."""

    # Enerji: kış aylarında %30-40 artış
    if category_id == 5:
        energy_factors = {
            1: 1.35, 2: 1.30, 3: 1.15, 4: 1.0, 5: 0.85, 6: 0.80,
            7: 0.90, 8: 0.95, 9: 1.0, 10: 1.10, 11: 1.25, 12: 1.40
        }
        return energy_factors[month]

    # Pazarlama: Q4 ve Ocak aylarında yüksek (kampanya dönemi)
    if category_id == 7:
        marketing_factors = {
            1: 1.25, 2: 0.90, 3: 0.85, 4: 0.90, 5: 0.95, 6: 1.0,
            7: 0.85, 8: 0.80, 9: 1.05, 10: 1.15, 11: 1.30, 12: 1.40
        }
        return marketing_factors[month]

    # Prim: Q1 (yılsonu primi) ve Q3 (yarıyıl primi)
    if category_id == 2:
        bonus_factors = {
            1: 2.0, 2: 0.5, 3: 0.8, 4: 0.5, 5: 0.5, 6: 0.8,
            7: 1.8, 8: 0.5, 9: 0.8, 10: 0.5, 11: 0.5, 12: 0.8
        }
        return bonus_factors[month]

    # Seyahat: yaz aylarında düşük (tatil), Q1 ve Q4 yüksek
    if category_id == 10:
        travel_factors = {
            1: 1.1, 2: 1.0, 3: 1.15, 4: 1.05, 5: 1.0, 6: 0.70,
            7: 0.60, 8: 0.55, 9: 1.05, 10: 1.15, 11: 1.20, 12: 0.80
        }
        return travel_factors[month]

    # Eğitim: Q1 ve Q3'te yoğun (planlama dönemleri)
    if category_id == 9:
        training_factors = {
            1: 1.3, 2: 1.2, 3: 1.1, 4: 0.9, 5: 0.8, 6: 0.7,
            7: 0.8, 8: 0.6, 9: 1.2, 10: 1.3, 11: 1.1, 12: 0.7
        }
        return training_factors[month]

    # Diğer kategoriler: mevsimsellik yok
    return 1.0


def get_yoy_growth(year: int, category_id: int) -> float:
    """Yıllar arası büyüme oranı."""
    base_inflation = {2024: 1.0, 2025: 1.07, 2026: 1.13}  # Kümülatif

    # Teknoloji harcamaları daha hızlı büyür
    if category_id == 8:
        tech_growth = {2024: 1.0, 2025: 1.12, 2026: 1.25}
        return tech_growth[year]

    # Personel giderleri enflasyonla paralel
    if category_id in [1, 3]:
        salary_growth = {2024: 1.0, 2025: 1.08, 2026: 1.17}
        return salary_growth[year]

    return base_inflation[year]


def get_revenue_seasonality(month: int, product_line: str) -> float:
    """Gelir tarafı mevsimsellik."""
    # Yazılım: Q4 yüksek (yılsonu bütçe harcama), Q1 düşük
    if product_line == "Kurumsal Yazılım":
        factors = {1: 0.80, 2: 0.85, 3: 0.95, 4: 1.0, 5: 1.0, 6: 1.05,
                   7: 0.90, 8: 0.85, 9: 1.10, 10: 1.15, 11: 1.25, 12: 1.35}
        return factors[month]

    # Danışmanlık: yaz düşük
    if product_line == "Danışmanlık Hizmetleri":
        factors = {1: 1.0, 2: 1.05, 3: 1.10, 4: 1.05, 5: 1.0, 6: 0.85,
                   7: 0.70, 8: 0.65, 9: 1.05, 10: 1.10, 11: 1.15, 12: 1.05}
        return factors[month]

    # Eğitim: eylül-kasım yoğun (akademik yıl)
    factors = {1: 0.80, 2: 0.90, 3: 1.0, 4: 1.0, 5: 0.90, 6: 0.70,
               7: 0.60, 8: 0.65, 9: 1.30, 10: 1.35, 11: 1.25, 12: 0.85}
    return factors[month]


# ============================================================
# VERİ ÜRETİMİ
# ============================================================

def generate_departments() -> pd.DataFrame:
    """Departman tablosu."""
    return pd.DataFrame(DEPARTMENTS)


def generate_budget_categories() -> pd.DataFrame:
    """Bütçe kategorileri tablosu."""
    return pd.DataFrame(BUDGET_CATEGORIES)


def generate_budget_plan() -> pd.DataFrame:
    """Yıllık bütçe planı — yılbaşında onaylanan tutarlar."""
    rows = []
    for dept in DEPARTMENTS:
        dept_id = dept["id"]
        for cat in BUDGET_CATEGORIES:
            cat_id = cat["id"]
            base = BASE_SPENDING[dept_id][cat_id]
            for year in YEARS:
                growth = get_yoy_growth(year, cat_id)
                for month in MONTHS:
                    seasonality = get_seasonality_factor(month, cat_id)
                    # Plan tutarı = baz × yıl büyümesi × mevsimsellik
                    planned = base * growth * seasonality
                    # Plana küçük yuvarlama
                    planned = round(planned / 100) * 100
                    rows.append({
                        "dept_id": dept_id,
                        "category_id": cat_id,
                        "year": year,
                        "month": month,
                        "planned_amount": planned,
                    })
    return pd.DataFrame(rows)


def generate_budget_actuals(plan_df: pd.DataFrame) -> pd.DataFrame:
    """Aylık gerçekleşmeler — plan tutarından sapma ile."""

    # Departman bazında sapma eğilimi:
    # Bazı departmanlar sistematik olarak bütçeyi aşar
    dept_bias = {
        1: 0.03,    # Satış: hafif aşım eğilimi
        2: 0.08,    # Pazarlama: belirgin aşım (kampanya baskısı)
        3: -0.02,   # İK: hafif altında kalır
        4: 0.05,    # IT: teknoloji maliyetleri beklenmedik artışlar
        5: 0.02,    # Operasyon: hafif aşım
        6: 0.06,    # Ar-Ge: projeler genişler
    }

    rows = []
    for _, row in plan_df.iterrows():
        dept_id = row["dept_id"]
        planned = row["planned_amount"]

        # Sapma = sistematik eğilim + rastgele gürültü
        bias = dept_bias[dept_id]
        noise = np.random.normal(0, 0.08)  # ±%8 standart sapma
        variance_pct = bias + noise

        actual = planned * (1 + variance_pct)
        actual = max(0, round(actual / 10) * 10)  # Negatif olmasın, 10'a yuvarla

        # İşlem tarihi: ayın 28'i ile sonraki ayın 5'i arası
        day = np.random.randint(25, 29)
        transaction_date = f"{row['year']}-{row['month']:02d}-{day:02d}"

        rows.append({
            "dept_id": dept_id,
            "category_id": row["category_id"],
            "year": row["year"],
            "month": row["month"],
            "actual_amount": actual,
            "transaction_date": transaction_date,
        })
    return pd.DataFrame(rows)


def generate_revenue() -> pd.DataFrame:
    """Ürün/bölge bazında aylık gelir planı ve gerçekleşmesi."""
    rows = []
    revenue_growth = {2024: 1.0, 2025: 1.10, 2026: 1.18}

    for product in PRODUCT_LINES:
        for region in REGIONS:
            base = BASE_REVENUE[product][region]
            for year in YEARS:
                growth = revenue_growth[year]
                for month in MONTHS:
                    seasonality = get_revenue_seasonality(month, product)
                    planned = base * growth * seasonality
                    planned = round(planned / 1000) * 1000

                    # Gerçekleşme: gelirde de sapma var ama genellikle planın altında
                    noise = np.random.normal(-0.02, 0.10)
                    actual = planned * (1 + noise)
                    actual = max(0, round(actual / 1000) * 1000)

                    rows.append({
                        "product_line": product,
                        "region": region,
                        "year": year,
                        "month": month,
                        "planned_revenue": planned,
                        "actual_revenue": actual,
                    })
    return pd.DataFrame(rows)


# ============================================================
# ANA FONKSİYON
# ============================================================

def generate_all(output_dir: str = None) -> dict:
    """Tüm verileri üretir ve CSV olarak kaydeder."""
    if output_dir is None:
        output_dir = str(Path(__file__).parent)

    os.makedirs(output_dir, exist_ok=True)

    print("📊 Veri üretimi başlıyor...")

    # Oluştur
    departments = generate_departments()
    categories = generate_budget_categories()
    budget_plan = generate_budget_plan()
    budget_actuals = generate_budget_actuals(budget_plan)
    revenue = generate_revenue()

    # Kaydet
    departments.to_csv(f"{output_dir}/departments.csv", index=False, encoding="utf-8-sig")
    categories.to_csv(f"{output_dir}/budget_categories.csv", index=False, encoding="utf-8-sig")
    budget_plan.to_csv(f"{output_dir}/budget_plan.csv", index=False, encoding="utf-8-sig")
    budget_actuals.to_csv(f"{output_dir}/budget_actuals.csv", index=False, encoding="utf-8-sig")
    revenue.to_csv(f"{output_dir}/revenue.csv", index=False, encoding="utf-8-sig")

    print(f"✅ Departmanlar:       {len(departments)} kayıt")
    print(f"✅ Bütçe Kategorileri: {len(categories)} kayıt")
    print(f"✅ Bütçe Planı:        {len(budget_plan)} kayıt")
    print(f"✅ Bütçe Gerçekleşme:  {len(budget_actuals)} kayıt")
    print(f"✅ Gelir:              {len(revenue)} kayıt")
    print(f"\n📁 Veriler '{output_dir}' klasörüne kaydedildi.")

    return {
        "departments": departments,
        "categories": categories,
        "budget_plan": budget_plan,
        "budget_actuals": budget_actuals,
        "revenue": revenue,
    }


if __name__ == "__main__":
    generate_all()
