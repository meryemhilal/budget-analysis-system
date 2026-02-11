"""
Sayfa 2: Departman Detayı
=========================
Finans müdürünün kullanacağı detaylı departman analiz sayfası.
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.utils import load_all_data, format_currency, traffic_light, MONTH_SHORT_TR

st.set_page_config(page_title="Departman Detayı", page_icon="🏢", layout="wide")

st.markdown("# 🏢 Departman Detayı")
st.markdown("*Departman bazında bütçe performansı ve sapma analizi*")

data = load_all_data()

# ============================================================
# FİLTRELER
# ============================================================

col1, col2 = st.columns(2)
with col1:
    year = st.selectbox("📅 Yıl", [2024, 2025, 2026], index=1)
with col2:
    dept_names = sorted(data["departments"]["name"].unique())
    selected_dept = st.selectbox("🏢 Departman", dept_names)

plan = data["plan"][(data["plan"]["year"] == year) & (data["plan"]["dept_name"] == selected_dept)]
actuals = data["actuals"][(data["actuals"]["year"] == year) & (data["actuals"]["dept_name"] == selected_dept)]

# ============================================================
# DEPARTMAN KPI KARTLARI
# ============================================================

dept_plan_total = plan["planned_amount"].sum()
dept_actual_total = actuals["actual_amount"].sum()
dept_variance = dept_actual_total - dept_plan_total
dept_variance_pct = (dept_variance / dept_plan_total * 100) if dept_plan_total > 0 else 0

# Headcount
hc = data["departments"][data["departments"]["name"] == selected_dept]["headcount"].values[0]
cost_per_head = dept_actual_total / hc if hc > 0 else 0

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("💰 Yıllık Bütçe", format_currency(dept_plan_total))
with col2:
    st.metric("📊 Gerçekleşme", format_currency(dept_actual_total),
              delta=f"{dept_variance_pct:+.1f}%", delta_color="inverse")
with col3:
    st.metric("👥 Çalışan Sayısı", hc)
with col4:
    st.metric("💵 Çalışan Başı Maliyet", format_currency(cost_per_head))

st.markdown("---")

# ============================================================
# AYLIK BÜTÇE vs GERÇEKLEŞME
# ============================================================

st.subheader("📊 Aylık Bütçe vs Gerçekleşme")

monthly_plan = plan.groupby("month")["planned_amount"].sum().reset_index()
monthly_actual = actuals.groupby("month")["actual_amount"].sum().reset_index()
monthly = monthly_plan.merge(monthly_actual, on="month")
monthly["sapma"] = monthly["actual_amount"] - monthly["planned_amount"]
monthly["sapma_pct"] = (monthly["sapma"] / monthly["planned_amount"] * 100)
monthly["ay"] = monthly["month"].map(MONTH_SHORT_TR)

fig = go.Figure()
fig.add_trace(go.Bar(
    x=monthly["ay"], y=monthly["planned_amount"],
    name="Planlanan", marker_color="#3a86ff", opacity=0.7,
))
fig.add_trace(go.Bar(
    x=monthly["ay"], y=monthly["actual_amount"],
    name="Gerçekleşen", marker_color="#e94560", opacity=0.9,
))
fig.add_trace(go.Scatter(
    x=monthly["ay"], y=monthly["sapma_pct"],
    name="Sapma %", yaxis="y2",
    line=dict(color="#f39c12", width=2, dash="dot"),
    marker=dict(size=6),
))
fig.update_layout(
    barmode="group",
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#a8a8b3"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
    height=400,
    margin=dict(l=20, r=60, t=30, b=20),
    yaxis2=dict(
        title="Sapma %", overlaying="y", side="right",
        showgrid=False, zeroline=True, zerolinecolor="rgba(255,255,255,0.1)",
    ),
)
fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
st.plotly_chart(fig, use_container_width=True)

# ============================================================
# KATEGORİ BAZINDA KIRILIM
# ============================================================

st.subheader("📂 Kategori Bazında Sapma Detayı")

cat_plan = plan.groupby(["category_name", "category_type"])["planned_amount"].sum().reset_index()
cat_actual = actuals.groupby("category_name")["actual_amount"].sum().reset_index()
cat_merged = cat_plan.merge(cat_actual, on="category_name")
cat_merged["sapma_tl"] = cat_merged["actual_amount"] - cat_merged["planned_amount"]
cat_merged["sapma_pct"] = (cat_merged["sapma_tl"] / cat_merged["planned_amount"] * 100)
cat_merged["durum"] = cat_merged["sapma_pct"].apply(
    lambda x: "🟢 Favorable" if x <= 0 else ("🟡 Dikkat" if x <= 10 else "🔴 Unfavorable")
)
cat_merged["sinyal"] = cat_merged["sapma_pct"].abs().apply(traffic_light)

# Formatla
display_df = cat_merged[["sinyal", "category_name", "category_type", "planned_amount",
                          "actual_amount", "sapma_tl", "sapma_pct", "durum"]].copy()
display_df.columns = ["🚦", "Kategori", "Tür", "Planlanan (TL)", "Gerçekleşen (TL)",
                       "Sapma (TL)", "Sapma (%)", "Durum"]

# Sayıları formatla
for col in ["Planlanan (TL)", "Gerçekleşen (TL)", "Sapma (TL)"]:
    display_df[col] = display_df[col].apply(lambda x: f"{x:,.0f}")
display_df["Sapma (%)"] = display_df["Sapma (%)"].apply(lambda x: f"{x:+.1f}%")

st.dataframe(display_df, use_container_width=True, hide_index=True)

# ============================================================
# EN BÜYÜK SAPMA KALEMLERİ
# ============================================================

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("⬆️ En Büyük Bütçe Aşımları")

    top_over = cat_merged.nlargest(5, "sapma_tl")
    fig2 = go.Figure(go.Bar(
        x=top_over["sapma_tl"],
        y=top_over["category_name"],
        orientation="h",
        marker_color="#e94560",
        text=[format_currency(v) for v in top_over["sapma_tl"]],
        textposition="outside",
    ))
    fig2.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a8a8b3"),
        height=300,
        margin=dict(l=20, r=80, t=10, b=20),
    )
    fig2.update_xaxes(gridcolor="rgba(255,255,255,0.05)")
    st.plotly_chart(fig2, use_container_width=True)

with col_right:
    st.subheader("⬇️ En İyi Bütçe Performansı")

    top_under = cat_merged.nsmallest(5, "sapma_tl")
    fig3 = go.Figure(go.Bar(
        x=top_under["sapma_tl"],
        y=top_under["category_name"],
        orientation="h",
        marker_color="#2ecc71",
        text=[format_currency(v) for v in top_under["sapma_tl"]],
        textposition="outside",
    ))
    fig3.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a8a8b3"),
        height=300,
        margin=dict(l=20, r=80, t=10, b=20),
    )
    fig3.update_xaxes(gridcolor="rgba(255,255,255,0.05)")
    st.plotly_chart(fig3, use_container_width=True)

# ============================================================
# KATEGORİ AYLIK TREND
# ============================================================

st.subheader("📈 Kategori Aylık Trend")

selected_cat = st.selectbox("Kategori Seçin", sorted(plan["category_name"].unique()))

cat_monthly_plan = plan[plan["category_name"] == selected_cat].groupby("month")["planned_amount"].sum().reset_index()
cat_monthly_actual = actuals[actuals["category_name"] == selected_cat].groupby("month")["actual_amount"].sum().reset_index()
cat_monthly = cat_monthly_plan.merge(cat_monthly_actual, on="month")
cat_monthly["ay"] = cat_monthly["month"].map(MONTH_SHORT_TR)

fig4 = go.Figure()
fig4.add_trace(go.Scatter(
    x=cat_monthly["ay"], y=cat_monthly["planned_amount"],
    mode="lines+markers", name="Plan",
    line=dict(color="#3a86ff", width=2),
))
fig4.add_trace(go.Scatter(
    x=cat_monthly["ay"], y=cat_monthly["actual_amount"],
    mode="lines+markers", name="Gerçekleşen",
    line=dict(color="#e94560", width=2),
    fill="tonexty", fillcolor="rgba(233,69,96,0.1)",
))
fig4.update_layout(
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#a8a8b3"),
    height=350,
    margin=dict(l=20, r=20, t=10, b=20),
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
)
fig4.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
st.plotly_chart(fig4, use_container_width=True)
