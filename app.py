"""
Aplikasi Prototipe Website Flask — UTS Rekayasa Perangkat Lunak (IF119)
Judul Proyek: EduMetrics — Sistem Analitik & Pemantauan Performa Akademik Siswa Berbasis Data
Dataset: Students Performance in Exams (Kaggle, 1.000 baris data)
"""

import csv
import io
import math
from typing import Optional
from flask import Flask, Response, abort, jsonify, render_template, request
from services.data_service import StudentDataService

app = Flask(__name__)
data_service = StudentDataService()


@app.context_processor
def inject_dataset_meta():
    """Menyuntikkan jumlah baris dataset secara real-time ke seluruh template (termasuk sidebar)."""
    return {"total_dataset_count": len(data_service.get_all_students())}


def _parse_float(val: Optional[str]) -> Optional[float]:
    if val is None or val.strip() == "":
        return None
    try:
        parsed = float(val)
        return max(0.0, min(100.0, parsed))
    except ValueError:
        return None


def _build_page_numbers(current_page: int, total_pages: int) -> list:
    """Menghasilkan daftar nomor halaman dengan elipsis (...) untuk navigasi paginasi."""
    if total_pages <= 7:
        return list(range(1, total_pages + 1))
    pages = [1]
    start = max(2, current_page - 2)
    end = min(total_pages - 1, current_page + 2)
    if start > 2:
        pages.append("...")
    pages.extend(range(start, end + 1))
    if end < total_pages - 1:
        pages.append("...")
    pages.append(total_pages)
    return pages


@app.route("/")
def index():
    """Halaman Utama (Dashboard Analitik & Ringkasan Eksekutif)."""
    summary = data_service.compute_summary()
    prep_comparison = data_service.compute_group_comparison("test_prep", ["completed", "none"])
    lunch_comparison = data_service.compute_group_comparison("lunch", ["standard", "free/reduced"])
    edu_comparison = data_service.compute_group_comparison(
        "parental_education",
        data_service.get_filter_options()["parental_educations"],
    )

    # Top 5 siswa berprestasi & 5 siswa prioritas intervensi
    top_students = data_service.query_students(sort_by="avg_score", sort_dir="desc")[:5]
    priority_students = data_service.query_students(
        status="Perlu Intervensi", sort_by="avg_score", sort_dir="asc"
    )[:5]

    return render_template(
        "index.html",
        summary=summary,
        prep_comparison=prep_comparison,
        lunch_comparison=lunch_comparison,
        edu_comparison=edu_comparison,
        top_students=top_students,
        priority_students=priority_students,
        active_page="dashboard",
    )


@app.route("/students")
def students_list():
    """Halaman Eksplorasi Data Siswa: Pencarian, Multi-Filter, Pengurutan, dan Ringkasan Dinamis."""
    search = request.args.get("search", "").strip()
    gender = request.args.get("gender", "").strip()
    race_ethnicity = request.args.get("race_ethnicity", "").strip()
    parental_education = request.args.get("parental_education", "").strip()
    lunch = request.args.get("lunch", "").strip()
    test_prep = request.args.get("test_prep", "").strip()
    grade = request.args.get("grade", "").strip()
    status = request.args.get("status", "").strip()
    min_avg = _parse_float(request.args.get("min_avg"))
    max_avg = _parse_float(request.args.get("max_avg"))
    sort_by = request.args.get("sort_by", "idx").strip()
    sort_dir = request.args.get("sort_dir", "asc").strip()

    try:
        page = max(1, int(request.args.get("page", "1")))
    except ValueError:
        page = 1

    try:
        per_page = max(10, min(100, int(request.args.get("per_page", "20"))))
    except ValueError:
        per_page = 20

    filtered_students = data_service.query_students(
        search=search,
        gender=gender,
        race_ethnicity=race_ethnicity,
        parental_education=parental_education,
        lunch=lunch,
        test_prep=test_prep,
        grade=grade,
        status=status,
        min_avg=min_avg,
        max_avg=max_avg,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )

    filtered_summary = data_service.compute_summary(filtered_students)
    total_items = len(filtered_students)
    total_pages = max(1, math.ceil(total_items / per_page))
    page = min(page, total_pages)
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_students = filtered_students[start_idx:end_idx]

    filters = {
        "search": search,
        "gender": gender,
        "race_ethnicity": race_ethnicity,
        "parental_education": parental_education,
        "lunch": lunch,
        "test_prep": test_prep,
        "grade": grade,
        "status": status,
        "min_avg": "" if min_avg is None else min_avg,
        "max_avg": "" if max_avg is None else max_avg,
        "sort_by": sort_by,
        "sort_dir": sort_dir,
        "per_page": per_page,
    }

    return render_template(
        "students.html",
        students=paginated_students,
        filtered_summary=filtered_summary,
        filter_options=data_service.get_filter_options(),
        filters=filters,
        page=page,
        total_pages=total_pages,
        page_numbers=_build_page_numbers(page, total_pages),
        total_items=total_items,
        start_num=start_idx + 1 if total_items > 0 else 0,
        end_num=min(end_idx, total_items),
        active_page="students",
    )


