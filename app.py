from flask import Flask, request, jsonify
from flask_cors import CORS
from agents.hint_agent import HintAgent
from agents.recommendation_agent import RecommendationAgent
from agents.question_agent import QuestionAgent
import mysql.connector
import os
import re
import uuid
import pdfplumber
import docx
import time
import traceback
import random


def calculate_level(answered,correct,current_level):

    if answered==0:
        return current_level

    accuracy=(correct/answered)*100

    if current_level=="easy":
        if answered>=10 and accuracy>=80:
            return "medium"
        return "easy"

    if current_level=="medium":
        if answered>=20 and accuracy>=80:
            return "hard"
        if accuracy<50:
            return "easy"
        return "medium"

    if current_level=="hard":
        if accuracy<60:
            return "medium"
        return "hard"

    return current_level


app = Flask(__name__)
CORS(
    app,
    origins=["http://localhost:5173"],
    supports_credentials=True
)
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "5#sQ&dBL!ra@37",
    "database": "adaptive_quiz",
    "autocommit": True
}


def get_db():
    return mysql.connector.connect(**DB_CONFIG)


@app.route("/register", methods=["POST"])
def register():
    try:
        data = request.get_json()

        fullname = data.get("fullname")
        dob = data.get("dob")
        userid = data.get("userid")
        email = data.get("email")
        address = data.get("address")
        phone = data.get("phone")
        password = data.get("password")

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("SELECT id FROM users WHERE username=%s",(userid,))

        if cursor.fetchone():
            cursor.close()
            db.close()
            return jsonify({
                "success": False,
                "message": "Username already exists."
            })

        cursor.execute("""INSERT INTO users (fullname,dob,username,email,password,address,phone)
            VALUES(%s,%s,%s,%s,%s,%s,%s)""",(fullname, dob, userid, email, password, address, phone))

        db.commit()
        cursor.close()
        db.close()

        return jsonify({
            "success": True
        })

    except Exception as e:
        print(e)
        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route("/login", methods=["POST"])
