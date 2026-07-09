from flask import Flask, render_template, request, jsonify
from sentence_transformers import SentenceTransformer
from transformers import pipeline
import mysql.connector
import os
import re
import random
import uuid
from datetime import datetime
import pdfplumber
import docx

model = SentenceTransformer("all-MiniLM-L6-v2")
print("Loading Question Generation model...")

qg = pipeline(
    "text2text-generation",
    model="valhalla/t5-small-qg-hl",
    tokenizer="valhalla/t5-small-qg-hl"
)

print("Question Generation model loaded.")

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ------------------ MySQL ------------------
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "5#sQ&dBL!ra@37",
    "database": "adaptive_quiz",
    "autocommit": True
}


def get_db():
    return mysql.connector.connect(**DB_CONFIG)

# ------------------ ROUTES ------------------
@app.route("/")
def login1():
    return render_template("login.html")  # ✅ Always open login first

@app.route("/home")
def home():
    return render_template("home.html")   

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/quiz")
def quiz():
    return render_template("quiz.html")

@app.route("/contact")
def contact():
    return render_template("contact.html")

@app.route("/latest_results")
def latest_results():
    session_id = request.args.get("session_id")
    return render_template(
        "latest_results.html",
        session_id=session_id
    )

@app.route("/history")
def history():
    return render_template("history.html")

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

        session_id=str(uuid.uuid4())

        cursor.execute("""
            INSERT INTO quiz_sessions (user_id,session_id,level,score,total,correct,wrong)
            VALUES(%s,%s,'easy',0,0,0,0)
        """,(user["id"],session_id))

        db.commit()
        cursor.close()
        db.close()

        return jsonify({
            "success":True,
            "session_id":session_id,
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



def generate_mcqs_from_text(text, num_questions=15):
    import nltk
    from nltk.tokenize import sent_tokenize, word_tokenize
    import numpy as np

    sentences = sent_tokenize(text)
    candidate_pool = set()
  
    for index, sent in enumerate(sentences):
        try:
            words = word_tokenize(sent)
            tags = nltk.pos_tag(words)
        except Exception:
            continue
        
        temp_noun = []
        for word, tag in tags:
            if tag in ('NN', 'NNS', 'NNP', 'NNPS', 'JJ'):
                if len(word) > 2 and word.isalnum():
                    temp_noun.append(word)
            else:
                if temp_noun:
                    phrase = " ".join(temp_noun)
                    try:
                        idx = words.index(temp_noun[-1])
                        last_word_tag = tags[idx][1]
                        if last_word_tag.startswith('NN'):
                            candidate_pool.add(phrase)
                    except Exception:
                        pass
                    temp_noun = []
        if temp_noun:
            phrase = " ".join(temp_noun)
            try:
                idx = words.index(temp_noun[-1])
                last_word_tag = tags[idx][1]
                if last_word_tag.startswith('NN'):
                    candidate_pool.add(phrase)
            except Exception:
                pass

    candidate_pool = list(candidate_pool)
    if len(candidate_pool) < 4:
        candidate_pool += ["Software engineering", "System architecture", "Data structures", "Algorithms", "Database management", "Network protocols"]
        
    try:
        pool_embeddings = model.encode(candidate_pool, convert_to_numpy=True)
    except Exception as e:
        print("Embedding encoding failed, using dummy embeddings:", e)
        pool_embeddings = np.random.rand(len(candidate_pool), 384)
    
    mcqs = []
    generated_questions = set()
    random.shuffle(sentences)
    
    for sent in sentences:
        sent = sent.strip()
        if len(sent.split()) < 8 or len(sent) > 300:
            continue
            
        try:
            sent_words = word_tokenize(sent)
            sent_tags = nltk.pos_tag(sent_words)
        except Exception:
            continue
        
        sent_candidates = []
        temp_noun = []
        for word, tag in sent_tags:
            if tag in ('NN', 'NNS', 'NNP', 'NNPS'):
                if len(word) > 2 and word.isalnum():
                    temp_noun.append(word)
            else:
                if temp_noun:
                    phrase = " ".join(temp_noun)
                    if phrase in candidate_pool:
                        sent_candidates.append(phrase)
                    temp_noun = []
        if temp_noun:
            phrase = " ".join(temp_noun)
            if phrase in candidate_pool:
                sent_candidates.append(phrase)
                
        if not sent_candidates:
            continue
            
        for correct_answer in sent_candidates:
            if len(correct_answer.split()) > 4: 
                continue
            if correct_answer not in sent:
                continue
                
            input_text = f"<hl> {correct_answer} <hl> {sent} </s>"

            try:
                outputs = qg(
                    input_text,
                    max_length=64,
                    num_return_sequences=1
                )

                question_text = outputs[0]["generated_text"].strip()

            except Exception as e:
                continue
                
            if not question_text or len(question_text.split()) < 4:
                continue
            if not question_text.endswith("?"):
                question_text += "?"
            
            question_text = question_text[0].upper() + question_text[1:]
            
            q_lower = question_text.lower()
            if q_lower in generated_questions:
                continue
            generated_questions.add(q_lower)
            
            try:
                correct_emb = model.encode([correct_answer], convert_to_numpy=True)[0]
            except Exception:
                correct_emb = np.random.rand(384)
            
            similarities = []
            for i, cand in enumerate(candidate_pool):
                if cand.lower() == correct_answer.lower() or cand.lower() in correct_answer.lower() or correct_answer.lower() in cand.lower():
                    continue
                try:
                    dot_prod = np.dot(correct_emb, pool_embeddings[i])
                    norm_a = np.linalg.norm(correct_emb)
                    norm_b = np.linalg.norm(pool_embeddings[i])
                    sim = dot_prod / (norm_a * norm_b) if norm_a > 0 and norm_b > 0 else 0.0
                except Exception:
                    sim = random.random()
                similarities.append((cand, sim))
                
            similarities.sort(key=lambda x: x[1], reverse=True)
            distractors = [item[0] for item in similarities[:3]]
            
            fallback_distractors = ["Alternative implementation", "Secondary process", "Standard approach", "System resource"]
            for f_dist in fallback_distractors:
                if len(distractors) >= 3:
                    break
                if f_dist.lower() != correct_answer.lower() and f_dist not in distractors:
                    distractors.append(f_dist)
                    
            clean=[]

            for d in distractors:
                if d.lower()==correct_answer.lower():
                    continue
                if d.lower() in [x.lower() for x in clean]:
                    continue

                clean.append(d)

            while len(clean)<3:
                clean.append("None of the above")

            options=[correct_answer]+clean[:3]
            random.shuffle(options)
            correct_letter = chr(65 + options.index(correct_answer))
            
            explanation = (
                f"The correct answer is '{correct_answer}'. "
                f"Explanation: Based on the study material sentence: \"{sent}\""
            )
            
            word_count = len(sent.split())
            if word_count < 12:
                difficulty = "easy"
            elif word_count < 22:
                difficulty = "medium"
            else:
                difficulty = "hard"
                
            mcqs.append({
                "question": question_text,
                "options": options,
                "correct": correct_letter,
                "explanation": explanation,
                "difficulty": difficulty
            })
            break 
            
        if len(mcqs) >= num_questions:
            break
    return mcqs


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


@app.route("/get_subject_quiz_history")
def get_subject_quiz_history():

    user_id=request.args.get("user_id")
    subject_id=request.args.get("subject_id")

    db=get_db()
    cursor=db.cursor(dictionary=True)

    cursor.execute("""
        SELECT id, quiz_number, DATE(created_at) date,created_at
        FROM quiz_sessions
        WHERE user_id=%s AND subject_id=%s AND total>0
        ORDER BY quiz_number
    """,(user_id,subject_id))

    rows=cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(rows)
    
    
@app.route("/get_quiz_history")
def get_quiz_history():

    user_id=request.args.get("user_id")
    subject_id=request.args.get("subject_id")
    db=get_db()
    cursor=db.cursor(dictionary=True)

    cursor.execute("""
    SELECT quiz_number,score,total,correct,wrong,level,created_at
    FROM quiz_sessions
    WHERE user_id=%s AND subject_id=%s
    ORDER BY quiz_number
    """,(user_id,subject_id))

    data=cursor.fetchall()
    cursor.close()
    db.close()

    return jsonify(data)

  
@app.route("/get_quiz_details")
def get_quiz_details():

    session_id=request.args.get("session_id")
    db=get_db()
    cursor=db.cursor(dictionary=True)

    cursor.execute("""
        SELECT score, total, correct, wrong, level, created_at, ended_at, quiz_number
        FROM quiz_sessions
        WHERE session_id=%s
    """,(session_id,))

    row=cursor.fetchone()
    cursor.close()
    db.close()
    return jsonify(row)


@app.route("/next_question_by_subject")
def next_question_by_subject():

    try:
        user_id = request.args.get("user_id")
        subject_id = request.args.get("subject_id")
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT i.id,i.question,i.option_a,i.option_b,i.option_c,i.option_d,i.correct_option,i.explanation,i.difficulty,
                a.response_text,a.is_correct
            FROM items i LEFT JOIN attempts a ON i.id = a.item_id AND a.user_id=%s
            WHERE i.subject_id=%s
            ORDER BY i.id
        """,(user_id, subject_id))

        questions = cursor.fetchall()
        cursor.close()
        db.close()

        return jsonify({
            "success": True,
            "count": len(questions),
            "questions": questions
        })

    except Exception as e:
        print("next_question_by_subject:", e)
        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route("/upload_doc", methods=["POST"])
def upload_doc():
    try:
        file = request.files.get("file")
        user_id = request.form.get("user_id")
        subject = request.form.get("subject")

        if not file:
            return jsonify({
                "success": False,
                "message": "Please choose a document."
            })

        if not subject:
            return jsonify({
                "success": False,
                "message": "Enter subject name."
            })

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""SELECT id FROM subjects WHERE user_id=%s AND name=%s""", (user_id, subject))
        row = cursor.fetchone()

        if row:
            subject_id = row["id"]
        else:
            cursor.execute("""
                INSERT INTO subjects(user_id,name)
                VALUES(%s,%s)
            """, (user_id, subject))

            db.commit()
            subject_id = cursor.lastrowid

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM quiz_sessions
            WHERE user_id=%s
            AND subject_id=%s
        """, (user_id, subject_id))

        quiz_number = cursor.fetchone()["total"] + 1

        session_id = str(uuid.uuid4())

        cursor.execute("""
        INSERT INTO quiz_sessions (user_id,subject_id,session_id,quiz_number,level,score,total,correct,wrong,created_at)
        VALUES(%s,%s,%s,%s,%s,0,0,0,0,NOW())
        """,(user_id,subject_id,session_id,quiz_number,"easy"))

        db.commit()

        cursor.execute("""DELETE FROM items WHERE subject_id=%s""", (subject_id,))
        db.commit()


        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            file.filename
        )

        file.save(filepath)

        text = extract_text(filepath)
        paragraphs = split_into_paragraphs(text)

        if not text:
            cursor.close()
            db.close()

            return jsonify({
                "success": False,
                "message": "Could not extract text."
            })

        paragraphs = split_into_paragraphs(text)
        count = 0

        for para in paragraphs:
            mcqs = generate_mcqs_from_text(para,num_questions=3)
            if not mcqs:
                continue

            for mcq in mcqs:
                question = mcq["question"]
                options = mcq["options"]
                correct = mcq["correct"]
                explanation = mcq["explanation"]
                difficulty = mcq["difficulty"]

                cursor.execute("""SELECT id FROM items WHERE question=%s AND subject_id=%s""",(question,subject_id))

                if cursor.fetchone():
                    continue

                cursor.execute("""
                    INSERT INTO items
                    (question, option_a, option_b, option_c, option_d, correct_option, explanation, subject_id, difficulty)
                    VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,(question, options[0], options[1], options[2], options[3], correct, explanation, subject_id, difficulty))

                count += 1
                db.commit()

        if count == 0:
            cursor.execute("""DELETE FROM quiz_sessions WHERE session_id=%s""", (session_id,))

            db.commit()
            cursor.close()
            db.close()

            return jsonify({
                "success": False,
                "message": "No conceptual questions could be generated."
            })

        cursor.close()
        db.close()
        
        print("=" * 60)
        print("Subject :", subject)
        print("Questions Generated :", count)
        print("Quiz Number :", quiz_number)
        print("=" * 60)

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
            "success": False,
            "message": str(e)
        })


