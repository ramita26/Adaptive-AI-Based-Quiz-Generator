import Navbar from "../components/Navbar";
import "../styles/about.css";

function Contact() {
    return (
        <div className="container">
            <Navbar />

            <h1>CONTACT US</h1>

            <div className="contact">
                <h2>Customer Care: 1203456789</h2>

                <h2>Email Us At: email@gmail.com</h2>

                <h2>
                    <img src="/insta.jpg" alt="Instagram" />
                    <a
                        href="about:blank"
                        target="_blank"
                        rel="noreferrer"
                    >
                        Instagram
                    </a>
                </h2>

                <h2>
                    <img src="/face.jpg" alt="Facebook" />
                    <a
                        href="about:blank"
                        target="_blank"
                        rel="noreferrer"
                    >
                        Facebook
                    </a>
                </h2>

                <h2>
                    <img src="/x.jpg" alt="X" />
                    <a
                        href="about:blank"
                        target="_blank"
                        rel="noreferrer"
                    >
                        X
                    </a>
                </h2>
            </div>
        </div>
    );
}

export default Contact;