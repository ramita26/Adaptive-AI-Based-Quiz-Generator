import { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import "../styles/login.css";

function Login() {

    const [isLogin, setIsLogin] = useState(true);

    const [loginData, setLoginData] = useState({
        userid: "",
        password: ""
    });

    const [registerData, setRegisterData] = useState({
        fullname: "",
        dob: "",
        userid: "",
        email: "",
        address: "",
        phone: "",
        password: "",
        confirm_password: ""
    });
    const navigate = useNavigate();
    
    const handleLogin = async (e) => {

        e.preventDefault();
    
        try{
    
            const response = await api.post("/login",{
    
                userid:loginData.userid,
                password:loginData.password
    
            });
    
            if(response.data.success){
    
                localStorage.setItem(
                    "user",
                    JSON.stringify(response.data.user)
                );
    
                localStorage.setItem(
                    "session_id",
                    response.data.session_id
                );
    
                navigate("/home");
    
            }
    
            else{
    
                alert(
                    response.data.message ||
                    "Invalid Credentials"
                );
    
            }
    
        }
    
        catch(error){
    
            console.log(error);
    
            alert("Login Failed");
    
        }
    
    };
    
    
    const handleRegister = async (e)=>{

        e.preventDefault();
    
        if(
            registerData.password!==registerData.confirm_password
        ){
    
            alert("Passwords do not match");
    
            return;
    
        }
    
        try{
    
            const response=await api.post(
    
                "/register",
    
                {
    
                    fullname:registerData.fullname,
    
                    dob:registerData.dob,
    
                    userid:registerData.userid,
    
                    email:registerData.email,
    
                    address:registerData.address,
    
                    phone:registerData.phone,
    
                    password:registerData.password
    
                }
    
            );
    
            if(response.data.success){
    
                alert("Registration Successful");
    
                setIsLogin(true);
    
            }
    
            else{
    
                alert(response.data.message);
    
            }
    
        }
    
        catch(error){
    
            console.log(error);
    
            alert("Registration Failed");
    
        }
    
    };
    

    return (
        <div className="login-page">
    
            <div className="login-card">
    
                <div className="toggle-wrapper">
    
                    <div
                        className={`toggle-slider ${isLogin ? "left" : "right"}`}
                    ></div>
    
                    <button
                        type="button"
                        className={`toggle-btn ${isLogin ? "active" : ""}`}
                        onClick={() => setIsLogin(true)}
                    >
                        Log In
                    </button>
    
                    <button
                        type="button"
                        className={`toggle-btn ${!isLogin ? "active" : ""}`}
                        onClick={() => setIsLogin(false)}
                    >
                        Register
                    </button>
    
                </div>
    
                {isLogin ? (
    
                    <form
                        className="login-form"
                        onSubmit={handleLogin}
                    >
    
                        <input
                            className="input-field"
                            placeholder="User Id"
                            value={loginData.userid}
                            onChange={(e) =>
                                setLoginData({
                                    ...loginData,
                                    userid: e.target.value
                                })
                            }
                        />
    
                        <input
                            type="password"
                            className="input-field"
                            placeholder="Enter Password"
                            value={loginData.password}
                            onChange={(e) =>
                                setLoginData({
                                    ...loginData,
                                    password: e.target.value
                                })
                            }
                        />
    
                        <label className="remember-row">
    
                            <input
                                type="checkbox"
                            />
    
                            <span>Remember Password</span>
    
                        </label>
    
                        <button
                            type="submit"
                            className="submit-btn"
                        >
                            Log In
                        </button>
    
                    </form>
    
                ) : (
    
                    <form
                        className="login-form"
                        onSubmit={handleRegister}
                    >
    
                        <input
                            className="input-field"
                            placeholder="Full Name"
                            value={registerData.fullname}
                            onChange={(e) =>
                                setRegisterData({
                                    ...registerData,
                                    fullname: e.target.value
                                })
                            }
                        />
    
                        <input
                            type="date"
                            className="input-field"
                            value={registerData.dob}
                            onChange={(e) =>
                                setRegisterData({
                                    ...registerData,
                                    dob: e.target.value
                                })
                            }
                        />
    
                        <input
                            className="input-field"
                            placeholder="User Id"
                            value={registerData.userid}
                            onChange={(e) =>
                                setRegisterData({
                                    ...registerData,
                                    userid: e.target.value
                                })
                            }
                        />
    
                        <input
                            type="email"
                            className="input-field"
                            placeholder="Email"
                            value={registerData.email}
                            onChange={(e) =>
                                setRegisterData({
                                    ...registerData,
                                    email: e.target.value
                                })
                            }
                        />
    
                        <input
                            className="input-field"
                            placeholder="Address"
                            value={registerData.address}
                            onChange={(e) =>
                                setRegisterData({
                                    ...registerData,
                                    address: e.target.value
                                })
                            }
                        />
    
                        <input
                            className="input-field"
                            placeholder="Phone Number"
                            value={registerData.phone}
                            onChange={(e) =>
                                setRegisterData({
                                    ...registerData,
                                    phone: e.target.value
                                })
                            }
                        />
    
                        <input
                            type="password"
                            className="input-field"
                            placeholder="Password"
                            value={registerData.password}
                            onChange={(e) =>
                                setRegisterData({
                                    ...registerData,
                                    password: e.target.value
                                })
                            }
                        />
    
                        <input
                            type="password"
                            className="input-field"
                            placeholder="Confirm Password"
                            value={registerData.confirm_password}
                            onChange={(e) =>
                                setRegisterData({
                                    ...registerData,
                                    confirm_password: e.target.value
                                })
                            }
                        />
    
                        <label className="remember-row">
    
                            <input type="checkbox" />
    
                            <span>I agree to terms</span>
    
                        </label>
    
                        <button
                            className="submit-btn"
                            type="submit"
                        >
                            Register
                        </button>
    
                    </form>
    
                )}
    
            </div>
    
        </div>
    );

}

export default Login;