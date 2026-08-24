import { useState } from "react";
import UserDetails from "./UserDetails";

function ProfileCard({ user }) {
    const [photo,setPhoto]=useState(
        localStorage.getItem("profilePhoto") ||
        "/person2.jpg"
    );

    function uploadPhoto(e) {

        if (!e.target.files.length)
            return;

        const reader = new FileReader();

        reader.onload=(event)=>{
            setPhoto(event.target.result);
            localStorage.setItem(
                "profilePhoto",
                event.target.result
            );
        
        };
        reader.readAsDataURL(e.target.files[0]);
    }

    function removePhoto() {
        setPhoto("/person2.jpg");
        localStorage.removeItem("profilePhoto");
    }

    return (
        <div className="profile-card">
            <div className="left-section">
                <img
                    src={photo}
                    className="profile-image"
                    alt="Profile"
                />

                <input
                    type="file"
                    hidden
                    id="photo"
                    onChange={uploadPhoto}
                />

                <button
                    className="upload-btn"
                    onClick={() => document.getElementById("photo").click()}
                >
                    Upload Photo
                </button>

                <button
                    className="remove-btn"
                    onClick={removePhoto}
                >
                    Remove Photo
                </button>
            </div>
            <UserDetails user={user} />
        </div>
    );
}

export default ProfileCard;