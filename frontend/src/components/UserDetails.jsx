function UserDetails({ user }) {

    if (!user) return null;

    return (

        <div className="right-section">
            <p><b>Full Name :</b> {user.fullname}</p>
            <p><b>Username :</b> {user.username}</p>
            <p><b>Date Of Birth :</b> {user.dob}</p>
            <p><b>Email :</b> {user.email}</p>
            <p><b>Address :</b> {user.address}</p>
            <p><b>Contact Number :</b> {user.phone}</p>
        </div>
    );
}

export default UserDetails;