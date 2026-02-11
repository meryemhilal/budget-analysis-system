"""
Sayfa 4: Uyarılar (Alerts)
===========================
Bütçe aşımı takip sistemi — FP&A ekipleri için anlaşılır raporlama.
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.utils import load_all_data, format_currency, MONTH_SHORT_TR

st.set_page_config(page_title="Uyarılar", page_icon="🚦", layout="wide")

st.markdown("# 🚦 Bütçe Uyarı Sistemi")
st.markdown("*Her bütçe kaleminin durumunu tek bakışta görün*")

data = load_all_data()

# --- Filtreler ---
col1, col2 = st.columns(2)
with col1:
    year = st.selectbox("📅 Yıl", [2024, 2025, 2026], index=1)
with col2:
    threshold = st.slider(
        "⚠️ Kritik Eşik (%)",
        min_value=1, max_value=20, value=10,
        help="Bu eşiğin üzerinde sapma gösteren kalemler 'Kritik' olarak işaretlenir."
    )

plan = data["plan"][data["plan"]["year"] == year]
actuals = data["actuals"][data["actuals"]["year"] == year]

# ============================================================
# VERİ HAZIRLAMA
# ============================================================

detail = plan.groupby(["dept_name", "category_name"])["planned_amount"].sum().reset_index()
actual_detail = actuals.groupby(["dept_name", "category_name"])["actual_amount"].sum().reset_index()
merged = detail.merge(actual_detail, on=["dept_name", "category_name"])
merged["sapma_tl"] = merged["actual_amount"] - merged["planned_amount"]
merged["sapma_pct"] = (merged["sapma_tl"] / merged["planned_amount"] * 100)

# Sınıflandırma
merged["durum"] = merged["sapma_pct"].apply(
    lambda x: "🔴 Kritik" if x > threshold else ("🟡 Dikkat" if x > threshold / 2 else "🟢 Normal")
)

critical = merged[merged["sapma_pct"] > threshold]
warning = merged[(merged["sapma_pct"] > threshold / 2) & (merged["sapma_pct"] <= threshold)]
normal = merged[merged["sapma_pct"] <= threshold / 2]

# ============================================================
# 1) GENEL DURUM KARTI — ANLAŞILIR ÖZET
# ============================================================

st.markdown("---")
st.subheader("📊 Genel Bütçe Sağlığı")

total_items = len(merged)
pct_critical = len(critical) / total_items * 100
pct_warning = len(warning) / total_items * 100
pct_normal = len(normal) / total_items * 100

# Genel durum mesajı
if pct_critical > 20:
    health_msg = "⚠️ **Dikkat:** Bütçe kalemlerinin önemli bir kısmı kritik seviyede. Acil müdahale gerekiyor."
    health_color = "#e94560"
elif pct_critical > 10:
    health_msg = "🟡 **Orta Risk:** Bazı kalemlerde bütçe aşımı var. Detayları inceleyin."
    health_color = "#f39c12"
else:
    health_msg = "✅ **Genel durum iyi.** Çoğu kalem bütçe sınırları içinde."
    health_color = "#2ecc71"

st.markdown(health_msg)

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("🔴 Kritik Kalem", f"{len(critical)} / {total_items}")
with col2:
    st.metric("🟡 Dikkat Gerektiren", f"{len(warning)} / {total_items}")
with col3:
    st.metric("🟢 Normal Kalem", f"{len(normal)} / {total_items}")
with col4:
    total_overrun = critical["sapma_tl"].sum() if len(critical) > 0 else 0
    st.metric("💸 Toplam Kritik Aşım", format_currency(total_overrun))

# Yatay progress bar (durum çubuğu)
st.markdown(f"""
<div style="display:flex; height:28px; border-radius:14px; overflow:hidden; margin:1rem 0; box-shadow: 0 2px 4px rgba(0,0,0,0.08);">
    <div style="width:{pct_critical:.0f}%; background:#e94560; display:flex; align-items:center; justify-content:center; color:white; font-size:12px; font-weight:600;">
        {"Kritik " + str(len(critical)) if pct_critical > 8 else ""}
    </div>
    <div style="width:{pct_warning:.0f}%; background:#f39c12; display:flex; align-items:center; justify-content:center; color:white; font-size:12px; font-weight:600;">
        {"Dikkat " + str(len(warning)) if pct_warning > 8 else ""}
    </div>
    <div style="width:{pct_normal:.0f}%; background:#2ecc71; display:flex; align-items:center; justify-content:center; color:white; font-size:12px; font-weight:600;">
        {"Normal " + str(len(normal)) if pct_normal > 8 else ""}
    </div>
