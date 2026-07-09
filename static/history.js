const user = JSON.parse(localStorage.getItem("user"));
let offset = 0;
let currentSession = "";

// -------------------------------
// Load Subjects
// -------------------------------
async function loadHistory() {

    try {
        const response = await fetch(`/get_subjects?user_id=${user.id}`);
        const subjects = await response.json();
        const subjectDropdown =document.getElementById("historySubject");
        subjectDropdown.innerHTML =`<option value="">Select Subject</option>`;

        subjects.forEach(subject => {
            subjectDropdown.innerHTML += `
                <option value="${subject.id}">
                    ${subject.name}
                </option>
            `;
        });
    }

    catch (err) {
        console.log(err);
    }
}


// -------------------------------
// Load Quiz Numbers
// -------------------------------
async function loadHistoryQuizzes() {

    const subjectId =document.getElementById("historySubject").value;
    const quizDropdown =document.getElementById("historyQuiz");
    quizDropdown.innerHTML = `<option value="">Select Quiz</option>`;
    if (!subjectId) return;

    try {
        const response = await fetch(
            `/get_subject_quizzes?user_id=${user.id}&subject_id=${subjectId}`
        );

        const quizzes = await response.json();
        quizzes.forEach(q => {
            quizDropdown.innerHTML += `
                <option value="${q.session_id}">
                    Quiz ${q.quiz_number} (${q.score}%)
                </option>
            `;
        });
    }

    catch (err) {
        console.log(err);
    }
}

async function loadQuizTitle() {

    const response = await fetch(`/get_quiz_report?session_id=${currentSession}`);
    const data = await response.json();
    document.getElementById("quizTitle").style.display = "block";
    document.getElementById("quizTitle").innerHTML =
        `${data.subject} - Quiz ${data.quiz_number}`;
}


// -------------------------------
// Open Selected Quiz
// -------------------------------
async function viewHistory(){
    
    document.getElementById("historySummary").style.display="none";
    document.getElementById("reviewContainer").innerHTML="";
    currentSession =document.getElementById("historyQuiz").value;

    if(!currentSession){
        document.getElementById("reviewContainer").innerHTML=
        "<h3 style='color:red;text-align:center'>Please select a quiz.</h3>";
        return;
    }

    offset = 0;
    document.getElementById("reviewContainer").innerHTML="";
    document.getElementById("loadMoreBtn").style.display = "none";
    await loadQuizTitle();
    await loadSummary();
    await loadMoreQuestions();
}


async function loadSummary(){

    const response=await fetch(`/get_history_summary?session_id=${currentSession}`);
    const data=await response.json();
    document.getElementById("historySummary").style.display="grid";
    document.getElementById("totalQ").innerHTML=data.total;
    document.getElementById("attemptedQ").innerHTML=data.attempted;
    document.getElementById("unattemptedQ").innerHTML=data.unattempted;
    document.getElementById("correctQ").innerHTML=data.correct;
    document.getElementById("wrongQ").innerHTML=data.wrong;
}


async function loadMoreQuestions() {

    const response = await fetch(`/get_quiz_review?session_id=${currentSession}&offset=${offset}`);
    const data = await response.json();

    if (!data.success) {
        alert(data.message);
        return;
    }
    const container = document.getElementById("reviewContainer");

    data.questions.forEach((q, index) => {
        function optionClass(letter) {
            if (letter === q.correct_option)
                return "correct";
            if (letter === q.response_text && !q.is_correct)
                return "wrong";
            return "";
        }
        let status = "";
        if (q.response_text == null || q.response_text == "") {
            status = "⚪ Not Attempted";
        }
        else if (q.is_correct) {
            status = "✅ Correct";
        }
        else {
            status = "❌ Wrong";
        }

        container.innerHTML += `
        <div class="review-card">
            <h3 style="color:#1565C0;">
                Question ${offset + index + 1}
            </h3>
            <p>
                <b>${q.question}</b>
            </p>
            <div class="option ${optionClass("A")}">
                A. ${q.option_a}
            </div>
            <div class="option ${optionClass("B")}">
                B. ${q.option_b}
            </div>
            <div class="option ${optionClass("C")}">
                C. ${q.option_c}
            </div>
            <div class="option ${optionClass("D")}">
                D. ${q.option_d}
            </div>
            <br>

            <b>Your Answer :</b>
            <span style="color:#444;font-weight:bold">
                ${q.response_text ? q.response_text : "Not Attempted"}
            </span>
            <br><br>

            <b>Correct Answer :</b>
            <span style="color:green;font-weight:bold">
                ${q.correct_option}
            </span>
            <br><br>

            <b>Status :</b>
            ${status}
            <div class="explanation">
                <h4>Explanation</h4>
                <p>${q.explanation}</p>
            </div>
            <hr style="margin-top:25px;">
        </div>
        `;
    });
    offset += 10;
    document.getElementById("loadMoreBtn").style.display =data.has_more ? "inline-block" : "none";
}


// -------------------------------
// Page Load
// -------------------------------
document.addEventListener("DOMContentLoaded", () => {
    loadHistory();
});