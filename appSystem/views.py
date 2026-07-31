import json
from openpyxl import load_workbook
from pymongo import MongoClient
from bson.codec_options import CodecOptions
from datetime import timezone as dt_timezone
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from datetime import datetime
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt

# Kết nối MongoDB
# client = MongoClient("mongodb://localhost:27017")
import os

client = MongoClient(
    os.environ["MONGO_URI"]
)
# Chọn Database
db = client["StudentDB"].with_options(
    codec_options=CodecOptions(tz_aware=True, tzinfo=dt_timezone.utc)
)

# Chọn Collection
students = db["students"]
attendance = db["attendance"]
classes = db["classes"]
enrollments = db["enrollments"]
homeworks = db["homeworks"]
questions = db["questions"]
submissions = db["submissions"]


def scanner(request):
    return render(request, "scanner.html")


def home(request):
    today = timezone.localdate().isoformat()  # gán today là thời gian trong django

    # Tổng số sinh viên
    total_students = students.count_documents({})

    # Số sinh viên đã điểm danh hôm nay
    total_attendance = attendance.count_documents({
        "date": today
    })

    # Số sinh viên vắng
    absent = total_students - total_attendance

    context = {
        "total_students": total_students,
        "total_attendance": total_attendance,
        "present": total_attendance,
        "absent": absent,
    }

    return render(request, "home.html", context)  # cách 1 để viết context


def home(request):
    today = timezone.localdate().isoformat()

    total_students = students.count_documents({})

    present_students = attendance.distinct(

        "student_id",

        {

            "date": today

        }

    )

    total_attendance = len(present_students)

    absent = total_students - total_attendance

    context = {

        "total_students": total_students,

        "total_attendance": total_attendance,

        "present": total_attendance,

        "absent": absent,

    }

    return render(

        request,

        "home.html",

        context

    )


def liststudents(request):
    search = request.GET.get("search", "").strip()
    class_code = request.GET.get("class_code", "").strip()

    class_list = list(classes.find())

    query = {}

    if class_code:
        query["class_code"] = class_code

    if search:

        search_query = {
            "$or": [
                {
                    "student_id": {
                        "$regex": search,
                        "$options": "i"
                    }
                },
                {
                    "name": {
                        "$regex": search,
                        "$options": "i"
                    }
                }
            ]
        }

        if query:
            query = {
                "$and": [
                    query,
                    search_query
                ]
            }
        else:
            query = search_query

    student_list = students.find(query)

    return render(
        request,
        "list-students.html",
        {
            "students": student_list,
            "classes": class_list,
            "selected_class": class_code,
            "search": search
        }
    )


def import_students(request):
    class_list = list(classes.find())

    if request.method == "POST":

        excel_file = request.FILES["excel_file"]

        workbook = load_workbook(excel_file)
        sheet = workbook.active

        class_code = request.POST.get("class_code")

        for row in sheet.iter_rows(min_row=2, values_only=True):

            student_id = str(row[0]).strip()
            name = row[1]
            class_name = str(row[2]).strip()  # Cột lớp trong Excel

            exist = students.find_one({
                "student_id": student_id
            })

            if exist is None:
                students.insert_one({

                    "student_id": student_id,
                    "name": name,
                    "class_name": class_name,
                    "class_code": class_code,
                })

    return render(
        request,
        "import-students.html",
        {
            "classes": class_list
        }
    )


# def history(request):
#     history_list = list(attendance.find())
#
#     print("===== HISTORY =====")
#     print(len(history_list))
#
#     for item in history_list:
#         print(item)
#
#     history_list.sort(
#         key=lambda x: x["check_in"],
#         reverse=True
#     )
#
#     for item in history_list:
#         item["check_in"] = timezone.localtime(item["check_in"])
#
#     return render(
#         request,
#         "history.html",
#         {
#             "history_list": history_list
#         }
#     )
def history(request):
    from_date = request.GET.get("from_date", "")
    to_date = request.GET.get("to_date", "")

    query = {}

    if from_date and to_date:
        start = datetime.strptime(
            from_date,
            "%Y-%m-%d"
        )

        end = datetime.strptime(
            to_date,
            "%Y-%m-%d"
        ).replace(
            hour=23,
            minute=59,
            second=59
        )

        query["check_in"] = {

            "$gte": start,

            "$lte": end

        }

    history_list = list(

        attendance.find(query).sort(

            "check_in",

            -1

        )

    )

    for item in history_list:
        item["check_in"] = timezone.localtime(

            item["check_in"]

        )

    return render(

        request,

        "history.html",

        {

            "history_list": history_list,

            "from_date": from_date,

            "to_date": to_date

        }

    )

def get_client_ip(request):

    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")

    if forwarded:
        ip = forwarded.split(",")[0]
    else:
        ip = request.META.get("REMOTE_ADDR")

    return ip


def receive_qr(request):
    ip = get_client_ip(request)

    print("CLIENT IP =", ip)

    if ip not in settings.ALLOWED_IPS:
        return JsonResponse({

            "success": False,

            "message": "Bạn không ở trong khu vực được phép."

        })
    if request.method == "POST":

        student_id = request.body.decode().strip()

        student = students.find_one({

            "student_id": student_id

        })

        if student is None:
            return JsonResponse({

                "success": False,

                "message": "Không tìm thấy sinh viên"

            })

        request.session["student_id"] = student["student_id"]

        request.session["class_name"] = student["class_name"]

        return JsonResponse({

            "success": True,

            "redirect": "/homeworks/"

        })

    return JsonResponse({

        "success": False

    })


