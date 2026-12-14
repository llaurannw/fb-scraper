# Facebook Scraper
## 1. Overview

**Fitur Utama Engine:**
- **Hybrid Extraction Architecture**: Memprioritaskan browser automation Playwright berotentikasi session cookies (`auth/facebook_state.json`) untuk mengakses postingan publik maupun login-required, dengan fallback Meta oEmbed untuk post publik.
- **Deep Comment Harvesting**: Mengakses dan membuka drawer/thread komentar (termasuk tombol *View more comments* / *Lihat komentar sebelumnya*) serta melaporkan progress ekstraksi komentar secara transparan (`X/Y komentar ditemukan`).
- **Comprehensive URL Parsing (9+ Format)**: Penguraian dan normalisasi URL Facebook otomatis ke bentuk kanonikal (Shared Post, Page Post, Reel, Shared Video, Page Post ID, Shared Reel, Legacy Permalink, Photo, Group Permalink, hingga Facebook Watch).
- **Parallel Scraping Workers**: Thread-pooled execution berbasis `ThreadPoolExecutor` untuk memproses banyak URL sekaligus secara terkontrol tanpa membebani memori server.
- **Timezone Standardization**: Seluruh timestamp postingan dan komentar otomatis dikonversi ke zona waktu target (default: `Europe/Budapest`, GMT+2 CEST / GMT+1 CET) dan diurai ke dalam kolom `Year`, `Month`, `Day`, `Hour`, `Minute`.
- **Persistent Session State**: Mendukung penggunaan sesi login Facebook yang disimpan (`auth/facebook_state.json`) sehingga scraper dapat mengakses postingan grup atau konten yang memicu login wall tanpa perlu memasukkan password berulang kali.
- **Neticle / NMI Auto-Fill & Security**: Otomatis mengisi cell kosong pada kolom `Text` dengan tanda titik (`.`) jika `Author` terisi, serta dilengkapi proteksi aktif terhadap Formula Injection (CWE-1236).

---

## 2. System / Architecture Overview

```text
                      [ Frontend ] (app.py)
                            │
                            ▼
┌────────────────────────────────────────────────────────┐
│                   ORCHESTRATION LAYER                  │
│  - Streamlit UI Controller & Live Progress (app.py)    │
│  - Batch Job Manager (app/services/job_manager.py)     │
│  - Bounded ThreadPoolExecutor Pool (max_workers=3)     │
│  - Persistent Job History & Dedup (app/database.py)    │
└───────────────────────────┬────────────────────────────┘
                            │
            ┌───────────────┴───────────────┐
            ▼                               ▼
┌───────────────────────────────┐   ┌───────────────────────────────┐
│     VALIDATION & ROUTING      │   │      UTILITIES & EXPORTER     │
│  - facebook_url_parser.py     │   │  - excel_exporter.py (NMI)    │
│    (9 Formats & SSRF Guard)   │   │  - logging_config.py          │
│  - facebook_scraper.py        │   │    (Secret Token Masker)      │
│    (Hybrid Decision Engine)   │   │  - SQLite (WAL Mode Storage)  │
└───────────────┬───────────────┘   └───────────────────────────────┘
                │
                ▼ (CDP / DevTools Protocol)
┌────────────────────────────────────────────────────────┐
│             PLAYWRIGHT BROWSER SCRAPER                 │
│  - Headless Chromium Instances                         │
│  - Authenticated Session State (auth/facebook_state)   │
│  - Dynamic Drawer Expansion & Comment Harvesting       │
└────────────────────────────────────────────────────────┘
```

---

## 3. Prerequisites

### Python Version
- **Python >=3.10**.

### Framework
- **Streamlit** (`>=1.35.0`): Web framework antarmuka pengguna interaktif dan reaktif.
- **Pydantic** (`>=2.7.0`): Validasi skema data, konfigurasi lingkungan, dan model domain.

### Dependencies
Semua dependensi terdaftar di `requirements.txt`:
- `playwright>=1.40.0`: Browser automation engine untuk navigasi headless dan ekstraksi DOM/komentar.
- `pandas>=2.2.0`: Manipulasi dan filtering dataset tabular.
- `openpyxl>=3.1.2`: Generator dan styling template workbook Excel NMI (`.xlsx`).
- `httpx>=0.27.0`: HTTP client asynchronous untuk Meta Graph API dan oEmbed endpoint.
- `python-dotenv>=1.0.1`: Loader variabel konfigurasi lingkungan `.env`.
- `requests>=2.31.0`: Helper HTTP synchronous fallback.
- `pytest>=8.0.0`: Automated test framework.

