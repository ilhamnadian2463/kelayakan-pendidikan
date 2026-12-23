from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Kelayakan Pendidikan Indonesia", layout="wide")
st.markdown("""<style>
[data-testid="stSidebar"] {background:#14304a;}
[data-testid="stSidebar"] h2, [data-testid="stSidebar"] label,
[data-testid="stSidebar"] [role="radiogroup"] p {color:white;}
</style>""", unsafe_allow_html=True)

NAMA_FILE = "kelayakan-pendidikan-indonesia.csv"
RUANG = ["Ruang kelas(baik)", "Ruang kelas(rusak ringan)",
         "Ruang kelas(rusak sedang)", "Ruang kelas(rusak berat)"]
GURU_BAWAH = "Kepala Sekolah dan Guru(<S1)"
GURU_S1 = "Kepala Sekolah dan Guru(≥ S1)"
# nama indikator: True jika semakin besar semakin baik
INDIKATOR = {
    "Ruang kelas baik (%)": True,
    "Guru S1 ke atas (%)": True,
    "Putus sekolah per 1.000 siswa": False,
    "Mengulang per 1.000 siswa": False,
    "Siswa per rombel": False,
}

unggah = st.sidebar.file_uploader("📂 Unggah dataset CSV", type="csv")
sumber = unggah or Path(__file__).with_name(NAMA_FILE)
if unggah is None and not sumber.exists():
    st.info(f"Unggah {NAMA_FILE} di sidebar untuk memulai.")
    st.stop()

mentah = pd.read_csv(sumber)
df = mentah.loc[:, ~mentah.columns.str.startswith("Unnamed")].copy()
wajib = ["Provinsi", "Siswa", "Mengulang", "Putus Sekolah", "Rombongan Belajar",
         GURU_BAWAH, GURU_S1, *RUANG]
hilang = [k for k in wajib if k not in df.columns]
if hilang:
    st.error("Kolom tidak ditemukan: " + ", ".join(hilang))
    st.stop()
df["Provinsi"] = df["Provinsi"].str.replace("Prov. ", "", regex=False).str.strip()

ind = pd.DataFrame({"Provinsi": df["Provinsi"]})
ind["Ruang kelas baik (%)"] = df[RUANG[0]] / df[RUANG].sum(axis=1) * 100
ind["Guru S1 ke atas (%)"] = df[GURU_S1] / (df[GURU_S1] + df[GURU_BAWAH]) * 100
ind["Putus sekolah per 1.000 siswa"] = df["Putus Sekolah"] / df["Siswa"] * 1000
ind["Mengulang per 1.000 siswa"] = df["Mengulang"] / df["Siswa"] * 1000
ind["Siswa per rombel"] = df["Siswa"] / df["Rombongan Belajar"]

st.sidebar.header("NAVIGASI")
menu = st.sidebar.radio("Menu", [
    "🏠 Dashboard", "📁 Dataset", "🧹 Preprocessing", "📊 Indikator",
    "🏫 Ruang Kelas", "🎯 Peringkat Kelayakan", "📥 Download Hasil"],
    label_visibility="collapsed")


def hitung_skor(bobot):
    skor = 0
    for nama, naik_baik in INDIKATOR.items():
        x = ind[nama]
        rentang = x.max() - x.min()
        n = (x - x.min()) / rentang if rentang else x * 0 + 1
        skor += (n if naik_baik else 1 - n) * bobot[nama]
    hasil = ind.assign(Skor=skor / sum(bobot.values()) * 100)
    hasil = hasil.sort_values("Skor", ascending=False).reset_index(drop=True)
    hasil.index += 1
    # tiga kelompok sama besar, bersifat relatif antarprovinsi
    hasil["Kategori"] = pd.qcut(hasil["Skor"].rank(method="first"), 3,
                                labels=["Rendah", "Sedang", "Tinggi"])
    return hasil


st.title("Kelayakan Pendidikan Indonesia")

if menu.endswith("Dashboard"):
    a, b, c, d = st.columns(4)
    a.metric("Jumlah baris wilayah", len(df))
    b.metric("Total siswa", f"{df['Siswa'].sum():,.0f}")
    c.metric("Ruang kelas baik",
             f"{df[RUANG[0]].sum() / df[RUANG].sum().sum() * 100:.1f}%")
    d.metric("Total putus sekolah", f"{df['Putus Sekolah'].sum():,.0f}")
    st.subheader("Jumlah siswa per provinsi")
    st.bar_chart(df.set_index("Provinsi")["Siswa"], horizontal=True, height=900)
elif menu.endswith("Dataset"):
    st.dataframe(df, hide_index=True)
elif menu.endswith("Preprocessing"):
    st.write(f"Kolom kosong dibuang: {mentah.shape[1] - df.shape[1]}")
    st.write(f"Nilai kosong: {int(df.isna().sum().sum())}")
    st.write(f"Provinsi ganda: {int(df['Provinsi'].duplicated().sum())}")
    st.dataframe(ind.round(2), hide_index=True)
elif menu.endswith("Indikator"):
    pilih = st.selectbox("Pilih indikator", list(INDIKATOR))
    st.caption("Semakin besar semakin baik." if INDIKATOR[pilih]
               else "Semakin kecil semakin baik.")
    st.bar_chart(ind.set_index("Provinsi")[pilih], horizontal=True, height=900)
elif menu.endswith("Ruang Kelas"):
    persen = df.set_index("Provinsi")[RUANG]
    persen = persen.div(persen.sum(axis=1), axis=0) * 100
    pilih = st.multiselect("Provinsi", persen.index, persen.index[:5])
    if pilih:
        st.bar_chart(persen.loc[pilih], horizontal=True)
    st.dataframe(persen.round(1))
else:
    st.sidebar.subheader("Bobot penilaian")
    bobot = {n: st.sidebar.slider(n, 1, 5, 3) for n in INDIKATOR}
    hasil = hitung_skor(bobot)
    if menu.endswith("Peringkat Kelayakan"):
        st.write("Skor 0–100 dari normalisasi min-max berbobot. "
                 "Kategori bersifat relatif, bukan standar resmi.")
        st.dataframe(hasil.round(2))
        st.bar_chart(hasil.set_index("Provinsi")["Skor"],
                     horizontal=True, height=900)
    else:
        st.dataframe(hasil.round(2))
        st.download_button("Unduh CSV", hasil.to_csv(index_label="Peringkat"),
                           "hasil_kelayakan.csv", "text/csv")
