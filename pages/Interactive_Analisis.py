from datetime import date
from pathlib import Path
import pandas as pd
import streamlit as st
from services.preprocessing import load_and_merge_datasets
from services.dashboard_analytics import get_dashboard_overview
from services.interactive_analytics import run_interactive_filter

st.set_page_config(page_title="Interactive Analisis - DisuruhSuruh", page_icon="🔍", layout="wide")

ACTIVE_DIR = Path(__file__).resolve().parent.parent / "data" / "active"
active_files = sorted(
    [p for p in ACTIVE_DIR.iterdir() if p.is_file() and p.suffix.lower() in {".xlsx", ".xls", ".csv"}]
) if ACTIVE_DIR.exists() else []

st.title("🔍 Interactive Analisis")

if not active_files:
    st.warning("Dataset aktif belum tersedia. Silakan unggah dataset terlebih dahulu di halaman utama (`app`).")
    st.stop()

df_active = load_and_merge_datasets(active_files)
opts = get_dashboard_overview(df_active)["filter_options"]

# Panel Filter di Sidebar
with st.sidebar:
    st.header("🎛️ Parameter Filter")
    sel_month = st.selectbox("Pilih Bulan", ["Semua"] + opts["months"])

    use_date_range = st.checkbox("Aktifkan Filter Rentang Tanggal")
    start_date_str = None
    end_date_str = None
    if use_date_range and opts["date_range"]["min_date"] and opts["date_range"]["max_date"]:
        min_d = date.fromisoformat(opts["date_range"]["min_date"])
        max_d = date.fromisoformat(opts["date_range"]["max_date"])
        date_vals = st.date_input("Rentang Tanggal", value=(min_d, max_d), min_value=min_d, max_value=max_d)
        if isinstance(date_vals, tuple) and len(date_vals) == 2:
            start_date_str = date_vals[0].isoformat()
            end_date_str = date_vals[1].isoformat()

    sel_service = st.selectbox("Jenis Layanan", ["Semua"] + opts["service_types"])
    sel_staff = st.selectbox("Nama Petugas", ["Semua"] + opts["staff_names"])
    sel_area = st.text_input("Kata Kunci Wilayah (Pickup/Stopover/Delivery)", placeholder="Contoh: Sempaja")
    limit_rows = st.slider("Maksimal Baris Tabel Preview", min_value=20, max_value=500, value=100, step=20)

# Eksekusi Filter Dinamis
result = run_interactive_filter(
    df=df_active,
    month=None if sel_month == "Semua" else sel_month,
    start_date=start_date_str,
    end_date=end_date_str,
    service_type=None if sel_service == "Semua" else sel_service,
    staff_name=None if sel_staff == "Semua" else sel_staff,
    area=sel_area.strip() if sel_area.strip() else None,
    limit_rows=limit_rows,
)

# Penanganan Empty State
if result["status"] == "empty":
    st.warning(result["message"])
    st.stop()

st.caption(f"Menampilkan hasil analisis dari **{result['total_records']:,}** baris transaksi yang sesuai filter.")

op = result["kpi"]["operational"]
fin = result["kpi"]["financial"]
charts = result["charts"]

# Kartu KPI Terfilter
c1, c2, c3, c4 = st.columns(4)
c1.metric("Completed Orders", f"{op['total_completed_orders']:,}")
c2.metric("Cancel Orders", f"{op['total_cancel_orders']} ({op['cancel_rate_pct']}%)")
c3.metric("Active Staff / Penugasan", f"{op['active_staff']} / {op['total_staff_assignments']:,}")
c4.metric("Unique Customers", f"{op['total_customers_completed']:,}")

f1, f2, f3, f4 = st.columns(4)
f1.metric("Total Cash", f"Rp {fin['total_cash']:,.0f}")
f2.metric("Potongan Admin", f"Rp {fin['total_admin_fee']:,.0f}")
f3.metric("Uang Freelance", f"Rp {fin['total_freelancer_payment']:,.0f}")
f4.metric("Biaya Mobil", f"Rp {fin['total_car_cost']:,.0f}")

st.divider()

# Grafik Dinamis Sesuai Filter
col_g1, col_g2 = st.columns(2)
with col_g1:
    st.markdown("**Tren Order Harian (Terfilter)**")
    df_trend = pd.DataFrame(charts["daily_trend"])
    if not df_trend.empty:
        st.line_chart(df_trend.set_index("date")["orders"])
    else:
        st.write("Tidak ada data tanggal harian pada subset ini.")

with col_g2:
    st.markdown("**Distribusi Layanan (Terfilter)**")
    df_svc = pd.DataFrame(charts["service_distribution"])
    if not df_svc.empty:
        st.bar_chart(df_svc.set_index("service_type")["orders"])
    else:
        st.write("Tidak ada data layanan selesai pada subset ini.")

# Business Insights Terfilter
if result["business_insights"]:
    with st.expander("💡 Insight Otomatis untuk Hasil Filter Ini", expanded=True):
        for insight in result["business_insights"]:
            st.write(f"- {insight}")

# Tabel Rincian Transaksi
st.subheader("📋 Rincian Transaksi Terfilter")
df_records = pd.DataFrame(result["records"])
st.dataframe(df_records, use_container_width=True, hide_index=True)