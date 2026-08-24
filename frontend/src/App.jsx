import { BrowserRouter, Routes, Route } from "react-router-dom";

import Login from "./pages/Login";
import Home from "./pages/Home";
import Quiz from "./pages/Quiz";
import LatestResults from "./pages/LatestResults";
import Performance from "./pages/Performance";
import History from "./pages/History";
import About from "./pages/About";
import Contact from "./pages/Contact";

function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route
                    path="/"
                    element={<Login />}
                />

                <Route
                    path="/home"
                    element={<Home />}
                />

                <Route
                    path="/quiz"
                    element={<Quiz />}
                />

                <Route
                    path="/latest-results"
                    element={<LatestResults />}
                />

                <Route
                    path="/performance"
                    element={<Performance />}
                />

                <Route
                    path="/history"
                    element={<History />}
                />

                <Route
                    path="/about"
                    element={<About />}
                />

                <Route
                    path="/contact"
                    element={<Contact />}
                />
            </Routes>
        </BrowserRouter>
    );
}

export default App;