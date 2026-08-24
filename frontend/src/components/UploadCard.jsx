import { useState } from "react";
import api from "../services/api";

function UploadCard() {

    const [file,setFile]=useState(null);
    const [loading,setLoading]=useState(false);

    async function uploadDocument(e){

        e.preventDefault();

        if(!file){
            alert("Please choose a file.");
            return;
        }

        const formData=new FormData();
        formData.append("file",file);

        try{

            setLoading(true);

            const response=await api.post(
                "/upload_doc",
                formData,
                {
                    headers:{
                        "Content-Type":"multipart/form-data"
                    }
                }
            );

            if(response.data.success){
                alert("Document uploaded successfully.");
            }
            else{
                alert(response.data.message);
            }
        }

        catch(err){
            console.log(err);
            alert("Upload failed.");
        }

        finally{
            setLoading(false);
        }
    }

    return(

        <form
            onSubmit={uploadDocument}
            className="upload-container"
        >

            <input
                type="file"
                accept=".pdf,.docx"
                onChange={(e)=>setFile(e.target.files[0])}
            />

            <button
                type="submit"
            >
                {
                    loading
                    ?
                    "Uploading..."
                    :
                    "Upload"
                }
            </button>
        </form>
    );
}

export default UploadCard;