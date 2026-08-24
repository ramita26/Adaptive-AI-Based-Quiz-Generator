import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import api from "../services/api";
import "../styles/latest_results.css";

function LatestResults() {
    const navigate = useNavigate();

    const [loading, setLoading] = useState(true);
    const [result, setResult] = useState(null);
    const [error, setError] = useState("");

    useEffect(() => {
        const storedUser = localStorage.getItem("user");

        if (!storedUser) {
            navigate("/");
            return;
        }

        try {
            const user = JSON.parse(storedUser);

            if (!user?.id) {
                setError("Invalid user information.");
                setLoading(false);
                return;
            }

            loadLatestResult(user.id);
        } catch (err) {
            console.error("USER DATA ERROR:", err);
            setError("Invalid login information.");
            setLoading(false);
        }
    }, [navigate]);

    const loadLatestResult = async (userId) => {
        try {
            setLoading(true);
            setError("");

            const response = await api.get("/get_latest_result", {
                params: {
                    user_id: userId
                }
            });

            console.log("LATEST RESULT:", response.data);

            if (response.data?.success) {
                setResult(response.data);
            } else {
                setResult(null);
            }
        } catch (err) {
            console.error("LATEST RESULT ERROR:", err);

            setError(
                err.response?.data?.message ||
                err.message ||
                "Unable to load latest quiz result."
            );
        } finally {
            setLoading(false);
        }
    };

    const getList = (value) => {
        if (!value) {
            return [];
        }

        return String(value)
            .split("\n")
            .map((item) => item.trim())
            .filter((item) => item.length > 0);
    };

    if (loading) {
        return (
            <div className="container latest-page">
                <Navbar />

                <main className="latest-container-main">
                    <div className="status-card">
                        <div className="status-icon">⏳</div>

                        <h2>Loading Latest Result</h2>

                        <p>
                            Please wait while we load your most recent quiz
                            performance.
                        </p>
                    </div>
                </main>
            </div>
        );
    }

    if (error) {
        return (
            <div className="container latest-page">
                <Navbar />

                <main className="latest-container-main">
                    <div className="status-card error-card">
                        <div className="status-icon">⚠️</div>

                        <h2>Unable to Load Result</h2>

                        <p>{error}</p>

                        <button
                            className="latest-action-btn"
                            onClick={() => navigate("/home")}
                        >
                            Back to Home
                        </button>
                    </div>
                </main>
            </div>
        );
    }

    if (!result) {
        return (
            <div className="container latest-page">
                <Navbar />

                <main className="latest-container-main">
                    <div className="status-card">
                        <div className="status-icon">📊</div>

                        <h2>No Quiz Completed Yet</h2>
                        <p>
                            Complete a quiz to see your latest performance
                            report here.
                        </p>

                        <button
                            className="latest-action-btn"
                            onClick={() => navigate("/quiz")}
                        >
                            Take Quiz
                        </button>
                    </div>
                </main>
            </div>
        );
    }

    const strengths = getList(result.strengths);
    const weaknesses = getList(result.weaknesses);
    const notAttemptedTopics = getList(
        result.not_attempted_topics
    );
    const recommendations = getList(
        result.recommendations
    );

    const total = Number(result.total || 0);
    const attempted = Number(result.attempted || 0);
    const unattempted = Number(result.unattempted || 0);
    const correct = Number(result.correct || 0);
    const wrong = Number(result.wrong || 0);
    const score = Number(result.score || 0);

    return (
        <div className="container latest-page">

            <Navbar />

            <main className="latest-container-main">

                <section className="page-heading">

                    <h1>
                        📊 Latest Quiz Performance
                    </h1>

                    <p>
                        <strong>
                            {result.subject || "Quiz"}
                        </strong>

                        {result.quiz_number
                            ? ` • Quiz ${result.quiz_number}`
                            : ""}
                    </p>

                </section>

                <section className="report-section">

                    <h2>Quiz Information</h2>

                    <div className="info-grid">

                        <div className="info-item">
                            <span>Date</span>

                            <strong>
                                {result.date || "-"}
                            </strong>
                        </div>


                        <div className="info-item">
                            <span>Day</span>

                            <strong>
                                {result.day || "-"}
                            </strong>
                        </div>


                        <div className="info-item">
                            <span>Started</span>

                            <strong>
                                {result.start || "-"}
                            </strong>
                        </div>


                        <div className="info-item">
                            <span>Finished</span>

                            <strong>
                                {result.end || "-"}
                            </strong>
                        </div>


                        <div className="info-item">
                            <span>Duration</span>

                            <strong>
                                {result.duration ?? 0} min
                            </strong>
                        </div>


                        <div className="info-item">
                            <span>Difficulty</span>

                            <strong className="capitalize">
                                {result.level || "-"}
                            </strong>
                        </div>

                    </div>

                </section>

                <section className="report-section">

                    <h2>Performance Summary</h2>

                    <div className="stats-grid">

                        <div className="stat-card">

                            <span className="stat-number">
                                {total}
                            </span>

                            <span className="stat-label">
                                Total Questions
                            </span>

                        </div>


                        <div className="stat-card">

                            <span className="stat-number">
                                {attempted}
                            </span>

                            <span className="stat-label">
                                Attempted
                            </span>

                        </div>


                        <div className="stat-card">

                            <span className="stat-number">
                                {unattempted}
                            </span>

                            <span className="stat-label">
                                Unattempted
                            </span>

                        </div>


                        <div className="stat-card correct-stat">

                            <span className="stat-number">
                                {correct}
                            </span>

                            <span className="stat-label">
                                Correct
                            </span>

                        </div>


                        <div className="stat-card wrong-stat">

                            <span className="stat-number">
                                {wrong}
                            </span>

                            <span className="stat-label">
                                Wrong
                            </span>

                        </div>


                        <div className="stat-card score-stat">

                            <span className="stat-number">
                                {score}%
                            </span>

                            <span className="stat-label">
                                Accuracy
                            </span>
                        </div>
                    </div>
                </section>


                <section className="recommendation-section">

                    <h2>
                        🎯 Learning Recommendation
                    </h2>

                    <p className="recommendation-intro">
                        Topic-wise analysis based on your answers in
                        this quiz.
                    </p>


                    <div className="recommendation-grid">

                        <div className="recommendation-card strong-card">

                            <div className="recommendation-icon">
                                ✅
                            </div>

                            <h3>
                                Strong Areas
                            </h3>

                            {strengths.length > 0 ? (
                                <ul>
                                    {strengths.map(
                                        (item, index) => (
                                            <li key={index}>
                                                {item}
                                            </li>
                                        )
                                    )}
                                </ul>
                            ) : (
                                <p className="empty-message">
                                    No strong topic identified yet.
                                </p>
                            )}

                        </div>

                        <div className="recommendation-card weak-card">

                            <div className="recommendation-icon">
                                📖
                            </div>

                            <h3>
                                Needs Improvement
                            </h3>

                            {weaknesses.length > 0 ? (
                                <ul>
                                    {weaknesses.map(
                                        (item, index) => (
                                            <li key={index}>
                                                {item}
                                            </li>
                                        )
                                    )}
                                </ul>
                            ) : (
                                <p className="empty-message">
                                    No major improvement area identified.
                                </p>
                            )}

                        </div>

                        <div className="recommendation-card pending-card">

                            <div className="recommendation-icon">
                                ⏳
                            </div>

                            <h3>
                                Not Attempted
                            </h3>

                            {notAttemptedTopics.length > 0 ? (
                                <ul>
                                    {notAttemptedTopics.map(
                                        (item, index) => (
                                            <li key={index}>
                                                {item}
                                            </li>
                                        )
                                    )}
                                </ul>
                            ) : (
                                <p className="empty-message">
                                    All questions were attempted.
                                </p>
                            )}

                        </div>

                        <div className="recommendation-card action-card">

                            <div className="recommendation-icon">
                                💡
                            </div>

                            <h3>
                                What You Should Do
                            </h3>

                            {recommendations.length > 0 ? (
                                <ul>
                                    {recommendations.map(
                                        (item, index) => (
                                            <li key={index}>
                                                {item}
                                            </li>
                                        )
                                    )}
                                </ul>
                            ) : (
                                <p className="empty-message">
                                    Continue practising the weak
                                    topics and retry the quiz.
                                </p>
                            )}

                        </div>
                    </div>
                </section>

                <div className="report-actions">

                    <button
                        className="latest-action-btn secondary-btn"
                        onClick={() => navigate("/home")}
                    >
                        Back to Home
                    </button>


                    <button
                        className="latest-action-btn"
                        onClick={() => navigate("/quiz")}
                    >
                        Take Another Quiz
                    </button>

                </div>
            </main>
        </div>
    );
}

export default LatestResults;