</div>
""", unsafe_allow_html=True)

st.caption(f"🔴 Kritik = {threshold}% üzeri sapma  |  🟡 Dikkat = %{threshold/2:.0f}–{threshold}% arası  |  🟢 Normal = %{threshold/2:.0f} altı")

# ============================================================
# 2) EN ÇOK BÜTÇE AŞAN KALEMLER — SIRALAMALI BAR CHART
# ============================================================

st.markdown("---")
st.subheader("📋 En Çok Bütçe Aşan 10 Kalem")
st.caption("Hangi departmanın hangi harcama kalemi en çok bütçeyi aşmış? En büyükten küçüğe sıralanmış.")

top10 = merged.nlargest(10, "sapma_pct").copy()
top10["etiket"] = top10["dept_name"] + " → " + top10["category_name"]
top10["renk"] = top10["sapma_pct"].apply(
    lambda x: "#e94560" if x > threshold else ("#f39c12" if x > threshold / 2 else "#2ecc71")
)

fig_top = go.Figure(go.Bar(
    x=top10["sapma_pct"],
    y=top10["etiket"],
    orientation="h",
    marker_color=top10["renk"],
    text=[f"%{v:.1f}  ({format_currency(tl)})" for v, tl in zip(top10["sapma_pct"], top10["sapma_tl"])],
    textposition="outside",
    textfont=dict(size=11),
))
fig_top.update_layout(
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#495057"),
    height=max(350, len(top10) * 40),
    margin=dict(l=10, r=120, t=10, b=20),
    xaxis_title="Bütçe Sapması (%)",
    yaxis=dict(autorange="reversed"),
)
fig_top.add_vline(x=threshold, line_dash="dash", line_color="#e94560",
                  annotation_text=f"Kritik Eşik (%{threshold})", annotation_position="top right")
fig_top.update_xaxes(gridcolor="rgba(0,0,0,0.06)")
st.plotly_chart(fig_top, use_container_width=True)

# ============================================================
# 3) DEPARTMAN KARŞILAŞTIRMASI — BASİT YATAY BAR
# ============================================================

st.markdown("---")
col_left, col_right = st.columns([3, 2])

with col_left:
    st.subheader("🏢 Departman Risk Durumu")
    st.caption("Her departmanın kaç kalemi hangi risk seviyesinde?")

    dept_summary = merged.groupby("dept_name").apply(
        lambda x: pd.Series({
            "Kritik": (x["sapma_pct"] > threshold).sum(),
            "Dikkat": ((x["sapma_pct"] > threshold / 2) & (x["sapma_pct"] <= threshold)).sum(),
            "Normal": (x["sapma_pct"] <= threshold / 2).sum(),
        })
    ).reset_index()

    # Risk skoru ile sırala (en riskli üstte)
    dept_summary["risk_skor"] = dept_summary["Kritik"] * 3 + dept_summary["Dikkat"]
    dept_summary = dept_summary.sort_values("risk_skor", ascending=True)

    fig_dept = go.Figure()
    fig_dept.add_trace(go.Bar(
        name="🔴 Kritik", y=dept_summary["dept_name"], x=dept_summary["Kritik"],
        marker_color="#e94560", orientation="h",
        text=dept_summary["Kritik"], textposition="inside",
    ))
    fig_dept.add_trace(go.Bar(
        name="🟡 Dikkat", y=dept_summary["dept_name"], x=dept_summary["Dikkat"],
        marker_color="#f39c12", orientation="h",
        text=dept_summary["Dikkat"], textposition="inside",
    ))
    fig_dept.add_trace(go.Bar(
        name="🟢 Normal", y=dept_summary["dept_name"], x=dept_summary["Normal"],
        marker_color="#2ecc71", orientation="h",
        text=dept_summary["Normal"], textposition="inside",
    ))
    fig_dept.update_layout(
        barmode="stack",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#495057"),
        height=300,
        margin=dict(l=10, r=20, t=10, b=20),
        xaxis_title="Kalem Sayısı",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    fig_dept.update_xaxes(gridcolor="rgba(0,0,0,0.06)")
    st.plotly_chart(fig_dept, use_container_width=True)

with col_right:
    st.subheader("� Departman Toplam Sapma")
    st.caption("TL bazında en çok bütçe aşan departmanlar")

    dept_total = merged.groupby("dept_name")["sapma_tl"].sum().reset_index()
    dept_total = dept_total.sort_values("sapma_tl", ascending=True)
    dept_total["renk"] = dept_total["sapma_tl"].apply(
        lambda x: "#e94560" if x > 0 else "#2ecc71"
    )

    fig_dept_tl = go.Figure(go.Bar(
        x=dept_total["sapma_tl"],
        y=dept_total["dept_name"],
        orientation="h",
        marker_color=dept_total["renk"],
        text=[format_currency(v) for v in dept_total["sapma_tl"]],
        textposition="outside",
    ))
    fig_dept_tl.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#495057"),
        height=300,
        margin=dict(l=10, r=80, t=10, b=20),
    )
    fig_dept_tl.update_xaxes(gridcolor="rgba(0,0,0,0.06)")
    st.plotly_chart(fig_dept_tl, use_container_width=True)

# ============================================================
# 4) AYLIK TREND — HANGİ AY SORUNLU?
# ============================================================

st.markdown("---")
st.subheader("📅 Aylık Sapma Trendi")
st.caption("Yıl içinde hangi aylarda bütçe aşımı artıyor? Çizgi eşik bölgelerine göre renkleniyor.")

monthly_plan = plan.groupby("month")["planned_amount"].sum().reset_index()
monthly_actual = actuals.groupby("month")["actual_amount"].sum().reset_index()
monthly = monthly_plan.merge(monthly_actual, on="month")
monthly["sapma_pct"] = ((monthly["actual_amount"] - monthly["planned_amount"]) / monthly["planned_amount"] * 100)
monthly["ay"] = monthly["month"].map(MONTH_SHORT_TR)

fig_trend = go.Figure()

# Arka plan eşik bölgeleri
y_max = max(monthly["sapma_pct"].max() * 1.3, threshold * 1.5)
y_min = min(monthly["sapma_pct"].min() * 1.3, -2)
fig_trend.add_hrect(y0=threshold, y1=y_max, fillcolor="rgba(233,69,96,0.08)", line_width=0,
                    annotation_text="Kritik Bölge", annotation_position="top left",
                    annotation=dict(font_color="#e94560", font_size=11))
fig_trend.add_hrect(y0=threshold / 2, y1=threshold, fillcolor="rgba(243,156,18,0.08)", line_width=0,
                    annotation_text="Dikkat Bölgesi", annotation_position="top left",
                    annotation=dict(font_color="#f39c12", font_size=11))
fig_trend.add_hrect(y0=y_min, y1=threshold / 2, fillcolor="rgba(46,204,113,0.05)", line_width=0,
                    annotation_text="Normal", annotation_position="bottom left",
                    annotation=dict(font_color="#2ecc71", font_size=11))

# Sapma çizgisi
fig_trend.add_trace(go.Scatter(
    x=monthly["ay"], y=monthly["sapma_pct"],
    mode="lines+markers+text",
    text=[f"%{v:.1f}" for v in monthly["sapma_pct"]],
    textposition="top center",
    textfont=dict(size=11, color="#495057"),
    line=dict(color="#495057", width=2.5),
    marker=dict(
        size=14,
        color=[
            "#e94560" if v > threshold else ("#f39c12" if v > threshold / 2 else "#2ecc71")
            for v in monthly["sapma_pct"]
        ],
        line=dict(color="white", width=2),
    ),
    hovertemplate="<b>%{x}</b><br>Sapma: %{y:.1f}%<extra></extra>",
))

fig_trend.update_layout(
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#495057"),
    height=380,
    margin=dict(l=20, r=20, t=30, b=20),
    yaxis_title="Aylık Sapma (%)",
    showlegend=False,
)
fig_trend.update_xaxes(gridcolor="rgba(0,0,0,0.06)")
fig_trend.update_yaxes(gridcolor="rgba(0,0,0,0.06)")
st.plotly_chart(fig_trend, use_container_width=True)

# ============================================================
# 5) KRİTİK KALEMLER DETAY TABLOSU
# ============================================================

st.markdown("---")
st.subheader("🔍 Kritik Kalemler — Detay Tablosu")

if len(critical) > 0:
    st.caption(f"Aşağıdaki {len(critical)} kalem %{threshold} eşiğini aşmaktadır. Sapma yüzdesine göre büyükten küçüğe sıralanmıştır.")

    critical_display = critical[["dept_name", "category_name", "planned_amount",
                                  "actual_amount", "sapma_tl", "sapma_pct"]].copy()
    critical_display = critical_display.sort_values("sapma_pct", ascending=False)
    critical_display.columns = ["Departman", "Harcama Kalemi", "Planlanan (TL)", "Gerçekleşen (TL)", "Fark (TL)", "Sapma (%)"]

    for col in ["Planlanan (TL)", "Gerçekleşen (TL)", "Fark (TL)"]:
        critical_display[col] = critical_display[col].apply(lambda x: f"₺{x:,.0f}")
    critical_display["Sapma (%)"] = critical_display["Sapma (%)"].apply(lambda x: f"%{x:+.1f}")

    st.dataframe(critical_display, use_container_width=True, hide_index=True)
else:
    st.success(f"🎉 Tebrikler! %{threshold} eşiğini aşan hiçbir kalem bulunmamaktadır.")

# ============================================================
# 6) DEPARTMAN DETAY — AÇILIR PANELLER
# ============================================================

st.markdown("---")
st.subheader("🏢 Departman Detay (Tıklayarak İnceleyin)")
st.caption("Departman adına tıklayarak o departmanın tüm kalemlerini görebilirsiniz.")

# Risk skoruna göre sırala
dept_risk = merged.groupby("dept_name").apply(
    lambda x: (x["sapma_pct"] > threshold).sum() * 3 + ((x["sapma_pct"] > threshold / 2) & (x["sapma_pct"] <= threshold)).sum()
).reset_index(name="risk")
dept_risk = dept_risk.sort_values("risk", ascending=False)

for dept in dept_risk["dept_name"]:
    dept_data = merged[merged["dept_name"] == dept].sort_values("sapma_pct", ascending=False)
    n_critical = (dept_data["sapma_pct"] > threshold).sum()
    n_warning = ((dept_data["sapma_pct"] > threshold / 2) & (dept_data["sapma_pct"] <= threshold)).sum()
    dept_sapma = dept_data["sapma_tl"].sum()

    if n_critical > 0:
        icon = "🔴"
    elif n_warning > 0:
        icon = "🟡"
    else:
        icon = "🟢"

    label = f"{icon} {dept}  —  {n_critical} kritik, {n_warning} dikkat  |  Toplam sapma: {format_currency(dept_sapma)}"

    with st.expander(label):
        display = dept_data[["category_name", "planned_amount", "actual_amount", "sapma_tl", "sapma_pct", "durum"]].copy()
        display.columns = ["Harcama Kalemi", "Planlanan (TL)", "Gerçekleşen (TL)", "Fark (TL)", "Sapma (%)", "Durum"]
        for c in ["Planlanan (TL)", "Gerçekleşen (TL)", "Fark (TL)"]:
            display[c] = display[c].apply(lambda x: f"₺{x:,.0f}")
        display["Sapma (%)"] = display["Sapma (%)"].apply(lambda x: f"%{x:+.1f}")
        st.dataframe(display, use_container_width=True, hide_index=True)
