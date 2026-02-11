"""
Aylık Rapor Üretici
===================
Otomatik Excel ve PDF raporu oluşturur.
"""

import pandas as pd
import sqlite3
from pathlib import Path
import sys
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from analysis.variance_analysis import load_data, calculate_variance, summary_by_department, summary_by_category
from analysis.kpi import calculate_all_kpis


def generate_excel_report(year: int = 2025, output_dir: str = None):
    """
    Çok sayfalı Excel raporu oluştur:
    - Özet
    - Departman Sapmaları
    - Kategori Sapmaları
    - KPI'lar
    """
    if output_dir is None:
        output_dir = str(PROJECT_ROOT / "outputs" / "reports")
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    filename = f"{output_dir}/butce_raporu_{year}_{timestamp}.xlsx"

    # Veri hazırla
    plan, actuals = load_data()
    variance = calculate_variance(plan, actuals)
    dept_summary = summary_by_department(variance, year)
    cat_summary = summary_by_category(variance, year)
    kpis = calculate_all_kpis(year)

    # Excel yaz
    with pd.ExcelWriter(filename, engine="openpyxl") as writer:
        # Sayfa 1: Özet
        overview = pd.DataFrame({
            "Metrik": [
                "Toplam Planlanan Gider",
                "Toplam Gerçekleşen Gider",
                "Toplam Sapma (TL)",
                "Sapma Oranı (%)",
                "OPEX Ratio",
                "Bütçe Doğruluk Oranı (%)",
            ],
            "Değer": [
                f"{variance[variance['year']==year]['planned_amount'].sum():,.0f}",
                f"{variance[variance['year']==year]['actual_amount'].sum():,.0f}",
                f"{variance[variance['year']==year]['variance_tl'].sum():,.0f}",
                f"{(variance[variance['year']==year]['variance_tl'].sum() / variance[variance['year']==year]['planned_amount'].sum() * 100):.1f}",
                f"{kpis['opex_ratio_overall']:.2%}",
                f"{kpis['budget_accuracy_overall']:.1%}",
            ]
        })
        overview.to_excel(writer, sheet_name="Özet", index=False)

        # Sayfa 2: Departman Sapmaları
        dept_report = dept_summary.copy()
        dept_report.columns = ["Departman", "Planlanan (TL)", "Gerçekleşen (TL)", "Sapma (TL)", "Sapma (%)", "Durum"]
        dept_report.to_excel(writer, sheet_name="Departman Sapmaları", index=False)

        # Sayfa 3: Kategori Sapmaları
        cat_report = cat_summary.copy()
        cat_report.columns = ["Kategori", "Tür", "Planlanan (TL)", "Gerçekleşen (TL)", "Sapma (TL)", "Sapma (%)", "Durum"]
        cat_report.to_excel(writer, sheet_name="Kategori Sapmaları", index=False)

        # Sayfa 4: KPI
        kpi_dept = kpis["cost_per_employee"].copy()
        kpi_dept.columns = ["Departman", "Çalışan", "Yıllık Gider (TL)", "Çalışan Başı (TL)"]
        kpi_dept.to_excel(writer, sheet_name="KPI - Çalışan Maliyeti", index=False)

        # Sayfa 5: Bütçe Doğruluğu
        accuracy = kpis["budget_accuracy"].copy()
        accuracy.columns = ["Departman", "Plan (TL)", "Gerçek (TL)", "Doğruluk (%)"]
        accuracy.to_excel(writer, sheet_name="Bütçe Doğruluğu", index=False)

    print(f"📄 Excel raporu oluşturuldu: {filename}")
    return filename


def generate_summary_text(year: int = 2025) -> str:
    """Metin bazlı özet rapor oluştur."""
    plan, actuals = load_data()
    variance = calculate_variance(plan, actuals)
    dept_summary = summary_by_department(variance, year)
    kpis = calculate_all_kpis(year)

    yr_variance = variance[variance["year"] == year]
    total_plan = yr_variance["planned_amount"].sum()
    total_actual = yr_variance["actual_amount"].sum()
    total_var = total_actual - total_plan
    var_pct = (total_var / total_plan * 100) if total_plan > 0 else 0

    report = f"""
{'='*60}
AYLIK BÜTÇE SAPMA RAPORU — {year}
Oluşturma Tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M')}
{'='*60}

GENEL ÖZET
{'─'*40}
Toplam Planlanan:     {total_plan:>15,.0f} TL
Toplam Gerçekleşen:   {total_actual:>15,.0f} TL
Toplam Sapma:         {total_var:>15,.0f} TL ({var_pct:+.1f}%)
OPEX Ratio:           {kpis['opex_ratio_overall']:.2%}
Bütçe Doğruluğu:      {kpis['budget_accuracy_overall']:.1%}

DEPARTMAN BAZINDA SAPMA
{'─'*40}"""

    for _, row in dept_summary.iterrows():
        icon = "✓" if row["durum"] == "Favorable" else "✗"
        report += f"\n  [{icon}] {row['dept_name']:<20} {row['toplam_sapma']:>12,.0f} TL ({row['sapma_yuzde']:>+6.1f}%)"

    report += f"""

ÇALIŞAN BAŞINA MALİYET
{'─'*40}"""
    for _, row in kpis["cost_per_employee"].iterrows():
        report += f"\n  {row['dept_name']:<20} {row['calisan_basina_maliyet']:>12,.0f} TL/yıl"

    report += f"\n\n{'='*60}\n"

    return report


def run(year: int = 2025):
    """Ana fonksiyon — rapor üretimi."""
    print("📊 Rapor üretimi başlıyor...\n")

    # Excel
    excel_path = generate_excel_report(year)

    # Metin özet
    summary = generate_summary_text(year)
    print(summary)

    # Metin raporunu dosyaya kaydet
    output_dir = str(PROJECT_ROOT / "outputs" / "reports")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    txt_path = f"{output_dir}/ozet_rapor_{year}_{timestamp}.txt"
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(summary)
    print(f"📄 Metin raporu oluşturuldu: {txt_path}")

    return excel_path, txt_path


if __name__ == "__main__":
    run()
