"""
Dashboard Yardımcı Fonksiyonları
================================
Veritabanı bağlantısı, veri yükleme ve ortak hesaplamalar.
"""

import pandas as pd
import sqlite3
from pathlib import Path
import sys

try:
    import streamlit as st
    _HAS_ST = True
except ImportError:
    _HAS_ST = False

# Proje kök dizinini ekle
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

DB_PATH = str(PROJECT_ROOT / "database" / "budget.db")


def get_connection():
    """SQLite bağlantısı oluştur."""
    return sqlite3.connect(DB_PATH)


def load_all_data() -> dict:
    """Tüm tabloları yükle ve cache'le.
    Eğer kullanıcı kendi verisini yüklediyse session_state'ten döner.
    """
    # Yüklenen veri varsa onu kullan
    if _HAS_ST and "uploaded_data" in st.session_state and st.session_state.uploaded_data is not None:
        return st.session_state.uploaded_data

    conn = get_connection()

    data = {
        "departments": pd.read_sql("SELECT * FROM departments", conn),
        "categories": pd.read_sql("SELECT * FROM budget_categories", conn),
        "plan": pd.read_sql("""
            SELECT bp.*, d.name as dept_name, d.headcount,
                   bc.name as category_name, bc.type as category_type,
                   bc.parent_category
            FROM budget_plan bp
            JOIN departments d ON bp.dept_id = d.id
            JOIN budget_categories bc ON bp.category_id = bc.id
        """, conn),
        "actuals": pd.read_sql("""
            SELECT ba.*, d.name as dept_name, d.headcount,
                   bc.name as category_name, bc.type as category_type,
                   bc.parent_category
            FROM budget_actuals ba
            JOIN departments d ON ba.dept_id = d.id
            JOIN budget_categories bc ON ba.category_id = bc.id
        """, conn),
        "revenue": pd.read_sql("SELECT * FROM revenue", conn),
    }

    conn.close()
    return data


def format_currency(value: float) -> str:
    """Para birimi formatla."""
    if abs(value) >= 1_000_000:
        return f"₺{value / 1_000_000:,.1f}M"
    elif abs(value) >= 1_000:
        return f"₺{value / 1_000:,.0f}K"
    else:
        return f"₺{value:,.0f}"


def variance_color(pct: float) -> str:
    """Sapma yüzdesine göre renk kodu."""
    if abs(pct) <= 5:
        return "green"
    elif abs(pct) <= 10:
        return "orange"
    else:
        return "red"


def traffic_light(pct: float) -> str:
    """Traffic light emoji."""
    if pct <= 5:
        return "🟢"
    elif pct <= 10:
        return "🟡"
    else:
        return "🔴"


MONTH_NAMES_TR = {
    1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan",
    5: "Mayıs", 6: "Haziran", 7: "Temmuz", 8: "Ağustos",
    9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
}

MONTH_SHORT_TR = {
    1: "Oca", 2: "Şub", 3: "Mar", 4: "Nis",
    5: "May", 6: "Haz", 7: "Tem", 8: "Ağu",
    9: "Eyl", 10: "Eki", 11: "Kas", 12: "Ara"
}
