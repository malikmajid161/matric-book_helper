/** Bound phone requests so a blocked LAN connection cannot spin forever. */
export async function requestWithTimeout(url:string,options:RequestInit={},timeout=45000){
  const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),timeout);
  try{return await fetch(url,{...options,signal:controller.signal});}
  catch(error){if(controller.signal.aborted)throw new Error('The textbook server did not respond. Check the connection and retry.');throw error;}
  finally{clearTimeout(timer);}
}
