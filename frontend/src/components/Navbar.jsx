import { NavLink } from "react-router-dom";
import "../styles/Navbar.css";

function Navbar() {
    return (
        <div className="nav-buttonbox">

            <NavLink to="/about">
                <button>About Us</button>
            </NavLink>

            <NavLink to="/home">
                <button>Home</button>
            </NavLink>

            <NavLink to="/quiz">
                <button>Quiz</button>
            </NavLink>

            <NavLink to="/latest-results">
                <button>Latest</button>
            </NavLink>

            <NavLink to="/performance">
                <button>Performance</button>
            </NavLink>

            <NavLink to="/history">
                <button>History</button>
            </NavLink>

            <NavLink to="/contact">
                <button>Contact</button>
            </NavLink>

        </div>
    );
}

export default Navbar;