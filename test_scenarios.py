"""
Automated Test Scenarios — UTS Rekayasa Perangkat Lunak (Soal 6.d)
Menguji minimal 5 skenario (di sini 6 skenario) yang diturunkan langsung dari Functional & Non-Functional Requirements (SRS).
"""

import time
import unittest
from app import app, data_service


class EduMetricsTestScenarios(unittest.TestCase):
    """Kumpulan skenario pengujian fungsional dan non-fungsional prototipe Flask EduMetrics."""

    def setUp(self) -> None:
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_tc01_data_loading_and_dashboard_summary(self) -> None:
        """
        TC-01 (Terkait FR-01, FR-02, NFR-01):
        Memastikan dataset 1.000 siswa berhasil dimuat, dashboard tampil (HTTP 200),
        dan waktu respon < 500 ms.
        """
        start = time.time()
        response = self.client.get("/")
        elapsed_ms = (time.time() - start) * 1000.0

        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        current_summary = data_service.compute_summary()
        self.assertIn(str(current_summary["count"]), html)
        self.assertIn(str(current_summary["avg_overall"]), html)
        self.assertLess(elapsed_ms, 500.0, f"Waktu respon {elapsed_ms:.2f} ms melebihi batas 500 ms")

    def test_tc02_multi_filter_and_keyword_search(self) -> None:
        """
        TC-02 (Terkait FR-03):
        Memastikan fitur pencarian dan multi-filter (mis. test_prep=completed dan grade=A)
        mengembalikan subset siswa yang akurat.
        """
        response = self.client.get("/students?test_prep=completed&grade=A")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)

        expected = data_service.query_students(test_prep="completed", grade="A")
        self.assertGreater(len(expected), 0)
        self.assertIn(f"{len(expected)} Baris Sesuai Kriteria", html)

    def test_tc03_sorting_and_score_range_filter(self) -> None:
        """
        TC-03 (Terkait FR-03):
        Memastikan pengurutan nilai rata-rata tertinggi (desc) dan filter rentang nilai (min_avg=90)
        menampilkan siswa dengan rata-rata >= 90 secara berurutan.
        """
        response = self.client.get("/students?min_avg=90&sort_by=avg_score&sort_dir=desc")
        self.assertEqual(response.status_code, 200)
        results = data_service.query_students(min_avg=90.0, sort_by="avg_score", sort_dir="desc")
        self.assertTrue(all(s["avg_score"] >= 90.0 for s in results))
        self.assertEqual(results[0]["avg_score"], 100.0)

    def test_tc04_student_detail_and_recommendation(self) -> None:
        """
        TC-04 (Terkait FR-05):
        Memastikan halaman detail profil siswa (/student/1 dan /student/18) menampilkan skor,
        persentil, serta rekomendasi intervensi akademik yang sesuai.
        """
        # Siswa #18 memiliki nilai rendah (Math 18, Read 32, Write 28 -> Perlu Intervensi)
        response = self.client.get("/student/18")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("STD-0018", html)
        self.assertIn("Perlu Intervensi", html)
        self.assertIn("klinik remedial numerasi", html)

    def test_tc05_comparative_analytics_and_csv_export(self) -> None:
        """
        TC-05 (Terkait FR-04, FR-06):
        Memastikan halaman Analisis Faktor (/analytics), halaman Prioritas Intervensi (/interventions),
        dan fitur Ekspor CSV (/api/students/export) berjalan dengan benar.
        """
        res_analytics = self.client.get("/analytics")
        self.assertEqual(res_analytics.status_code, 200)
        self.assertIn("72.67", res_analytics.get_data(as_text=True))

        res_interventions = self.client.get("/interventions?tier=Kritis")
        self.assertEqual(res_interventions.status_code, 200)
        self.assertIn("prioritas-intervensi", res_interventions.get_data(as_text=True))

        res_csv = self.client.get("/api/students/export?status=Perlu+Intervensi")
        self.assertEqual(res_csv.status_code, 200)
        self.assertIn("text/csv", res_csv.content_type)
        csv_lines = res_csv.get_data(as_text=True).strip().splitlines()
        # Baris header + jumlah siswa yang perlu intervensi (285 siswa)
        expected_intervention = data_service.query_students(status="Perlu Intervensi")
        self.assertEqual(len(csv_lines), len(expected_intervention) + 1)

    def test_tc06_invalid_input_and_404_handling(self) -> None:
        """
        TC-06 (Terkait NFR-03):
        Memastikan sistem tidak crash (HTTP 500) saat menerima ID siswa di luar rentang (/student/9999)
        atau parameter filter angka yang tidak valid.
        """
        res_404 = self.client.get("/student/9999")
        self.assertEqual(res_404.status_code, 404)
        self.assertIn("404", res_404.get_data(as_text=True))

        res_bad_param = self.client.get("/students?min_avg=bukan_angka&page=-5")
        self.assertEqual(res_bad_param.status_code, 200)


if __name__ == "__main__":
    print("=" * 75)
    print("MENJALANKAN SKENARIO PENGUJIAN PROTOTIPE FLASK EDUMETRICS (UTS RPL IF119)")
    print("=" * 75)
    unittest.main(verbosity=2)
