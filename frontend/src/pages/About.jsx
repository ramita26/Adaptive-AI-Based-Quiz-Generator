import Navbar from "../components/Navbar";
import "../styles/about.css";

function About() {
    return (
        <div className="container">
            <Navbar />

            <h1>ABOUT US</h1>

            <p>
                🧠✨ Our Adaptive Quiz Generator is an intelligent learning
                platform designed to make studying more personalized,
                effective, and engaging! 📚💡
            </p>

            <p>
                📄🔍 The system analyzes the learning material uploaded by the
                user and automatically generates quiz questions based on that
                content. 🤖❓
            </p>

            <p>
                🎯📈 It starts with easy-level questions and gradually increases
                the difficulty as the user demonstrates better understanding.
                🚀🌟
            </p>

            <p>
                💪📖 If a learner struggles with a concept, the system adapts by
                providing more practice at the same level, ensuring strong
                conceptual clarity. 🎓✨
            </p>

            <p>
                📊🔒 User progress is securely stored and tracked, allowing
                learners to resume their journey anytime and visualize their
                improvement over time. 📈🏆
            </p>

            <p>
                🌟🎉 Our goal is to boost confidence, strengthen understanding,
                and create a smarter way of learning through adaptive
                technology. 🚀🧩
            </p>
        </div>
    );
}

export default About;