@app.route("/submit_answer", methods=["POST"])
def submit_answer():

    try:
        data=request.get_json(force=True)
        user_id=data.get("user_id")
        item_id=data.get("item_id")
        response=data.get("response")
        session_id=data.get("session_id")

        db=get_db()
        cursor=db.cursor(dictionary=True)

        cursor.execute("""SELECT correct_option, explanation,difficulty,subject_id FROM items WHERE id=%s""",(item_id,))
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
        subject_id=row["subject_id"]

        is_correct=1 if response==correct_option else 0

        cursor.execute("""
            INSERT INTO attempts
            (user_id,item_id, response_text, is_correct,session_id)
            VALUES(%s,%s,%s,%s,%s)
        """,(user_id,item_id,response,is_correct,session_id))

        db.commit()

        new_level=current_level

        if is_correct:
            if current_level=="easy":
                new_level="medium"
            elif current_level=="medium":
                new_level="hard"
            else:
                new_level="hard"
        else:
            new_level=current_level


        cursor.execute("""
            SELECT COUNT(*) total,SUM(is_correct) correct
            FROM attempts
            WHERE session_id=%s
        """,(session_id,))

        stats=cursor.fetchone()
        total=stats["total"] or 0
        correct=stats["correct"] or 0
        wrong=total-correct
        accuracy=0

        if total>0:
            accuracy=round((correct/total)*100)

        cursor.execute("""SELECT COUNT(*) AS total FROM items WHERE subject_id=%s""", (subject_id,))
        available=cursor.fetchone()["total"]

        cursor.execute("""
            UPDATE quiz_sessions
            SET total=%s,correct=%s,wrong=%s, score=%s,level=%s
            WHERE session_id=%s
        """,(total,correct,wrong,accuracy,new_level,session_id))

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
            "total":total,
            "available":available
        })

    except Exception as e:
        import traceback
        traceback.print_exc()

        return jsonify({
            "success": False,
            "message": str(e)
        })


