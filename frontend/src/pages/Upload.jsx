import Navbar from "../components/Navbar";
import UploadCard from "../components/UploadCard";

function Upload(){

    return(
        <div className="container">
            <Navbar/>
            <h1>Upload Document</h1>
            <UploadCard/>
        </div>
    );
}

export default Upload;