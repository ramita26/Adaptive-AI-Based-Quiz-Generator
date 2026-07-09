const user = JSON.parse(localStorage.getItem("user"));
if (!user) {
  alert("Please login to continue");
  window.location.href = "/";
}

let currentItemId = null;
let level = "easy";

document.addEventListener("DOMContentLoaded", function () {
  document.getElementById("scoreBox").innerHTML = `
    <b>Score:</b> 0% <br>
    <b>Level:</b> easy <br>
    <b>Answered:</b> 0/0
  `;
});

document.addEventListener("DOMContentLoaded", function () {
  const btn = document.getElementById("generateBtn");
  if (!btn) return;
  btn.addEventListener("click", function () {
    uploadFile();
  });
});


function uploadFile() {
  const subject = document.getElementById("subjectName").value.trim();
  const file = document.getElementById("uploadFileInput").files[0];

  if (!subject || !file) {
    alert("Please enter subject name and select a file");
    return;
  }

  fetch(`/check_subject?user_id=${user.id}&subject=${subject}`)
    .then(r => r.json())
    .then(data => {
      if (data.exists) {
        if (confirm("⚠ Subject already exists. Upload again?")) {
          uploadNow(subject, file);
        }
      } else {
        uploadNow(subject, file);
      }
    });
}

function uploadNow(subject,file){

    const formData=new FormData();
    formData.append("file",file);
    formData.append("user_id",user.id);
    formData.append("subject",subject);

    fetch("/upload_doc",{
        method:"POST",
        body:formData
    })

    .then(r=>r.json())

    .then(data=>{
        if(!data.success){
            alert(data.message);
            return;
        }

        localStorage.setItem("subject_id", data.subject_id);
        localStorage.setItem("session_id", data.session_id);
        loadScore();

        document.getElementById("questionBox").style.display="none";
        document.getElementById("showQuestionBtn").style.display="inline-block";

        loadHistory();

        localStorage.setItem("quiz_number", data.quiz_number);

        alert(
        `✅ ${data.questions} Questions Generated
        Subject : ${subject}
        Quiz No : ${data.quiz_number}
        Click Start Quiz to begin.`
        );
        loadHistory();
    });
}


async function loadScore(){

    const sessionId = localStorage.getItem("session_id");
    if(!sessionId) return;

    const response = await fetch(
        `/get_score?session_id=${sessionId}`
    );

    const score = await response.json();
    const attempted =
        Number(score.correct || 0) +
        Number(score.wrong || 0);

    document.getElementById("scoreBox").innerHTML=`
    <h3>Current Progress</h3>
    <p><b>Level :</b> ${score.level}</p>
    <p><b>Accuracy :</b> ${score.score}%</p>
    <p><b>Answered :</b> ${attempted}</p>
    <p><b>Correct :</b> ${score.correct}</p>
    <p><b>Wrong :</b> ${score.wrong}</p>
    `;
}


async function startQuiz(){

    const btn=document.getElementById("showQuestionBtn");
    if(btn){
        btn.style.display="none";
    }
    document.getElementById("scoreBox").style.display="block";
    document.getElementById("questionBox").style.display="block";
    await loadScore();
    await loadQuestion();
}


async function loadHistory() {

    try {

        const response = await fetch(
            `/get_subjects?user_id=${user.id}`
        );

        const subjects = await response.json();

        const subjectDropdown =
            document.getElementById("historySubject");

        subjectDropdown.innerHTML = `
            <option value="">Select Subject</option>
        `;

        subjects.forEach(subject => {

            subjectDropdown.innerHTML += `
                <option value="${subject.id}">
                    ${subject.name}
                </option>
            `;

        });

        document.getElementById("historyQuiz").innerHTML = `
            <option value="">Select Quiz</option>
        `;

    }

    catch (err) {

        console.error(err);

    }

}


async function loadHistoryQuizzes() {

    try {

        const subjectId =
            document.getElementById("historySubject").value;

        const quizDropdown =
            document.getElementById("historyQuiz");

        quizDropdown.innerHTML =
            `<option value="">Select Quiz</option>`;

        if (!subjectId)
            return;

        const response =
            await fetch(
                `/get_subject_quizzes?subject_id=${subjectId}`
            );

        const quizzes =
            await response.json();

        quizzes.forEach(quiz => {

            quizDropdown.innerHTML += `
                <option value="${quiz.session_id}">
                    Quiz ${quiz.quiz_number}
                </option>
            `;

        });

    }

    catch (err) {

        console.error(err);

    }

}


