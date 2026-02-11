"""
Veritabanı Yükleme (Seed) Script'i
===================================
CSV dosyalarından SQLite veritabanına veri yükler.
"""

import sqlite3
import pandas as pd
from pathlib import Path
import sys
import os

# Proje kök dizinini ekle
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


def create_database(db_path: str, schema_path: str) -> sqlite3.Connection:
    """Veritabanını oluştur ve şemayı uygula."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")

    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())

    print(f"✅ Veritabanı oluşturuldu: {db_path}")
    return conn


def seed_from_csv(conn: sqlite3.Connection, data_dir: str):
    """CSV dosyalarını veritabanına yükle."""

    # Departmanlar
    df = pd.read_csv(f"{data_dir}/departments.csv")
    df.to_sql("departments", conn, if_exists="replace", index=False)
    print(f"  📥 departments: {len(df)} kayıt yüklendi")

    # Bütçe Kategorileri
    df = pd.read_csv(f"{data_dir}/budget_categories.csv")
    df.rename(columns={"parent": "parent_category"}, inplace=True)
    df.to_sql("budget_categories", conn, if_exists="replace", index=False)
    print(f"  📥 budget_categories: {len(df)} kayıt yüklendi")

    # Bütçe Planı
    df = pd.read_csv(f"{data_dir}/budget_plan.csv")
    df.to_sql("budget_plan", conn, if_exists="replace", index=False)
    print(f"  📥 budget_plan: {len(df)} kayıt yüklendi")

    # Bütçe Gerçekleşmeleri
    df = pd.read_csv(f"{data_dir}/budget_actuals.csv")
    df.to_sql("budget_actuals", conn, if_exists="replace", index=False)
    print(f"  📥 budget_actuals: {len(df)} kayıt yüklendi")

    # Gelir
    df = pd.read_csv(f"{data_dir}/revenue.csv")
    df.to_sql("revenue", conn, if_exists="replace", index=False)
    print(f"  📥 revenue: {len(df)} kayıt yüklendi")

    conn.commit()
    print("\n✅ Tüm veriler başarıyla yüklendi!")


def verify_data(conn: sqlite3.Connection):
    """Veri bütünlüğünü kontrol et."""
    print("\n🔍 Veri doğrulama:")
    tables = ["departments", "budget_categories", "budget_plan", "budget_actuals", "revenue"]
    for table in tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table}: {count} kayıt")

    # Toplam bütçe tutarı kontrol
    total_plan = conn.execute("SELECT SUM(planned_amount) FROM budget_plan").fetchone()[0]
    total_actual = conn.execute("SELECT SUM(actual_amount) FROM budget_actuals").fetchone()[0]
    total_rev_plan = conn.execute("SELECT SUM(planned_revenue) FROM revenue").fetchone()[0]
    total_rev_actual = conn.execute("SELECT SUM(actual_revenue) FROM revenue").fetchone()[0]

    print(f"\n  💰 Toplam Planlanan Gider:  {total_plan:>15,.0f} TL")
    print(f"  💰 Toplam Gerçekleşen Gider: {total_actual:>14,.0f} TL")
    print(f"  💰 Toplam Planlanan Gelir:   {total_rev_plan:>14,.0f} TL")
    print(f"  💰 Toplam Gerçekleşen Gelir: {total_rev_actual:>14,.0f} TL")


def main():
    db_dir = Path(__file__).parent
    db_path = str(db_dir / "budget.db")
    schema_path = str(db_dir / "schema.sql")
    data_dir = str(PROJECT_ROOT / "data")

    # Eski veritabanını sil
    if os.path.exists(db_path):
        os.remove(db_path)
        print("🗑️  Eski veritabanı silindi.")

    # Önce veri üret (yoksa)
    if not os.path.exists(f"{data_dir}/budget_plan.csv"):
        print("⚙️  CSV verisi bulunamadı, üretiliyor...")
        from data.generate_data import generate_all
        generate_all(data_dir)

    conn = create_database(db_path, schema_path)
    seed_from_csv(conn, data_dir)
    verify_data(conn)
    conn.close()


if __name__ == "__main__":
    main()