---

## 4. Project Structure

```text
.
├── app.py                      # Entry point utama Streamlit Web UI
├── run.py                      # Shortcut launcher script untuk menjalankan Streamlit
├── login_facebook.py           # Helper login interaktif lokal untuk membuat auth/facebook_state.json
├── requirements.txt            # Daftar dependensi Python
├── .env.example                # Template variabel konfigurasi environment
├── .gitignore                  # Konfigurasi file yang diabaikan Git (secrets, outputs, venv)
├── README.md                   # Dokumentasi teknis proyek dan deployment
├── app/
│   ├── __init__.py             # Inisialisasi package app
│   ├── config.py               # Pydantic Settings & environment variable loader terpusat
│   ├── database.py             # SQLite persistence manager (WAL mode) untuk riwayat job
│   ├── models.py               # Definisi Pydantic schema (UrlType, ExtractionStatus, Record)
│   ├── main.py                 # Entry point alias Streamlit di dalam folder app
│   ├── services/
│   │   ├── __init__.py         # Inisialisasi package services
│   │   ├── facebook_url_parser.py      # Parser 9 format URL Facebook, pembersih query, & SSRF guard
│   │   ├── facebook_api_client.py      # Client resmi Meta Graph API v20.0 & oEmbed
│   │   ├── facebook_browser_scraper.py # Core engine Playwright: postingan & comment harvester
│   │   ├── facebook_scraper.py         # Orchestrator perutean hybrid (Session/Browser/API)
│   │   ├── excel_exporter.py           # Generator Excel berstandar NMI Neticle Template
│   │   └── job_manager.py              # Batch concurrency pool & comment aggregator
│   └── utils/
│       ├── __init__.py         # Inisialisasi package utils
│       └── logging_config.py   # Logger terstruktur dengan filter penyensor token/credentials
├── auth/                       # Folder persistent session (auth/facebook_state.json)
├── output/                     # Folder penyimpanan database SQLite dan file Excel hasil ekspor
├── tests/                      # Rangkaian automated unit & mock tests (45 passed test cases)
│   ├── test_url_parser.py      # Pengujian validasi 9 pola URL dan penolakan SSRF
│   ├── test_api_client.py      # Pengujian respons mocked Meta Graph API
│   ├── test_browser_scraper.py # Pengujian fixture DOM, barrier detection, dan count parser
│   ├── test_scraper_service.py # Pengujian perutean hybrid orchestrator
│   ├── test_excel_export.py    # Pengujian skema template NMI dan formula injection
│   └── test_job_manager.py     # Pengujian concurrency pool dan deduplikasi
└── docs/
    ├── api_capability_matrix.md# Matriks kapabilitas & batasan resmi Meta Graph API
    └── architecture.md         # Dokumentasi arsitektur sistem mendalam
```

---

## 5. Installation

### A. Lokal

1. **Clone repository dan masuk ke direktori project:**
   ```bash
   git clone https://gitlab.digivla.id/llauranw/scraper-facebook.git
   cd "Facebook Scraping"
   ```

