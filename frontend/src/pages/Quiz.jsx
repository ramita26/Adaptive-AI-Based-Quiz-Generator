import { useEffect, useState } from "react";
import Navbar from "../components/Navbar";
import api from "../services/api";
import "../styles/quiz.css";

function Quiz() {
    const [subject, setSubject] = useState("");
    const [file, setFile] = useState(null);
    const [showStart, setShowStart] = useState(false);
    const [showQuestionBox, setShowQuestionBox] = useState(false);

    const [question, setQuestion] = useState(null);
    const [score, setScore] = useState(null);

    const [result, setResult] = useState("");
    const [explanation, setExplanation] = useState("");

    const [level, setLevel] = useState("easy");
    const [currentItemId, setCurrentItemId] = useState(null);

    const [showNext, setShowNext] = useState(false);
    const [showEnd, setShowEnd] = useState(false);
    const [selectedOption, setSelectedOption] = useState(null);
    const [correctOption, setCorrectOption] = useState("");
    const [answered, setAnswered] = useState(false);
    const [hint, setHint] = useState("");
    const [showHint, setShowHint] = useState(false);

    useEffect(() => {
        const user = localStorage.getItem("user");

        if (!user) {
            alert("Please login to continue");
            window.location.href = "/";
        }
    }, []);

    const generateQuestions = async () => {
        const user = JSON.parse(localStorage.getItem("user"));

        if (!subject || !file) {
            alert("Please enter subject name and select a file");
            return;
        }

        try {
            const check = await api.get("/check_subject", {
                params: {
                    user_id: user.id,
                    subject
                }
            });

            if (check.data.exists) {
                const confirmUpload = window.confirm(
                    "Subject already exists. Upload again?"
                );

                if (!confirmUpload) return;
            }

            const formData = new FormData();
            formData.append("file", file);
            formData.append("user_id", user.id);
            formData.append("subject", subject);

            const response = await api.post("/upload_doc", formData);

            if (!response.data.success) {
                alert(response.data.message);
                return;
            }

            localStorage.setItem("subject_id", response.data.subject_id);
            localStorage.setItem("session_id", response.data.session_id);
            localStorage.setItem("quiz_number", response.data.quiz_number);

            setShowStart(true);

            alert(
                `${response.data.questions} Questions Generated\nSubject: ${subject}\nQuiz No: ${response.data.quiz_number}`
            );
        } catch (err) {
            console.error(err);
            alert("Upload failed.");
        }
    };

    const loadScore = async () => {
        const sessionId = localStorage.getItem("session_id");

        if (!sessionId) return;

        try {
            const response = await api.get("/get_score", {
                params: {
                    session_id: sessionId
                }
            });

            setScore(response.data);
        } catch (err) {
            console.error(err);
        }
    };

    const loadQuestion = async () => {
        try {
            const user = JSON.parse(localStorage.getItem("user"));

            const response = await api.get("/next_question", {
                params: {
                    user_id: user.id,
                    subject_id: localStorage.getItem("subject_id"),
                    level,
                    session_id: localStorage.getItem("session_id")
                }
            });

            const data = response.data;

            if (!data.success || data.finished) {
                setQuestion(null);
                setShowNext(false);
                setShowEnd(true);
                return;
            }

            setQuestion(data.question);
            setCurrentItemId(data.question.id);
            setLevel(data.level);

            setResult("");
            setExplanation("");

            setAnswered(false);
            setSelectedOption(null);
            setCorrectOption("");
            setHint("");
            setShowHint(false);

            setShowNext(false);
            setShowEnd(false);
        } catch (err) {
            console.error(err);
        }
    };
    
    const submitAnswer = async (choice) => {
        if (answered) return;
    
        try {
            const user = JSON.parse(localStorage.getItem("user"));
    
            const response = await api.post("/submit_answer", {
                user_id: user.id,
                item_id: currentItemId,
                response: choice,
                session_id: localStorage.getItem("session_id")
            });
    
            const data = response.data;
    
            if (!data.success) {
                setResult("Unable to submit answer.");
                return;
            }
    
            setAnswered(true);
            setSelectedOption(choice);
            setCorrectOption(data.correct_option);
    
            if (data.correct === 1) {
                setResult("✅ Correct Answer");
            } else {
                setResult(`❌ Wrong Answer\nCorrect Answer: ${data.correct_option}`);
            }
    
            setExplanation(data.explanation);
            setLevel(data.level);
    
            await loadScore();
    
            if (data.answered >= data.total) {
                setShowNext(false);
                setShowEnd(true);
            } else {
                setShowNext(true);
                setShowEnd(true);
            }
        } catch (err) {
            console.error(err);
            setResult("Server Error");
        }
    };
    
    
    const getHint = async () => {
        if (!question) return;
    
        try {
            const response = await api.post("/get_hint", {
                question: question.question
            });
    
            if (response.data.success) {
                setHint(response.data.hint);
                setShowHint(true);
            }
        } catch (err) {
            console.error(err);
        }
    };
    
    
    async function endQuiz() {
        if (!window.confirm("Are you sure you want to end the quiz?")) {
            return;
        }
    
        try {
            const sessionId = localStorage.getItem("session_id");
    
            if (!sessionId) {
                alert("Quiz session not found.");
                return;
            }
    
            const response = await fetch("http://127.0.0.1:5000/end_quiz", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    session_id: sessionId
                })
            });
    
            const text = await response.text();
    
            console.log("END QUIZ STATUS:", response.status);
            console.log("END QUIZ RESPONSE:", text);
    
            let data;
    
            try {
                data = JSON.parse(text);
            } catch (error) {
                console.error("Invalid backend response:", text);
    
                alert(
                    "Backend returned an invalid response.\n\n" +
                    "Response: " + text.substring(0, 300)
                );
    
                return;
            }
    
            if (!response.ok || !data.success) {
                alert(
                    "Unable to end quiz.\n\n" +
                    (data.message || "Unknown backend error")
                );
    
                return;
            }
    
            localStorage.setItem("last_session_id", sessionId);
            localStorage.removeItem("session_id");
    
            window.location.href = "/latest-results";
    
        } catch (error) {
            console.error("END QUIZ ERROR:", error);
    
            alert(
                "Could not connect to Flask backend.\n\n" +
                "Make sure Flask is running on port 5000."
            );
        }
    }
    

    const startQuiz = async () => {
        setShowStart(false);
        setShowQuestionBox(true);

        await loadScore();
        await loadQuestion();
    };

    return (
        <div className="container">
            <Navbar />

            <div className="center-wrapper">
                <h1>Adaptive Quiz</h1>

                <h2>Upload New Subject</h2>

                <input
                    type="text"
                    placeholder="Enter Subject Name"
                    value={subject}
                    onChange={(e) => setSubject(e.target.value)}
                />

                <input
                    type="file"
                    onChange={(e) => setFile(e.target.files[0])}
                />

                <button onClick={generateQuestions}>
                    Generate Questions
                </button>

                {showStart && (
                    <button onClick={startQuiz}>
                        Start Quiz
                    </button>
                )}

                {showQuestionBox && (
                    <div id="questionBox">
                        <hr />

                        {score && (
                            <div className="score-box">
                                <h3>Current Progress</h3>

                                <p><b>Level:</b> {score.level}</p>

                                <p><b>Accuracy:</b> {score.score}%</p>

                                <p>
                                    <b>Answered:</b>{" "}
                                    {Number(score.correct) + Number(score.wrong)}/{score.total}
                                </p>

                                <p><b>Correct:</b> {score.correct}</p>

                                <p><b>Wrong:</b> {score.wrong}</p>
                            </div>
                        )}

                        {question ? (
                            <>
                                <h3>{question.question}</h3>

                                <div id="options">
                                    {["A", "B", "C", "D"].map((option) => {
                                        const value = question[`option_${option.toLowerCase()}`];

                                    let className = "option-btn";

                                    if (answered) {
                                        if (correctOption === option) {
                                            className += " correct-btn";
                                        } else if (selectedOption === option) {
                                            className += " wrong-btn";
                                        }
                                    }

                                    return (
                                        <button
                                            key={option}
                                            className={className}
                                            disabled={answered}
                                            onClick={() => submitAnswer(option)}
                                        >
                                            {value}
                                        </button>
                                    );
                                })}
                            </div>

                            <p style={{ whiteSpace: "pre-line" }}>{result}</p>
                            <button onClick={getHint}>💡 Need Hint???</button>
                            {showHint && (
                                <div id="hintBox">
                                    <b>💡 Hint:</b>
                                    <br />
                                    {hint}
                                </div>
                            )}

                                <p>{explanation && (
                                    <>
                                        <hr />
                                        <p><b>Explanation</b></p>
                                        <p>{explanation}</p>
                                        </>
                                    )}
                                </p>

                                {showNext && (
                                    <button className="next-btn" onClick={loadQuestion}>
                                        Next Question
                                    </button>
                                )}

                                {showEnd && (
                                    <button className="end-btn"
                                    onClick={endQuiz}>
                                        End Quiz
                                    </button>
                                )}
                            </>
                        ) : (
                            <>
                                <h3>🎉 Quiz Completed!</h3>

                                <button className="end-btn" onClick={endQuiz}>
                                    Submit Quiz
                                </button>
                            </>
                        )}
                    </div>
                )}
            </div>
        </div>
    );
}

export default Quiz;