def exam(request, homework_id):
    # =========================
    # Kiểm tra sinh viên
    # =========================

    student_id = request.session.get("student_id")

    if not student_id:
        return redirect("scanner")

    student = students.find_one({
        "student_id": student_id
    })

    if not student:
        return redirect("scanner")

    # =========================
    # Lấy bài tập
    # =========================

    homework = homeworks.find_one({
        "homework_id": homework_id
    })

    if not homework:
        return redirect("homeworks")

    # =========================
    # Lấy câu hỏi
    # =========================

    question_list = list(
        questions.find(
            {
                "homework_id": homework_id
            }
        ).sort("question_no", 1)
    )

    # =========================
    # Hiển thị đề
    # =========================

    if request.method != "POST":
        return render(
            request,
            "exam.html",
            {
                "homework": homework,
                "questions": question_list
            }
        )

    # =========================
    # Kiểm tra đã nộp chưa
    # =========================

    exist_submit = submissions.find_one({

        "student_id": student_id,

        "homework_id": homework_id

    })

    if exist_submit:
        return render(

            request,

            "result.html",

            {

                "message": "Bạn đã làm bài này rồi.",

                "score": exist_submit["score"],

                "correct": exist_submit["correct"],

                "total": exist_submit["total"]

            }

        )

    # =========================
    # Chấm điểm
    # =========================

    correct = 0

    answers = {}

    total = len(question_list)

    for q in question_list:

        key = f"q{q['question_no']}"

        choose = request.POST.get(key)

        print("KEY =", key)
        print("POST =", request.POST.get(key))

        answer = q["answer"]
        answers[str(q["question_no"])] = choose

        print("ANSWER =", answer)

        if choose == answer:
            correct += 1

    score = round(correct * 10 / total, 2)

    # =========================
    # Lưu bài làm
    # =========================

    submissions.insert_one({

        "student_id": student_id,

        "homework_id": homework_id,

        "score": score,

        "correct": correct,

        "total": total,

        "answers": answers,

        "submit_time": timezone.now()

    })

    # =========================
    # Lưu điểm danh
    # =========================

    today = timezone.localdate().isoformat()

    exist = attendance.find_one({

        "student_id": student_id,

        "date": today

    })

    if exist is None:
        attendance.insert_one({

            "student_id": student["student_id"],

            "name": student["name"],

            "date": today,

            "check_in": timezone.now()

        })

        students.update_one(

            {

                "student_id": student_id

            },

            {

                "$inc": {

                    "attendance_count": 1

                }

            }

        )

    return render(

        request,

        "result.html",

        {

            "score": score,

            "correct": correct,

            "total": total

        }

    )


def add_student(request):
    class_list = list(classes.find())
    if request.method == "POST":

        student_id = request.POST.get("student_id").strip()
        name = request.POST.get("name").strip()
        class_code = request.POST.get("class_code")
        exist = students.find_one({
            "student_id": student_id
        })

        if exist:
            return render(
                request,
                "add-student.html",
                {
                    "message": "Mã sinh viên đã tồn tại!",
                    "classes": class_list,
                }
            )

        students.insert_one({
            "student_id": student_id,
            "name": name,
            "attendance_count": 0
        })
        enrollments.insert_one({

            "student_id": student_id,

            "class_code": class_code

        })

        return redirect("list-students")

    return render(
        request,
        "add-student.html",
        {
            "classes": class_list,
        }
    )


def homework_list(request):
    student_id = request.session.get("student_id")

    if student_id is None:
        return redirect("scanner")

    student = students.find_one({

        "student_id": student_id

    })

    homework_list = list(

        homeworks.find({

            "status": True,

            "classes": student["class_name"]

        })

    )

    return render(

        request,

        "homework-list.html",

        {

            "student": student,

            "homeworks": homework_list

        }

    )


def edit_student(request, student_id):
    student = students.find_one({
        "student_id": student_id
    })

    if student is None:
        return redirect("list-students")

    if request.method == "POST":
        name = request.POST.get("name").strip()
        attendance_count = int(request.POST.get("attendance_count"))

        students.update_one(

            {
                "student_id": student_id
            },

            {
                "$set": {
                    "name": name,
                    "attendance_count": attendance_count

                }
            }

        )

        return redirect("list-students")

    return render(
        request,
        "edit-student.html",
        {
            "student": student
        }
    )


def delete_student(request, student_id):
    students.delete_one({
        "student_id": student_id
    })
    attendance.delete_many({
        "student_id": student_id
    })
    return redirect("list-students")


def homework_test(request):
    return render(
        request,
        "homework_test.html"
    )


def profile(request):
    student_id = request.session.get("student_id")

    if student_id is None:
        return redirect("scanner")

    student = students.find_one({

        "student_id": student_id

    })

    history = list(

        submissions.find({

            "student_id": student_id

        }).sort(

            "submit_time",

            -1

        )

    )

    return render(

        request,

        "profile.html",

        {

            "student": student,

            "history": history

        }

    )


def submission_detail(request, homework_id):
    student_id = request.session.get("student_id")

    if student_id is None:
        return redirect("scanner")

    submission = submissions.find_one({

        "student_id": student_id,

        "homework_id": homework_id

    })

    if submission is None:
        return redirect("profile")

    question_list = list(

        questions.find({

            "homework_id": homework_id

        }).sort(

            "question_no",

            1

        )

    )

    answers = submission.get(

        "answers",

        {}

    )

    for q in question_list:
        student_answer = answers.get(

            str(q["question_no"]),

            ""

        )

        q["student_answer"] = student_answer

        q["is_correct"] = (

                student_answer == q["answer"]

        )

    return render(

        request,

        "submission_detail.html",

        {

            "submission": submission,

            "questions": question_list

        }

    )