2. **Buat dan aktifkan virtual environment:**
   ```bash
   # Linux / macOS
   python3 -m venv venv
   source venv/bin/activate

   # Windows (PowerShell)
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Install dependency Python:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Install binary browser Playwright (Chromium):**
   ```bash
   playwright install chromium
   
   # Khusus di Linux bare-metal (Debian/Ubuntu), wajib jalankan untuk library OS:
   playwright install-deps chromium
   ```

5. **Setup file environment:**
   ```bash
   cp .env.example .env
   ```

---

## 6. Configuration / Environment Variables

Semua konfigurasi diatur melalui variabel environment (didukung via file `.env` atau host environment):

| Nama Variabel | Tipe Data | Default | Deskripsi |
|---|---|---|---|
| `HEADLESS` | boolean | `true` | Menjalankan browser Playwright Chromium tanpa GUI di background |
| `MAX_CONCURRENT_JOBS` | integer | `3` | Batas maksimum worker thread browser yang berjalan secara paralel |
| `MAX_URLS_PER_BATCH` | integer | `50` | Batas maksimum baris URL yang diproses dalam 1 kali eksekusi batch |
| `REQUEST_TIMEOUT` | float | `15.0` | Timeout untuk pemanggilan network API Meta (dalam detik) |
| `BROWSER_TIMEOUT` | float | `25.0` | Timeout navigasi dan rendering halaman Playwright (dalam detik) |
| `AUTH_STATE_PATH` | string | `auth/facebook_state.json` | Path file cookie session / state autentikasi akun Facebook |
| `OUTPUT_DIR` | string | `output` | Folder penyimpanan file Excel output `.xlsx` |
| `DATABASE_PATH` | string | `output/scraper_jobs.sqlite` | Path database SQLite untuk persistensi riwayat job & deduplikasi |
| `LOG_LEVEL` | string | `INFO` | Tingkat output logging (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `EXPORT_TIMEZONE` | string | `Europe/Budapest` | Zona waktu target konversi timestamp Excel (Neticle standard) |
| `BROWSER_USER_AGENT` | string | `Mozilla/5.0 ...` | Header User-Agent default untuk request browser Playwright |
| `FACEBOOK_ACCESS_TOKEN` | string | *(kosong)* | Opsional: Token resmi Meta Graph API jika mengelola Page sendiri |
| `FACEBOOK_APP_ID` | string | *(kosong)* | Opsional: App ID Meta for Developers |
| `FACEBOOK_APP_SECRET` | string | *(kosong)* | Opsional: App Secret Meta for Developers |

---

## 7. How to Run Locally

### A. Setup Sesi Login Facebook (Hanya 1x di Awal)
Untuk mengakses postingan Facebook yang memerlukan login (*Login Required*), buat session cookies terlebih dahulu melalui browser nyata:
```bash
python login_facebook.py
```
1. Browser Chromium akan terbuka secara otomatis.
2. Login ke akun Facebook Anda (termasuk verifikasi 2FA jika aktif).
3. Setelah masuk ke beranda Facebook, session akan otomatis tersimpan di `auth/facebook_state.json`.
4. Browser akan tertutup sendiri dan scraper siap digunakan berulang kali tanpa login ulang.

### B. Menjalankan Web UI Streamlit
Jalankan salah satu perintah berikut:
```bash
streamlit run app.py
```

Buka browser di **`http://localhost:8501`**.

### C. Menjalankan Unit Test
```bash
python -m pytest tests -v
```

---

## 8. Streamlit / Execution Command

### Mode Produksi (Standar Server)
```bash
streamlit run app.py \
    --server.port 8501 \
    --server.address 0.0.0.0 \
    --server.headless true \
    --server.enableCORS false \
    --server.enableXsrfProtection true
```

> **Catatan Arsitektur:** Flag `--server.enableCORS false` dan `--server.enableXsrfProtection true` disarankan saat berjalan di balik Nginx Reverse Proxy agar koneksi WebSocket (`/_stcore/stream`) tetap stabil tanpa kendala CORS.

### Mode Pengembangan (Hot-Reload)
```bash
streamlit run app.py
```

---

## 9. User Interface & Feature Workflow

### Ringkasan Komponen UI

| Komponen | Tipe | Deskripsi & Fungsi |
|---|---|---|
| **Input Link Facebook** | `st.text_area` | Form penerima 1 atau banyak tautan Facebook (dipisahkan per baris baru). |
| **Rename File Output** | `st.text_input` | Opsi kustomisasi nama file `.xlsx` yang akan diunduh (opsional). |
| **Mulai Scraping** | `st.button` (primary) | Memicu validasi batch, concurrent worker pool, dan ekstraksi data. |
| **Live Status Progress** | `st.status` | Box progress dinamis yang menampilkan progress per URL (`X/Y komentar ditemukan`). |
| **Download Excel** | `st.download_button` | Tombol unduh langsung file `.xlsx` berformat template Neticle / NMI. |
| **Sidebar Status Akun** | `st.sidebar` | Indikator deteksi file `auth/facebook_state.json` & tombol reset sesi. |
| **Sidebar Riwayat File**| `st.sidebar` | Menampilkan 6 file ekspor Excel terakhir yang tersimpan di server beserta ukurannya. |

---

## 10. Output / Data Flow (Neticle NMI Specification)