@app.route("/student/<int:student_idx>")
def student_detail(student_idx: int):
    """Halaman Detail Profil Siswa, Perbandingan Kohort, dan Rekomendasi Intervensi."""
    analysis = data_service.get_student_analysis(student_idx)
    if not analysis:
        abort(404, description=f"Data siswa dengan ID indeks {student_idx} tidak ditemukan.")

    return render_template(
        "student_detail.html",
        analysis=analysis,
        student=analysis["student"],
        cohort=analysis["cohort"],
        active_page="students",
    )


@app.route("/interventions")
def interventions_page():
    """Halaman Khusus Prioritas Intervensi & Pemetaan Klinik Remedial Siswa Berisiko."""
    tier_filter = request.args.get("tier", "").strip()
    subject_filter = request.args.get("weakest_subject", "").strip()
    prep_filter = request.args.get("test_prep", "").strip()

    all_interventions = data_service.query_students(
        status="Perlu Intervensi",
        sort_by="avg_score",
        sort_dir="asc",
    )

    # Klasifikasi tingkat urgensi (Kritis < 45, Siaga 45-54.99, Pantauan >= 55)
    enriched = []
    tier_counts = {"Kritis": 0, "Siaga": 0, "Pantauan": 0}
    subject_counts = {"Matematika": 0, "Membaca (Reading)": 0, "Menulis (Writing)": 0}
    no_prep_count = 0

    for s in all_interventions:
        if s["avg_score"] < 45.0:
            tier = "Kritis"
            action = "Klinik Intensif 3 Mapel & Pendampingan Wali Kelas"
        elif s["avg_score"] < 55.0:
            tier = "Siaga"
            action = f"Kelas Remedial Terfokus ({s['weakest_subject']})"
        else:
            tier = "Pantauan"
            action = f"Bimbingan Perbaikan Nilai {s['weakest_subject']} (< 50)"

        tier_counts[tier] += 1
        subject_counts[s["weakest_subject"]] = subject_counts.get(s["weakest_subject"], 0) + 1
        if s["test_prep"] == "none":
            no_prep_count += 1

        item = dict(s)
        item["urgency_tier"] = tier
        item["recommended_action"] = action
        enriched.append(item)

    filtered = enriched
    if tier_filter:
        filtered = [x for x in filtered if x["urgency_tier"] == tier_filter]
    if subject_filter:
        filtered = [x for x in filtered if x["weakest_subject"] == subject_filter]
    if prep_filter:
        filtered = [x for x in filtered if x["test_prep"] == prep_filter]

    for rank_idx, item in enumerate(filtered, start=1):
        item["rank"] = rank_idx

    try:
        page = max(1, int(request.args.get("page", "1")))
    except ValueError:
        page = 1
    per_page = 20
    total_filtered = len(filtered)
    total_pages = max(1, math.ceil(total_filtered / per_page))
    page = min(page, total_pages)
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paginated_filtered = filtered[start_idx:end_idx]

    return render_template(
        "interventions.html",
        students=paginated_filtered,
        total_interventions=len(all_interventions),
        filtered_count=total_filtered,
        tier_counts=tier_counts,
        subject_counts=subject_counts,
        no_prep_count=no_prep_count,
        no_prep_pct=round((no_prep_count / len(all_interventions)) * 100, 1) if all_interventions else 0.0,
        filters={
            "tier": tier_filter,
            "weakest_subject": subject_filter,
            "test_prep": prep_filter,
        },
        page=page,
        total_pages=total_pages,
        page_numbers=_build_page_numbers(page, total_pages),
        start_num=start_idx + 1 if total_filtered > 0 else 0,
        end_num=min(end_idx, total_filtered),
        active_page="interventions",
    )


