import { useEffect, useState } from "react";
import api from "../services/api";

function PageQuote({ page }) {

    const [quote,setQuote]=useState("");

    useEffect(()=>{

        async function loadQuote(){

            try{

                const response=await api.get("/get_quote",{

                    params:{page}

                });

                if(response.data.success){

                    setQuote(response.data.quote);
                }
            }
            catch(err){
                console.log(err);
            }
        }
        loadQuote();
    },[page]);

    return(
        <p className="page-quote">
            {quote}
        </p>
    );
}

export default PageQuote;