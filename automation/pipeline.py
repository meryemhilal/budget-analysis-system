"""
Aylık Pipeline
==============
Yeni veriler girildiğinde çalıştırılacak uçtan uca süreç:
1. Veri üret / güncelle
2. Veritabanını yeniden yükle
3. Tüm analizleri çalıştır
4. Raporları oluştur
"""

import sys
from pathlib import Path
import argparse

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def run_pipeline(year: int = 2025, regenerate_data: bool = False):
    """Uçtan uca aylık bütçe raporu pipeline'ı."""

    print("=" * 60)
    print("🚀 AYLIK BÜTÇE RAPORU PIPELINE'I BAŞLIYOR")
    print("=" * 60)

    # Adım 1: Veri üretimi (opsiyonel)
    if regenerate_data:
        print("\n📊 Adım 1/5: Veri üretiliyor...")
        from data.generate_data import generate_all
        generate_all()
        print("  ✅ Veri üretimi tamamlandı.")
    else:
        print("\n📊 Adım 1/5: Veri üretimi atlandı (mevcut veri kullanılıyor)")

    # Adım 2: Veritabanı yükleme
    print("\n🗄️  Adım 2/5: Veritabanı güncelleniyor...")
    from database.seed_data import main as seed_main
    seed_main()
    print("  ✅ Veritabanı güncellendi.")

    # Adım 3: Sapma Analizi
    print(f"\n📈 Adım 3/5: Sapma analizi çalıştırılıyor ({year})...")
    from analysis.variance_analysis import run as variance_run
    variance_run(year)

    # Adım 4: KPI Hesaplama
    print(f"\n📊 Adım 4/5: KPI'lar hesaplanıyor ({year})...")
    from analysis.kpi import run as kpi_run
    kpi_run(year)

    # Adım 5: Rapor Üretimi
    print(f"\n📄 Adım 5/5: Raporlar oluşturuluyor ({year})...")
    from automation.monthly_report import run as report_run
    excel_path, txt_path = report_run(year)

    print("\n" + "=" * 60)
    print("✅ PIPELINE TAMAMLANDI!")
    print("=" * 60)
    print(f"\n📂 Çıktılar:")
    print(f"  📄 Excel: {excel_path}")
    print(f"  📄 Metin: {txt_path}")
    print(f"  🌐 Dashboard: streamlit run dashboard/app.py")
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Aylık Bütçe Raporu Pipeline'ı")
    parser.add_argument("--year", type=int, default=2025, help="Analiz yılı (varsayılan: 2025)")
    parser.add_argument("--regenerate", action="store_true", help="Veriyi yeniden üret")

    args = parser.parse_args()
    run_pipeline(args.year, args.regenerate)
