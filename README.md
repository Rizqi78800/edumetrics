# EduMetrics — Sistem Analitik & Pemantauan Performa Akademik Siswa Berbasis Data

Proyek Ujian Tengah Semester (UTS) Mata Kuliah **Rekayasa Perangkat Lunak (IF119)** — Program Studi Informatika Semester Ganjil TA 2026/2027.

Aplikasi prototipe berbasis **Python & Flask** ini dirancang untuk membantu guru, wali kelas, konselor akademik, dan manajemen sekolah dalam menganalisis capaian ujian siswa (**Matematika, Membaca, Menulis**), mengevaluasi efektivitas kursus persiapan ujian (*Test Preparation Course*), serta mengidentifikasi siswa yang membutuhkan intervensi akademik dini (*at-risk students*).

---

## 1. Sumber Dataset & Sitasi

- **Nama Dataset:** *Students Performance in Exams*
- **Sumber / Penyedia:** Kaggle (Jakki Seshapanpu / Roya)
- **URL Sumber:** https://www.kaggle.com/datasets/spscientist/students-performance-in-exams
- **Berkas Lokal:** `StudentsPerformance.csv` (1.000 baris data, 8 kolom atribut)
- **Lisensi / Ketentuan Penggunaan:** Dataset publik terbuka untuk tujuan pendidikan dan penelitian akademik (*Open Data / Public Domain*). Dataset bersifat anonim dan tidak memuat informasi identitas pribadi (*Personally Identifiable Information* / PII).

---

## 2. Struktur Folder Proyek

```text
uts-rpl/
├── app.py                        # Aplikasi utama Python Flask (routing & controller)
├── services/
│   ├── __init__.py
│   └── data_service.py           # Modul pemuatan data CSV, validasi, filter, sorting & analitik
├── templates/
│   ├── base.html                 # Layout utama & sidebar navigasi responsif
│   ├── index.html                # Halaman Dashboard Utama & Ringkasan Statistik
│   ├── students.html             # Halaman Eksplorasi Data (Search, Multi-Filter, Sorting, Paginasi)
│   ├── interventions.html        # Halaman Triage Prioritas Intervensi & Pemetaan Klinik Remedial
│   ├── student_detail.html       # Halaman Profil Siswa & Rekomendasi Intervensi Akademik
│   ├── analytics.html            # Halaman Analisis Komparatif Faktor Sosial-Akademik
│   ├── rpl_docs.html             # Halaman Ringkasan Dokumentasi RPL & SRS di dalam aplikasi
│   └── 404.html                  # Halaman penanganan kesalahan HTTP 404
├── static/
│   └── css/
│       └── style.css             # Stylesheet mandiri (berjalan 100% offline tanpa CDN eksternal)
├── StudentsPerformance.csv       # Dataset Kaggle (1.000 baris data performa siswa)
├── test_scenarios.py             # Skrip pengujian otomatis 6 skenario uji (unittest Flask)
├── requirements.txt              # Daftar dependensi paket Python
└── README.md                     # Petunjuk instalasi dan cara menjalankan aplikasi secara lokal
```

---

## 3. Cara Menjalankan Aplikasi Secara Lokal

### Prasyarat
- Python 3.9 atau versi yang lebih baru.

### Langkah 1 — Buat & Aktifkan Virtual Environment (Opsional namun Disarankan)
```bash
cd /Users/macbook/Downloads/uts-rpl
python3 -m venv .venv
source .venv/bin/activate
```

### Langkah 2 — Instal Dependensi
```bash
pip install -r requirements.txt
```

### Langkah 3 — Jalankan Server Flask
```bash
python3 app.py
```

Aplikasi akan berjalan secara lokal dan dapat diakses melalui peramban web pada alamat:
- **Dashboard Utama:** `http://127.0.0.1:5000/`
- **Eksplorasi & Filter Data Siswa:** `http://127.0.0.1:5000/students`
- **Detail Profil & Rekomendasi Siswa:** `http://127.0.0.1:5000/student/1`
- **Analisis Komparatif Faktor Akademik:** `http://127.0.0.1:5000/analytics`
- **Dokumentasi RPL & SRS:** `http://127.0.0.1:5000/rpl-docs`
- **Endpoint JSON Summary:** `http://127.0.0.1:5000/api/summary`

---

## 4. Cara Menjalankan Pengujian Otomatis (Soal 6.d)

Untuk memverifikasi 6 skenario pengujian yang diturunkan dari kebutuhan fungsional dan non-fungsional (SRS):

```bash
python3 test_scenarios.py
```
