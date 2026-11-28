"""
Data Service Module — Sistem Analitik & Pemantauan Performa Akademik Siswa (EduMetrics)
Memuat, memvalidasi, dan mengolah dataset StudentsPerformance.csv dari Kaggle.
"""

import csv
import os
import time
from typing import Any, Dict, List, Optional, Tuple


class StudentDataService:
    """Service class untuk memuat, memfilter, mengurutkan, dan menganalisis data performa siswa."""

    def __init__(self, csv_path: Optional[str] = None) -> None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.csv_path = csv_path or os.path.join(base_dir, "StudentsPerformance.csv")
        self._students: List[Dict[str, Any]] = []
        self._filter_options: Dict[str, List[str]] = {}
        self._last_mtime: float = 0.0
        self.load_data()

    def _ensure_fresh_data(self) -> None:
        """Mengecek apakah file CSV diubah di disk; jika berubah, muat ulang secara otomatis (real-time)."""
        try:
            current_mtime = os.path.getmtime(self.csv_path)
            if current_mtime != self._last_mtime:
                self.load_data()
        except OSError:
            pass

    @staticmethod
    def _determine_grade(avg_score: float) -> str:
        if avg_score >= 85.0:
            return "A"
        if avg_score >= 75.0:
            return "B"
        if avg_score >= 65.0:
            return "C"
        if avg_score >= 55.0:
            return "D"
        return "E"

    @staticmethod
    def _determine_status(avg_score: float, math_s: int, read_s: int, write_s: int) -> str:
        # Siswa dinyatakan "Perlu Intervensi" jika rata-rata < 60 atau ada mata pelajaran < 50
        if avg_score < 60.0 or min(math_s, read_s, write_s) < 50:
            return "Perlu Intervensi"
        return "Lulus Standar"

    @staticmethod
    def _determine_weakest_subject(math_s: int, read_s: int, write_s: int) -> str:
        scores = {
            "Matematika": math_s,
            "Membaca (Reading)": read_s,
            "Menulis (Writing)": write_s,
        }
        return min(scores, key=scores.get)

    @staticmethod
    def _determine_strongest_subject(math_s: int, read_s: int, write_s: int) -> str:
        scores = {
            "Matematika": math_s,
            "Membaca (Reading)": read_s,
            "Menulis (Writing)": write_s,
        }
        return max(scores, key=scores.get)

    def load_data(self) -> List[Dict[str, Any]]:
        """Memuat dan memvalidasi dataset CSV ke dalam memori."""
        if not os.path.exists(self.csv_path):
            raise FileNotFoundError(f"Dataset tidak ditemukan pada lokasi: {self.csv_path}")

        students: List[Dict[str, Any]] = []
        with open(self.csv_path, mode="r", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            for idx, row in enumerate(reader, start=1):
                try:
                    math_score = int(float(row.get("math score", 0)))
                    reading_score = int(float(row.get("reading score", 0)))
                    writing_score = int(float(row.get("writing score", 0)))
                except (ValueError, TypeError):
                    continue

                # Validasi rentang nilai 0-100
                math_score = max(0, min(100, math_score))
                reading_score = max(0, min(100, reading_score))
                writing_score = max(0, min(100, writing_score))

                total_score = math_score + reading_score + writing_score
                avg_score = round(total_score / 3.0, 2)
                grade = self._determine_grade(avg_score)
                status = self._determine_status(avg_score, math_score, reading_score, writing_score)

                student = {
                    "idx": idx,
                    "student_id": f"STD-{idx:04d}",
                    "gender": (row.get("gender") or "unknown").strip(),
                    "race_ethnicity": (row.get("race/ethnicity") or "unknown").strip(),
                    "parental_education": (row.get("parental level of education") or "unknown").strip(),
                    "lunch": (row.get("lunch") or "unknown").strip(),
                    "test_prep": (row.get("test preparation course") or "unknown").strip(),
                    "math_score": math_score,
                    "reading_score": reading_score,
                    "writing_score": writing_score,
                    "total_score": total_score,
                    "avg_score": avg_score,
                    "grade": grade,
                    "status": status,
                    "weakest_subject": self._determine_weakest_subject(math_score, reading_score, writing_score),
                    "strongest_subject": self._determine_strongest_subject(math_score, reading_score, writing_score),
                }
                students.append(student)

        self._students = students
        self._last_mtime = os.path.getmtime(self.csv_path)
        self._build_filter_options()
        return self._students

    def _build_filter_options(self) -> None:
        education_order = [
            "some high school",
            "high school",
            "some college",
            "associate's degree",
            "bachelor's degree",
            "master's degree",
        ]
        existing_edu = {s["parental_education"] for s in self._students}
        ordered_edu = [e for e in education_order if e in existing_edu]
        for e in sorted(existing_edu):
            if e not in ordered_edu:
                ordered_edu.append(e)

        self._filter_options = {
            "genders": sorted({s["gender"] for s in self._students}),
            "races": sorted({s["race_ethnicity"] for s in self._students}),
            "parental_educations": ordered_edu,
            "lunches": sorted({s["lunch"] for s in self._students}),
            "test_preps": sorted({s["test_prep"] for s in self._students}),
            "grades": ["A", "B", "C", "D", "E"],
            "statuses": ["Lulus Standar", "Perlu Intervensi"],
        }

    def get_all_students(self) -> List[Dict[str, Any]]:
        self._ensure_fresh_data()
        return list(self._students)

    def get_filter_options(self) -> Dict[str, List[str]]:
        self._ensure_fresh_data()
        return self._filter_options

    def get_student_by_idx(self, idx: int) -> Optional[Dict[str, Any]]:
        self._ensure_fresh_data()
        for s in self._students:
            if s["idx"] == idx:
                return s
        return None

    def query_students(
        self,
        search: str = "",
        gender: str = "",
        race_ethnicity: str = "",
        parental_education: str = "",
        lunch: str = "",
        test_prep: str = "",
        grade: str = "",
        status: str = "",
        min_avg: Optional[float] = None,
        max_avg: Optional[float] = None,
        sort_by: str = "idx",
        sort_dir: str = "asc",
    ) -> List[Dict[str, Any]]:
        """Memfilter dan mengurutkan data siswa sesuai parameter pencarian pengguna."""
        self._ensure_fresh_data()
        results = self._students

        if search:
            q = search.strip().lower()
            results = [
                s
                for s in results
                if q in s["student_id"].lower()
                or q in s["gender"].lower()
                or q in s["race_ethnicity"].lower()
                or q in s["parental_education"].lower()
                or q in s["lunch"].lower()
                or q in s["test_prep"].lower()
                or q in s["grade"].lower()
                or q in s["status"].lower()
            ]

        if gender:
            results = [s for s in results if s["gender"] == gender]
        if race_ethnicity:
            results = [s for s in results if s["race_ethnicity"] == race_ethnicity]
        if parental_education:
            results = [s for s in results if s["parental_education"] == parental_education]
        if lunch:
            results = [s for s in results if s["lunch"] == lunch]
        if test_prep:
            results = [s for s in results if s["test_prep"] == test_prep]
        if grade:
            results = [s for s in results if s["grade"] == grade]
        if status:
            results = [s for s in results if s["status"] == status]
        if min_avg is not None:
            results = [s for s in results if s["avg_score"] >= min_avg]
        if max_avg is not None:
            results = [s for s in results if s["avg_score"] <= max_avg]

        valid_sort_fields = {
            "idx": "idx",
            "avg_score": "avg_score",
            "math_score": "math_score",
            "reading_score": "reading_score",
            "writing_score": "writing_score",
            "total_score": "total_score",
        }
        sort_key = valid_sort_fields.get(sort_by, "idx")
        reverse = sort_dir.lower() == "desc"
        results = sorted(results, key=lambda x: x[sort_key], reverse=reverse)
        return results

    def compute_summary(self, students: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Menghitung statistik deskriptif dan distribusi untuk daftar siswa yang diberikan."""
        if students is None:
            self._ensure_fresh_data()
        data = self._students if students is None else students
        count = len(data)
        if count == 0:
            return {
                "count": 0,
                "avg_overall": 0.0,
                "avg_math": 0.0,
                "avg_reading": 0.0,
                "avg_writing": 0.0,
                "max_avg": 0.0,
                "min_avg": 0.0,
                "pass_count": 0,
                "intervention_count": 0,
                "pass_rate": 0.0,
                "intervention_rate": 0.0,
                "prep_completed_rate": 0.0,
                "grade_distribution": {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0},
                "grade_percentages": {"A": 0.0, "B": 0.0, "C": 0.0, "D": 0.0, "E": 0.0},
                "weakest_subject_counts": {"Matematika": 0, "Membaca (Reading)": 0, "Menulis (Writing)": 0},
            }

        avg_math = round(sum(s["math_score"] for s in data) / count, 2)
        avg_reading = round(sum(s["reading_score"] for s in data) / count, 2)
        avg_writing = round(sum(s["writing_score"] for s in data) / count, 2)
        avg_overall = round(sum(s["avg_score"] for s in data) / count, 2)
        max_avg = max(s["avg_score"] for s in data)
        min_avg = min(s["avg_score"] for s in data)

        pass_count = sum(1 for s in data if s["status"] == "Lulus Standar")
        intervention_count = count - pass_count
        prep_completed = sum(1 for s in data if s["test_prep"] == "completed")

        grade_dist = {"A": 0, "B": 0, "C": 0, "D": 0, "E": 0}
        weakest_counts = {"Matematika": 0, "Membaca (Reading)": 0, "Menulis (Writing)": 0}
        for s in data:
            grade_dist[s["grade"]] = grade_dist.get(s["grade"], 0) + 1
            w = s["weakest_subject"]
            weakest_counts[w] = weakest_counts.get(w, 0) + 1

        grade_pct = {k: round((v / count) * 100, 1) for k, v in grade_dist.items()}

        return {
            "count": count,
            "avg_overall": avg_overall,
            "avg_math": avg_math,
            "avg_reading": avg_reading,
            "avg_writing": avg_writing,
            "max_avg": max_avg,
            "min_avg": min_avg,
            "pass_count": pass_count,
            "intervention_count": intervention_count,
            "pass_rate": round((pass_count / count) * 100, 1),
            "intervention_rate": round((intervention_count / count) * 100, 1),
            "prep_completed_rate": round((prep_completed / count) * 100, 1),
            "grade_distribution": grade_dist,
            "grade_percentages": grade_pct,
            "weakest_subject_counts": weakest_counts,
        }

    def compute_group_comparison(self, field: str, custom_order: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Mengelompokkan siswa berdasarkan atribut kategorikal dan menghitung rata-rata nilai per kelompok."""
        self._ensure_fresh_data()
        groups: Dict[str, List[Dict[str, Any]]] = {}
        for s in self._students:
            key = s.get(field, "unknown")
            groups.setdefault(key, []).append(s)

        keys = custom_order if custom_order else sorted(groups.keys())
        comparison: List[Dict[str, Any]] = []
        for k in keys:
            items = groups.get(k, [])
            if not items:
                continue
            n = len(items)
            avg_math = round(sum(x["math_score"] for x in items) / n, 2)
            avg_reading = round(sum(x["reading_score"] for x in items) / n, 2)
            avg_writing = round(sum(x["writing_score"] for x in items) / n, 2)
            avg_overall = round(sum(x["avg_score"] for x in items) / n, 2)
            intervention_cnt = sum(1 for x in items if x["status"] == "Perlu Intervensi")
            comparison.append(
                {
                    "label": k,
                    "count": n,
                    "pct_total": round((n / len(self._students)) * 100, 1),
                    "avg_math": avg_math,
                    "avg_reading": avg_reading,
                    "avg_writing": avg_writing,
                    "avg_overall": avg_overall,
                    "intervention_count": intervention_cnt,
                    "intervention_rate": round((intervention_cnt / n) * 100, 1),
                    "pass_rate": round(((n - intervention_cnt) / n) * 100, 1),
                }
            )
        return comparison

    def get_student_analysis(self, idx: int) -> Optional[Dict[str, Any]]:
        """Menghasilkan analisis komprehensif dan rekomendasi intervensi untuk satu siswa."""
        student = self.get_student_by_idx(idx)
        if not student:
            return None

        cohort_summary = self.compute_summary()
        better_than = sum(1 for s in self._students if s["avg_score"] < student["avg_score"])
        percentile = round((better_than / len(self._students)) * 100, 1)

        diff_math = round(student["math_score"] - cohort_summary["avg_math"], 2)
        diff_reading = round(student["reading_score"] - cohort_summary["avg_reading"], 2)
        diff_writing = round(student["writing_score"] - cohort_summary["avg_writing"], 2)
        diff_overall = round(student["avg_score"] - cohort_summary["avg_overall"], 2)

        recommendations: List[str] = []
        if student["test_prep"] == "none":
            recommendations.append(
                "Siswa belum mengikuti Test Preparation Course. Data populasi menunjukkan siswa yang menyelesaikan "
                "kursus persiapan memiliki rata-rata nilai +7.63 poin lebih tinggi. Direkomendasikan mengikuti kelas persiapan."
            )
        if student["math_score"] < 60:
            recommendations.append(
                f"Nilai Matematika ({student['math_score']}) berada di bawah ambang batas kompetensi (60). "
                "Diperlukan klinik remedial numerasi dan latihan pemecahan masalah bertahap."
            )
        if student["reading_score"] < 60:
            recommendations.append(
                f"Nilai Membaca ({student['reading_score']}) di bawah standar (60). "
                "Disarankan program literasi pemahaman bacaan intensif."
            )
        if student["writing_score"] < 60:
            recommendations.append(
                f"Nilai Menulis ({student['writing_score']}) di bawah standar (60). "
                "Disarankan pendampingan penulisan esai terstruktur dan tata bahasa."
            )
        if student["lunch"] == "free/reduced" and student["status"] == "Perlu Intervensi":
            recommendations.append(
                "Siswa penerima subsidi makan siang (free/reduced lunch) dengan status perlu intervensi. "
                "Disarankan dukungan fasilitas belajar tambahan di sekolah dan konseling akademik."
            )
        if not recommendations:
            recommendations.append(
                "Performa akademik siswa sudah sangat baik dan melampaui standar kelulusan di seluruh mata pelajaran. "
                "Direkomendasikan program pengayaan (enrichment) atau peer-tutoring."
            )

        return {
            "student": student,
            "cohort": cohort_summary,
            "percentile": percentile,
            "diff_math": diff_math,
            "diff_reading": diff_reading,
            "diff_writing": diff_writing,
            "diff_overall": diff_overall,
            "recommendations": recommendations,
        }
