"""
Sayfa 1: Yönetici Özeti (Executive Summary)
============================================
Üst yönetimin bakacağı genel tablo.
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

st.set_page_config(page_title="Yönetici Özeti", page_icon="📋", layout="wide")

st.markdown("# 📋 Yönetici Özeti")
st.markdown("*Üst yönetim için genel bütçe performansı*")

# Veri yükle
data = load_all_data()

# Yıl seçici
col_filter, _ = st.columns([1, 3])
with col_filter:
    year = st.selectbox("📅 Yıl", [2024, 2025, 2026], index=1)

plan = data["plan"][data["plan"]["year"] == year]
actuals = data["actuals"][data["actuals"]["year"] == year]
revenue = data["revenue"][data["revenue"]["year"] == year]

# ============================================================
# KPI KARTLARI
# ============================================================

total_plan = plan["planned_amount"].sum()
total_actual = actuals["actual_amount"].sum()
total_variance = total_actual - total_plan
variance_pct = (total_variance / total_plan) * 100 if total_plan > 0 else 0
total_revenue = revenue["actual_revenue"].sum()
total_rev_plan = revenue["planned_revenue"].sum()
net_income = total_revenue - total_actual

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric(
        "💰 Toplam Bütçe",
        format_currency(total_plan),
    )
with col2:
    st.metric(
        "📊 Toplam Gerçekleşme",
        format_currency(total_actual),
        delta=f"{variance_pct:+.1f}%",
        delta_color="inverse",
    )
with col3:
    st.metric(
        "📈 Toplam Gelir",
        format_currency(total_revenue),
        delta=f"{((total_revenue - total_rev_plan) / total_rev_plan * 100):+.1f}%",
    )
with col4:
    st.metric(
        "💵 Net Kâr/Zarar",
        format_currency(net_income),
        delta="Kâr" if net_income > 0 else "Zarar",
        delta_color="normal" if net_income > 0 else "inverse",
    )
with col5:
    accuracy = (1 - abs(total_variance) / total_plan) * 100 if total_plan > 0 else 0
    st.metric(
        "🎯 Bütçe Doğruluğu",
        f"%{accuracy:.1f}",
    )

st.markdown("---")

# ============================================================
# AYLIK BÜTÇE vs GERÇEKLEŞME GRAFİĞİ
# ============================================================

col_left, col_right = st.columns([3, 2])

with col_left:
    st.subheader("📊 Aylık Bütçe vs Gerçekleşme")

    monthly_plan = plan.groupby("month")["planned_amount"].sum().reset_index()
    monthly_actual = actuals.groupby("month")["actual_amount"].sum().reset_index()

    monthly = monthly_plan.merge(monthly_actual, on="month")
    monthly["ay"] = monthly["month"].map(MONTH_SHORT_TR)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=monthly["ay"], y=monthly["planned_amount"],
        name="Planlanan", marker_color="#3a86ff",
        opacity=0.7,
    ))
    fig.add_trace(go.Bar(
        x=monthly["ay"], y=monthly["actual_amount"],
        name="Gerçekleşen", marker_color="#e94560",
        opacity=0.9,
    ))
    fig.update_layout(
        barmode="group",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a8a8b3"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        height=400,
        margin=dict(l=20, r=20, t=30, b=20),
    )
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("🏢 Departman Sapma Dağılımı")

    dept_plan = plan.groupby("dept_name")["planned_amount"].sum().reset_index()
    dept_actual = actuals.groupby("dept_name")["actual_amount"].sum().reset_index()
    dept_merged = dept_plan.merge(dept_actual, on="dept_name")
    dept_merged["sapma_pct"] = (
        (dept_merged["actual_amount"] - dept_merged["planned_amount"])
        / dept_merged["planned_amount"] * 100
    )
    dept_merged["renk"] = dept_merged["sapma_pct"].apply(
        lambda x: "#2ecc71" if x <= 0 else ("#f39c12" if x <= 10 else "#e94560")
    )

    fig2 = go.Figure(go.Bar(
        x=dept_merged["sapma_pct"],
        y=dept_merged["dept_name"],
        orientation="h",
        marker_color=dept_merged["renk"],
        text=[f"{v:+.1f}%" for v in dept_merged["sapma_pct"]],
        textposition="outside",
    ))
    fig2.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a8a8b3"),
        height=400,
        margin=dict(l=20, r=60, t=10, b=20),
        xaxis_title="Sapma (%)",
    )
    fig2.update_xaxes(gridcolor="rgba(255,255,255,0.05)")
    st.plotly_chart(fig2, use_container_width=True)

# ============================================================
# GELİR vs GİDER TRENDİ
# ============================================================

st.subheader("💰 Aylık Gelir vs Gider Trendi")

monthly_rev = revenue.groupby("month")["actual_revenue"].sum().reset_index()
monthly_exp = actuals.groupby("month")["actual_amount"].sum().reset_index()
trend = monthly_rev.merge(monthly_exp, on="month")
trend["net"] = trend["actual_revenue"] - trend["actual_amount"]
trend["ay"] = trend["month"].map(MONTH_SHORT_TR)

fig3 = go.Figure()
fig3.add_trace(go.Scatter(
    x=trend["ay"], y=trend["actual_revenue"],
    mode="lines+markers", name="Gelir",
    line=dict(color="#2ecc71", width=3),
    marker=dict(size=8),
))
fig3.add_trace(go.Scatter(
    x=trend["ay"], y=trend["actual_amount"],
    mode="lines+markers", name="Gider",
    line=dict(color="#e94560", width=3),
    marker=dict(size=8),
))
fig3.add_trace(go.Bar(
    x=trend["ay"], y=trend["net"],
    name="Net Kâr/Zarar",
    marker_color=["#2ecc71" if v >= 0 else "#e94560" for v in trend["net"]],
    opacity=0.3,
))
fig3.update_layout(
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#a8a8b3"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
    height=350,
    margin=dict(l=20, r=20, t=30, b=20),
)
fig3.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
st.plotly_chart(fig3, use_container_width=True)

# ============================================================
# SABİT vs DEĞİŞKEN GİDER DAĞILIMI
# ============================================================

col_a, col_b = st.columns(2)

with col_a:
    st.subheader("🔄 Sabit vs Değişken Gider")

    type_dist = actuals.groupby("category_type")["actual_amount"].sum().reset_index()
    fig4 = px.pie(
        type_dist, values="actual_amount", names="category_type",
        color_discrete_sequence=["#3a86ff", "#e94560"],
        hole=0.45,
    )
    fig4.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a8a8b3"),
        height=350,
        margin=dict(l=20, r=20, t=10, b=20),
    )
    st.plotly_chart(fig4, use_container_width=True)

with col_b:
    st.subheader("📂 Üst Kategori Dağılımı")

    parent_dist = actuals.groupby("parent_category")["actual_amount"].sum().reset_index()
    parent_dist = parent_dist.sort_values("actual_amount", ascending=True)

    fig5 = go.Figure(go.Bar(
        x=parent_dist["actual_amount"],
        y=parent_dist["parent_category"],
        orientation="h",
        marker_color=px.colors.qualitative.Set2[:len(parent_dist)],
        text=[format_currency(v) for v in parent_dist["actual_amount"]],
        textposition="outside",
    ))
    fig5.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#a8a8b3"),
        height=350,
        margin=dict(l=20, r=80, t=10, b=20),
    )
    fig5.update_xaxes(gridcolor="rgba(255,255,255,0.05)")
    st.plotly_chart(fig5, use_container_width=True)
