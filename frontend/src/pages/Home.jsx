import { useEffect, useState } from "react";
import Navbar from "../components/Navbar";
import ProfileCard from "../components/ProfileCard";
import PageQuote from "../components/PageQuote";
import "../styles/home.css";

function Home() {

    const [user, setUser] = useState(null);

    useEffect(() => {

        const data = localStorage.getItem("user");

        if (!data) {
            window.location.href = "/";
            return;
        }
        setUser(JSON.parse(data));

    }, []);

    return (
        <div className="container">
            <Navbar />
            <h1>HOME</h1>
            <PageQuote page="home"/>
            <ProfileCard user={user} />
        </div>
    );
}

export default Home;