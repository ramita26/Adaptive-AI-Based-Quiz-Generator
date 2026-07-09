// website.js
var x = document.getElementById("loginForm");
var y = document.getElementById("registerForm");
var z = document.getElementById("btn");

// show / hide functions (no name collision)
function showLogin() {
    x.style.left = "50px";
    y.style.left = "450px";
    z.style.left = "0";
}

function showRegister() {
    x.style.left = "-400px";
    y.style.left = "50px";
    z.style.left = "110px";
}

// ---------------------
// HANDLE REGISTER
// ---------------------
async function handleRegister(event) {

    event.preventDefault();

    const pass = document.getElementById("reg-pass").value;
    const confirm = document.getElementById("reg-confirm-pass").value;

    if(pass !== confirm){
        alert("Passwords do not match.");
        return;
    }

    const data = {
        fullname: document.getElementById("reg-fullname").value,
        dob: document.getElementById("reg-dob").value,
        userid: document.getElementById("reg-userid").value,
        email: document.getElementById("reg-email").value,
        address: document.getElementById("reg-address").value,
        phone: document.getElementById("reg-phone").value,
        password: pass
    };

    try{

        const response = await fetch("/register",{
            method:"POST",
            headers:{
                "Content-Type":"application/json"
            },
            body:JSON.stringify(data)
        });

        const result = await response.json();

        if(result.success){

            alert("Registration Successful!");

            showLogin();

        }else{

            alert(result.message);

        }

    }catch(err){

        console.error(err);

        alert("Registration Failed. Check Flask terminal.");

    }

}

// ---------------------
// HANDLE LOGIN
// ---------------------
async function handleLogin(event) {
    event.preventDefault();

    let data = {
        userid: document.getElementById("userid").value,
        password: document.getElementById("pass").value
    };

    try {
        let response = await fetch("/login", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(data)
        });

        if (!response.ok) {
            throw new Error("Server error");
        }

        let result = await response.json();

        if (result.success) {
            localStorage.setItem("user", JSON.stringify(result.user));
            localStorage.setItem("session_id", result.session_id);   // ✅ ADD THIS
            window.location.href = "/dashboard";
        } else {
            alert("Login failed: " + (result.message || "Invalid credentials"));
        }

    } catch (err) {
        alert("Login failed: Server error");
        console.error("Login error:", err);
    }
}