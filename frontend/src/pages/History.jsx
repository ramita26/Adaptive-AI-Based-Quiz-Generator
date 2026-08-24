import { useEffect, useState } from "react";
import Navbar from "../components/Navbar";
import api from "../services/api";
import "../styles/history.css";

function History() {

    const user = JSON.parse(localStorage.getItem("user"));

    const [subjects, setSubjects] = useState([]);
    const [quizzes, setQuizzes] = useState([]);

    const [selectedSubject, setSelectedSubject] = useState("");
    const [selectedQuiz, setSelectedQuiz] = useState("");

    const [quote, setQuote] = useState("");
    const [quizTitle, setQuizTitle] = useState("");
    const [summary, setSummary] = useState(null);

    const [strengths, setStrengths] = useState([]);
    const [weaknesses, setWeaknesses] = useState([]);
    const [recommendations, setRecommendations] = useState([]);

    const [questions, setQuestions] = useState([]);
    const [offset, setOffset] = useState(0);
    const [hasMore, setHasMore] = useState(false);

    useEffect(() => {

        if (!user) {
            window.location.href = "/";
            return;
        }

        loadHistory();
        loadQuote();

    }, []);

    async function loadHistory() {

        try {

            const response = await api.get("/get_subjects", {
                params: {
                    user_id: user.id
                }
            });

            setSubjects(response.data);

        } catch (err) {
            console.error(err);
        }
    }

    async function loadHistoryQuizzes(subjectId) {

        setSelectedSubject(subjectId);
        setSelectedQuiz("");
        setQuestions([]);
        setSummary(null);

        if (!subjectId) {
            setQuizzes([]);
            return;
        }

        try {

            const response = await api.get(
                "/get_subject_quizzes",
                {
                    params: {
                        user_id: user.id,
                        subject_id: subjectId
                    }
                }
            );

            setQuizzes(response.data);

        } catch (err) {
            console.error(err);
        }
    }

    async function loadQuote() {

        try {

            const key = "history_last_quote";
            const lastId = localStorage.getItem(key);

            const response = await api.get("/get_quote", {
                params: {
                    page: "history",
                    last_id: lastId
                }
            });

            if (response.data.success) {

                setQuote(response.data.quote);

                localStorage.setItem(
                    key,
                    response.data.id
                );
            }
        } catch (err) {
            console.error(err);
        }
    }

    function fillList(text) {

        if (!text) {
            return [];
        }

        return text
            .split("\n")
            .filter(item => item.trim() !== "");
    }
    
    async function loadQuizTitle(sessionId) {

        try {

            const response = await api.get(
                "/get_quiz_report",
                {
                    params: {
                        session_id: sessionId
                    }
                }
            );

            const data = response.data;

            setQuizTitle(
                `${data.subject} - Quiz ${data.quiz_number}`
            );

            setStrengths(
                fillList(data.strengths)
            );

            setWeaknesses(
                fillList(data.weaknesses)
            );

            setRecommendations(
                fillList(data.recommendations)
            );

        } catch (err) {
            console.error(err);
        }
    }

    async function loadSummary(sessionId) {

        try {

            const response = await api.get(
                "/get_history_summary",
                {
                    params: {
                        session_id: sessionId
                    }
                }
            );

            setSummary(response.data);

        } catch (err) {
            console.error(err);
        }
    }

    async function loadMoreQuestions(sessionId, startOffset) {

        try {

            const response = await api.get(
                "/get_quiz_review",
                {
                    params: {
                        session_id: sessionId,
                        offset: startOffset
                    }
                }
            );

            const data = response.data;

            if (!data.success) {

                alert(data.message);
                return;

            }

            if (startOffset === 0) {
                setQuestions(data.questions);
            } 
            else {
                setQuestions(prev => [
                    ...prev,
                    ...data.questions
                ]);
            }

            setOffset(startOffset + 10);
            setHasMore(data.has_more);

        } catch (err) {
            console.error(err);
        }
    }

    async function viewHistory() {

        if (!selectedQuiz) {
            alert("Please select a quiz.");
            return;
        }
        setQuestions([]);
        setOffset(0);
        await loadQuizTitle(selectedQuiz);
        await loadSummary(selectedQuiz);

        await loadMoreQuestions(
            selectedQuiz,
            0
        );
    }

    function optionClass(question, option) {

        if (option === question.correct_option) {

            return "correct";

        }

        if (
            option === question.response_text &&
            !question.is_correct
        ) {
            return "wrong";
        }
        return "";
    }

    return (
        <div className="container">

        <Navbar />

        <h1>📜 Quiz History</h1>

        <p className="page-quote">
            {quote}
        </p>

        <div className="history-box">

            <label>Select Subject</label>

            <select
                value={selectedSubject}
                onChange={(e) =>
                    loadHistoryQuizzes(e.target.value)
                }
            >
                <option value="">
                    Select Subject
                </option>

                {subjects.map((subject) => (
                    <option
                        key={subject.id}
                        value={subject.id}
                    >
                        {subject.name}
                    </option>
                ))}

            </select>

            <label>Select Quiz</label>

            <select
                value={selectedQuiz}
                onChange={(e) =>
                    setSelectedQuiz(e.target.value)
                }
            >
                <option value="">
                    Select Quiz
                </option>

                {quizzes.map((quiz) => (
                    <option
                        key={quiz.session_id}
                        value={quiz.session_id}
                    >
                        Quiz {quiz.quiz_number} ({quiz.score}%)
                    </option>
                ))}

            </select>

            <button onClick={viewHistory}>
                View Result
            </button>

        </div>

        {quizTitle && (
            <h2
                style={{
                    textAlign: "center",
                    color: "#1565C0"
                }}
            >
                {quizTitle}
            </h2>
        )}

        {summary && (

            <>

                <div className="summary-box">

                    <div className="summary-item">
                        <h3>{summary.total}</h3>
                        <p>Total Questions</p>
                    </div>

                    <div className="summary-item">
                        <h3>{summary.attempted}</h3>
                        <p>Attempted</p>
                    </div>

                    <div className="summary-item">
                        <h3>{summary.unattempted}</h3>
                        <p>Unattempted</p>
                    </div>

                    <div className="summary-item">
                        <h3>{summary.correct}</h3>
                        <p>Correct</p>
                    </div>

                    <div className="summary-item">
                        <h3>{summary.wrong}</h3>
                        <p>Wrong</p>
                    </div>

                </div>

                <div
                    className="review-card"
                    style={{ marginTop: "30px" }}
                >

                    <h2>🎯 Learning Recommendation</h2>

                    <h3>✅ Strong Areas</h3>

                    <ul>
                        {strengths.map((item, index) => (
                            <li key={index}>
                                {item}
                            </li>
                        ))}
                    </ul>

                    <h3>📖 Needs Improvement</h3>

                    <ul>
                        {weaknesses.map((item, index) => (
                            <li key={index}>
                                {item}
                            </li>
                        ))}
                    </ul>

                    <h3>💡 Recommendations</h3>

                    <ul>
                        {recommendations.map((item, index) => (
                            <li key={index}>
                                {item}
                            </li>
                        ))}
                    </ul>

                </div>

                <div id="reviewContainer">

                    {questions.map((question, index) => {

                        const status =
                            !question.response_text
                                ? "⚪ Not Attempted"
                                : question.is_correct
                                ? "✅ Correct"
                                : "❌ Wrong";

                        return (

                            <div
                                className="review-card"
                                key={index}
                            >

                                <h3
                                    style={{
                                        color: "#1565C0"
                                    }}
                                >
                                    Question {index + 1}
                                </h3>

                                <p>
                                    <b>{question.question}</b>
                                </p>

                                <div
                                    className={`option ${optionClass(question, "A")}`}
                                >
                                    A. {question.option_a}
                                </div>

                                <div
                                    className={`option ${optionClass(question, "B")}`}
                                >
                                    B. {question.option_b}
                                </div>

                                <div
                                    className={`option ${optionClass(question, "C")}`}
                                >
                                    C. {question.option_c}
                                </div>

                                <div
                                    className={`option ${optionClass(question, "D")}`}
                                >
                                    D. {question.option_d}
                                </div>

                                <br />

                                <b>Your Answer:</b>{" "}
                                {question.response_text || "Not Attempted"}

                                <br />
                                <br />

                                <b>Correct Answer:</b>{" "}
                                {question.correct_option}

                                <br />
                                <br />

                                <b>Status:</b> {status}

                                <div className="explanation">

                                    <h4>Explanation</h4>

                                    <p>
                                        {question.explanation}
                                    </p>

                                </div>

                                <hr
                                    style={{
                                        marginTop: "25px"
                                    }}
                                />

                            </div>

                        );

                    })}

                </div>

                <div
                    style={{
                        textAlign: "center"
                    }}
                >

                    {hasMore && (

                        <button
                            onClick={() =>
                                loadMoreQuestions(
                                    selectedQuiz,
                                    offset
                                )
                            }
                        >
                            Show Next 10 Questions
                        </button>

                    )}

                </div>
            </>
        )}
    </div>
);
}

export default History;