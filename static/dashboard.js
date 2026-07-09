const user = JSON.parse(localStorage.getItem("user"));

if (!user) {
    alert("Please login again.");
    window.location.href = "/";
} else {
    document.querySelector(".text").innerHTML = `
        <h2>Full Name : ${user.fullname}</h2>
        <h2>Username : ${user.username}</h2>
        <h2>Date Of Birth : ${user.dob}</h2>
        <h2>Email-Id : ${user.email}</h2>
        <h2>Address : ${user.address}</h2>
        <h2>Contact Number : ${user.phone}</h2>
    `;
}
