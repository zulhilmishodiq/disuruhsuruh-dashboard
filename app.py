import shutil
from datetime import datetime
from pathlib import Path
import streamlit as st
from services.preprocessing import (
    load_and_merge_datasets,
    read_raw_file,
    validate_and_preprocess,
)

st.set_page_config(
    page_title="DisuruhSuruh Analytics",
    page_icon="📊",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
ACTIVE_DIR = BASE_DIR / "data" / "active"
ARCHIVE_DIR = BASE_DIR / "data" / "archive"
ACTIVE_DIR.mkdir(parents=True, exist_ok=True)
ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)


def get_active_files() -> list[Path]:
    return sorted(
        [p for p in ACTIVE_DIR.iterdir() if p.is_file() and p.suffix.lower() in {".xlsx", ".xls", ".csv"}]
    )


st.title("📊 DisuruhSuruh Business Analytics Dashboard")
st.markdown(
    "Gunakan menu navigasi di **sidebar sebelah kiri** untuk berpindah antara "
    "**Dashboard Analisis** (ringkasan menyeluruh) dan **Interactive Analisis** (eksplorasi berbasis filter)."
)

st.divider()

# Bagian Status Dataset Aktif
st.subheader("📂 Dataset Aktif Saat Ini")
active_files = get_active_files()

if not active_files:
    st.warning("Belum ada file dataset di `data/active/`. Silakan unggah file Excel/CSV di bawah ini.")
else:
    df_preview = load_and_merge_datasets(active_files)
    col1, col2, col3 = st.columns(3)
    col1.metric("Jumlah File Aktif", len(active_files))
    col2.metric("Total Baris Valid", f"{len(df_preview):,}")
    col3.metric("Periode Tercakup", ", ".join(sorted(df_preview["source_file"].unique().tolist())))

    with st.expander("Lihat daftar file aktif"):
        for f in active_files:
            st.write(f"- `{f.name}`")

st.divider()

# Bagian Upload & Manajemen Dataset
st.subheader("⬆️ Unggah Dataset Transaksi Baru (.xlsx / .xls / .csv)")
uploaded_file = st.file_uploader("Pilih file pencatatan orderan", type=["xlsx", "xls", "csv"])
upload_mode = st.radio(
    "Mode Penyimpanan:",
    options=[
        "Tambahkan ke dataset aktif (untuk menambah bulan baru, misal Desember)",
        "Ganti seluruh dataset aktif (arsipkan file lama ke data/archive/)",
    ],
)

if uploaded_file is not None:
    if st.button("Proses & Simpan Dataset", type="primary"):
        temp_path = BASE_DIR / "data" / f"_tmp_{uploaded_file.name}"
        try:
            with temp_path.open("wb") as buffer:
                buffer.write(uploaded_file.getbuffer())

            # Validasi menggunakan pipeline preprocessing DS sebelum disimpan
            raw_df = read_raw_file(temp_path)
            clean_df = validate_and_preprocess(raw_df, source_filename=uploaded_file.name)

            if upload_mode.startswith("Ganti seluruh"):
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                for old_file in get_active_files():
                    shutil.move(str(old_file), str(ARCHIVE_DIR / f"{ts}_{old_file.name}"))

            target_path = ACTIVE_DIR / uploaded_file.name
            shutil.move(str(temp_path), str(target_path))

            st.success(
                f"File **{uploaded_file.name}** berhasil divalidasi ({len(clean_df)} baris) "
                f"dan disimpan ke dataset aktif!"
            )
            st.rerun()
        except ValueError as e:
            if temp_path.exists():
                temp_path.unlink()
            st.error(f"Validasi dataset gagal: {e}")
        except Exception as e:
            if temp_path.exists():
                temp_path.unlink()
            st.error(f"Terjadi kesalahan saat memproses file: {e}")