def login():
    try:
        data = request.get_json()
        userid = data.get("userid")
        password = data.get("password")
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""SELECT * FROM users WHERE username=%s AND password=%s""",(userid,password))
        user = cursor.fetchone()

        if not user:
            cursor.close()
            db.close()
            return jsonify({
                "success":False,
                "message":"Invalid credentials"
            })

        cursor.close()
        db.close()

        return jsonify({
            "success":True,
            "user":{
                "id":user["id"],
                "fullname":user["fullname"],
                "dob":str(user["dob"]),
                "username":user["username"],
                "email":user["email"],
                "address":user["address"],
                "phone":user["phone"]
            }
        })

    except Exception as e:
        print(e)
        return jsonify({
            "success":False,
            "message":str(e)
        })


def extract_text(filepath):
    """
    Extract clean text from PDF, DOCX or TXT.
    """
    ext = os.path.splitext(filepath)[1].lower()

    text = ""

    try:
        if ext == ".pdf":
            with pdfplumber.open(filepath) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"

        elif ext == ".docx":
            document = docx.Document(filepath)
            for para in document.paragraphs:
                if para.text.strip():
                    text += para.text + "\n"

        elif ext == ".txt":
            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read()

        text = re.sub(r'\n+', '\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'Page \d+', '', text, flags=re.I)
        text = re.sub(r'\d+\s*$', '', text)
        return text.strip()

    except Exception as e:
        print("TEXT EXTRACTION ERROR :", e)
        return ""


@app.route("/upload_doc",methods=["POST"])
def upload_doc():
    try:
        file=request.files.get("file")
        user_id=request.form.get("user_id")
        subject=request.form.get("subject")

        if not file:
            return jsonify({"success":False,"message":"Please choose a document."})

        if not subject:
            return jsonify({"success":False,"message":"Enter subject name."})

        db=get_db()
        cursor=db.cursor(dictionary=True)

        cursor.execute("SELECT id FROM subjects WHERE user_id=%s AND name=%s",(user_id,subject))
        row=cursor.fetchone()

        if row:
            subject_id=row["id"]
        else:
            cursor.execute("INSERT INTO subjects(user_id,name) VALUES(%s,%s)",(user_id,subject))
            db.commit()
            subject_id=cursor.lastrowid

        cursor.execute("""
        SELECT COUNT(*) total
        FROM quiz_sessions
        WHERE user_id=%s
        AND subject_id=%s
        """,(user_id,subject_id))

        quiz_number=cursor.fetchone()["total"]+1
        session_id=str(uuid.uuid4())

        cursor.execute("""
        INSERT INTO quiz_sessions(user_id,subject_id,session_id,quiz_number,level,score,total,correct,wrong,created_at)
        VALUES(%s,%s,%s,%s,%s,0,0,0,0,NOW())
        """,(user_id,subject_id,session_id,quiz_number,"easy"))
        db.commit()

        filepath=os.path.join(app.config["UPLOAD_FOLDER"],file.filename)
        file.save(filepath)

        text=extract_text(filepath)

        if not text:
            cursor.close()
            db.close()
            return jsonify({"success":False,"message":"Could not extract text."})

        print("="*70)
        print("Generating AI Questions...")
        print("="*70)

        start=time.time()
        
        mcqs = QuestionAgent.generate(text)

        print("Gemini Time :",round(time.time()-start,2),"seconds")

        if not mcqs:
            cursor.execute("DELETE FROM quiz_sessions WHERE session_id=%s",(session_id,))
            db.commit()
            cursor.close()
            db.close()
            return jsonify({"success":False,"message":"AI could not generate questions."})

        values=[]

        for mcq in mcqs:
            cursor.execute("""
            SELECT id 
            FROM items 
            WHERE question=%s AND session_id=%s""",(mcq["question"],session_id))

            if cursor.fetchone():
                continue

            values.append((
                session_id,
                mcq["topic"],
                mcq["question"],
                mcq["option_a"],
                mcq["option_b"],
                mcq["option_c"],
                mcq["option_d"],
                mcq["correct_option"],
                mcq["explanation"],
                subject_id,
                mcq.get("difficulty", "easy"),
                mcq.get("difficulty_reason", ""),
                mcq.get("difficulty_confidence", 95)
            ))

        generated_questions = len(mcqs)
        count = len(values)

        if values:
            cursor.executemany("""
            INSERT INTO items
            (session_id,topic,question,option_a,option_b,option_c,option_d,correct_option,explanation,subject_id,difficulty,
            difficulty_reason,difficulty_confidence)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, values)

        db.commit()

        cursor.execute("""
        UPDATE quiz_sessions
        SET total=%s
        WHERE session_id=%s
        """, (generated_questions, session_id))

        db.commit()

        if count==0:
            cursor.execute("DELETE FROM quiz_sessions WHERE session_id=%s",(session_id,))
            db.commit()
            cursor.close()
            db.close()
            return jsonify({"success":False,"message":"No valid questions generated."})

        print("="*70)
        print("Subject :",subject)
        print("Quiz Number :",quiz_number)
        print("Questions Generated :",count)
        print("="*70)

        cursor.close()
        db.close()

        return jsonify({
            "success":True,
            "message":f"{count} Questions Generated Successfully",
            "questions":count,
            "subject_id":subject_id,
            "session_id":session_id,
            "quiz_number":quiz_number
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            "success":False,
            "message":str(e)
        })