1. **Client Submission**: User memasukkan daftar URL Facebook ke form input UI dan menekan tombol **Mulai Scraping**.
2. **URL Normalization & Validation**:
   - `facebook_url_parser.py` memvalidasi domain terhadap whitelist Facebook dan menolak upaya SSRF/domain palsu.
   - Mengidentifikasi jenis URL (Page Post, Shared Post, Reel, Video, Foto, Group).
   - Membersihkan query string pelacak (`fbclid`, `utm_*`, `mibextid`) sambil mempertahankan ID konten (`story_fbid`, `fbid`, `id`).
3. **Playwright Execution with Session Injection**:
   - Browser context Chromium dibuat secara headless dengan menyuntikkan cookies dari `auth/facebook_state.json`.
   - Mengakses URL target, mengekstrak data postingan (author, teks caption, metrik likes/shares/comments).
   - Membuka panel komentar (termasuk drawer Reel), melakukan klik pada tombol *View more comments* / *Lihat komentar*, dan melakukan auto-scroll.
4. **Data Parsing & Deduplication**:
   - Komentar diurai menjadi `Author`, `Isi Komentar`, dan timestamp.
   - Deduplikasi internal otomatis mencegah komentar yang sama dicatat ganda.
   - Menghitung rasio komentar yang ditemukan terhadap total komentar pada post (`X/Y komentar ditemukan`).
5. **NMI Template Generation & Neticle ID Alignment**:
   - Kolom waktu postingan dan komentar dikonversi dari UTC ke zona waktu **`Europe/Budapest`** (GMT+2 / GMT+1) dan dipecah ke kolom `Year`, `Month`, `Day`, `Hour`, `Minute`.
   - Menetapkan Content Type ID sesuai standar Neticle:
     - **Main Content Type ID:** `110` (Facebook)
     - **Facebook Page Comment:** `11011`
     - **Facebook Page Post:** `11012`
     - **Facebook Page Comment Reply:** `11013`
     - **Facebook Group Post:** `11031`
     - **Facebook Group Comment:** `11032`
     - **Facebook Group Comment Reply:** `11033`
6. **Auto-Fill & Formula Injection Protection**:
   - Fungsi `_fill_missing_text()` secara otomatis mengisi cell kosong pada kolom `Text` dengan tanda titik (`.`) jika kolom `Author` terisi.
   - Fungsi `sanitize_excel_cell()` mensterilkan karakter pemicu Formula Injection (`=`, `+`, `-`, `@`, `\t`, `\r`) dengan prepend tanda petik tunggal (`'`).
7. **Workbook Delivery**: File workbook disimpan di direktori `output/` dan user dapat langsung mengunduhnya via tombol **Download File Excel**.

---

## 11. Error Handling / Troubleshooting

| Gejala / Error | Penyebab | Solusi |
|---|---|---|
| `Status: Login Required` / Konten tidak muncul | Sesi cookies Facebook kedaluwarsa atau belum login | Jalankan `python login_facebook.py` di mesin lokal, login ulang ke Facebook, dan pastikan file `auth/facebook_state.json` terbarui. |
| `Browser error: NameError: name 'Path' is not defined` | Modul `Path` belum ter-import pada scraper context | Sudah diperbaiki di `app/services/facebook_browser_scraper.py`. Pastikan menggunakan versi commit terbaru. |
| `Gagal: Target page, context or browser has been closed` | Worker kehabisan resource memori RAM (OOM) | Turunkan `MAX_CONCURRENT_JOBS` di `.env` (misal diset ke `2`) dan pastikan RAM server minimal 2–4 GB. |
| `Facebook URL format '/...' is not supported` | Format tautan Facebook belum dikenali parser | Pastikan URL menggunakan domain resmi (`facebook.com`, `m.facebook.com`, `fb.watch`) dan mengikuti salah satu dari 9 format yang didukung. |
| Playwright browser crash saat berjalan di Docker | Kurang flags browser sandbox di container Linux | Pastikan argumen `--no-sandbox` dan `--disable-setuid-sandbox` aktif (sudah terpasang secara default pada `facebook_browser_scraper.py`). |
| Streamlit tidak merespons klik tombol / rerun macet | Menggunakan launcher script lama | Jalankan aplikasi menggunakan entrypoint kanonikal: `streamlit run app.py` atau `python run.py`. |

