"""
Sayfa 5: Veri Yükle (Excel/CSV Upload)
=======================================
Kullanıcı kendi bütçe verisini yükler, sistem anında analiz üretir.
Akıllı sütun eşleştirme ile farklı formatlardaki dosyaları da kabul eder.
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import sys
from pathlib import Path
from io import BytesIO

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.utils import format_currency, MONTH_SHORT_TR

st.set_page_config(page_title="Veri Yükle", page_icon="📤", layout="wide")

st.markdown("# 📤 Kendi Verinizi Yükleyin")
st.markdown("*Excel veya CSV dosyanızı yükleyin — sistem otomatik analiz üretsin*")


# ============================================================
# AKILLI SÜTUN EŞLEŞTİRME
# ============================================================

# Her mantıksal sütun için olası isimler (Türkçe, İngilizce, kısaltmalar)
COLUMN_ALIASES = {
    "departman": [
        "departman", "department", "dept", "departman adı", "department name",
        "birim", "bölüm", "bolum", "unit", "dept_name", "departman_adi",
        "departman adi", "bölüm adı", "bolum adi", "müdürlük", "mudurluk",
    ],
    "kategori": [
        "kategori", "category", "kalem", "harcama kalemi", "gider kalemi",
        "masraf kalemi", "category_name", "kategori_adi", "kategori adı",
        "expense type", "expense_type", "hesap", "hesap adı", "hesap_adi",
        "budget item", "budget_item", "harcama türü", "harcama turu",
        "gider türü", "gider turu", "cost type", "cost_type", "cost center",
        "bütçe kalemi", "butce kalemi", "gider adı", "gider adi",
        "kalem adı", "kalem adi", "alt kalem", "alt kategori",
    ],
    "ay": [
        "ay", "month", "ay_no", "ay no", "ay numarası", "month_number",
        "month_no", "dönem", "donem", "period", "ay_numarasi",
    ],
    "yil": [
        "yıl", "yil", "year", "sene", "mali yıl", "mali yil",
        "fiscal year", "fiscal_year", "mali_yil",
    ],
    "planlanan": [
        "planlanan", "planned", "budget", "bütçe", "butce", "plan",
        "planlanan tutar", "planlanan_tutar", "planned_amount",
        "budget_amount", "bütçe tutarı", "butce tutari", "tahmini",
        "öngörülen", "ongorulen", "hedef", "target", "approved",
        "onaylanan", "bütçelenen", "butcelenen", "plan tutar",
        "yıllık tutar", "yillik tutar", "yıllık tutar (tl)",
        "yillik tutar (tl)", "toplam tutar", "toplam bütçe",
        "toplam butce", "tutar", "tutar (tl)", "amount",
        "bütçe (tl)", "butce (tl)", "plan (tl)",
    ],
    "gerceklesen": [
        "gerçekleşen", "gerceklesen", "actual", "fiili", "gerçek",
        "gercek", "actual_amount", "gerceklesen_tutar", "gerçekleşen tutar",
        "gerçekleşen_tutar", "harcanan", "harcama", "spent", "realized",
        "realize", "fiili tutar", "fiili_tutar", "actual amount",
        "gerçekleşen (tl)", "gerceklesen (tl)", "fiili (tl)",
    ],
    "tip": [
        "tip", "tür", "tur", "type", "gider tipi", "gider_tipi",
        "expense type", "kategori tipi", "sabit/değişken", "cost type",
        "gider türü", "gider turu", "harcama tipi", "harcama_tipi",
    ],
    "aciklama": [
        "açıklama", "aciklama", "description", "not", "notlar",
        "notes", "detay", "detail", "kaynak", "kaynak/not",
    ],
}

REVENUE_ALIASES = {
    "urun": [
        "ürün", "urun", "product", "ürün adı", "urun adi", "product_name",
        "hizmet", "service", "gelir kalemi", "gelir_kalemi", "revenue item",
    ],
    "bolge": [
        "bölge", "bolge", "region", "şehir", "sehir", "city", "lokasyon",
        "lokasyon", "location", "alan", "market", "pazar",
    ],
    "planlanan_gelir": [
        "planlanan gelir", "planlanan_gelir", "planned_revenue",
        "hedef gelir", "hedef_gelir", "bütçe gelir", "butce gelir",
        "budget_revenue", "gelir hedef", "revenue_budget",
    ],
    "gerceklesen_gelir": [
        "gerçekleşen gelir", "gerceklesen_gelir", "actual_revenue",
        "fiili gelir", "gerçek gelir", "gercek gelir", "realized_revenue",
        "gelir gerçekleşen", "revenue_actual",
    ],
}


# Türkçe ay isimleri — pivot algılama için
MONTH_NAMES_TR = {
    "ocak": 1, "şubat": 2, "subat": 2, "mart": 3, "nisan": 4,
    "mayıs": 5, "mayis": 5, "haziran": 6, "temmuz": 7, "ağustos": 8,
    "agustos": 8, "eylül": 9, "eylul": 9, "ekim": 10, "kasım": 11,
    "kasim": 11, "aralık": 12, "aralik": 12,
    "oca": 1, "şub": 2, "sub": 2, "mar": 3, "nis": 4,
    "may": 5, "haz": 6, "tem": 7, "ağu": 8, "agu": 8,
    "eyl": 9, "eki": 10, "kas": 11, "ara": 12,
}

# Özet / bilgi sayfası olarak atlanacak sheet isimleri
SKIP_SHEET_KEYWORDS = [
    "özet", "ozet", "summary", "açıklama", "aciklama", "info",
    "bilgi", "readme", "kapak", "cover", "içindekiler", "icindekiler",
]


def smart_map_columns(df: pd.DataFrame, alias_dict: dict) -> dict:
    """
    DataFrame sütunlarını akıllı eşleştirme ile mantıksal sütunlara map eder.
    Dönüş: {mantıksal_ad: gerçek_sütun_adı} veya None (eşleşme yoksa)
    """
    mapping = {}
    df_cols_lower = {col: str(col).strip().lower() for col in df.columns}

    for logical_name, aliases in alias_dict.items():
        matched = False
        for col, col_lower in df_cols_lower.items():
            if col_lower in aliases:
                mapping[logical_name] = col
                matched = True
                break
        # Kısmi eşleşme dene (sütun adı alias'ın içinde geçiyorsa)
        if not matched:
            for col, col_lower in df_cols_lower.items():
                for alias in aliases:
                    if col_lower in alias or alias in col_lower:
                        mapping[logical_name] = col
                        matched = True
                        break
                if matched:
                    break

    return mapping


def normalize_dataframe(df: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    """Eşleştirme sonucuna göre sütunları yeniden adlandır."""
    rename_map = {v: k for k, v in mapping.items()}
    return df.rename(columns=rename_map)


def detect_header_row(uploaded_file, sheet_name: str, max_scan: int = 20) -> int:
    """
    Excel sheet'inde gerçek sütun başlığının hangi satırda olduğunu algıla.
    Üstteki başlık/metadata satırlarını atlar.
    Dönüş: header satır numarası (0-indexed)
    """
    df_scan = pd.read_excel(uploaded_file, sheet_name=sheet_name,
                            header=None, nrows=max_scan)

    best_row = 0
    best_score = 0

    for i in range(min(max_scan, len(df_scan))):
        row_vals = [str(v).strip().lower() for v in df_scan.iloc[i] if pd.notna(v)]
        if len(row_vals) < 2:
            continue

        score = 0
        # Bilinen sütun adlarıyla eşleşme puanı
        all_aliases = []
        for aliases in list(COLUMN_ALIASES.values()) + list(REVENUE_ALIASES.values()):
            all_aliases.extend(aliases)
        # Ay isimlerini de ekle
        all_aliases.extend(MONTH_NAMES_TR.keys())

        for val in row_vals:
            # Tam eşleşme
            if val in all_aliases:
                score += 3
            # Kısmi eşleşme
            elif any(alias in val or val in alias for alias in all_aliases):
                score += 2
            # Sayısal olmayan, kısa metin → muhtemel başlık
            elif not val.replace('.', '').replace(',', '').isdigit() and len(val) < 50:
                score += 0.5

        # Satır çok fazla NaN içeriyorsa düşür
        nan_ratio = df_scan.iloc[i].isna().sum() / len(df_scan.columns)
        score *= (1 - nan_ratio * 0.5)

        if score > best_score:
            best_score = score
            best_row = i

    return best_row


def read_sheet_smart(uploaded_file, sheet_name: str) -> pd.DataFrame:
    """
    Bir sheet'i akıllıca oku: başlık satırını otomatik algıla,
    TOPLAM/ara toplam satırlarını temizle.
    """
    header_row = detect_header_row(uploaded_file, sheet_name)
    df = pd.read_excel(uploaded_file, sheet_name=sheet_name, header=header_row)

    # Sütun adlarını string'e çevir
    df.columns = [str(c).strip() for c in df.columns]

    # TOPLAM, Ara Toplam gibi özet satırları sil
    summary_keywords = ["toplam", "total", "genel toplam", "ara toplam", "grand total"]
    for col in df.columns:
        if df[col].dtype == object:
            mask = df[col].astype(str).str.strip().str.lower().isin(summary_keywords)
            df = df[~mask]

    # Tamamen boş satırları sil
    df = df.dropna(how="all")

    return df


def detect_month_columns(df: pd.DataFrame) -> dict:
    """
    DataFrame'de ay isimli sütunları algıla.
    Dönüş: {sütun_adı: ay_numarası} veya boş dict
    """
    month_cols = {}
    for col in df.columns:
        col_lower = str(col).strip().lower()
        if col_lower in MONTH_NAMES_TR:
            month_cols[col] = MONTH_NAMES_TR[col_lower]
    return month_cols


def unpivot_month_columns(df: pd.DataFrame, month_cols: dict,
                          id_cols: list) -> pd.DataFrame:
    """
    Ay sütunlarını satırlara çevir (pivot → long format).
    Sonuç: id_cols + [ay, planlanan] sütunları
    """
    month_col_names = list(month_cols.keys())
    melted = df.melt(
        id_vars=[c for c in id_cols if c in df.columns],
        value_vars=month_col_names,
        var_name="_ay_adi",
        value_name="planlanan",
    )
    melted["ay"] = melted["_ay_adi"].str.strip().str.lower().map(MONTH_NAMES_TR)
    melted = melted.drop(columns=["_ay_adi"])
    melted["planlanan"] = pd.to_numeric(melted["planlanan"], errors="coerce")
    return melted.dropna(subset=["planlanan"])


def is_skip_sheet(name: str) -> bool:
    """Bu sheet atlanmalı mı? (özet, açıklama vb.)"""
    name_lower = name.strip().lower()
    # Emoji'leri de kontrol et
    name_clean = ''.join(c for c in name_lower if c.isalnum() or c == ' ').strip()
    return any(kw in name_lower or kw in name_clean for kw in SKIP_SHEET_KEYWORDS)


def try_merge_department_sheets(uploaded_file, sheet_names: list) -> pd.DataFrame | None:
    """
    Çoklu sheet'li departman yapısını algıla ve birleştir.
    Her sheet bir departmanı temsil eder, sheet adı departman adı olur.
    Dönüş: Birleştirilmiş DataFrame veya None (bu format değilse)
    """
    # Atlanacak sheet'leri filtrele
    dept_sheets = [s for s in sheet_names if not is_skip_sheet(s)]

    if len(dept_sheets) < 2:
        return None  # Tek sheet varsa normal akışa dön

    all_dfs = []
    detected_format = None  # "flat" veya "pivot"

    for sheet_name in dept_sheets:
        try:
            df_sheet = read_sheet_smart(uploaded_file, sheet_name)
            if df_sheet.empty or len(df_sheet.columns) < 2:
                continue

            # Ay sütunlarını algıla (pivot format mı?)
            month_cols = detect_month_columns(df_sheet)

            if len(month_cols) >= 3:  # En az 3 ay sütunu varsa pivot
                detected_format = "pivot"
                # Ay olmayan sütunları id_cols olarak kullan
                id_cols = [c for c in df_sheet.columns if c not in month_cols]
                df_long = unpivot_month_columns(df_sheet, month_cols, id_cols)
                df_long["departman"] = sheet_name

                # İlk metin sütununu kategori olarak işaretle
                mapping = smart_map_columns(df_long, COLUMN_ALIASES)
                if "kategori" not in mapping:
                    for c in id_cols:
                        if df_sheet[c].dtype == object:
                            df_long = df_long.rename(columns={c: "kategori"})
                            break

                all_dfs.append(df_long)

            else:
                detected_format = detected_format or "flat"
                df_sheet["departman"] = sheet_name

                # Akıllı eşleştirme dene
                mapping = smart_map_columns(df_sheet, COLUMN_ALIASES)

                # Kategori eşleşmemişse, ilk metin sütununu kategori yap
                if "kategori" not in mapping:
                    for c in df_sheet.columns:
                        if c != "departman" and df_sheet[c].dtype == object:
                            df_sheet = df_sheet.rename(columns={c: "kategori"})
                            break

                # Planlanan eşleşmemişse, ilk sayısal sütunu planlanan yap
                if "planlanan" not in mapping:
                    for c in df_sheet.columns:
                        if c not in ["departman", "kategori", "ay", "yil"] and pd.api.types.is_numeric_dtype(df_sheet[c]):
                            df_sheet = df_sheet.rename(columns={c: "planlanan"})
                            break

                all_dfs.append(df_sheet)

        except Exception:
            continue  # Sorunlu sheet'i atla

    if not all_dfs:
        return None

    # Tüm sheet'leri birleştir
    combined = pd.concat(all_dfs, ignore_index=True)

    # Eğer "gerceklesen" sütunu hiç yoksa, planlananı kopyala (sadece plan verisi)
    if "gerceklesen" not in combined.columns:
        gerc_map = smart_map_columns(combined, {"gerceklesen": COLUMN_ALIASES.get("gerceklesen", [])})
        if "gerceklesen" not in gerc_map:
            combined["gerceklesen"] = combined.get("planlanan", 0)
            combined["_sadece_plan"] = True  # Bilgi amaçlı flag

    # Eğer "ay" sütunu yoksa, yıllık veriyi 12 aya böl
    if "ay" not in combined.columns:
        ay_map = smart_map_columns(combined, {"ay": COLUMN_ALIASES.get("ay", [])})
        if "ay" not in ay_map:
            # Yıllık veriyi 12 aya eşit dağıt
            rows_expanded = []
            for _, row in combined.iterrows():
                for month in range(1, 13):
                    new_row = row.copy()
                    new_row["ay"] = month
                    if "planlanan" in new_row.index:
                        new_row["planlanan"] = new_row["planlanan"] / 12
                    if "gerceklesen" in new_row.index:
                        new_row["gerceklesen"] = new_row["gerceklesen"] / 12
                    rows_expanded.append(new_row)
            combined = pd.DataFrame(rows_expanded)

    return combined


# ============================================================
# ŞABLON OLUŞTURMA — DETAYLI
# ============================================================

def create_detailed_template():
    """Kullanıcılar için detaylı örnek Excel şablonu oluştur."""

    departments = ["Satış", "Pazarlama", "IT", "Operasyon", "İnsan Kaynakları"]
    categories = {
        "Personel Giderleri (Maaş)": "Sabit",
        "Personel Giderleri (Prim)": "Değişken",
        "Kira ve Ofis Giderleri": "Sabit",
        "Seyahat ve Temsil": "Değişken",
        "Yazılım ve Lisans": "Sabit",
        "Eğitim ve Danışmanlık": "Değişken",
        "Pazarlama ve Reklam": "Değişken",
        "Operasyonel Giderler": "Değişken",
    }

    rows = []
    import random
    random.seed(42)
    for dept in departments:
        for cat, tip in categories.items():
            base = random.randint(20000, 200000)
            for month in range(1, 13):
                # Mevsimsellik ekle
                seasonal = 1.0
                if month in [1, 7]:
                    seasonal = 1.15
                elif month in [6, 12]:
                    seasonal = 1.10

                planned = int(base * seasonal)
                # %2-12 arası sapma
                variance = random.uniform(-0.03, 0.12)
                actual = int(planned * (1 + variance))

                rows.append({
                    "departman": dept,
                    "kategori": cat,
                    "tip": tip,
                    "ay": month,
                    "yil": 2025,
                    "planlanan": planned,
                    "gerceklesen": actual,
                })

    df_budget = pd.DataFrame(rows)

    # Gelir sheet'i — daha detaylı
    revenue_rows = []
    products = ["Ana Ürün", "Yan Ürün", "Danışmanlık Hizmeti"]
    regions = ["İstanbul", "Ankara", "İzmir"]
    for product in products:
        for region in regions:
            base_rev = random.randint(300000, 1500000)
            for month in range(1, 13):
                planned_rev = int(base_rev * (1 + random.uniform(-0.05, 0.05)))
                actual_rev = int(planned_rev * (1 + random.uniform(-0.08, 0.08)))
                revenue_rows.append({
                    "urun": product,
                    "bolge": region,
                    "ay": month,
                    "yil": 2025,
                    "planlanan_gelir": planned_rev,
                    "gerceklesen_gelir": actual_rev,
                })

    df_revenue = pd.DataFrame(revenue_rows)

    # Açıklama sheet'i
    info_data = {
        "Sütun Adı": [
            "departman", "kategori", "tip", "ay", "yil", "planlanan", "gerceklesen",
            "", "urun", "bolge", "ay", "yil", "planlanan_gelir", "gerceklesen_gelir"
        ],
        "Zorunlu mu?": [
            "✅ Evet", "✅ Evet", "❌ Hayır", "✅ Evet", "❌ Hayır (varsayılan: 2025)",
            "✅ Evet", "✅ Evet",
            "", "✅ Evet", "❌ Hayır", "✅ Evet", "❌ Hayır", "✅ Evet", "✅ Evet"
        ],
        "Açıklama": [
            "Departman veya birim adı",
            "Harcama/gider kalemi adı",
            "Sabit veya Değişken (opsiyonel)",
            "Ay numarası (1-12)",
            "Yıl (4 haneli, opsiyonel)",
            "Planlanan/bütçelenen tutar (TL)",
            "Gerçekleşen/fiili tutar (TL)",
            "── Gelir Sayfası (Opsiyonel) ──",
            "Ürün veya hizmet adı",
            "Satış bölgesi/şehir",
            "Ay numarası (1-12)",
            "Yıl (4 haneli)",
            "Planlanan gelir tutarı (TL)",
            "Gerçekleşen gelir tutarı (TL)",
        ],
        "Alternatif Sütun Adları": [
            "department, dept, birim, bölüm",
            "category, kalem, harcama kalemi, hesap",
            "type, gider tipi, tür",
            "month, dönem, period",
            "year, sene, mali yıl",
            "planned, budget, bütçe, hedef, tahmini",
            "actual, fiili, gerçek, harcanan",
            "",
            "product, hizmet, gelir kalemi",
            "region, şehir, lokasyon",
            "month, dönem",
            "year, sene",
            "planned_revenue, hedef gelir",
            "actual_revenue, fiili gelir",
        ],
    }
    df_info = pd.DataFrame(info_data)

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_info.to_excel(writer, sheet_name="📖 Açıklama", index=False)
        df_budget.to_excel(writer, sheet_name="Bütçe", index=False)
        df_revenue.to_excel(writer, sheet_name="Gelir", index=False)
    output.seek(0)
    return output


# ============================================================
# SAYFA BAŞLANGIÇ
# ============================================================

st.markdown("---")

# 1. ADIM: ŞABLON
st.subheader("📥 1. Adım: Şablonu İndirin ve Doldurun")

col_dl1, col_dl2 = st.columns([1, 3])
with col_dl1:
    template = create_detailed_template()
    st.download_button(
        label="📥 Excel Şablonu İndir",
        data=template,
        file_name="butce_sablonu.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
with col_dl2:
    st.markdown("""
    **Şablon 3 sayfa içerir:**

    | Sayfa | İçerik | Zorunlu |
    |-------|--------|---------|
    | 📖 Açıklama | Tüm sütunların açıklaması ve alternatif adları | — |
    | Bütçe | 5 departman × 8 kategori × 12 ay = **480 satır** örnek veri | ✅ Evet |
    | Gelir | 3 ürün × 3 bölge × 12 ay = **108 satır** örnek veri | ❌ Opsiyonel |
    """)

st.info("""
💡 **Farklı sütun adları mı kullanıyorsunuz?** Sorun değil!
Sistem Türkçe ve İngilizce pek çok alternatif sütun adını otomatik tanır.
Örneğin: `department` = `departman` = `birim` = `bölüm` — hepsi aynı şekilde işlenir.
Eğer hiçbir sütun otomatik tanınamazsa, manuel eşleştirme ekranı açılır.
""")

# 2. ADIM: DOSYA YÜKLEME
st.markdown("---")
st.subheader("📂 2. Adım: Dosyanızı Yükleyin")

uploaded_file = st.file_uploader(
    "Excel (.xlsx) veya CSV (.csv) dosyası seçin",
    type=["xlsx", "csv"],
    help="Şablondaki veya benzeri sütun adlarını kullanın. Sistem farklı formatları da tanır."
)

if uploaded_file is not None:
    try:
        # ============================================================
        # DOSYA OKUMA
        # ============================================================

        if uploaded_file.name.endswith(".csv"):
            df_raw = pd.read_csv(uploaded_file)
            df_revenue_raw = None
            _pre_normalized = False
            st.info(f"📄 CSV dosyası okundu — **{len(df_raw)}** satır, **{len(df_raw.columns)}** sütun")
        else:
            excel_file = pd.ExcelFile(uploaded_file)
            sheet_names = excel_file.sheet_names

            # Açıklama sayfasını filtrele
            data_sheets = [s for s in sheet_names if not is_skip_sheet(s)]

            # ── ÇOKLU SHEET DEPARTMAN YAPISI ALGILA ──
            # Önce çoklu-sheet departman formatını dene
            merged_df = try_merge_department_sheets(uploaded_file, sheet_names)
            _pre_normalized = False  # Çoklu sheet birleştirmesi sütunları zaten normalize etti mi?

            if merged_df is not None:
                df_raw = merged_df
                _pre_normalized = True
                has_only_plan = "_sadece_plan" in df_raw.columns
                if has_only_plan:
                    df_raw = df_raw.drop(columns=["_sadece_plan"], errors="ignore")

                dept_count = df_raw["departman"].nunique() if "departman" in df_raw.columns else 0
                st.info(f"📊 **Çoklu sheet formatı algılandı** — "
                        f"**{dept_count}** departman, **{len(df_raw)}** satır birleştirildi")
                if has_only_plan:
                    st.warning("⚠️ Dosyada sadece planlanan/bütçe tutarı bulundu. "
                               "Gerçekleşen değerler planlanan ile aynı kabul edildi.")
            else:
                # ── TEK SHEET FORMATI ──
                budget_sheet = None
                for name in data_sheets:
                    if name.lower() in ["bütçe", "butce", "budget", "bütce", "harcama", "gider"]:
                        budget_sheet = name
                        break
                if budget_sheet is None and len(data_sheets) > 0:
                    budget_sheet = data_sheets[0]

                # Akıllı başlık satırı tespiti
                df_raw = read_sheet_smart(uploaded_file, budget_sheet)
                st.info(f"📊 **'{budget_sheet}'** sayfası okundu — "
                        f"**{len(df_raw)}** satır, **{len(df_raw.columns)}** sütun")

                # Pivot format kontrolü (ay sütunları satır olarak)
                month_cols = detect_month_columns(df_raw)
                if len(month_cols) >= 3:
                    id_cols = [c for c in df_raw.columns if c not in month_cols]
                    df_raw = unpivot_month_columns(df_raw, month_cols, id_cols)
                    st.info(f"🔄 Aylık sütunlar satırlara dönüştürüldü — "
                            f"**{len(df_raw)}** satır")

            # Gelir sheet'ini bul (opsiyonel)
            df_revenue_raw = None
            revenue_sheet = None
            for name in sheet_names:
                if name.lower() in ["gelir", "revenue", "satış", "satis", "income"]:
                    revenue_sheet = name
                    break
            if revenue_sheet:
                df_revenue_raw = read_sheet_smart(uploaded_file, revenue_sheet)
                st.info(f"💰 **'{revenue_sheet}'** gelir sayfası okundu — **{len(df_revenue_raw)}** satır")

        # ============================================================
        # AKILLI SÜTUN EŞLEŞTİRME
        # ============================================================

        required_logical = {"departman", "kategori", "ay", "planlanan", "gerceklesen"}

        if _pre_normalized:
            mapping = {col: col for col in df_raw.columns if col in
                       {"departman", "kategori", "ay", "planlanan", "gerceklesen", "yil", "tip", "aciklama"}}
            missing_required = required_logical - set(df_raw.columns)
        else:
            mapping = smart_map_columns(df_raw, COLUMN_ALIASES)
            missing_required = required_logical - set(mapping.keys())

        # Eşleşme durumunu göster
        st.markdown("### 🔄 Sütun Eşleştirme Sonucu")
        if len(mapping) > 0:
            match_data = []
            for logical, actual in mapping.items():
                is_req = "✅ Zorunlu" if logical in required_logical else "ℹ️ Opsiyonel"
                match_data.append({"Sistem Sütunu": logical, "Dosyanızdaki Sütun": actual,
                                   "Durum": "✅ Eşleşti", "Zorunluluk": is_req})
            for m in missing_required:
                match_data.append({"Sistem Sütunu": m, "Dosyanızdaki Sütun": "—",
                                   "Durum": "❌ Bulunamadı", "Zorunluluk": "✅ Zorunlu"})
            st.dataframe(pd.DataFrame(match_data), use_container_width=True, hide_index=True)

        # Eksik zorunlu sütunlar varsa
        if missing_required:
            st.warning(f"⚠️ **{len(missing_required)}** zorunlu sütun bulunamadı: **{', '.join(missing_required)}**")

            # Manuel eşleştirme
            st.markdown("#### Manuel eşleştirme yapın veya varsayılanlarla devam edin:")
            available_cols = ["(seçiniz)"] + list(df_raw.columns)
            manual_mapping = {}
            cols = st.columns(min(len(missing_required), 5))
            for i, logical_col in enumerate(sorted(missing_required)):
                with cols[i % len(cols)]:
                    selected = st.selectbox(
                        f"**{logical_col}** için sütun seçin:",
                        available_cols,
                        key=f"map_{logical_col}",
                    )
                    if selected != "(seçiniz)":
                        manual_mapping[logical_col] = selected

            if manual_mapping:
                mapping.update(manual_mapping)
                missing_required -= set(manual_mapping.keys())

            if missing_required:
                defaults_info = {
                    "departman": "→ 'Genel' olarak ayarlanacak",
                    "kategori": "→ 'Belirtilmemiş' olarak ayarlanacak",
                    "ay": "→ Veriler 12 aya eşit dağıtılacak",
                    "planlanan": "→ 0 olarak ayarlanacak",
                    "gerceklesen": "→ Planlanan ile aynı kabul edilecek",
                }
                info_lines = [f"- **{col}** {defaults_info.get(col, '')}" for col in sorted(missing_required)]
                st.info("ℹ️ **Eksik sütunlar için varsayılanlar:**\n" + "\n".join(info_lines))

                proceed_without = st.checkbox(
                    "✅ Eksik sütunlar olmadan varsayılanlarla devam etmek istiyorum",
                    key="proceed_without_cols",
                )
                if not proceed_without:
                    st.stop()
                else:
                    st.success("👍 Varsayılan değerlerle devam ediliyor.")
            else:
                st.success("✅ Manuel eşleştirme ile tüm zorunlu sütunlar tamamlandı!")
        else:
            st.success("✅ Tüm zorunlu sütunlar otomatik olarak eşleştirildi!")

        # DataFrame'i normalize et
        if _pre_normalized:
            df_budget = df_raw.copy()
        else:
            df_budget = normalize_dataframe(df_raw, mapping)

        # Eksik zorunlu sütunlara varsayılan değer ata
        if "departman" not in df_budget.columns:
            df_budget["departman"] = "Genel"
        if "kategori" not in df_budget.columns:
            df_budget["kategori"] = "Belirtilmemiş"
        if "planlanan" not in df_budget.columns:
            df_budget["planlanan"] = 0
        if "gerceklesen" not in df_budget.columns:
            df_budget["gerceklesen"] = df_budget.get("planlanan", 0)
        if "ay" not in df_budget.columns:
            rows = []
            for _, row in df_budget.iterrows():
                for m in range(1, 13):
                    new_row = row.copy()
                    new_row["ay"] = m
                    if "planlanan" in row.index and pd.notna(row["planlanan"]):
                        new_row["planlanan"] = row["planlanan"] / 12
                    if "gerceklesen" in row.index and pd.notna(row["gerceklesen"]):
                        new_row["gerceklesen"] = row["gerceklesen"] / 12
                    rows.append(new_row)
            df_budget = pd.DataFrame(rows)

        # Yıl sütunu yoksa ekle
        if "yil" not in df_budget.columns:
            df_budget["yil"] = 2025

        # Tip sütunu yoksa ekle
        if "tip" not in df_budget.columns:
            df_budget["tip"] = "Belirtilmemiş"

        # Sayısal dönüşüm
        for col in ["planlanan", "gerceklesen", "ay"]:
            if col in df_budget.columns:
                df_budget[col] = pd.to_numeric(df_budget[col], errors="coerce")

        # NaN satırları temizle
        drop_cols = [c for c in ["departman", "kategori", "ay", "planlanan", "gerceklesen"] if c in df_budget.columns]
        before_rows = len(df_budget)
        df_budget = df_budget.dropna(subset=drop_cols)
        after_rows = len(df_budget)
        if before_rows > after_rows:
            st.warning(f"⚠️ {before_rows - after_rows} satır eksik veri nedeniyle atlandı.")

        # Gelir verisi
        df_revenue = None
        if df_revenue_raw is not None:
            rev_mapping = smart_map_columns(df_revenue_raw, REVENUE_ALIASES)
            if {"planlanan_gelir", "gerceklesen_gelir"}.issubset(set(rev_mapping.keys())):
                df_revenue = normalize_dataframe(df_revenue_raw, rev_mapping)
                if "ay" not in df_revenue.columns:
                    ay_map = smart_map_columns(df_revenue_raw, {"ay": COLUMN_ALIASES["ay"]})
                    if "ay" in ay_map:
                        df_revenue = df_revenue.rename(columns={ay_map["ay"]: "ay"})

        # ============================================================
        # ÖN İZLEME — VERİ ÖZETİ
        # ============================================================
        st.markdown("---")
        st.subheader("👁️ Veri Ön İzleme")

        col_p1, col_p2, col_p3 = st.columns(3)
        with col_p1:
            st.metric("📋 Toplam Satır", f"{len(df_budget):,}")
        with col_p2:
            st.metric("🏢 Departman Sayısı", df_budget["departman"].nunique())
        with col_p3:
            st.metric("📂 Kategori Sayısı", df_budget["kategori"].nunique())

        with st.expander("📄 İlk 10 satırı gör", expanded=False):
            st.dataframe(df_budget.head(10), use_container_width=True, hide_index=True)

        # ============================================================
        # 🚀 İŞLE BUTONU
        # ============================================================
        st.markdown("---")
        st.markdown("### 🚀 Veriyi İşle ve Sayfalara Aktar")
        st.markdown("Aşağıdaki butona tıklayarak verinizi sisteme aktarın. "
                     "Veriler **Yönetici Özeti**, **Departman Detayı**, **Trendler** ve **Uyarılar** "
                     "sayfalarında görüntülenebilir hale gelecektir.")

        process_btn = st.button("🚀 Veriyi İşle ve Sayfalara Aktar", type="primary",
                                use_container_width=True)

        if process_btn:
            # ---- Veriyi DB formatına dönüştür ----
            df_plan = df_budget.copy()
            df_plan = df_plan.rename(columns={
                "departman": "dept_name",
                "kategori": "category_name",
                "planlanan": "planned_amount",
                "ay": "month",
                "yil": "year",
                "tip": "category_type",
            })

            df_actuals = df_budget.copy()
            df_actuals = df_actuals.rename(columns={
                "departman": "dept_name",
                "kategori": "category_name",
                "gerceklesen": "actual_amount",
                "ay": "month",
                "yil": "year",
                "tip": "category_type",
            })

            # Sayfaların beklediği sütunları hazırla
            for df_conv in [df_plan, df_actuals]:
                if "parent_category" not in df_conv.columns:
                    df_conv["parent_category"] = df_conv["category_name"]
                if "headcount" not in df_conv.columns:
                    df_conv["headcount"] = 0

            # Plan'da actual, actuals'da plan sütunları da olmalı
            if "actual_amount" not in df_plan.columns:
                df_plan["actual_amount"] = df_budget["gerceklesen"].values
            if "planned_amount" not in df_actuals.columns:
                df_actuals["planned_amount"] = df_budget["planlanan"].values

            # Gelir verisi dönüştür
            df_rev_converted = None
            if df_revenue is not None:
                df_rev_converted = df_revenue.copy()
                rev_rename = {}
                if "planlanan_gelir" in df_rev_converted.columns:
                    rev_rename["planlanan_gelir"] = "planned_revenue"
                if "gerceklesen_gelir" in df_rev_converted.columns:
                    rev_rename["gerceklesen_gelir"] = "actual_revenue"
                if "ay" in df_rev_converted.columns:
                    rev_rename["ay"] = "month"
                if "yil" in df_rev_converted.columns:
                    rev_rename["yil"] = "year"
                if "urun" in df_rev_converted.columns:
                    rev_rename["urun"] = "product_line"
                if "bolge" in df_rev_converted.columns:
                    rev_rename["bolge"] = "region"
                df_rev_converted = df_rev_converted.rename(columns=rev_rename)

            # Gelir verisi yoksa boş oluştur
            if df_rev_converted is None:
                default_year = int(df_budget["yil"].mode().iloc[0]) if len(df_budget) > 0 else 2025
                df_rev_converted = pd.DataFrame({
                    "month": list(range(1, 13)),
                    "year": [default_year] * 12,
                    "planned_revenue": [0.0] * 12,
                    "actual_revenue": [0.0] * 12,
                    "product_line": ["Belirtilmemiş"] * 12,
                    "region": ["Belirtilmemiş"] * 12,
                })

            # Session state'e kaydet
            st.session_state.uploaded_data = {
                "departments": pd.DataFrame({
                    "name": df_budget["departman"].unique(),
                    "headcount": [0] * df_budget["departman"].nunique(),
                }),
                "categories": pd.DataFrame({
                    "name": df_budget["kategori"].unique(),
                    "type": ["Değişken"] * df_budget["kategori"].nunique(),
                    "parent_category": df_budget["kategori"].unique(),
                }),
                "plan": df_plan,
                "actuals": df_actuals,
                "revenue": df_rev_converted,
            }

            st.success("✅ **Veri başarıyla işlendi ve sisteme aktarıldı!**")
            st.balloons()

            st.markdown("""
            <div style="background: linear-gradient(135deg, #e8f5e9, #c8e6c9); border-radius: 12px; padding: 1.5rem; margin: 1rem 0; border: 1px solid #a5d6a7;">
                <h4 style="color: #2e7d32; margin: 0 0 0.5rem 0;">🎉 Verileriniz hazır!</h4>
                <p style="color: #33691e; margin: 0;">Sol menüdeki sayfalardan verilerinizi analiz edebilirsiniz:</p>
                <ul style="color: #33691e; margin: 0.5rem 0 0 0;">
                    <li>📋 <strong>Yönetici Özeti</strong> — KPI kartları, aylık bütçe vs gerçekleşme</li>
                    <li>🏢 <strong>Departman Detayı</strong> — Departman bazında analiz</li>
                    <li>📈 <strong>Trendler</strong> — Yıllar arası karşılaştırma, mevsimsellik</li>
                    <li>🚦 <strong>Uyarılar</strong> — Bütçe aşımı takip sistemi</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

        # Daha önce aktarılmış veri var mı?
        if "uploaded_data" in st.session_state and st.session_state.uploaded_data is not None and not process_btn:
            st.info("ℹ️ Daha önce yüklenmiş veri sistemde aktif. Yeni veri yükleyip **Veriyi İşle** butonuna basarak güncelleyebilirsiniz.")

        # ============================================================
        # YIL FİLTRESİ
        # ============================================================

        available_years = sorted(df_budget["yil"].unique())
        if len(available_years) > 1:
            year = st.selectbox("📅 Yıl Seçin", available_years, index=len(available_years) - 1)
            df_budget = df_budget[df_budget["yil"] == year]
            if df_revenue is not None and "yil" in df_revenue.columns:
                df_revenue = df_revenue[df_revenue["yil"] == year]
        else:
            year = available_years[0] if len(available_years) > 0 else 2025

        # ============================================================
        # 3. ADIM: HIZLI ANALİZ ÖZETİ
        # ============================================================

        st.markdown("---")
        st.subheader("📊 3. Adım: Hızlı Analiz Özeti")

        # --- Sapma hesaplama ---
        df_budget["sapma_tl"] = df_budget["gerceklesen"] - df_budget["planlanan"]
        df_budget["sapma_pct"] = (df_budget["sapma_tl"] / df_budget["planlanan"] * 100).round(1)

        # --- KPI KARTLARI ---
        total_plan = df_budget["planlanan"].sum()
        total_actual = df_budget["gerceklesen"].sum()
        total_variance = total_actual - total_plan
        variance_pct = (total_variance / total_plan * 100) if total_plan > 0 else 0
        accuracy = (1 - abs(total_variance) / total_plan) * 100 if total_plan > 0 else 0

        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("💰 Toplam Planlanan", format_currency(total_plan))
        with col2:
            st.metric("📊 Toplam Gerçekleşen", format_currency(total_actual),
                      delta=f"{variance_pct:+.1f}%", delta_color="inverse")
        with col3:
            st.metric("📐 Toplam Sapma", format_currency(total_variance))
        with col4:
            st.metric("🎯 Bütçe Doğruluğu", f"%{accuracy:.1f}")

        # Genel durum mesajı
        if abs(variance_pct) < 3:
            st.success(f"✅ Bütçe performansı mükemmel. Toplam sapma sadece %{variance_pct:+.1f}")
        elif abs(variance_pct) < 8:
            st.warning(f"� Bütçe performansı kabul edilebilir. Toplam sapma %{variance_pct:+.1f}")
        else:
            st.error(f"🔴 Bütçe performansı kritik seviyede. Toplam sapma %{variance_pct:+.1f}")

        st.markdown("---")

        # ============================================================
        # GRAFİKLER
        # ============================================================

        col_left, col_right = st.columns(2)

        # --- 1. Departman Bazında Sapma ---
        with col_left:
            st.subheader("🏢 Departman Bazında Sapma")

            dept_summary = df_budget.groupby("departman").agg(
                planlanan=("planlanan", "sum"),
                gerceklesen=("gerceklesen", "sum"),
            ).reset_index()
            dept_summary["sapma_pct"] = ((dept_summary["gerceklesen"] - dept_summary["planlanan"]) / dept_summary["planlanan"] * 100).round(1)
            dept_summary = dept_summary.sort_values("sapma_pct", ascending=True)
            dept_summary["renk"] = dept_summary["sapma_pct"].apply(
                lambda x: "#2ecc71" if x <= 0 else ("#f39c12" if x <= 10 else "#e94560")
            )

            fig1 = go.Figure(go.Bar(
                x=dept_summary["sapma_pct"],
                y=dept_summary["departman"],
                orientation="h",
                marker_color=dept_summary["renk"],
                text=[f"%{v:+.1f}" for v in dept_summary["sapma_pct"]],
                textposition="outside",
            ))
            fig1.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#495057"),
                height=max(250, len(dept_summary) * 45),
                margin=dict(l=10, r=60, t=10, b=20),
                xaxis_title="Sapma (%)",
            )
            fig1.update_xaxes(gridcolor="rgba(0,0,0,0.06)")
            st.plotly_chart(fig1, use_container_width=True)

        # --- 2. Aylık Bütçe vs Gerçekleşme ---
        with col_right:
            st.subheader("📅 Aylık Plan vs Gerçek")

            monthly = df_budget.groupby("ay").agg(
                planlanan=("planlanan", "sum"),
                gerceklesen=("gerceklesen", "sum"),
            ).reset_index()
            monthly["ay_adi"] = monthly["ay"].map(MONTH_SHORT_TR).fillna(monthly["ay"].astype(str))

            fig2 = go.Figure()
            fig2.add_trace(go.Bar(
                x=monthly["ay_adi"], y=monthly["planlanan"],
                name="Planlanan", marker_color="#3a86ff", opacity=0.7,
            ))
            fig2.add_trace(go.Bar(
                x=monthly["ay_adi"], y=monthly["gerceklesen"],
                name="Gerçekleşen", marker_color="#e94560", opacity=0.9,
            ))
            fig2.update_layout(
                barmode="group",
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#495057"),
                legend=dict(orientation="h", yanchor="bottom", y=1.02),
                height=max(250, len(dept_summary) * 45),
                margin=dict(l=20, r=20, t=30, b=20),
            )
            fig2.update_yaxes(gridcolor="rgba(0,0,0,0.06)")
            st.plotly_chart(fig2, use_container_width=True)

        # --- 3. En Çok Sapan Kalemler ---
        st.subheader("📋 En Çok Bütçe Aşan Kalemler")
        st.caption("Her departman × kategori kombinasyonu ayrı bir bütçe kalemidir. En yüksek sapmadan en düşüğe sıralanmış.")

        item_summary = df_budget.groupby(["departman", "kategori"]).agg(
            planlanan=("planlanan", "sum"),
            gerceklesen=("gerceklesen", "sum"),
        ).reset_index()
        item_summary["sapma_tl"] = item_summary["gerceklesen"] - item_summary["planlanan"]
        item_summary["sapma_pct"] = ((item_summary["sapma_tl"] / item_summary["planlanan"]) * 100).round(1)

        top_count = min(10, len(item_summary))
        top_items = item_summary.nlargest(top_count, "sapma_pct")
        top_items["etiket"] = top_items["departman"] + " → " + top_items["kategori"]
        top_items["renk"] = top_items["sapma_pct"].apply(
            lambda x: "#e94560" if x > 10 else ("#f39c12" if x > 5 else "#2ecc71")
        )

        fig3 = go.Figure(go.Bar(
            x=top_items["sapma_pct"],
            y=top_items["etiket"],
            orientation="h",
            marker_color=top_items["renk"],
            text=[f"%{v:.1f}  ({format_currency(tl)})" for v, tl in zip(top_items["sapma_pct"], top_items["sapma_tl"])],
            textposition="outside",
        ))
        fig3.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#495057"),
            height=max(300, top_count * 40),
            margin=dict(l=10, r=120, t=10, b=20),
            xaxis_title="Sapma (%)",
            yaxis=dict(autorange="reversed"),
        )
        fig3.add_vline(x=10, line_dash="dash", line_color="#e94560",
                      annotation_text="Kritik Eşik (%10)")
        fig3.update_xaxes(gridcolor="rgba(0,0,0,0.06)")
        st.plotly_chart(fig3, use_container_width=True)

        # --- 4. Kategori Dağılımı ---
        col_a, col_b = st.columns(2)

        with col_a:
            st.subheader("🔄 Kategori Dağılımı")

            cat_dist = df_budget.groupby("kategori")["gerceklesen"].sum().reset_index()
            cat_dist = cat_dist.sort_values("gerceklesen", ascending=False)

            fig4 = px.pie(
                cat_dist, values="gerceklesen", names="kategori",
                color_discrete_sequence=px.colors.qualitative.Set2,
                hole=0.4,
            )
            fig4.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#495057"),
                height=350,
                margin=dict(l=20, r=20, t=10, b=20),
            )
            st.plotly_chart(fig4, use_container_width=True)

        with col_b:
            if "tip" in df_budget.columns and df_budget["tip"].nunique() > 1 and not (df_budget["tip"] == "Belirtilmemiş").all():
                st.subheader("📊 Sabit vs Değişken Giderler")

                type_dist = df_budget.groupby("tip")["gerceklesen"].sum().reset_index()
                fig5 = px.pie(
                    type_dist, values="gerceklesen", names="tip",
                    color_discrete_sequence=["#3a86ff", "#e94560", "#f39c12"],
                    hole=0.4,
                )
                fig5.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#495057"),
                    height=350,
                    margin=dict(l=20, r=20, t=10, b=20),
                )
                st.plotly_chart(fig5, use_container_width=True)

        # --- 5. Uyarı Tablosu ---
        st.markdown("---")
        st.subheader("🚦 Uyarı Tablosu")
        st.caption("Tüm departman × kategori bazında sapma durumu")

        display_df = item_summary.sort_values("sapma_pct", ascending=False).copy()
        display_df["Durum"] = display_df["sapma_pct"].apply(
            lambda x: "🔴 Kritik" if x > 10 else ("🟡 Dikkat" if x > 5 else "🟢 Normal")
        )
        display_df.columns = ["Departman", "Kategori", "Planlanan (TL)", "Gerçekleşen (TL)",
                              "Fark (TL)", "Sapma (%)", "Durum"]
        for c in ["Planlanan (TL)", "Gerçekleşen (TL)", "Fark (TL)"]:
            display_df[c] = display_df[c].apply(lambda x: f"₺{x:,.0f}")
        display_df["Sapma (%)"] = display_df["Sapma (%)"].apply(lambda x: f"%{x:+.1f}")

        st.dataframe(display_df, use_container_width=True, hide_index=True)

        # --- 6. Gelir Analizi ---
        if df_revenue is not None and "planlanan_gelir" in df_revenue.columns and "gerceklesen_gelir" in df_revenue.columns:
            st.markdown("---")
            st.subheader("💰 Gelir Analizi")

            total_rev_plan = df_revenue["planlanan_gelir"].sum()
            total_rev_actual = df_revenue["gerceklesen_gelir"].sum()
            rev_var = ((total_rev_actual - total_rev_plan) / total_rev_plan * 100) if total_rev_plan > 0 else 0

            c1, c2, c3 = st.columns(3)
            with c1:
                st.metric("📈 Planlanan Gelir", format_currency(total_rev_plan))
            with c2:
                st.metric("📊 Gerçekleşen Gelir", format_currency(total_rev_actual),
                          delta=f"{rev_var:+.1f}%")
            with c3:
                net = total_rev_actual - total_actual
                st.metric("💵 Net Kâr/Zarar", format_currency(net),
                          delta="Kâr" if net > 0 else "Zarar",
                          delta_color="normal" if net > 0 else "inverse")

            if "urun" in df_revenue.columns:
                rev_by_product = df_revenue.groupby("urun")["gerceklesen_gelir"].sum().reset_index()
                fig_rev = px.bar(
                    rev_by_product, x="urun", y="gerceklesen_gelir",
                    color_discrete_sequence=["#3a86ff"],
                )
                fig_rev.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#495057"),
                    height=300,
                    xaxis_title="Ürün",
                    yaxis_title="Gelir (TL)",
                )
                fig_rev.update_yaxes(gridcolor="rgba(0,0,0,0.06)")
                st.plotly_chart(fig_rev, use_container_width=True)

        # --- 7. Excel Rapor İndir ---
        st.markdown("---")
        st.subheader("📥 Analiz Raporunu İndirin")

        def create_report():
            output = BytesIO()
            with pd.ExcelWriter(output, engine="openpyxl") as writer:
                summary_data = {
                    "Metrik": ["Toplam Planlanan", "Toplam Gerçekleşen", "Toplam Sapma",
                               "Sapma (%)", "Bütçe Doğruluğu"],
                    "Değer": [f"₺{total_plan:,.0f}", f"₺{total_actual:,.0f}",
                             f"₺{total_variance:,.0f}", f"%{variance_pct:+.1f}", f"%{accuracy:.1f}"],
                }
                pd.DataFrame(summary_data).to_excel(writer, sheet_name="Özet", index=False)
                dept_summary.to_excel(writer, sheet_name="Departman Sapması", index=False)
                item_summary.sort_values("sapma_pct", ascending=False).to_excel(
                    writer, sheet_name="Kalem Detay", index=False)
            output.seek(0)
            return output

        report = create_report()
        st.download_button(
            label="📊 Analiz Raporu İndir (Excel)",
            data=report,
            file_name=f"butce_analiz_raporu_{year}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    except Exception as e:
        st.error(f"❌ Dosya işlenirken bir hata oluştu: {str(e)}")
        st.info("Lütfen dosyanızın formatını kontrol edin veya şablonu indirip doldurun.")

else:
    # Dosya yüklenmemişse bilgi göster
    st.info("👆 Yukarıdan bir dosya yükleyin veya önce şablonu indirip doldurun.")

    st.markdown("---")
    st.subheader("💡 Hangi Sektörler İçin Kullanılabilir?")
    st.markdown("""
    Bu sistem **sektör-bağımsız** bir FP&A (Financial Planning & Analysis) aracıdır.
    Excel dosyanızdaki departman ve kategori isimlerini kendi şirketinize göre düzenleyin:

    | Sektör | Departman Örnekleri | Kategori Örnekleri |
    |--------|--------------------|--------------------|
    | 🏭 **Üretim** | Fabrika, Lojistik, Kalite Kontrol | Hammadde, Enerji, Bakım-Onarım |
    | 🛒 **Perakende** | Mağazalar, E-ticaret, Depo | Kira, Stok Maliyeti, Lojistik |
    | 💻 **Teknoloji** | Ürün, Mühendislik, DevOps | Cloud, Lisans, Ar-Ge |
    | 🏥 **Sağlık** | Klinik, Eczane, Laboratuvar | Tıbbi Malzeme, Cihaz, İlaç |
    | 🏦 **Finans / Bankacılık** | Risk, Hazine, Uyum | Regülasyon, Sigorta, Danışmanlık |
    | 🎓 **Eğitim** | Akademik, İdari, Araştırma | Personel, Burs, Altyapı |
    """)

    st.markdown("---")
    st.subheader("🔄 Desteklenen Sütun Formatları")
    st.markdown("""
    Dosyanızdaki sütun adları aşağıdaki alternatiflerden herhangi biri olabilir:

    | Gerekli Alan | Kabul Edilen Sütun Adları |
    |-------------|--------------------------|
    | **Departman** | departman, department, dept, birim, bölüm, müdürlük |
    | **Kategori** | kategori, category, kalem, harcama kalemi, gider kalemi, hesap |
    | **Ay** | ay, month, dönem, period |
    | **Plan Tutar** | planlanan, planned, budget, bütçe, hedef, tahmini, onaylanan |
    | **Gerçek Tutar** | gerceklesen, actual, fiili, gerçek, harcanan, harcama |

    Hiçbir sütun eşleşmezse **manuel eşleştirme** ekranı açılır.
    """)
