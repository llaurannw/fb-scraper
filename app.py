"""Streamlit Web UI untuk Facebook Scraper.

Menyediakan form input link Facebook, opsi rename file, progress live, dan download Excel.
Mendukung sesi login Facebook (auth/facebook_state.json) untuk mengakses konten login-required.
"""

import os
import re
import sys
import uuid
from pathlib import Path

import streamlit as st

# Setup path agar modul app dapat diakses
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import settings
from app.database import DatabaseManager
from app.models import ExtractionStatus, ScrapedPostRecord
from app.services.excel_exporter import ExcelExporter
from app.services.job_manager import JobManager

# Inisialisasi singletons
db_manager = DatabaseManager()
job_manager = JobManager(db_manager=db_manager)
excel_exporter = ExcelExporter()

# Konfigurasi Halaman Streamlit
st.set_page_config(
    page_title="Facebook Scraper",
    page_icon="📘",
    layout="centered",
)

# Custom Styling (Aksen Biru Facebook & Typography Bersih)
st.markdown(
    """
    <style>
    .main-title {
        font-size: 2.2rem;
        font-weight: 800;
        color: #1877F2;
        margin-bottom: 0.1rem;
    }
    .sub-title {
        font-size: 0.95rem;
        color: #64748B;
        margin-bottom: 1.5rem;
    }
    div[data-testid="stTextInput"] > label,
    div[data-testid="stTextArea"] > label {
        font-weight: 600 !important;
        font-size: 0.95rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Inisialisasi Session State
if "urls_input" not in st.session_state:
    st.session_state["urls_input"] = ""
if "last_result" not in st.session_state:
    st.session_state["last_result"] = None


# --- SIDEBAR ---
with st.sidebar:
    st.header("⚙️ Status & Akun")

    # Status Sesi Login Facebook
    has_session = settings.is_auth_session_active()
    if has_session:
        st.success("✅ Akun Facebook: Terhubung (Login Aktif)")
        st.caption("Sesi tersimpan di `auth/facebook_state.json`. Scraper dapat mengakses postingan yang butuh login.")
        if st.button("🗑️ Hapus Sesi Tersimpan", use_container_width=True):
            try:
                settings.auth_state_path.unlink(missing_ok=True)
                st.toast("Sesi login telah dihapus.", icon="🗑️")
                st.rerun()
            except Exception as e:
                st.error(f"Gagal menghapus sesi: {e}")
    else:
        st.warning("⚠️ Akun Facebook: Belum Login")
        st.caption("Jika target postingan meminta login (*Login Required*), Anda bisa login 1x agar session disimpan.")
        
        with st.expander("🔑 Cara Login 1x (Buka Browser)"):
            st.markdown(
                """
                1. Buka terminal/PowerShell di folder ini.
                2. Jalankan perintah:
                   ```bash
                   python login_facebook.py
                   ```
                3. Browser Chrome akan terbuka. Login ke akun Facebook Anda.
                4. Setelah login berhasil, session akan otomatis tersimpan di `auth/facebook_state.json`.
                """
            )

    st.divider()

    # Daftar File Output Sebelumnya
    st.markdown("**📁 File Output Sebelumnya:**")
    try:
        existing_files = sorted(list(settings.output_dir.glob("*.xlsx")), key=os.path.getmtime, reverse=True)
        if existing_files:
            for f in existing_files[:6]:
                try:
                    size_kb = round(f.stat().st_size / 1024, 1)
                    clean_name = re.sub(r"^[a-f0-9]{8}_", "", f.name)
                    st.caption(f"📄 `{clean_name}` ({size_kb} KB)")
                except OSError:
                    continue
        else:
            st.caption("Belum ada file di folder output.")
    except Exception:
        st.caption("Belum ada file di folder output.")


# --- HEADER UTAMA ---
st.markdown('<div class="main-title">📘 Facebook Scraper</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Ekstraksi data postingan Facebook, Reel, Video, Foto, dan Grup ke file Excel.</div>', unsafe_allow_html=True)

# --- FORM INPUT ---
urls_raw = st.text_area(
    "1. Masukkan Link Facebook:",
    key="urls_input",
    placeholder="https://www.facebook.com/meta/posts/...\nhttps://www.facebook.com/share/p/...\nhttps://www.facebook.com/reel/...\nhttps://www.facebook.com/groups/.../permalink/...\n(Bisa 1 link atau banyak link, pisahkan per baris)",
    height=130,
)

custom_filename = st.text_input(
    "2. Rename File Output (Excel):",
    placeholder="facebook_export.xlsx (Opsional)",
    help="Nama file hasil download. Ekstensi .xlsx otomatis ditambahkan jika belum ada.",
)

st.markdown("<br>", unsafe_allow_html=True)

# Tombol Eksekusi
btn_scrape = st.button("🚀 Mulai Scraping", type="primary", use_container_width=True)

# --- PROSES SCRAPING ---
if btn_scrape:
    # 1. Parse URLs
    urls = [u.strip() for u in re.split(r"[\n,]+", urls_raw) if u.strip()]
    if not urls:
        st.warning("⚠️ Masukkan minimal 1 link Facebook terlebih dahulu.")
        st.stop()

    if len(urls) > 100:
        st.error("⚠️ Jumlah URL maksimal 100 per proses demi kestabilan performa.")
        st.stop()

    # 2. Format filename
    safe_filename = custom_filename.strip() if (custom_filename and custom_filename.strip()) else "facebook_export.xlsx"
    safe_filename = re.sub(r'[\\/*?:"<>|]', "_", safe_filename)
    if not safe_filename.endswith(".xlsx"):
        safe_filename += ".xlsx"

    physical_filename = f"{uuid.uuid4().hex[:8]}_{safe_filename}"
    output_path = settings.output_dir / physical_filename

    # 3. Status Progress Live
    with st.status(f"Sedang memproses {len(urls)} item...", expanded=True) as status_box:
        def update_progress(done: int, total: int, url_str: str, status_txt: str):
            status_box.write(f"⏳ [{done}/{total}] `{url_str[:60]}...` → **{status_txt}**")

        try:
            results, total_posts, total_comments = job_manager.run_nmi_batch_job(
                raw_urls=urls,
                max_workers=min(settings.max_concurrent_jobs, 3),
                progress_callback=update_progress,
            )

            # Export Excel to official NMI template
            excel_path = excel_exporter.export_nmi(
                results=results,
                custom_filename=physical_filename,
            )

            status_box.update(
                label=f"Scraping Selesai! ({total_comments} komentar ditemukan dari {total_posts} postingan)",
                state="complete",
                expanded=False,
            )

            # Simpan hasil ke session state agar tidak hilang saat tombol download diklik
            st.session_state["last_result"] = {
                "file_path": str(excel_path),
                "filename": safe_filename,
                "total_posts": total_posts,
                "total_comments": total_comments,
            }

        except Exception as e:
            status_box.update(label="Scraping Gagal", state="error", expanded=True)
            st.error(f"❌ Terjadi kesalahan: {e}")
            st.session_state["last_result"] = None

# --- TAMPILKAN TOMBOL DOWNLOAD JIKA ADA HASIL ---
if st.session_state.get("last_result"):
    res = st.session_state["last_result"]
    res_path = Path(res["file_path"])
    res_name = res["filename"]

    if res_path.exists():
        st.success(f"🎉 File berhasil dibuat: **{res_name}** ({res.get('total_comments', 0)} komentar ditemukan dari {res.get('total_posts', 0)} postingan)")
        with open(res_path, "rb") as f:
            file_bytes = f.read()

        st.download_button(
            label=f"⬇️ Download File Excel ({res_name})",
            data=file_bytes,
            file_name=res_name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            use_container_width=True,
        )

