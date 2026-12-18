"use strict";
(() => {
  const boot=globalThis.EMSE_SQLITE_BOOT;
  const status=document.getElementById("storage-mode");
  if(!boot){
    status.textContent="Storage: this browser";
    return;
  }
  let revision=boot.revision;
  let pending=null;
  let saving=false;
  let blocked=false;
  let waiters=[];
  status.textContent="Storage: local SQLite database";

  function resolveSaves(confirmed){
    const completed=waiters;
    waiters=[];
    completed.forEach(resolve=>resolve(confirmed));
  }

  async function flush(){
    if(saving||blocked||!pending)return;
    saving=true;
    status.textContent="Saving to local SQLite…";
    const state=pending;
    pending=null;
    try{
      const response=await fetch("/api/review-state",{
        method:"POST",headers:{"Content-Type":"application/json","X-Review-Token":boot.token},
        body:JSON.stringify({revision,corpus:boot.corpus,state}),
      });
      const payload=await response.json();
      if(!response.ok){
        if(response.status===409||response.status===403)blocked=true;
        throw new Error(payload.error||"The database did not confirm the save.");
      }
      revision=payload.revision;
      if(!pending){
        status.textContent="Saved in local SQLite";
        resolveSaves(true);
      }
    }catch(error){
      pending??=state;
      status.textContent=error.message+" Keep a portable backup.";
      // A later edit can retry a temporary failure. Conflicts require a reload.
      saving=false;
      resolveSaves(false);
      return;
    }
    saving=false;
    if(pending)void flush();
  }

  window.addEventListener("beforeunload",event=>{
    if(!pending&&!saving)return;
    event.preventDefault();
    event.returnValue=true;
  });
  globalThis.EMSE_DATABASE={
    state:boot.state,
    confirmed(){
      if(blocked)return Promise.resolve(false);
      if(!pending&&!saving)return Promise.resolve(true);
      return new Promise(resolve=>waiters.push(resolve));
    },
    save(state){
      pending=structuredClone(state);
      if(!blocked)void flush();
    },
  };
})();
