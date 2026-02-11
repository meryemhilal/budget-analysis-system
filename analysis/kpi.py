"""
KPI Hesaplama Modülü
====================
Finans dünyasında kullanılan temel performans göstergeleri.
"""

import pandas as pd
import sqlite3
from pathlib import Path


def load_all_data(db_path: str = None) -> dict:
    """Tüm tabloları yükle."""
    if db_path is None:
        db_path = str(Path(__file__).parent.parent / "database" / "budget.db")

    conn = sqlite3.connect(db_path)

    data = {
        "plan": pd.read_sql("""
            SELECT bp.*, d.name as dept_name, d.headcount,
                   bc.name as category_name, bc.type as category_type
            FROM budget_plan bp
            JOIN departments d ON bp.dept_id = d.id
            JOIN budget_categories bc ON bp.category_id = bc.id
        """, conn),
        "actuals": pd.read_sql("""
            SELECT ba.*, d.name as dept_name, d.headcount,
                   bc.name as category_name, bc.type as category_type
            FROM budget_actuals ba
            JOIN departments d ON ba.dept_id = d.id
            JOIN budget_categories bc ON ba.category_id = bc.id
        """, conn),
        "revenue": pd.read_sql("SELECT * FROM revenue", conn),
        "departments": pd.read_sql("SELECT * FROM departments", conn),
    }

    conn.close()
    return data


def opex_ratio(data: dict, year: int = 2025) -> pd.DataFrame:
    """
    OPEX Ratio = Operasyonel Gider / Toplam Gelir
    Düşük → verimli, Yüksek → giderler geliri yiyor
    """
    actuals = data["actuals"][data["actuals"]["year"] == year]
    revenue = data["revenue"][data["revenue"]["year"] == year]

    total_opex = actuals["actual_amount"].sum()
    total_revenue = revenue["actual_revenue"].sum()

    # Aylık bazda
    monthly_opex = actuals.groupby("month")["actual_amount"].sum()
    monthly_rev = revenue.groupby("month")["actual_revenue"].sum()

    monthly_ratio = pd.DataFrame({
        "month": range(1, 13),
        "opex": [monthly_opex.get(m, 0) for m in range(1, 13)],
        "revenue": [monthly_rev.get(m, 0) for m in range(1, 13)],
    })
    monthly_ratio["opex_ratio"] = monthly_ratio["opex"] / monthly_ratio["revenue"].replace(0, float("nan"))

    overall = total_opex / total_revenue if total_revenue > 0 else None

    return monthly_ratio, overall


def department_cost_ratio(data: dict, year: int = 2025) -> pd.DataFrame:
    """
    Departman Maliyet Payı = Departman Gideri / Toplam Gider
    Departmanların toplam maliyetteki ağırlığını gösterir.
    """
    actuals = data["actuals"][data["actuals"]["year"] == year]

    total = actuals["actual_amount"].sum()
    by_dept = actuals.groupby("dept_name")["actual_amount"].sum().reset_index()
    by_dept.columns = ["dept_name", "toplam_gider"]
    by_dept["maliyet_payi_pct"] = (by_dept["toplam_gider"] / total) * 100
    by_dept = by_dept.sort_values("maliyet_payi_pct", ascending=False)

    return by_dept


def cost_per_employee(data: dict, year: int = 2025) -> pd.DataFrame:
    """
    Çalışan Başına Maliyet = Departman Yıllık Gideri / Çalışan Sayısı
    İK ve üst yönetim için önemli bir verimlilik metriği.
    """
    actuals = data["actuals"][data["actuals"]["year"] == year]
    depts = data["departments"]

    by_dept = actuals.groupby("dept_id")["actual_amount"].sum().reset_index()
    by_dept.columns = ["dept_id", "yillik_gider"]

    merged = by_dept.merge(depts[["id", "name", "headcount"]], left_on="dept_id", right_on="id")
    merged["calisan_basina_maliyet"] = merged["yillik_gider"] / merged["headcount"]
    merged = merged[["name", "headcount", "yillik_gider", "calisan_basina_maliyet"]]
    merged.columns = ["dept_name", "calisan_sayisi", "yillik_gider", "calisan_basina_maliyet"]

    return merged.sort_values("calisan_basina_maliyet", ascending=False)


