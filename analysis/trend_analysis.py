"""
Trend Analizi
=============
Aylık harcama trendleri, mevsimsellik tespiti ve yıllar arası büyüme.
"""

import pandas as pd
import numpy as np
import sqlite3
from pathlib import Path


def load_data(db_path: str = None) -> tuple:
    """Veritabanından veri yükle."""
    if db_path is None:
        db_path = str(Path(__file__).parent.parent / "database" / "budget.db")

    conn = sqlite3.connect(db_path)

    actuals = pd.read_sql("""
        SELECT ba.dept_id, ba.category_id, ba.year, ba.month, ba.actual_amount,
               d.name as dept_name, bc.name as category_name, bc.type as category_type,
               bc.parent_category
        FROM budget_actuals ba
        JOIN departments d ON ba.dept_id = d.id
        JOIN budget_categories bc ON ba.category_id = bc.id
    """, conn)

    revenue = pd.read_sql("SELECT * FROM revenue", conn)
    conn.close()

    return actuals, revenue


def monthly_spending_trend(actuals: pd.DataFrame, year: int = None) -> pd.DataFrame:
    """Aylık toplam harcama trendi."""
    df = actuals if year is None else actuals[actuals["year"] == year]

    trend = df.groupby(["year", "month"]).agg(
        toplam_harcama=("actual_amount", "sum")
    ).reset_index()

    trend["ay_adi"] = trend["month"].map({
        1: "Oca", 2: "Şub", 3: "Mar", 4: "Nis", 5: "May", 6: "Haz",
        7: "Tem", 8: "Ağu", 9: "Eyl", 10: "Eki", 11: "Kas", 12: "Ara"
    })

    return trend


def department_trend(actuals: pd.DataFrame) -> pd.DataFrame:
    """Departman bazında aylık harcama trendi."""
    trend = actuals.groupby(["dept_name", "year", "month"]).agg(
        toplam_harcama=("actual_amount", "sum")
    ).reset_index()

    return trend


def category_trend(actuals: pd.DataFrame) -> pd.DataFrame:
    """Kategori bazında aylık harcama trendi."""
    trend = actuals.groupby(["category_name", "category_type", "year", "month"]).agg(
        toplam_harcama=("actual_amount", "sum")
    ).reset_index()

    return trend


def detect_seasonality(actuals: pd.DataFrame) -> pd.DataFrame:
    """
    Her kategori için mevsimsellik indeksi hesapla.
    Mevsimsellik indeksi = ayın ortalaması / genel ortalama
    1.0'dan sapma mevsimsellik gösterir.
    """
    cat_monthly = actuals.groupby(["category_name", "month"]).agg(
        ortalama=("actual_amount", "mean")
    ).reset_index()

    cat_overall = actuals.groupby("category_name").agg(
        genel_ortalama=("actual_amount", "mean")
    ).reset_index()

    merged = cat_monthly.merge(cat_overall, on="category_name")
    merged["mevsimsellik_indeksi"] = merged["ortalama"] / merged["genel_ortalama"]

    # Mevsimsellik gücü: standart sapma > 0.1 ise mevsimsel kabul et
    strength = merged.groupby("category_name")["mevsimsellik_indeksi"].std().reset_index()
    strength.columns = ["category_name", "mevsimsellik_gucu"]
    strength["mevsimsel_mi"] = strength["mevsimsellik_gucu"] > 0.10

    return merged, strength


def yoy_growth(actuals: pd.DataFrame) -> pd.DataFrame:
    """Yıllar arası büyüme oranı (Year-over-Year)."""
    annual = actuals.groupby(["dept_name", "year"]).agg(
        toplam_harcama=("actual_amount", "sum")
    ).reset_index()

    # Pivot: yıllar sütun olsun
    pivot = annual.pivot(index="dept_name", columns="year", values="toplam_harcama").reset_index()

    years = sorted(actuals["year"].unique())
    for i in range(1, len(years)):
        prev = years[i - 1]
        curr = years[i]
        col_name = f"buyume_{prev}_{curr}_pct"
        pivot[col_name] = ((pivot[curr] - pivot[prev]) / pivot[prev]) * 100

    return pivot


def revenue_trend(revenue: pd.DataFrame) -> pd.DataFrame:
    """Gelir trendi — ürün bazında aylık."""
    trend = revenue.groupby(["product_line", "year", "month"]).agg(
        plan_gelir=("planned_revenue", "sum"),
        gercek_gelir=("actual_revenue", "sum"),
    ).reset_index()

    trend["gelir_sapma_pct"] = (
        (trend["gercek_gelir"] - trend["plan_gelir"]) / trend["plan_gelir"]
    ) * 100

    return trend


def spending_heatmap_data(actuals: pd.DataFrame, year: int = 2025) -> pd.DataFrame:
    """Departman × Ay harcama matrisi (heatmap için)."""
    df = actuals[actuals["year"] == year]

    heatmap = df.groupby(["dept_name", "month"]).agg(
        toplam=("actual_amount", "sum")
    ).reset_index()

    matrix = heatmap.pivot(index="dept_name", columns="month", values="toplam")
    return matrix


def run(year: int = 2025):
    """Ana fonksiyon — trend analizini çalıştır."""
    actuals, revenue = load_data()

    print("=" * 70)
    print(f"TREND ANALİZİ RAPORU — {year}")
    print("=" * 70)

    # Mevsimsellik
    _, strength = detect_seasonality(actuals)
    seasonal = strength[strength["mevsimsel_mi"]]
    print("\n🌊 MEVSİMSEL KATEGORİLER:")
    for _, row in seasonal.iterrows():
        print(f"  📈 {row['category_name']} (güç: {row['mevsimsellik_gucu']:.2f})")

    # YoY büyüme
    print("\n📊 YILLAR ARASI BÜYÜME:")
    growth = yoy_growth(actuals)
    growth_cols = [c for c in growth.columns if c.startswith("buyume_")]
    for _, row in growth.iterrows():
        parts = [f"{row[c]:+.1f}%" for c in growth_cols]
        print(f"  {row['dept_name']:<20} {' | '.join(parts)}")

    return actuals, revenue


if __name__ == "__main__":
    run()
