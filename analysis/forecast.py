"""
Tahmin (Forecast)
=================
YTD verilerine dayanarak yılsonu tahmini.
3 yöntem: basit ortalama, doğrusal regresyon, hareketli ortalama.
"""

import pandas as pd
import numpy as np
import sqlite3
from pathlib import Path
from scipy import stats


def load_data(db_path: str = None) -> tuple:
    """Veritabanından veri yükle."""
    if db_path is None:
        db_path = str(Path(__file__).parent.parent / "database" / "budget.db")

    conn = sqlite3.connect(db_path)

    plan = pd.read_sql("""
        SELECT bp.dept_id, bp.year, bp.month, bp.planned_amount,
               d.name as dept_name
        FROM budget_plan bp
        JOIN departments d ON bp.dept_id = d.id
    """, conn)

    actuals = pd.read_sql("""
        SELECT ba.dept_id, ba.year, ba.month, ba.actual_amount,
               d.name as dept_name
        FROM budget_actuals ba
        JOIN departments d ON ba.dept_id = d.id
    """, conn)

    conn.close()
    return plan, actuals


def forecast_simple_average(actuals: pd.DataFrame, year: int = 2025, ytd_months: int = 6) -> pd.DataFrame:
    """
    Basit Ortalama Yöntemi:
    Yılsonu Tahmini = YTD Gerçekleşme + (Aylık Ortalama × Kalan Ay)

    En temel forecast yöntemi. Kolay anlaşılır ama mevsimselliği görmezden gelir.
    """
    df = actuals[(actuals["year"] == year) & (actuals["month"] <= ytd_months)]

    dept_ytd = df.groupby("dept_name").agg(
        ytd_gerceklesen=("actual_amount", "sum"),
        ay_sayisi=("month", "nunique")
    ).reset_index()

    dept_ytd["aylik_ortalama"] = dept_ytd["ytd_gerceklesen"] / dept_ytd["ay_sayisi"]
    remaining = 12 - ytd_months
    dept_ytd["yilsonu_tahmini"] = dept_ytd["ytd_gerceklesen"] + (dept_ytd["aylik_ortalama"] * remaining)
    dept_ytd["yontem"] = "Basit Ortalama"

    return dept_ytd[["dept_name", "ytd_gerceklesen", "yilsonu_tahmini", "yontem"]]


def forecast_linear_regression(actuals: pd.DataFrame, year: int = 2025, ytd_months: int = 6) -> pd.DataFrame:
    """
    Doğrusal Regresyon Yöntemi:
    YTD aylık verilerine trend çizgisi fit et, kalan ayları tahmin et.

    Avantaj: trendi yakalar (artan/azalan eğilim).
    Dezavantaj: doğrusal olmayan kalıpları kaçırabilir.
    """
    df = actuals[(actuals["year"] == year) & (actuals["month"] <= ytd_months)]

    results = []
    for dept_name in df["dept_name"].unique():
        dept_df = df[df["dept_name"] == dept_name]

        monthly = dept_df.groupby("month")["actual_amount"].sum().reset_index()
        x = monthly["month"].values
        y = monthly["actual_amount"].values

        # Doğrusal regresyon
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)

        # YTD gerçekleşme
        ytd = y.sum()

        # Kalan ayları tahmin et
        remaining_months = np.arange(ytd_months + 1, 13)
        predicted = slope * remaining_months + intercept
        predicted = np.maximum(predicted, 0)  # Negatif olmasın

        forecast_total = ytd + predicted.sum()

        results.append({
            "dept_name": dept_name,
            "ytd_gerceklesen": ytd,
            "yilsonu_tahmini": forecast_total,
            "r_squared": r_value ** 2,
            "trend_yonu": "Artan" if slope > 0 else "Azalan",
            "yontem": "Doğrusal Regresyon",
        })

    return pd.DataFrame(results)


def forecast_moving_average(actuals: pd.DataFrame, year: int = 2025, ytd_months: int = 6, window: int = 3) -> pd.DataFrame:
    """
    Hareketli Ortalama Yöntemi:
    Son N ayın ortalamasını kalan aylara uygula.

    Avantaj: son dönem performansına ağırlık verir.
    Dezavantaj: hızlı değişimlerde geç kalabilir.
    """
    df = actuals[(actuals["year"] == year) & (actuals["month"] <= ytd_months)]

    results = []
    for dept_name in df["dept_name"].unique():
        dept_df = df[df["dept_name"] == dept_name]
        monthly = dept_df.groupby("month")["actual_amount"].sum().sort_values()

        ytd = monthly.sum()

        # Son N ayın ortalaması
        recent = monthly.tail(window).mean()
        remaining = 12 - ytd_months
        forecast_total = ytd + (recent * remaining)

        results.append({
            "dept_name": dept_name,
            "ytd_gerceklesen": ytd,
            "yilsonu_tahmini": forecast_total,
            "son_n_ay_ortalama": recent,
            "yontem": f"Hareketli Ortalama ({window} ay)",
        })

    return pd.DataFrame(results)


def compare_forecasts(actuals: pd.DataFrame, plan: pd.DataFrame,
                       year: int = 2025, ytd_months: int = 6) -> pd.DataFrame:
    """Tüm forecast yöntemlerini karşılaştır ve bütçeyle kıyasla."""

    f1 = forecast_simple_average(actuals, year, ytd_months)
    f2 = forecast_linear_regression(actuals, year, ytd_months)
    f3 = forecast_moving_average(actuals, year, ytd_months)

    # Bütçe toplamı
    plan_year = plan[plan["year"] == year].groupby("dept_name")["planned_amount"].sum().reset_index()
    plan_year.columns = ["dept_name", "yillik_butce"]

    all_forecasts = pd.concat([
        f1[["dept_name", "yilsonu_tahmini", "yontem"]],
        f2[["dept_name", "yilsonu_tahmini", "yontem"]],
        f3[["dept_name", "yilsonu_tahmini", "yontem"]],
    ])

    merged = all_forecasts.merge(plan_year, on="dept_name")
    merged["tahmini_sapma_tl"] = merged["yilsonu_tahmini"] - merged["yillik_butce"]
    merged["tahmini_sapma_pct"] = (merged["tahmini_sapma_tl"] / merged["yillik_butce"]) * 100

    return merged


def run(year: int = 2025, ytd_months: int = 6):
    """Ana fonksiyon — forecast karşılaştırması."""
    plan, actuals = load_data()

    print("=" * 70)
    print(f"YILSONU TAHMİNİ (FORECAST) — {year} (İlk {ytd_months} Ay Verisi)")
    print("=" * 70)

    comparison = compare_forecasts(actuals, plan, year, ytd_months)

    for method in comparison["yontem"].unique():
        method_df = comparison[comparison["yontem"] == method]
        print(f"\n📈 {method.upper()}")
        print("-" * 50)
        for _, row in method_df.iterrows():
            icon = "🟢" if row["tahmini_sapma_pct"] <= 5 else ("🟡" if row["tahmini_sapma_pct"] <= 10 else "🔴")
            print(f"  {icon} {row['dept_name']:<20} Tahmin: {row['yilsonu_tahmini']:>14,.0f} TL "
                  f"| Bütçe: {row['yillik_butce']:>14,.0f} TL | Sapma: {row['tahmini_sapma_pct']:>+6.1f}%")

    return comparison


if __name__ == "__main__":
    run()
