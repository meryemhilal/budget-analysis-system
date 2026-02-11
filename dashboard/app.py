"""
Bütçe Planlama ve Sapma Analizi Dashboard'u
==========================================
Ana giriş noktası — Streamlit uygulaması.
"""

import streamlit as st
import sys
from pathlib import Path

# Proje kök dizinini ekle
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

st.set_page_config(
    page_title="Bütçe Planlama & Sapma Analizi",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Özel CSS
st.markdown("""
<style>
    /* Genel tema — Beyaz arka plan */
    .stApp {
        background-color: #ffffff;
    }

    /* Başlık stili */
    .main-header {
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 50%, #dee2e6 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        border: 1px solid rgba(0, 0, 0, 0.08);
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }
    .main-header h1 {
        color: #e94560;
        font-size: 2rem;
        margin: 0;
    }
    .main-header p {
        color: #6c757d;
        font-size: 1rem;
        margin: 0.5rem 0 0 0;
    }

    /* Metrik kartlar */
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #f8f9fa, #e9ecef);
        border: 1px solid rgba(233, 69, 96, 0.15);
        border-radius: 12px;
        padding: 1rem;
        box-shadow: 0 2px 6px rgba(0,0,0,0.04);
    }
    [data-testid="stMetricLabel"] {
        color: #6c757d !important;
    }
    [data-testid="stMetricValue"] {
        color: #212529 !important;
        font-weight: 700;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f8f9fa, #ffffff);
        border-right: 1px solid rgba(0, 0, 0, 0.08);
    }

    /* Tablar */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #f8f9fa;
        border-radius: 8px;
        padding: 8px 16px;
        color: #6c757d;
    }
    .stTabs [aria-selected="true"] {
        background-color: #e94560 !important;
        color: white !important;
    }

    /* Tablo stili */
    .dataframe {
        border: 1px solid rgba(0, 0, 0, 0.08) !important;
    }
</style>
""", unsafe_allow_html=True)

# Ana sayfa içeriği
st.markdown("""
<div class="main-header">
    <h1>📊 Bütçe Planlama & Sapma Analizi Sistemi</h1>
    <p>Şirket içi bütçe takibi, sapma analizi ve finansal raporlama platformu</p>
</div>
""", unsafe_allow_html=True)

st.markdown("""
### 🏢 Sistem Hakkında

Bu platform, orta ölçekli bir şirketin **yıllık bütçe sürecini** uçtan uca yönetmek için tasarlanmıştır:

| Özellik | Açıklama |
|---------|----------|
| **📈 Bütçe Planı** | 6 departman × 10 harcama kalemi × 12 ay = kapsamlı bütçe yapısı |
| **📊 Sapma Analizi** | Favorable/Unfavorable variance hesaplama ve raporlama |
| **🔮 Tahmin (Forecast)** | 3 farklı yöntemle yılsonu tahmini |
| **⚡ KPI Takibi** | Opex ratio, çalışan başına maliyet, bütçe doğruluk oranı |
| **🚦 Erken Uyarı** | Traffic light sistemi ile kritik sapma tespiti |

### 📂 Sayfalar

Sol menüden sayfalara ulaşabilirsiniz:

1. **Yönetici Özeti** — Üst yönetim için genel tablo
2. **Departman Detayı** — Her departmanın bütçe performansı
3. **Trendler** — Aylık ve yıllık harcama trendleri
4. **Uyarılar** — Bütçe aşımı takip sistemi
""")

# Sidebar bilgi
with st.sidebar:
    st.markdown("### ⚙️ Kontroller")
    st.info("📌 Sol menüdeki sayfalardan detaylı analizlere ulaşabilirsiniz.")

    st.markdown("---")
    st.markdown("### 📋 Veri Kapsamı")
    st.markdown("""
    - **Yıllar:** 2024, 2025, 2026
    - **Departmanlar:** 6
    - **Kategoriler:** 10
    - **Ürün Hatları:** 3
    - **Bölgeler:** 4
    """)

    st.markdown("---")
    st.caption("Bütçe Planlama Sistemi v1.0")