@app.route("/analytics")
def analytics_page():
    """Halaman Analisis Komparatif Faktor Sosial-Ekonomi & Akademik."""
    summary = data_service.compute_summary()
    by_prep = data_service.compute_group_comparison("test_prep", ["completed", "none"])
    by_lunch = data_service.compute_group_comparison("lunch", ["standard", "free/reduced"])
    by_edu = data_service.compute_group_comparison(
        "parental_education",
        data_service.get_filter_options()["parental_educations"],
    )
    by_gender = data_service.compute_group_comparison("gender", ["female", "male"])
    by_race = data_service.compute_group_comparison(
        "race_ethnicity",
        data_service.get_filter_options()["races"],
    )

    return render_template(
        "analytics.html",
        summary=summary,
        by_prep=by_prep,
        by_lunch=by_lunch,
        by_edu=by_edu,
        by_gender=by_gender,
        by_race=by_race,
        active_page="analytics",
    )


@app.route("/rpl-docs")
def rpl_docs():
    """Halaman Dokumentasi Rekayasa Perangkat Lunak (SRS, Model Proses, Risiko, Pengujian)."""
    summary = data_service.compute_summary()
    return render_template(
        "rpl_docs.html",
        summary=summary,
        active_page="rpl_docs",
    )


@app.route("/api/students/export")
def export_students_csv():
    """Endpoint untuk mengunduh hasil filter data siswa dalam format CSV."""
    search = request.args.get("search", "").strip()
    gender = request.args.get("gender", "").strip()
    race_ethnicity = request.args.get("race_ethnicity", "").strip()
    parental_education = request.args.get("parental_education", "").strip()
    lunch = request.args.get("lunch", "").strip()
    test_prep = request.args.get("test_prep", "").strip()
    grade = request.args.get("grade", "").strip()
    status = request.args.get("status", "").strip()
    min_avg = _parse_float(request.args.get("min_avg"))
    max_avg = _parse_float(request.args.get("max_avg"))
    sort_by = request.args.get("sort_by", "idx").strip()
    sort_dir = request.args.get("sort_dir", "asc").strip()

    filtered = data_service.query_students(
        search=search,
        gender=gender,
        race_ethnicity=race_ethnicity,
        parental_education=parental_education,
        lunch=lunch,
        test_prep=test_prep,
        grade=grade,
        status=status,
        min_avg=min_avg,
        max_avg=max_avg,
        sort_by=sort_by,
        sort_dir=sort_dir,
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "student_id",
            "gender",
            "race_ethnicity",
            "parental_education",
            "lunch",
            "test_prep",
            "math_score",
            "reading_score",
            "writing_score",
            "avg_score",
            "grade",
            "status",
            "weakest_subject",
        ]
    )
    for s in filtered:
        writer.writerow(
            [
                s["student_id"],
                s["gender"],
                s["race_ethnicity"],
                s["parental_education"],
                s["lunch"],
                s["test_prep"],
                s["math_score"],
                s["reading_score"],
                s["writing_score"],
                s["avg_score"],
                s["grade"],
                s["status"],
                s["weakest_subject"],
            ]
        )

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=edumetrics_filtered_students.csv"},
    )


@app.route("/api/summary")
def api_summary():
    """Endpoint JSON untuk verifikasi otomatis dan integrasi data."""
    summary = data_service.compute_summary()
    return jsonify({"status": "ok", "dataset": "StudentsPerformance.csv", "summary": summary})


@app.errorhandler(404)
def page_not_found(err):
    return (
        render_template(
            "404.html",
            error_message=str(err),
            active_page="",
        ),
        404,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