import re
def split_into_paragraphs(text):

    text = re.sub(r"\r", "", text)
    text = re.sub(r"\n+", "\n", text)
    paragraphs = []

    for para in text.split("\n\n"):
        para = para.strip()
        if not para:
            continue
            
        words = para.split()
        chunk = []

        for word in words:
            chunk.append(word)
            if len(chunk) >= 120:
                paragraphs.append(" ".join(chunk))
                chunk = []

        if chunk:
            paragraphs.append(" ".join(chunk))

    return paragraphs


@app.route("/get_progress")
def get_progress():
    try:
        user_id = request.args.get("user_id")
        subject_id = request.args.get("subject_id")

        if not subject_id:
            return jsonify({
                "success": False,
                "message": "Select a subject first."
            })

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""SELECT fullname FROM users WHERE id=%s""", (user_id,))
        user = cursor.fetchone()

        cursor.execute("""
            SELECT total, correct, wrong, score, level
            FROM quiz_sessions
            WHERE user_id=%s
            AND subject_id=%s
            ORDER BY id DESC
            LIMIT 1
        """, (user_id, subject_id))

        session = cursor.fetchone()
        cursor.close()
        db.close()

        if not session:
            return jsonify({
                "success": False,
                "message": "No quiz attempted for this subject."
            })

        return jsonify({
            "success": True,
            "fullname": user["fullname"],
            "total": session["total"],
            "correct": session["correct"],
            "wrong": session["wrong"],
            "accuracy": session["score"],
            "current_score": session["score"],
            "level": session["level"]
        })

    except Exception as e:
        print("get_progress:", e)
        return jsonify({
            "success": False,
            "message": str(e)
        })


@app.route("/results_graph")
def results_graph():

    user_id=request.args.get("user_id")
    db=get_db()
    cursor=db.cursor(dictionary=True)

    cursor.execute("""
    SELECT correct,wrong
    FROM quiz_sessions
    WHERE user_id=%s
    ORDER BY id DESC
    LIMIT 1
    """,(user_id,))

    row=cursor.fetchone()
    cursor.close()
    db.close()

    if not row:
        return jsonify({
            "success":False
        })

    return jsonify({
        "success":True,
        "correct":row["correct"],
        "wrong":row["wrong"]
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


@app.route("/get_history_graph")
def get_history_graph():
    try:
        user_id = request.args.get("user_id")
        subject_id = request.args.get("subject_id")

        if not subject_id:
            return jsonify([])

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
        SELECT quiz_number, score, created_at
        FROM quiz_sessions
        WHERE user_id=%s
        AND subject_id=%s
        ORDER BY quiz_number
        """,(user_id,subject_id))

        rows = cursor.fetchall()
        rows.reverse()      
        cursor.close()
        db.close()
        return jsonify(rows)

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

        SELECT

        total,

        correct,

        wrong

        FROM quiz_sessions

        WHERE session_id=%s

        """,(session_id,))

        row=cursor.fetchone()

        attempted=row["total"]

        correct=row["correct"]

        wrong=row["wrong"]

        unattempted=0

        cursor.close()
        db.close()

        return jsonify({

            "attempted":attempted,

            "correct":correct,

            "wrong":wrong,

            "unattempted":unattempted,

            "total":attempted+unattempted

        })

    except Exception as e:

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
            SELECT
                session_id,
                quiz_number,
                score,
                DATE_FORMAT(created_at,'%d %b %Y') AS quiz_date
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


@app.route("/get_overall_performance")
def get_overall_performance():

    user_id=request.args.get("user_id")
    subject_id=request.args.get("subject_id")
    db=get_db()
    cursor=db.cursor(dictionary=True)

    cursor.execute("""

    SELECT SUM(total) attempted, SUM(correct) correct,SUM(wrong) wrong,ROUND(AVG(score),2) accuracy
    FROM quiz_sessions
    WHERE user_id=%s AND subject_id=%s
    """,(user_id,subject_id))

    data=cursor.fetchone()
    cursor.close()
    db.close()
    return jsonify(data)

    
@app.route("/get_overall_subject")
def get_overall_subject():

    try:
        user_id = request.args.get("user_id")
        subject_id = request.args.get("subject_id")
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                COUNT(*) AS quizzes,
                SUM(total) AS attempted,
                SUM(correct) AS correct,
                SUM(wrong) AS wrong,
                ROUND(AVG(score),2) AS accuracy
            FROM quiz_sessions
            WHERE user_id=%s
            AND subject_id=%s
            AND ended_at IS NOT NULL
        """,(user_id,subject_id))

        result = cursor.fetchone()
        cursor.close()
        db.close()
        return jsonify(result)

    except Exception as e:
        print(e)
        return jsonify({})
        

