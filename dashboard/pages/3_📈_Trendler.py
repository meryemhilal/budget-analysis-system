"""
Sayfa 3: Trendler
=================
Yıllar arası karşılaştırma, aylık harcama trendleri, mevsimsellik.
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.utils import load_all_data, format_currency, MONTH_SHORT_TR, MONTH_NAMES_TR

st.set_page_config(page_title="Trendler", page_icon="📈", layout="wide")

st.markdown("# 📈 Trend Analizi")
st.markdown("*Aylık ve yıllık harcama trendleri, mevsimsellik ve büyüme analizi*")

data = load_all_data()
actuals = data["actuals"]
plan = data["plan"]
revenue = data["revenue"]

# ============================================================
# YILLAR ARASI KARŞILAŞTIRMA
# ============================================================

st.subheader("📊 Yıllar Arası Toplam Harcama Karşılaştırması")

yearly_total = actuals.groupby(["year", "month"])["actual_amount"].sum().reset_index()

fig = go.Figure()
colors = {2024: "#3a86ff", 2025: "#e94560", 2026: "#2ecc71"}

for year in sorted(yearly_total["year"].unique()):
    yr_data = yearly_total[yearly_total["year"] == year]
    yr_data = yr_data.sort_values("month")
    fig.add_trace(go.Scatter(
        x=[MONTH_SHORT_TR[m] for m in yr_data["month"]],
        y=yr_data["actual_amount"],
        mode="lines+markers",
        name=str(year),
        line=dict(color=colors.get(year, "#ffffff"), width=3),
        marker=dict(size=8),
    ))

fig.update_layout(
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#a8a8b3"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
    height=400,
    margin=dict(l=20, r=20, t=30, b=20),
    yaxis_title="Toplam Harcama (TL)",
)
fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
st.plotly_chart(fig, use_container_width=True)

# ============================================================
# DEPARTMAN BAZINDA YOY BÜYÜME
# ============================================================

st.subheader("📊 Departman Bazında Yıllık Büyüme")

annual_by_dept = actuals.groupby(["dept_name", "year"])["actual_amount"].sum().reset_index()
pivot = annual_by_dept.pivot(index="dept_name", columns="year", values="actual_amount").fillna(0)

years = sorted(pivot.columns)
growth_data = []
for dept in pivot.index:
    row = {"Departman": dept}
    for i in range(1, len(years)):
        prev, curr = years[i-1], years[i]
        if pivot.loc[dept, prev] > 0:
            growth = ((pivot.loc[dept, curr] - pivot.loc[dept, prev]) / pivot.loc[dept, prev]) * 100
        else:
            growth = 0
        row[f"{prev}→{curr}"] = growth
    for y in years:
        row[f"Toplam {y}"] = pivot.loc[dept, y]
    growth_data.append(row)

growth_df = pd.DataFrame(growth_data)

# Heatmap
growth_cols = [c for c in growth_df.columns if "→" in c]
if growth_cols:
    heatmap_data = growth_df.set_index("Departman")[growth_cols]

    fig2 = px.imshow(
        heatmap_data.values,
        x=heatmap_data.columns,
        y=heatmap_data.index,
        color_continuous_scale="RdYlGn",
        text_auto=".1f",
        aspect="auto",
    )
    fig2.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a8a8b3"),
        height=300,
        margin=dict(l=20, r=20, t=10, b=20),
        coloraxis_colorbar_title="Büyüme %",
    )
    st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

# ============================================================
# HARCAMA HEATMAP — DEPARTMAN × AY
# ============================================================

st.subheader("🗺️ Harcama Yoğunluk Haritası (Departman × Ay)")

year_heatmap = st.selectbox("📅 Yıl Seçin", [2024, 2025, 2026], index=1, key="heatmap_year")

heatmap_actuals = actuals[actuals["year"] == year_heatmap]
heatmap_pivot = heatmap_actuals.groupby(["dept_name", "month"])["actual_amount"].sum().reset_index()
heatmap_matrix = heatmap_pivot.pivot(index="dept_name", columns="month", values="actual_amount").fillna(0)
heatmap_matrix.columns = [MONTH_SHORT_TR[m] for m in heatmap_matrix.columns]

fig3 = px.imshow(
    heatmap_matrix.values,
    x=heatmap_matrix.columns,
    y=heatmap_matrix.index,
    color_continuous_scale="YlOrRd",
    aspect="auto",
)
fig3.update_layout(
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#a8a8b3"),
    height=350,
    margin=dict(l=20, r=20, t=10, b=20),
    coloraxis_colorbar_title="Harcama (TL)",
)
st.plotly_chart(fig3, use_container_width=True)

# ============================================================
# MEVSİMSELLİK ANALİZİ
# ============================================================

st.subheader("🌊 Mevsimsellik Analizi")

# Kategori bazında mevsimsellik indeksi hesapla
cat_monthly = actuals.groupby(["category_name", "month"]).agg(
    ortalama=("actual_amount", "mean")
).reset_index()
cat_overall = actuals.groupby("category_name").agg(
    genel_ortalama=("actual_amount", "mean")
).reset_index()
seasonal = cat_monthly.merge(cat_overall, on="category_name")
seasonal["indeks"] = seasonal["ortalama"] / seasonal["genel_ortalama"]

# Mevsimsellik gücü
strength = seasonal.groupby("category_name")["indeks"].std().reset_index()
strength.columns = ["category_name", "guc"]
top_seasonal = strength.nlargest(5, "guc")["category_name"].tolist()

st.markdown(f"**En mevsimsel kategoriler:** {', '.join(top_seasonal)}")

# Seçili kategorileri göster
selected_cats = st.multiselect(
    "Kategorileri Seçin",
    sorted(actuals["category_name"].unique()),
    default=top_seasonal[:3],
)

if selected_cats:
    filtered = seasonal[seasonal["category_name"].isin(selected_cats)]
    filtered["ay"] = filtered["month"].map(MONTH_SHORT_TR)

    fig4 = px.line(
        filtered, x="ay", y="indeks", color="category_name",
        markers=True,
    )
    fig4.add_hline(y=1.0, line_dash="dash", line_color="rgba(255,255,255,0.3)",
                   annotation_text="Ortalama (1.0)")
    fig4.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a8a8b3"),
        height=400,
        margin=dict(l=20, r=20, t=30, b=20),
        yaxis_title="Mevsimsellik İndeksi",
        legend_title="Kategori",
    )
    fig4.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
    st.plotly_chart(fig4, use_container_width=True)

# ============================================================
# GELİR TRENDLERİ
# ============================================================

st.markdown("---")
st.subheader("💰 Gelir Trendleri")

rev_trend = revenue.groupby(["product_line", "year", "month"]).agg(
    gelir=("actual_revenue", "sum")
).reset_index()

fig5 = go.Figure()
product_colors = {"Kurumsal Yazılım": "#3a86ff", "Danışmanlık Hizmetleri": "#e94560", "Eğitim Programları": "#2ecc71"}

for product in rev_trend["product_line"].unique():
    for year in sorted(rev_trend["year"].unique()):
        pdata = rev_trend[(rev_trend["product_line"] == product) & (rev_trend["year"] == year)]
        pdata = pdata.sort_values("month")
        fig5.add_trace(go.Scatter(
            x=[MONTH_SHORT_TR[m] for m in pdata["month"]],
            y=pdata["gelir"],
            mode="lines",
            name=f"{product} ({year})",
            line=dict(
                color=product_colors.get(product, "#ffffff"),
                width=2 if year == 2025 else 1,
                dash="solid" if year == 2025 else "dot",
            ),
            opacity=1 if year == 2025 else 0.4,
        ))

fig5.update_layout(
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#a8a8b3"),
    height=400,
    margin=dict(l=20, r=20, t=30, b=20),
    yaxis_title="Gelir (TL)",
    legend=dict(font=dict(size=10)),
)
fig5.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
st.plotly_chart(fig5, use_container_width=True)