---

## 12. Deployment Notes

### A. Deployment Menggunakan Docker

Gunakan base image resmi Microsoft Playwright yang telah menyertakan seluruh libraries Linux untuk Chromium:

#### 1. File `Dockerfile`
```dockerfile
FROM mcr.microsoft.com/playwright/python:v1.49.0-noble

WORKDIR /app

# Install dependencies Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install binary Chromium
RUN playwright install chromium

# Copy kode aplikasi
COPY . .

# Buat direktori volume persistensi
RUN mkdir -p /app/auth /app/output

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8501/_stcore/health || exit 1

ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true", "--server.enableCORS=false", "--server.enableXsrfProtection=true"]
```

#### 2. File `docker-compose.yml`
```yaml
version: '3.8'

services:
  facebook-scraper:
    build: .
    container_name: facebook-scraper
    restart: always
    ports:
      - "8501:8501"
    environment:
      - HEADLESS=true
      - MAX_CONCURRENT_JOBS=3
      - LOG_LEVEL=INFO
      - EXPORT_TIMEZONE=Europe/Budapest
    volumes:
      - ./auth:/app/auth
      - ./output:/app/output
```

Jalankan container:
```bash
docker compose up -d --build
```

---

### B. Deployment Native Linux (Systemd Service)

#### 1. Setup Service di Server Linux (Ubuntu / Debian):
```bash
# Update package OS & install Python
sudo apt update && sudo apt install -y python3 python3-pip python3-venv curl

# Clone repository
git clone https://gitlab.digivla.id/llauranw/scraper-facebook.git /opt/facebook-scraper
cd /opt/facebook-scraper

# Setup Virtual Environment & Dependencies
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Install binary Playwright Chromium dan OS libraries
playwright install --with-deps chromium
```

#### 2. Konfigurasi Systemd Unit (`/etc/systemd/system/facebook-scraper.service`):
```ini
[Unit]
Description=Facebook Scraper Streamlit Production Service
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/facebook-scraper
Environment="PATH=/opt/facebook-scraper/venv/bin"
ExecStart=/opt/facebook-scraper/venv/bin/streamlit run app.py \
    --server.port=8501 \
    --server.address=127.0.0.1 \
    --server.headless=true \
    --server.enableCORS=false \
    --server.enableXsrfProtection=true

Restart=on-failure
RestartSec=5s
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Aktifkan service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable facebook-scraper
sudo systemctl start facebook-scraper
```

---

### C. Reverse Proxy (Nginx) & WebSocket Support

Streamlit membutuhkan koneksi WebSocket aktif (`/_stcore/stream`). Konfigurasi Nginx:

```nginx
server {
    listen 80;
    server_name scraper.domainanda.com;

    client_max_body_size 50M;

    location / {
        proxy_pass http://127.0.0.1:8501;
        proxy_http_version 1.1;
        
        # Wajib untuk WebSocket Streamlit
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_read_timeout 86400s;
        proxy_send_timeout 86400s;
    }
}
```

---

## 13. Important Notes / Limitations

1. **State & File Storage Lifecycle**:
   - Riwayat pekerjaan dicatat dalam database lokal SQLite (`output/scraper_jobs.sqlite`) menggunakan mode WAL (*Write-Ahead Logging*) untuk konkurensi aman.
   - File Excel tersimpan di folder `output/` dan diunduh langsung ke komputer pengguna melalui browser.
2. **Autentikasi & Session Storage**:
   - Sesi autentikasi disimpan dalam format JSON di `auth/facebook_state.json`.
   - File ini diabaikan oleh Git (`.gitignore`) untuk menjaga keamanan akun.
   - Pada server container/VPS, folder `auth/` wajib di-mount secara persisten agar tidak hilang saat container restart.
3. **Facebook Groups API Dimatikan Meta**:
   - Meta telah resmi menghapus akses API pihak ketiga ke Facebook Groups sejak 22 April 2024 (Graph API v19.0). Seluruh konten grup publik diekstraksi murni melalui Playwright browser automation.
4. **Rate Limiting & Anti-Scraping**:
   - Disarankan menjaga nilai `MAX_CONCURRENT_JOBS` antara **2 sampai 4 worker** untuk mencegah pembatasan akses sementara (temporary action block / checkpoint) dari sistem proteksi Facebook.