function viewHistory() {

    const sessionId =
        document.getElementById("historyQuiz").value;

    if (!sessionId) {

        alert("Please select a quiz.");

        return;

    }

    window.location.href =
        `/latest_results?session_id=${encodeURIComponent(sessionId)}`;

}


async function loadQuestion() {

    document.getElementById("questionBox").style.display = "block";

    try {
        const sessionId = localStorage.getItem("session_id");
        const subjectId = localStorage.getItem("subject_id");
        const response = await fetch(
            `/next_question?user_id=${user.id}&subject_id=${subjectId}&level=${level}&session_id=${sessionId}`
        );

        const data = await response.json();

        if (!data.success || data.finished) {
            document.getElementById("question").innerHTML ="🎉 Quiz Completed!";
            document.getElementById("options").innerHTML ="";
            document.getElementById("result").innerHTML ="";
            document.getElementById("explanation").innerHTML = "";
            document.getElementById("nextBtn").style.display = "none";
            document.getElementById("endBtn").style.display = "inline-block";
            document.getElementById("endBtn").innerHTML = "Submit Quiz";
            return;
        }

        level = data.level;
        const q = data.question;
        currentItemId = q.id;
        document.getElementById("question").innerHTML = q.question;

        document.getElementById("options").innerHTML=`
            <button class="option-btn" data-option="A" onclick="submitAnswer(this,'A')">${q.option_a}</button>
            <button class="option-btn" data-option="B" onclick="submitAnswer(this,'B')">${q.option_b}</button>
            <button class="option-btn" data-option="C" onclick="submitAnswer(this,'C')">${q.option_c}</button>
            <button class="option-btn" data-option="D" onclick="submitAnswer(this,'D')">${q.option_d}</button>
        `;

        document.getElementById("result").innerHTML = "";
        document.getElementById("explanation").innerHTML = "";
        document.getElementById("nextBtn").style.display = "none";
        document.getElementById("endBtn").style.display = "none";
        document.querySelectorAll(".option-btn").forEach(btn => {
            btn.disabled = false;
            btn.classList.remove("correct-btn");
            btn.classList.remove("wrong-btn");
        });
    }
    catch (err) {
        console.error("Load Question:", err);
    }
}


function submitAnswer(button, choice) {

    document.querySelectorAll(".option-btn").forEach(btn => {
        btn.disabled = true;
    });

    fetch("/submit_answer", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            user_id: user.id,
            item_id: currentItemId,
            response: choice,
            session_id: localStorage.getItem("session_id")
        })
    })
    .then(response => response.json())
    .then(async data => {
        if (!data.success) {
            document.getElementById("result").innerHTML =
                "❌ Unable to submit answer.";
            return;
        }
        if (data.correct == 1) {
            button.classList.add("correct-btn");
            document.getElementById("result").innerHTML =
                "✅ Correct Answer";
        }
        else {
            button.classList.add("wrong-btn");
            document.querySelectorAll(".option-btn").forEach(btn=>{

                if(btn.dataset.option===data.correct_option){
            
                    btn.classList.add("correct-btn");
            
                }
            
            });

            document.getElementById("result").innerHTML =
                `❌ Wrong Answer<br><br>Correct Answer : ${data.correct_option}`;
        }

        document.getElementById("explanation").innerHTML = `
            <hr>
            <b>Explanation</b>
            <br><br>
            ${data.explanation}
        `;

        level = data.level;
        await loadScore();

        if (data.total >= data.available) {
            document.getElementById("nextBtn").style.display = "none";
            document.getElementById("endBtn").style.display = "inline-block";
        }
        else {
            document.getElementById("nextBtn").style.display = "inline-block";
            document.getElementById("endBtn").style.display = "inline-block";
        }
    })

    .catch(err => {
        console.error(err);
        document.getElementById("result").innerHTML =
            "❌ Server Error";
    });
}

async function endQuiz() {

    if (!confirm("Are you sure you want to end the quiz?"))
        return;

    try {

        const sessionId =
            localStorage.getItem("session_id");

        const response =
            await fetch("/end_quiz", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({

                    session_id: sessionId

                })

            });

        const data = await response.json();

        if (!data.success) {

            alert("Unable to end quiz.");

            return;

        }

        window.location.href =
            `/latest_results?session_id=${encodeURIComponent(sessionId)}`;

    }

    catch (err) {

        console.error(err);

        alert("Server Error");

    }

}

document.addEventListener("DOMContentLoaded", async () => {

    await loadHistory();

});