@app.route("/submit_answer",methods=["POST"])
def submit_answer():

    try:
        data=request.get_json(force=True)
        user_id=data.get("user_id")
        item_id=data.get("item_id")
        response=data.get("response")
        session_id=data.get("session_id")

        db=get_db()
        cursor=db.cursor(dictionary=True)

        cursor.execute("""
        SELECT correct_option,explanation,difficulty,subject_id
        FROM items
        WHERE id=%s
        """,(item_id,))

        row=cursor.fetchone()

        if not row:
            cursor.close()
            db.close()

            return jsonify({
                "success":False,
                "message":"Question not found"
            })

        correct_option=row["correct_option"]
        explanation=row["explanation"]
        current_level=row["difficulty"]
        is_correct=1 if response==correct_option else 0

        cursor.execute("""
        INSERT INTO attempts (user_id,item_id,response_text,is_correct,session_id)
        VALUES(%s,%s,%s,%s,%s)
        """,(user_id,item_id,response,is_correct,session_id))

        db.commit()

        cursor.execute("""
        SELECT COUNT(*) total,SUM(is_correct) correct
        FROM attempts
        WHERE session_id=%s
        """,(session_id,))

        stats=cursor.fetchone()
        answered=stats["total"] or 0
        correct=stats["correct"] or 0
        wrong=answered-correct

        accuracy=0

        if answered>0:
            accuracy=round((correct/answered)*100)

        new_level=calculate_level(answered,correct, current_level)

        cursor.execute("""
        SELECT total
        FROM quiz_sessions
        WHERE session_id=%s
        """,(session_id,))

        total_questions=cursor.fetchone()["total"]

        cursor.execute("""
        UPDATE quiz_sessions
        SET correct=%s,wrong=%s, score=%s,level=%s
        WHERE session_id=%s
        """,(correct,wrong, accuracy,new_level, session_id))

        db.commit()
        cursor.close()
        db.close()

        return jsonify({
            "success":True,
            "correct":is_correct,
            "correct_option":correct_option,
            "explanation":explanation,
            "level":new_level,
            "score":accuracy,
            "answered":answered,
            "total":total_questions,
            "available":total_questions
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route("/get_history_quizzes")
def get_history_quizzes():

    try:
        user_id=request.args.get("user_id")
        subject_id=request.args.get("subject_id")
        db=get_db()
        cursor=db.cursor(dictionary=True)

        cursor.execute("""
            SELECT session_id,quiz_number
            FROM quiz_sessions
            WHERE user_id=%s AND subject_id=%s AND ended_at IS NOT NULL
            ORDER BY quiz_number
        """,(user_id,subject_id))

        quizzes=cursor.fetchall()
        cursor.close()
        db.close()
        return jsonify(quizzes)

    except Exception as e:
        print(e)
        return jsonify([])


@app.route("/get_quiz_review")
def get_quiz_review():

    try:
        session_id = request.args.get("session_id")
        offset = int(request.args.get("offset",0))
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
        SELECT
            i.question,
            i.option_a,
            i.option_b,
            i.option_c,
            i.option_d,
            i.correct_option,
            i.explanation,
            a.response_text,
            a.is_correct
        FROM attempts a
        JOIN items i
        ON a.item_id=i.id
        WHERE a.session_id=%s
        ORDER BY a.id
        LIMIT 10 OFFSET %s
        """,(session_id,offset))

        questions=cursor.fetchall()

        cursor.execute("""
        SELECT COUNT(*) total
        FROM attempts
        WHERE session_id=%s
        """,(session_id,))

        total=cursor.fetchone()["total"]
        cursor.close()
        db.close()

        return jsonify({
            "success":True,
            "questions":questions,
            "has_more":offset+10<total
        })

    except Exception as e:
        return jsonify({
            "success":False,
            "message":str(e)
        })


@app.route("/get_history_summary")
def get_history_summary():

    try:
        session_id=request.args.get("session_id")
        db=get_db()
        cursor=db.cursor(dictionary=True)

        cursor.execute("""
        SELECT total,correct, wrong
        FROM quiz_sessions
        WHERE session_id=%s
        """,(session_id,))

        row=cursor.fetchone()

        total=row["total"] or 0
        correct=row["correct"] or 0
        wrong=row["wrong"] or 0

        cursor.execute("""
        SELECT COUNT(*) total
        FROM attempts
        WHERE session_id=%s
        """,(session_id,))

        attempted=cursor.fetchone()["total"]
        unattempted=max(total-attempted,0)

        cursor.close()
        db.close()

        return jsonify({
            "total":total,
            "attempted":attempted,
            "correct":correct,
            "wrong":wrong,
            "unattempted":unattempted
        })

    except Exception as e:
        print(e)
        return jsonify({})


@app.route("/get_subjects")
def get_subjects():

    try:
        user_id = request.args.get("user_id")

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                s.id,
                s.name,
                COUNT(q.session_id) AS quizzes
            FROM subjects s
            LEFT JOIN quiz_sessions q
                ON s.id = q.subject_id
            WHERE s.user_id=%s
            GROUP BY s.id,s.name
            ORDER BY s.name
        """, (user_id,))

        subjects = cursor.fetchall()

        cursor.close()
        db.close()

        return jsonify(subjects)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify([])
    

@app.route("/get_subject_quizzes")
def get_subject_quizzes():

    try:
        subject_id = request.args.get("subject_id")

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT session_id,quiz_number, score,DATE_FORMAT(created_at,'%d %b %Y') AS quiz_date
            FROM quiz_sessions
            WHERE subject_id=%s
            AND ended_at IS NOT NULL
            ORDER BY quiz_number
        """, (subject_id,))

        quizzes = cursor.fetchall()
        cursor.close()
        db.close()

        return jsonify(quizzes)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify([])


@app.route("/get_subject_summary")
def get_subject_summary():
    """
    Calculate performance directly from items and attempts.

    This keeps the recommendation meaningful even when Gemini is unavailable.
    """
    db = None
    cursor = None

    try:
        user_id = request.args.get("user_id")
        subject_id = request.args.get("subject_id")

        if not user_id or not subject_id:
            return jsonify({
                "success": False,
                "message": "user_id and subject_id are required."
            }), 400

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT session_id, quiz_number, score
            FROM quiz_sessions
            WHERE user_id=%s
              AND subject_id=%s
              AND ended_at IS NOT NULL
            ORDER BY quiz_number
        """, (user_id, subject_id))

        sessions = cursor.fetchall()

        if not sessions:
            return jsonify({
                "success": True,
                "quizzes": 0,
                "best_score": 0,
                "average_score": 0,
                "latest_score": 0,
                "total_questions": 0,
                "attempted": 0,
                "unattempted": 0,
                "correct": 0,
                "wrong": 0,
                "accuracy": 0,
                "strengths": "",
                "weaknesses": "",
                "not_attempted_topics": "",
                "recommendations": [],
                "history": []
            })

        session_ids = [row["session_id"] for row in sessions]
        placeholders = ",".join(["%s"] * len(session_ids))

        total_questions = 0
        attempted = 0
        correct = 0
        wrong = 0

        for session_id in session_ids:
            cursor.execute("""
                SELECT COUNT(*) AS total
                FROM items
                WHERE session_id=%s
            """, (session_id,))
            item_row = cursor.fetchone() or {}
            total_questions += int(item_row.get("total") or 0)

            cursor.execute("""
                SELECT
                    COUNT(DISTINCT item_id) AS attempted,
                    COUNT(DISTINCT CASE
                        WHEN is_correct=1 THEN item_id
                    END) AS correct,
                    COUNT(DISTINCT CASE
                        WHEN is_correct=0 THEN item_id
                    END) AS wrong
                FROM attempts
                WHERE session_id=%s
            """, (session_id,))
            attempt_row = cursor.fetchone() or {}

            attempted += int(attempt_row.get("attempted") or 0)
            correct += int(attempt_row.get("correct") or 0)
            wrong += int(attempt_row.get("wrong") or 0)

        unattempted = max(total_questions - attempted, 0)
        accuracy = round((correct / attempted) * 100, 2) if attempted else 0

        scores = [float(row["score"] or 0) for row in sessions]

        cursor.execute(f"""
            SELECT
                COALESCE(i.topic, 'General') AS topic,
                COUNT(DISTINCT i.id) AS total,
                COUNT(DISTINCT a.item_id) AS attempted,
                COUNT(DISTINCT CASE
                    WHEN a.is_correct=1 THEN i.id
                END) AS correct
            FROM items i
            LEFT JOIN attempts a
                ON a.item_id=i.id
               AND a.session_id=i.session_id
            WHERE i.session_id IN ({placeholders})
            GROUP BY COALESCE(i.topic, 'General')
            ORDER BY total DESC, topic ASC
        """, session_ids)

        topic_rows = cursor.fetchall()

        strengths = []
        weaknesses = []
        not_attempted_topics = []
        recommendations = []

        for row in topic_rows:
            topic = str(row.get("topic") or "General").strip()
            topic_total = int(row.get("total") or 0)
            topic_attempted = int(row.get("attempted") or 0)
            topic_correct = int(row.get("correct") or 0)

            if topic_total == 0:
                continue

            if topic_attempted == 0:
                not_attempted_topics.append(
                    f"{topic} — 0/{topic_total} attempted"
                )
                recommendations.append(
                    f"{topic}: You have not tested this topic yet. "
                    "Review it and attempt the unanswered questions."
                )
                continue

            topic_accuracy = round(
                (topic_correct / topic_attempted) * 100, 1
            )

            topic_text = (
                f"{topic} — {topic_accuracy:.0f}% "
                f"({topic_correct}/{topic_attempted})"
            )

            if topic_accuracy >= 80:
                strengths.append(topic_text)
                recommendations.append(
                    f"{topic}: Strong area — {topic_correct} of "
                    f"{topic_attempted} answers were correct. "
                    "Maintain this performance and try harder questions."
                )

            elif topic_accuracy >= 50:
                weaknesses.append(topic_text)
                recommendations.append(
                    f"{topic}: Needs improvement — {topic_correct} of "
                    f"{topic_attempted} answers were correct. "
                    "Review the concepts behind your wrong answers and "
                    "practise more questions on this topic."
                )

            else:
                weaknesses.append(topic_text)
                recommendations.append(
                    f"{topic}: Priority area — only {topic_correct} of "
                    f"{topic_attempted} answers were correct. "
                    "Revise the fundamentals, then practise basic questions "
                    "before moving to harder ones."
                )

        if not strengths:
            strengths.append(
                "No topic reached 80% accuracy yet. Keep practising "
                "to build stronger topic-level understanding."
            )

        if not weaknesses:
            weaknesses.append(
                "No topic is currently below 80% accuracy."
            )

        if not not_attempted_topics:
            not_attempted_topics.append(
                "All generated questions were attempted."
            )

        recommendations = list(dict.fromkeys(recommendations))

        history = [
            {
                "quiz_number": int(row["quiz_number"] or 0),
                "score": float(row["score"] or 0)
            }
            for row in sessions
        ]

        return jsonify({
            "success": True,
            "quizzes": len(sessions),
            "best_score": round(max(scores), 2) if scores else 0,
            "average_score": round(sum(scores) / len(scores), 2) if scores else 0,
            "latest_score": round(scores[-1], 2) if scores else 0,
            "total_questions": total_questions,
            "attempted": attempted,
            "unattempted": unattempted,
            "correct": correct,
            "wrong": wrong,
            "accuracy": accuracy,
            "strengths": "\n".join(strengths),
            "weaknesses": "\n".join(weaknesses),
            "not_attempted_topics": "\n".join(not_attempted_topics),
            "recommendations": recommendations,
            "history": history
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()


@app.route("/get_hint", methods=["POST"])
def get_hint():

    try:

        data = request.get_json(force=True)
        question = data.get("question")

        if not question:
            return jsonify({
                "success": False,
                "message": "Question is required."
            })

        try:
            hint = HintAgent.generate(question)
        except Exception as hint_error:
            print("Hint AI unavailable:", hint_error)
            hint = "Focus on the key concept in the question, recall its definition or purpose, and eliminate the options that do not match."

        return jsonify({
            "success": True,
            "hint": hint
        })

    except Exception as e:
        print(e)

        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route("/check_subject")
def check_subject():

    user_id=request.args.get("user_id")
    subject=request.args.get("subject")
    db=get_db()
    cursor=db.cursor()

    cursor.execute("""SELECT id FROM subjects WHERE user_id=%s AND name=%s""",(user_id,subject))
    row=cursor.fetchone()
    cursor.close()
    db.close()

    return jsonify({
        "exists":row is not None
    })


@app.route("/get_quote")
def get_quote():

    try:

        page = request.args.get("page")
        last_id = request.args.get("last_id")

        db = get_db()
        cursor = db.cursor(dictionary=True)

        if last_id:

            cursor.execute("""
            SELECT id,quote
            FROM page_quotes
            WHERE page_name=%s
            AND id<>%s
            ORDER BY RAND()
            LIMIT 1
            """,(page,last_id))

            row = cursor.fetchone()

            if not row:
                cursor.execute("""
                SELECT id,quote
                FROM page_quotes
                WHERE page_name=%s
                ORDER BY RAND()
                LIMIT 1
                """,(page,))

                row = cursor.fetchone()

        else:
            cursor.execute("""
            SELECT id,quote
            FROM page_quotes
            WHERE page_name=%s
            ORDER BY RAND()
            LIMIT 1
            """,(page,))

            row = cursor.fetchone()

        cursor.close()
        db.close()

        return jsonify({
            "success":True,
            "id":row["id"],
            "quote":row["quote"]
        })

    except Exception as e:

        print(e)

        return jsonify({
            "success":False
        })


@app.route("/get_quiz_report")
def get_quiz_report():

    try:

        session_id = request.args.get("session_id")

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
        SELECT
            s.name AS subject,
            q.quiz_number,
            q.total,
            q.correct,
            q.wrong,
            q.score,
            q.level,

            q.strengths,
            q.weaknesses,
            q.recommendations,

            DATE_FORMAT(q.created_at,'%d %b %Y') AS date,
            DATE_FORMAT(q.created_at,'%W') AS day,
            DATE_FORMAT(q.created_at,'%h:%i %p') AS start_time,
            DATE_FORMAT(q.ended_at,'%h:%i %p') AS end_time,

            TIMESTAMPDIFF(
                MINUTE,
                q.created_at,
                q.ended_at
            ) AS duration

        FROM quiz_sessions q
        JOIN subjects s
            ON s.id = q.subject_id

        WHERE q.session_id=%s
        """,(session_id,))

        report = cursor.fetchone()

        if not report:

            cursor.close()
            db.close()

            return jsonify({})

        cursor.execute("""
        SELECT COUNT(*) total
        FROM attempts
        WHERE session_id=%s
        """,(session_id,))

        attempted = cursor.fetchone()["total"]

        report["attempted"] = attempted
        report["unattempted"] = max(report["total"]-attempted,0)

        report["strengths"] = report["strengths"] or ""
        report["weaknesses"] = report["weaknesses"] or ""
        report["recommendations"] = report["recommendations"] or ""

        cursor.close()
        db.close()

        return jsonify(report)

    except Exception as e:
        import traceback
        traceback.print_exc()

        return jsonify({})


@app.route("/next_question")
def next_question():

    try:
        db=get_db()
        cursor=db.cursor(dictionary=True)

        session_id=request.args.get("session_id")

        cursor.execute("""
        SELECT level
        FROM quiz_sessions
        WHERE session_id=%s
        """,(session_id,))

        session=cursor.fetchone()

        if not session:
            cursor.close()
            db.close()
            return jsonify({
                "success":False,
                "message":"Session not found"
            })

        current_level=session["level"]

        cursor.execute("""
        SELECT *
        FROM items
        WHERE session_id=%s
        AND difficulty=%s
        AND id NOT IN
        (
            SELECT item_id
            FROM attempts
            WHERE session_id=%s
        )
        """,(session_id,current_level,session_id))

        questions=cursor.fetchall()

        if questions:
            question=random.choice(questions)
        else:
            question=None

        if not question:

            for level in ["easy","medium","hard"]:

                cursor.execute("""
                SELECT *
                FROM items
                WHERE session_id=%s
                AND difficulty=%s
                AND id NOT IN
                (SELECT item_id FROM attempts WHERE session_id=%s)
                """,(session_id,level,session_id))

                questions=cursor.fetchall()

                if questions:
                    question=random.choice(questions)
                    current_level=level
                    break

        cursor.close()
        db.close()

        if not question:
            return jsonify({
                "success":False,
                "finished":True,
                "message":"Quiz Completed"
            })

        return jsonify({
            "success":True,
            "question":question,
            "level":current_level
        })

    except Exception as e:
        print(e)
        return jsonify({
            "success":False,
            "message":str(e)
        })


@app.route("/get_score")
def get_score():

    try:
        session_id = request.args.get("session_id")
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT total,correct,wrong, score,level
            FROM quiz_sessions
            WHERE session_id=%s
        """,(session_id,))

        row = cursor.fetchone()
        cursor.close()
        db.close()

        if not row:
            return jsonify({
                "score":0,
                "correct":0,
                "wrong":0,
                "level":"easy"
            })
        return jsonify(row)

    except Exception as e:
        print(e)
        return jsonify({
            "score":0
        })
        

@app.route("/get_latest_result")
def get_latest_result():
    try:
        user_id = request.args.get("user_id")

        if not user_id:
            return jsonify({
                "success": False,
                "message": "User ID is required."
            })

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                q.id,
                q.session_id,
                s.name AS subject,
                q.quiz_number,
                q.total,
                q.correct,
                q.wrong,
                q.score,
                q.level,
                q.strengths,
                q.weaknesses,
                q.recommendations,
                q.ai_summary,
                q.next_level,
                DATE_FORMAT(q.created_at, '%d %b %Y') AS date,
                DATE_FORMAT(q.created_at, '%W') AS day,
                DATE_FORMAT(q.created_at, '%h:%i %p') AS start,
                DATE_FORMAT(q.ended_at, '%h:%i %p') AS end,
                TIMESTAMPDIFF(
                    MINUTE,
                    q.created_at,
                    q.ended_at
                ) AS duration
            FROM quiz_sessions q
            JOIN subjects s ON s.id = q.subject_id
            WHERE q.user_id = %s
              AND q.ended_at IS NOT NULL
            ORDER BY q.id DESC
            LIMIT 1
        """, (user_id,))

        row = cursor.fetchone()

        if not row:
            cursor.close()
            db.close()

            return jsonify({
                "success": False,
                "message": "No completed quiz found."
            })

        total = int(row["total"] or 0)
        correct = int(row["correct"] or 0)
        wrong = int(row["wrong"] or 0)

        attempted = correct + wrong
        unattempted = max(total - attempted, 0)

        accuracy = (
            round((correct / attempted) * 100, 2)
            if attempted > 0
            else 0
        )

        cursor.close()
        db.close()

        return jsonify({
            "success": True,
            "session_id": row["session_id"],
            "subject": row["subject"],
            "quiz_number": row["quiz_number"],
            "total": total,
            "attempted": attempted,
            "unattempted": unattempted,
            "correct": correct,
            "wrong": wrong,
            "score": accuracy,
            "level": row["level"],
            "date": row["date"],
            "day": row["day"],
            "start": row["start"],
            "end": row["end"],
            "duration": row["duration"],
            "strengths": row["strengths"],
            "weaknesses": row["weaknesses"],
            "recommendations": row["recommendations"],
            "ai_summary": row["ai_summary"],
            "next_level": row["next_level"]
        })

    except Exception as e:
        print("GET LATEST RESULT ERROR:", e)

        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route("/end_quiz", methods=["POST"])
def end_quiz():

    try:
        data = request.get_json()
        session_id = data["session_id"]

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT COUNT(*) AS total,
                   SUM(is_correct) AS correct
            FROM attempts
            WHERE session_id=%s
        """, (session_id,))

        stats = cursor.fetchone()

        total = stats["total"] or 0
        correct = stats["correct"] or 0
        wrong = total - correct
        score = 0

        if total > 0:
            score = round((correct / total) * 100, 2)

        cursor.execute("""
            SELECT level
            FROM quiz_sessions
            WHERE session_id=%s
        """, (session_id,))

        row = cursor.fetchone()
        level = row["level"]

        cursor.execute("""
            SELECT
                i.question,
                i.topic,
                i.difficulty,
                a.is_correct
            FROM attempts a
            JOIN items i
                ON a.item_id = i.id
            WHERE a.session_id=%s
        """, (session_id,))

        questions = cursor.fetchall()

        report = {
            "score": score,
            "correct": correct,
            "wrong": wrong,
            "total": total,
            "level": level,
            "questions": questions
        }

        try:
            ai = RecommendationAgent.generate(report)

            generic_text = " ".join(
                str(value).lower()
                for key in ("strengths", "weaknesses", "recommendations")
                for value in ai.get(key, [])
            )

            vague = (
                "you attempted the quiz and identified areas to improve",
                "several concepts need stronger understanding",
                "review the subject notes and retry the quiz"
            )

            if any(phrase in generic_text for phrase in vague):
                raise ValueError("AI returned generic recommendation text.")

        except Exception as ai_error:
            print("Recommendation AI unavailable:", ai_error)

            topic_stats = {}

            for q in questions:
                topic = str(q.get("topic") or "General").strip()

                if topic not in topic_stats:
                    topic_stats[topic] = {
                        "attempted": 0,
                        "correct": 0
                    }

                topic_stats[topic]["attempted"] += 1

                if q.get("is_correct"):
                    topic_stats[topic]["correct"] += 1

            strengths = []
            weaknesses = []
            recommendations = []

            for topic, values in topic_stats.items():
                attempted_topic = values["attempted"]
                correct_topic = values["correct"]

                if attempted_topic == 0:
                    continue

                topic_accuracy = round(
                    (correct_topic / attempted_topic) * 100, 1
                )

                topic_text = (
                    f"{topic} — {topic_accuracy:.0f}% "
                    f"({correct_topic}/{attempted_topic})"
                )

                if topic_accuracy >= 80:
                    strengths.append(topic_text)
                    recommendations.append(
                        f"{topic}: Strong area — you answered "
                        f"{correct_topic} of {attempted_topic} correctly. "
                        "Keep practising and try harder questions."
                    )

                elif topic_accuracy >= 50:
                    weaknesses.append(topic_text)
                    recommendations.append(
                        f"{topic}: Needs improvement — review the concepts "
                        "behind your wrong answers and practise more questions."
                    )

                else:
                    weaknesses.append(topic_text)
                    recommendations.append(
                        f"{topic}: Priority area — revise the fundamentals "
                        "and practise basic questions before harder ones."
                    )

            if not strengths:
                strengths = [
                    "No topic reached 80% accuracy in this quiz."
                ]

            if not weaknesses:
                weaknesses = [
                    "No major topic-level weakness was identified."
                ]

            if not recommendations:
                recommendations = [
                    "Review the questions you got wrong and practise "
                    "the related topics before retaking the quiz."
                ]

            ai = {
                "strengths": strengths,
                "weaknesses": weaknesses,
                "recommendations": list(dict.fromkeys(recommendations))
            }

        cursor.execute("""
            UPDATE quiz_sessions
            SET
                correct=%s,
                wrong=%s,
                score=%s,
                level=%s,
                strengths=%s,
                weaknesses=%s,
                recommendations=%s,
                ended_at=NOW()
            WHERE session_id=%s
        """,
        (
            correct,
            wrong,
            score,
            level,
            "\n".join(map(str, ai.get("strengths", []))),
            "\n".join(map(str, ai.get("weaknesses", []))),
            "\n".join(map(str, ai.get("recommendations", []))),
            session_id
        ))

        db.commit()

        cursor.close()
        db.close()

        return jsonify({
            "success": True,
            "score": score,
            "level": level
        })

    except Exception as e:
        traceback.print_exc()

        return jsonify({
            "success": False,
            "message": str(e)
        })

if __name__ == "__main__":
    app.run(debug=True,use_reloader=False)