@app.route("/get_overall_graph")
def get_overall_graph():

    try:
        user_id = request.args.get("user_id")
        subject_id = request.args.get("subject_id")

        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT quiz_number,score
            FROM quiz_sessions
            WHERE user_id=%s
            AND subject_id=%s
            AND ended_at IS NOT NULL
            ORDER BY quiz_number
        """,(user_id,subject_id))

        graph = cursor.fetchall()
        cursor.close()
        db.close()
        return jsonify(graph)

    except Exception as e:
        print(e)
        return jsonify([])


@app.route("/get_quiz_cards")
def get_quiz_cards():

    user_id=request.args.get("user_id")
    subject_id=request.args.get("subject_id")
    db=get_db()
    cursor=db.cursor(dictionary=True)

    cursor.execute("""
    SELECT id, quiz_number,DATE_FORMAT(created_at,'%d %b %Y') date,DATE_FORMAT(created_at,'%W') day,score
    FROM quiz_sessions
    WHERE user_id=%s
    AND subject_id=%s
    ORDER BY quiz_number DESC
    """,(user_id,subject_id))

    data=cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(data)


@app.route("/get_subject_summary")
def get_subject_summary():

    try:
        user_id = request.args.get("user_id")
        subject_id = request.args.get("subject_id")
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
        SELECT
            COUNT(*) AS quizzes,
            MAX(score) AS best_score,
            ROUND(AVG(score),2) AS average_score,
            (
                SELECT score
                FROM quiz_sessions
                WHERE user_id=%s
                AND subject_id=%s
                AND ended_at IS NOT NULL
                ORDER BY quiz_number DESC
                LIMIT 1
            ) AS latest_score,

            SUM(total) AS total_questions,
            SUM(correct) AS correct,
            SUM(wrong) AS wrong,

            ROUND(
                SUM(correct)*100/
                NULLIF(SUM(total),0),
            2) AS accuracy

        FROM quiz_sessions
        WHERE user_id=%s
        AND subject_id=%s
        AND ended_at IS NOT NULL
        """,(user_id,subject_id,user_id,subject_id))

        data = cursor.fetchone()
        cursor.close()
        db.close()
        return jsonify(data)

    except Exception as e:
        print(e)
        return jsonify({})


