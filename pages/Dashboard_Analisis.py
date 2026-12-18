from pathlib import Path
import pandas as pd
import streamlit as st
from services.preprocessing import load_and_merge_datasets
from services.dashboard_analytics import get_dashboard_overview

st.set_page_config(page_title="Dashboard Analisis - DisuruhSuruh", page_icon="📈", layout="wide")

ACTIVE_DIR = Path(__file__).resolve().parent.parent / "data" / "active"
active_files = sorted(
    [p for p in ACTIVE_DIR.iterdir() if p.is_file() and p.suffix.lower() in {".xlsx", ".xls", ".csv"}]
) if ACTIVE_DIR.exists() else []

st.title("📈 Dashboard Analisis (Overview)")

if not active_files:
    st.warning("Dataset aktif belum tersedia. Silakan unggah dataset terlebih dahulu di halaman utama (`app`).")
    st.stop()

df_active = load_and_merge_datasets(active_files)
overview = get_dashboard_overview(df_active)

op = overview["overview_kpi"]["operational"]
fin = overview["overview_kpi"]["financial"]
charts = overview["charts"]

# 1. Kartu KPI Operasional
st.subheader("1. Indikator Kinerja Operasional")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Completed Orders", f"{op['total_completed_orders']:,}")
c2.metric("Cancel Orders", f"{op['total_cancel_orders']} ({op['cancel_rate_pct']}%)")
c3.metric("Active Staff / Penugasan", f"{op['active_staff']} / {op['total_staff_assignments']:,}")
c4.metric("Unique Customers (Selesai)", f"{op['total_customers_completed']:,}")

# 2. Kartu KPI Keuangan (4 indikator terpisah sesuai aturan bisnis)
st.subheader("2. Indikator Kinerja Keuangan")
f1, f2, f3, f4 = st.columns(4)
f1.metric("Total Cash", f"Rp {fin['total_cash']:,.0f}")
f2.metric("Potongan Admin", f"Rp {fin['total_admin_fee']:,.0f}")
f3.metric("Uang Freelance", f"Rp {fin['total_freelancer_payment']:,.0f}")
f4.metric("Biaya Mobil", f"Rp {fin['total_car_cost']:,.0f}")

st.divider()

# 3. Business Insights Otomatis
st.subheader("3. Ringkasan Business Insights")
for item in overview["business_insights"]:
    st.info(item)

st.divider()

# 4. Visualisasi Grafik Utama
st.subheader("4. Analisis Tren & Perbandingan Bulanan")
col_m1, col_m2 = st.columns(2)
with col_m1:
    st.markdown("**Perbandingan Total Cash per Bulan**")
    df_monthly = pd.DataFrame(charts["monthly_comparison"])
    if not df_monthly.empty:
        st.bar_chart(df_monthly.set_index("month")["cash"])

with col_m2:
    st.markdown("**Tren Order Selesai Harian**")
    df_daily = pd.DataFrame(charts["daily_trend"])
    if not df_daily.empty:
        st.line_chart(df_daily.set_index("date")["orders"])

st.subheader("5. Distribusi Layanan & Kinerja Petugas")
col_s1, col_s2 = st.columns(2)
with col_s1:
    st.markdown("**Jumlah Order per Jenis Layanan**")
    df_svc = pd.DataFrame(charts["service_distribution"])
    if not df_svc.empty:
        st.bar_chart(df_svc.set_index("service_type")["orders"])

with col_s2:
    st.markdown("**Top 10 Petugas Teraktif (Penugasan)**")
    df_staff = pd.DataFrame(charts["top_staff"])
    if not df_staff.empty:
        st.bar_chart(df_staff.set_index("staff_name")["assignments"])

st.subheader("6. Sebaran Wilayah Terpadat")
col_a1, col_a2 = st.columns(2)
with col_a1:
    st.markdown("**Top 10 Daerah Pengambilan**")
    df_pickup = pd.DataFrame(charts["top_areas"]["pickup"])
    if not df_pickup.empty:
        st.dataframe(df_pickup, use_container_width=True, hide_index=True)

with col_a2:
    st.markdown("**Top 10 Daerah Pengantaran**")
    df_delivery = pd.DataFrame(charts["top_areas"]["delivery"])
    if not df_delivery.empty:
        st.dataframe(df_delivery, use_container_width=True, hide_index=True)