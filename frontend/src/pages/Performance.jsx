import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import api from "../services/api";
import "../styles/performance.css";

function Performance() {
    const navigate = useNavigate();

    const [subjects, setSubjects] = useState([]);
    const [selectedSubject, setSelectedSubject] = useState("");
    const [summary, setSummary] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [quote, setQuote] = useState("");

    const getUser = () => {
        try {
            const stored = localStorage.getItem("user");
            return stored ? JSON.parse(stored) : null;
        } catch (e) {
            console.error("Invalid user data:", e);
            return null;
        }
    };

    const user = getUser();

    useEffect(() => {
        if (!user) {
            navigate("/");
            return;
        }

        loadSubjects();
        loadQuote();
    }, []);

    async function loadSubjects() {
        try {
            const response = await api.get("/get_subjects", {
                params: { user_id: user.id }
            });

            setSubjects(Array.isArray(response.data) ? response.data : []);
        } catch (err) {
            console.error("SUBJECTS ERROR:", err);
            setError("Unable to load subjects.");
        }
    }

    async function loadQuote() {
        try {
            const lastId = localStorage.getItem("performance_last_quote");

            const response = await api.get("/get_quote", {
                params: {
                    page: "performance",
                    last_id: lastId || ""
                }
            });

            if (response.data?.success) {
                setQuote(response.data.quote || "");

                if (response.data.id !== undefined) {
                    localStorage.setItem(
                        "performance_last_quote",
                        String(response.data.id)
                    );
                }
            }
        } catch (err) {
            console.error("QUOTE ERROR:", err);
        }
    }

    function list(value) {
        if (!value) return [];

        return String(value)
            .split("\n")
            .map((item) => item.trim())
            .filter(Boolean);
    }

    async function loadSubjectProgress() {
        if (!selectedSubject) {
            setError("Please select a subject.");
            return;
        }

        setLoading(true);
        setError("");
        setSummary(null);

        try {
            const response = await api.get("/get_subject_summary", {
                params: {
                    user_id: user.id,
                    subject_id: selectedSubject
                }
            });

            const data = response.data;

            if (!data || data.success === false) {
                throw new Error(
                    data?.message || "Unable to load performance result."
                );
            }

            setSummary(data);
        } catch (err) {
            console.error("PERFORMANCE RESULT ERROR:", err);

            setError(
                err.response?.data?.message ||
                err.message ||
                "Unable to load performance result."
            );
        } finally {
            setLoading(false);
        }
    }

    const strengths = list(summary?.strengths);
    const weaknesses = list(summary?.weaknesses);
    const notAttempted = list(summary?.not_attempted_topics);
    const recommendations = list(summary?.recommendations);

    const history = Array.isArray(summary?.history)
        ? summary.history
        : [];

    function getTopicName(item) {
        return String(item || "")
            .split(" — ")[0]
            .trim();
    }

    function buildRecommendation() {
        const result = [];

        const weakTopics = weaknesses
            .filter((item) => !item.toLowerCase().includes("no major"))
            .map(getTopicName)
            .filter(Boolean);

        const unansweredTopics = notAttempted
            .filter((item) => !item.toLowerCase().includes("all questions"))
            .map(getTopicName)
            .filter(Boolean);

        if (weakTopics.length > 0) {
            const focusTopics = weakTopics.slice(0, 3).join(", ");

            result.push(
                `Focus first on ${focusTopics}. These topics need more practice.`
            );

            result.push(
                "Review the notes for these topics, then retry the questions you got wrong."
            );
        } else if (strengths.length > 0) {
            result.push(
                "Your current topics are mostly strong. Keep practising and try harder questions."
            );
        } else {
            result.push(
                "Review the subject notes and practise a few questions before your next quiz."
            );
        }

        if (unansweredTopics.length > 0) {
            result.push(
                `You also have unanswered questions in ${unansweredTopics.slice(0, 2).join(" and ")}. Try these before the next quiz.`
            );
        }

        if (recommendations.length === 0) {
            result.push(
                "Retake the quiz after revision and check whether your score improves."
            );
        }
        return result;
    }

    function getLineChartPoints() {
        if (history.length === 0) return "";

        const left = 70;
        const right = 830;
        const top = 35;
        const bottom = 275;

        return history
            .map((quiz, index) => {
                const x =
                    history.length === 1
                        ? (left + right) / 2
                        : left + (index / (history.length - 1)) * (right - left);

                const score = Math.max(
                    0,
                    Math.min(100, Number(quiz.score) || 0)
                );

                const y = bottom - (score / 100) * (bottom - top);

                return `${x},${y}`;
            })
            .join(" ");
    }

    function getPointPosition(index, score) {
        const left = 70;
        const right = 830;
        const top = 35;
        const bottom = 275;

        const x =
            history.length === 1
                ? (left + right) / 2
                : left + (index / (history.length - 1)) * (right - left);

        const safeScore = Math.max(
            0,
            Math.min(100, Number(score) || 0)
        );

        const y = bottom - (safeScore / 100) * (bottom - top);

        return { x, y };
    }

    function renderLineChart() {
        if (history.length === 0) {
            return (
                <p className="no-trend">
                    Complete at least one quiz to see your performance trend.
                </p>
            );
        }

        const firstScore = Number(history[0]?.score || 0);
        const lastScore = Number(history[history.length - 1]?.score || 0);
        const change = Math.round((lastScore - firstScore) * 100) / 100;

        return (
            <>
                <div className="trend-chart-wrapper">
                    <svg
                        className="trend-chart"
                        viewBox="0 0 900 360"
                        role="img"
                        aria-label="Quiz score line chart"
                    >
                        {[0, 25, 50, 75, 100].map((value) => {
                            const y = 275 - (value / 100) * 240;

                            return (
                                <g key={value}>
                                    <line
                                        x1="70"
                                        y1={y}
                                        x2="830"
                                        y2={y}
                                        className="chart-grid-line"
                                    />
                                    <text
                                        x="52"
                                        y={y + 5}
                                        className="chart-axis-label"
                                        textAnchor="end"
                                    >
                                        {value}%
                                    </text>
                                </g>
                            );
                        })}

                        <line
                            x1="70"
                            y1="35"
                            x2="70"
                            y2="275"
                            className="chart-axis-line"
                        />

                        <line
                            x1="70"
                            y1="275"
                            x2="830"
                            y2="275"
                            className="chart-axis-line"
                        />

                        <polyline
                            points={getLineChartPoints()}
                            className="chart-line"
                            fill="none"
                        />

                        {history.map((quiz, index) => {
                            const position = getPointPosition(
                                index,
                                quiz.score
                            );

                            return (
                                <g key={`${quiz.quiz_number}-${index}`}>
                                    <circle
                                        cx={position.x}
                                        cy={position.y}
                                        r="6"
                                        className="chart-point"
                                    />

                                    <text
                                        x={position.x}
                                        y="305"
                                        className="chart-quiz-label"
                                        textAnchor="middle"
                                    >
                                        Quiz {quiz.quiz_number}
                                    </text>

                                    <text
                                        x={position.x}
                                        y={position.y - 13}
                                        className="chart-score-label"
                                        textAnchor="middle"
                                    >
                                        {Number(quiz.score || 0)}%
                                    </text>
                                </g>
                            );
                        })}
                    </svg>
                </div>

                <div className="trend-summary">
                    {change > 0 && (
                        <span>
                            ↗ Your score improved by {change}% from the first
                            recorded quiz.
                        </span>
                    )}

                    {change < 0 && (
                        <span>
                            ↘ Your score dropped by {Math.abs(change)}% from
                            the first recorded quiz. Review the weak areas
                            before your next attempt.
                        </span>
                    )}

                    {change === 0 && (
                        <span>
                            → Your score is currently unchanged. Keep
                            practising the weak areas to improve.
                        </span>
                    )}
                </div>
            </>
        );
    }

    return (
        <div className="container performance-page">
            <Navbar />

            <h1 style={{ textAlign: "center" }}>
                Overall Performance
            </h1>

            <p className="page-quote">
                {quote ||
                    "Track your progress and understand where you can improve."}
            </p>

            <div className="performance-selector">
                <h3>Select Subject</h3>

                <select
                    className="subject-dropdown"
                    value={selectedSubject}
                    onChange={(e) => setSelectedSubject(e.target.value)}
                >
                    <option value="">Select Subject</option>

                    {subjects.map((subject) => (
                        <option key={subject.id} value={subject.id}>
                            {subject.name}
                        </option>
                    ))}
                </select>

                <br />
                <br />

                <button
                    className="load-btn"
                    onClick={loadSubjectProgress}
                    disabled={loading}
                >
                    {loading ? "Loading..." : "Load Result"}
                </button>
            </div>

            {error && (
                <div className="performance-error">
                    {error}
                </div>
            )}

            {summary && (
                <>
                    <section className="overall-box">
                        <h2>📊 Performance Summary</h2>

                        <div className="summary-grid">
                            <div className="summary-card">
                                <h4>Total Questions</h4>
                                <h2>{Number(summary.total_questions || 0)}</h2>
                            </div>

                            <div className="summary-card">
                                <h4>Attempted</h4>
                                <h2>{Number(summary.attempted || 0)}</h2>
                            </div>

                            <div className="summary-card">
                                <h4>Unattempted</h4>
                                <h2>{Number(summary.unattempted || 0)}</h2>
                            </div>

                            <div className="summary-card correct-card">
                                <h4>Correct</h4>
                                <h2>{Number(summary.correct || 0)}</h2>
                            </div>

                            <div className="summary-card wrong-card">
                                <h4>Wrong</h4>
                                <h2>{Number(summary.wrong || 0)}</h2>
                            </div>

                            <div className="summary-card accuracy-card">
                                <h4>Accuracy</h4>
                                <h2>{Number(summary.accuracy || 0)}%</h2>
                            </div>
                        </div>
                    </section>

                    <section className="overall-box learning-box">
                        <h2>🎯 Overall Learning Recommendation</h2>

                        <div className="learning-grid">
                            <div className="learning-card strong-learning">
                                <div className="learning-icon">✅</div>

                                <h3>Strong Areas</h3>

                                <ul>
                                    {strengths.map((item, index) => (
                                        <li key={index}>{item}</li>
                                    ))}
                                </ul>
                            </div>

                            <div className="learning-card weak-learning">
                                <div className="learning-icon">📖</div>

                                <h3>Needs Improvement</h3>

                                <ul>
                                    {weaknesses.map((item, index) => (
                                        <li key={index}>{item}</li>
                                    ))}
                                </ul>
                            </div>

                            <div className="learning-card pending-learning">
                                <div className="learning-icon">⏳</div>

                                <h3>Not Attempted</h3>

                                <ul>
                                    {notAttempted.map((item, index) => (
                                        <li key={index}>{item}</li>
                                    ))}
                                </ul>
                            </div>

                            <div className="learning-card action-learning">
                                <div className="learning-icon">💡</div>

                                <h3>What You Should Do</h3>

                                <ul>
                                    {buildRecommendation().map(
                                        (item, index) => (
                                            <li key={index}>{item}</li>
                                        )
                                    )}
                                </ul>
                            </div>
                        </div>
                    </section>

                    <section className="overall-box trend-box">
                        <h2>📈 Overall Quiz Performance Trend</h2>

                        {renderLineChart()}
                    </section>
                </>
            )}
        </div>
    );
}

export default Performance;