@app.route("/get_previous_quizzes")
def get_previous_quizzes():

    user_id=request.args.get("user_id")
    subject_id=request.args.get("subject_id")
    db=get_db()
    cursor=db.cursor(dictionary=True)

    cursor.execute("""
    SELECT id,quiz_number,DATE_FORMAT(created_at,'%d %b %Y') AS date,DATE_FORMAT(created_at,'%W') AS day,
           score,correct,wrong,total
    FROM quiz_sessions
    WHERE user_id=%s
    AND subject_id=%s
    ORDER BY quiz_number DESC
    """,(user_id,subject_id))

    quizzes=cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(quizzes)


@app.route("/view_quiz")
def view_quiz():

    quiz_id = request.args.get("quiz_id")
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
    SELECT
        q.quiz_number,
        s.name AS subject,
        q.total,
        q.correct,
        q.wrong,
        q.score,
        q.level,
        DATE_FORMAT(q.created_at,'%d %b %Y') AS date,
        DATE_FORMAT(q.created_at,'%W') AS day,
        DATE_FORMAT(q.created_at,'%h:%i %p') AS start_time,
        DATE_FORMAT(q.ended_at,'%h:%i %p') AS end_time,
        TIMESTAMPDIFF(MINUTE,q.created_at,q.ended_at) AS duration
    FROM quiz_sessions q
    JOIN subjects s
    ON q.subject_id=s.id
    WHERE q.id=%s
    """,(quiz_id,))

    result = cursor.fetchone()
    cursor.close()
    db.close()
    return jsonify(result)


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


@app.route("/get_subject_history")
def get_subject_history():

    user_id=request.args.get("user_id")
    subject_id=request.args.get("subject_id")
    db=get_db()
    cursor=db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            quiz_number,
            score,
            level,
            DATE_FORMAT(created_at,'%d %b %Y') quiz_date,
            DATE_FORMAT(created_at,'%W') quiz_day
        FROM quiz_sessions
        WHERE user_id=%s
        AND subject_id=%s
        AND ended_at IS NOT NULL
        ORDER BY quiz_number
    """,(user_id,subject_id))

    data=cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify(data)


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
            ON s.id=q.subject_id

            WHERE q.session_id=%s

        """, (session_id,))

        report = cursor.fetchone()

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
        db = get_db()
        cursor = db.cursor(dictionary=True)
        
        user_id = request.args.get("user_id")
        subject_id = request.args.get("subject_id")
        session_id = request.args.get("session_id")
        cursor.execute("""
        SELECT level
        FROM quiz_sessions
        WHERE session_id=%s
        """,(session_id,))

        row=cursor.fetchone()

        if row:
            level=row["level"]
        else:
            level="easy"

        levels = ["easy", "medium", "hard"]

        if level not in levels:
            level = "easy"

        current_index = levels.index(level)

        question = None
        selected_level = level

        # Try current level and then remaining levels
        for i in range(current_index, len(levels)):

            selected_level = levels[i]

            cursor.execute("""
                SELECT *
                FROM items
                WHERE subject_id=%s
                AND difficulty=%s
                AND id NOT IN
                (
                    SELECT item_id
                    FROM attempts
                    WHERE session_id=%s
                )
                ORDER BY RAND()
                LIMIT 1
            """,(subject_id, selected_level, session_id))

            question = cursor.fetchone()

            if question:
                break


        if not question:
            for i in range(0, current_index):
                selected_level = levels[i]

                cursor.execute("""
                    SELECT *
                    FROM items
                    WHERE subject_id=%s
                    AND difficulty=%s
                    AND id NOT IN
                    (
                        SELECT item_id
                        FROM attempts
                        WHERE session_id=%s
                    )
                    ORDER BY RAND()
                    LIMIT 1
                """,(subject_id, selected_level, session_id))

                question = cursor.fetchone()

                if question:
                    break

        cursor.close()
        db.close()

        if not question:
            return jsonify({
                "success": False,
                "finished": True,
                "message": "Quiz Completed"
            })

        return jsonify({
            "success": True,
            "question": question,
            "level": selected_level
        })

    except Exception as e:
        print("next_question:", e)
        return jsonify({
            "success": False,
            "message": str(e)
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
        

@app.route("/quiz_stats")
def quiz_stats():

    try:
        db = get_db()
        cursor = db.cursor()
        user_id = request.args.get("user_id")
        cursor.execute("SELECT COUNT(*) FROM items")
        total = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM attempts WHERE user_id=%s",
            (user_id,)
        )
        attempted = cursor.fetchone()[0]
        remaining = total - attempted

        cursor.execute("""
        SELECT level
        FROM quiz_sessions
        WHERE user_id=%s
        ORDER BY id DESC
        LIMIT 1
        """,(user_id,))

        row = cursor.fetchone()
        level = row[0] if row else "easy"

        return jsonify({
            "total": total,
            "attempted": attempted,
            "remaining": remaining,
            "level": level
        })

    finally:
        cursor.close()
        db.close()


@app.route("/get_latest_result")
def get_latest_result():

    try:
        user_id = request.args.get("user_id")
        db = get_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                s.name subject,
                q.quiz_number,
                q.total,
                q.correct,
                q.wrong,
                q.score,
                q.level,
                DATE_FORMAT(q.created_at,'%d %b %Y') date,
                DATE_FORMAT(q.created_at,'%W') day,
                DATE_FORMAT(q.created_at,'%h:%i %p') start,
                DATE_FORMAT(q.ended_at,'%h:%i %p') end,
                TIMESTAMPDIFF(MINUTE,q.created_at,q.ended_at) duration
            FROM quiz_sessions q
            JOIN subjects s
            ON s.id=q.subject_id
            WHERE
                q.user_id=%s
                AND q.ended_at IS NOT NULL
            ORDER BY q.id DESC
            LIMIT 1
        """,(user_id,))

        row = cursor.fetchone()
        cursor.close()
        db.close()

        if not row:
            return jsonify({
                "success":False
            })

        row["success"]=True
        return jsonify(row)

    except Exception as e:
        print(e)
        return jsonify({
            "success":False
        })


@app.route("/end_quiz", methods=["POST"])
def end_quiz():

    try:
        data=request.get_json()
        session_id=data["session_id"]
        db=get_db()
        cursor=db.cursor(dictionary=True)

        cursor.execute("""
        SELECT COUNT(*) AS total,SUM(is_correct) AS correct
        FROM attempts
        WHERE session_id=%s
        """,(session_id,))

        stats=cursor.fetchone()
        total=stats["total"] or 0
        correct=stats["correct"] or 0
        wrong=total-correct
        score=0

        if total>0:
            score=round((correct/total)*100,2)

        cursor.execute("""SELECT level FROM quiz_sessions WHERE session_id=%s""",(session_id,))
        row=cursor.fetchone()
        level=row["level"]

        cursor.execute("""
        UPDATE quiz_sessions
        SET total=%s,correct=%s, wrong=%s,score=%s, ended_at=NOW()
        WHERE session_id=%s
        """,(total,correct,wrong,score,session_id))

        db.commit()
        cursor.close()
        db.close()

        return jsonify({
            "success":True,
            "score":score,
            "level":level
        })

    except Exception as e:
        print(e)
        return jsonify({
            "success":False,
            "message":str(e)
        })

if __name__ == "__main__":
    app.run(debug=True)