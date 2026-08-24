from docx import Document
import mysql.connector

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="5#sQ&dBL!ra@37",
    database="adaptive_quiz"
)

cursor = db.cursor()
cursor.execute("DELETE FROM page_quotes")
db.commit()
doc = Document("Lines adaptive quiz.docx")
current_page = None

for para in doc.paragraphs:
    line = para.text.strip()
    if not line:
        continue

    lower = line.lower()

    if lower == "performance":
        current_page = "performance"
        continue

    elif lower == "home":
        current_page = "home"
        continue

    elif lower == "history":
        current_page = "history"
        continue

    if current_page:

        if line.startswith("·"):
            line = line[1:].strip()

        cursor.execute("""INSERT INTO page_quotes(page_name,quote) VALUES(%s,%s)""",(current_page, line))

db.commit()
cursor.execute("SELECT page_name,COUNT(*) FROM page_quotes GROUP BY page_name")
print(cursor.fetchall())
cursor.close()
db.close()

print("Quotes Imported Successfully.")