def budget_accuracy(data: dict, year: int = 2025) -> pd.DataFrame:
    """
    Bütçe Doğruluk Oranı = 1 - |Gerçekleşen - Plan| / Plan
    1.0 = mükemmel tahmin, 0.0 = tamamen yanlış
    FP&A ekibinin bütçe planlama kalitesini ölçer.
    """
    plan = data["plan"][data["plan"]["year"] == year]
    actuals = data["actuals"][data["actuals"]["year"] == year]

    plan_by_dept = plan.groupby("dept_name")["planned_amount"].sum().reset_index()
    actual_by_dept = actuals.groupby("dept_name")["actual_amount"].sum().reset_index()

    merged = plan_by_dept.merge(actual_by_dept, on="dept_name")
    merged["dogruluk"] = 1 - (
        (merged["actual_amount"] - merged["planned_amount"]).abs()
        / merged["planned_amount"]
    )
    merged["dogruluk_pct"] = merged["dogruluk"] * 100

    # Genel doğruluk
    total_plan = merged["planned_amount"].sum()
    total_actual = merged["actual_amount"].sum()
    overall = 1 - abs(total_actual - total_plan) / total_plan

    return merged[["dept_name", "planned_amount", "actual_amount", "dogruluk_pct"]], overall


def calculate_all_kpis(year: int = 2025) -> dict:
    """Tüm KPI'ları hesapla ve döndür."""
    data = load_all_data()

    monthly_opex, overall_opex = opex_ratio(data, year)
    dept_cost = department_cost_ratio(data, year)
    cpe = cost_per_employee(data, year)
    accuracy, overall_accuracy = budget_accuracy(data, year)

    return {
        "opex_ratio_monthly": monthly_opex,
        "opex_ratio_overall": overall_opex,
        "department_cost_ratio": dept_cost,
        "cost_per_employee": cpe,
        "budget_accuracy": accuracy,
        "budget_accuracy_overall": overall_accuracy,
    }


def run(year: int = 2025):
    """Ana fonksiyon — KPI raporunu yazdır."""
    kpis = calculate_all_kpis(year)

    print("=" * 70)
    print(f"KPI RAPORU — {year}")
    print("=" * 70)

    # OPEX Ratio
    print(f"\n📊 OPEX RATIO (Operasyonel Gider / Gelir)")
    print(f"  Genel: {kpis['opex_ratio_overall']:.2%}")

    # Departman Maliyet Payı
    print("\n📊 DEPARTMAN MALİYET PAYI")
    for _, row in kpis["department_cost_ratio"].iterrows():
        bar = "█" * int(row["maliyet_payi_pct"] / 2)
        print(f"  {row['dept_name']:<20} {bar} {row['maliyet_payi_pct']:.1f}%")

    # Çalışan Başına Maliyet
    print("\n📊 ÇALIŞAN BAŞINA MALİYET")
    for _, row in kpis["cost_per_employee"].iterrows():
        print(f"  {row['dept_name']:<20} {row['calisan_basina_maliyet']:>12,.0f} TL/yıl ({row['calisan_sayisi']} çalışan)")

    # Bütçe Doğruluk
    print(f"\n📊 BÜTÇE DOĞRULUK ORANI")
    print(f"  Genel: {kpis['budget_accuracy_overall']:.1%}")
    for _, row in kpis["budget_accuracy"].iterrows():
        icon = "🟢" if row["dogruluk_pct"] > 90 else ("🟡" if row["dogruluk_pct"] > 80 else "🔴")
        print(f"  {icon} {row['dept_name']:<20} {row['dogruluk_pct']:.1f}%")

    return kpis


if __name__ == "__main__":
    run()
