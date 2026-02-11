"""
Sapma Analizi (Variance Analysis)
=================================
Bütçe vs gerçekleşme farkını hem TL hem yüzde olarak hesaplar.
FP&A terminolojisi: Favorable (olumlu) / Unfavorable (olumsuz)
"""

import pandas as pd
import sqlite3
from pathlib import Path


def load_data(db_path: str = None) -> tuple:
    """Veritabanından plan ve gerçekleşme verilerini yükle."""
    if db_path is None:
        db_path = str(Path(__file__).parent.parent / "database" / "budget.db")

    conn = sqlite3.connect(db_path)

    plan = pd.read_sql("""
        SELECT bp.dept_id, bp.category_id, bp.year, bp.month, bp.planned_amount,
               d.name as dept_name, bc.name as category_name, bc.type as category_type
        FROM budget_plan bp
        JOIN departments d ON bp.dept_id = d.id
        JOIN budget_categories bc ON bp.category_id = bc.id
    """, conn)

    actuals = pd.read_sql("""
        SELECT ba.dept_id, ba.category_id, ba.year, ba.month, ba.actual_amount
        FROM budget_actuals ba
    """, conn)

    conn.close()
    return plan, actuals


def calculate_variance(plan: pd.DataFrame, actuals: pd.DataFrame) -> pd.DataFrame:
    """
    Her satır için sapma hesapla.

    Giderler için:
    - Gerçekleşen < Plan → Favorable (olumlu): beklediğinden az harcadın
    - Gerçekleşen > Plan → Unfavorable (olumsuz): bütçeyi aştın
    """
    merged = plan.merge(
        actuals,
        on=["dept_id", "category_id", "year", "month"],
        how="left"
    )

    # TL sapma
    merged["variance_tl"] = merged["actual_amount"] - merged["planned_amount"]

    # Yüzde sapma
    merged["variance_pct"] = (
        merged["variance_tl"] / merged["planned_amount"].replace(0, float("nan"))
    ) * 100

    # Favorable / Unfavorable
    merged["status"] = merged["variance_tl"].apply(
        lambda x: "Favorable" if x <= 0 else "Unfavorable"
    )

    # Önem seviyesi (materiality threshold)
    merged["materiality"] = merged["variance_pct"].abs().apply(
        lambda x: "Kritik" if x > 15 else ("Önemli" if x > 10 else ("İzlenmeli" if x > 5 else "Normal"))
    )

    return merged


def summary_by_department(variance_df: pd.DataFrame, year: int = 2025) -> pd.DataFrame:
    """Departman bazında yıllık sapma özeti."""
    df = variance_df[variance_df["year"] == year]

    summary = df.groupby("dept_name").agg(
        toplam_plan=("planned_amount", "sum"),
        toplam_gercek=("actual_amount", "sum"),
        toplam_sapma=("variance_tl", "sum"),
    ).reset_index()

    summary["sapma_yuzde"] = (summary["toplam_sapma"] / summary["toplam_plan"]) * 100
    summary["durum"] = summary["toplam_sapma"].apply(
        lambda x: "Favorable" if x <= 0 else "Unfavorable"
    )

    return summary.sort_values("toplam_sapma", ascending=False)


def summary_by_category(variance_df: pd.DataFrame, year: int = 2025) -> pd.DataFrame:
    """Kategori bazında yıllık sapma özeti."""
    df = variance_df[variance_df["year"] == year]

    summary = df.groupby(["category_name", "category_type"]).agg(
        toplam_plan=("planned_amount", "sum"),
        toplam_gercek=("actual_amount", "sum"),
        toplam_sapma=("variance_tl", "sum"),
    ).reset_index()

    summary["sapma_yuzde"] = (summary["toplam_sapma"] / summary["toplam_plan"]) * 100
    summary["durum"] = summary["toplam_sapma"].apply(
        lambda x: "Favorable" if x <= 0 else "Unfavorable"
    )

    return summary.sort_values("toplam_sapma", ascending=False)


def monthly_variance(variance_df: pd.DataFrame, year: int = 2025) -> pd.DataFrame:
    """Aylık toplam sapma trendi."""
    df = variance_df[variance_df["year"] == year]

    monthly = df.groupby("month").agg(
        toplam_plan=("planned_amount", "sum"),
        toplam_gercek=("actual_amount", "sum"),
        toplam_sapma=("variance_tl", "sum"),
    ).reset_index()

    monthly["sapma_yuzde"] = (monthly["toplam_sapma"] / monthly["toplam_plan"]) * 100
    return monthly


def top_variances(variance_df: pd.DataFrame, year: int = 2025, n: int = 10) -> pd.DataFrame:
    """En büyük sapma kalemleri (mutlak değere göre)."""
    df = variance_df[variance_df["year"] == year]

    # Yıllık bazda özetle
    annual = df.groupby(["dept_name", "category_name"]).agg(
        toplam_plan=("planned_amount", "sum"),
        toplam_gercek=("actual_amount", "sum"),
        toplam_sapma=("variance_tl", "sum"),
    ).reset_index()

    annual["sapma_yuzde"] = (annual["toplam_sapma"] / annual["toplam_plan"]) * 100
    annual["abs_sapma"] = annual["toplam_sapma"].abs()

    return annual.nlargest(n, "abs_sapma").drop(columns=["abs_sapma"])


def run(year: int = 2025):
    """Ana fonksiyon — sapma analizini çalıştır ve sonuçları yazdır."""
    plan, actuals = load_data()
    variance = calculate_variance(plan, actuals)

    print("=" * 70)
    print(f"SAPMA ANALİZİ RAPORU — {year}")
    print("=" * 70)

    print("\n📊 DEPARTMAN BAZINDA SAPMA")
    print("-" * 50)
    dept_summary = summary_by_department(variance, year)
    for _, row in dept_summary.iterrows():
        icon = "🟢" if row["durum"] == "Favorable" else "🔴"
        print(f"  {icon} {row['dept_name']:<20} Sapma: {row['toplam_sapma']:>12,.0f} TL ({row['sapma_yuzde']:>+6.1f}%)")

    print(f"\n📊 EN BÜYÜK {5} SAPMA KALEMİ")
    print("-" * 50)
    top = top_variances(variance, year, 5)
    for _, row in top.iterrows():
        print(f"  {row['dept_name']} — {row['category_name']}: {row['toplam_sapma']:>12,.0f} TL ({row['sapma_yuzde']:>+6.1f}%)")

    return variance


if __name__ == "__main__":
    run()
