"use strict";
(() => {
  const {study,element,link,saveFile,csv}=EMSE;
  const root=document.getElementById("judgment-panel");
  const reviewers=["Reviewer A · Bento","Reviewer B"];
  const stances={
    SUPPORTED:"The answer supports the complete proposition.",
    CONTRADICTED:"The answer takes a stance contrary to the proposition.",
    INDETERMINATE:"The answer explicitly leaves the proposition unresolved.",
    ABSENT:"The answer does not address the proposition.",
    UNRATABLE:"The treatment of the proposition is insufficient to rate it as stated.",
  };
  const stanceExamples={
    SUPPORTED:"“The test asserts that should_retry(503) returns true.”",
    CONTRADICTED:"“The test asserts that should_retry(503) returns false.”",
    INDETERMINATE:"“I cannot establish whether the test asserts that return value.”",
    ABSENT:"The answer discusses other behavior and says nothing about this assertion.",
    UNRATABLE:"“The test calls should_retry(503).” The result asserted is unclear, so the complete proposition cannot be classified.",
  };
  const ordinals=["traceability","fidelity","coverage","clarity"];
  const scoreAnchors={
  "traceability": {
    "0": "A central relation or claim lacks a verifiable source locator, or its binding is wrong.",
    "1": "Some central relations or claims have compatible locators; a material traceability gap remains.",
    "2": "Central relations or claims and their relevant qualifiers have compatible, verifiable locators within the frozen sources."
  },
  "fidelity": {
    "0": "A central statement conflicts with the supplied source or turns an unresolved or qualified statement into unsupported certainty.",
    "1": "The account mixes faithful statements with a localized mismatch or omitted relevant qualification.",
    "2": "The account preserves the meaning, direction, polarity and relevant qualifications of the supplied source and distinguishes written expectations from observed results."
  },
  "coverage": {
    "0": "The output does not address the focal task or changes the task.",
    "1": "It addresses part of the predeclared focal requirements or relations; a material required element or explicit gap is omitted.",
    "2": "It addresses the frozen focal requirements or relations and explicitly identifies relevant unavailable evidence, without inventing new requirements."
  },
  "clarity": {
    "0": "The central account is too ambiguous or internally unclear to identify the intended relation, claim or evidence boundary.",
    "1": "The main account can be followed, but a material ambiguity remains in its wording, organization or explanation of limits.",
    "2": "The account is understandable and distinguishes claims, source support and relevant uncertainty or limits clearly."
  }
};
  const makeState=()=>({phase:"b",codebook:[],adjudication:{},findingAdjudication:{},profiles:reviewers.map(()=>({items:{},ratings:{},findings:{},complete:[]}))});
  const key="emse-review-workbench-historical-a-v1:"+study.corpus;
  const reviewerAFile="04_Individual_Assessments/Reviewer_A_Original.json";
  const legacyKey="emse-review-workbench-blinded-v1:"+study.corpus;
  let state=makeState(), selected=0, active=0, lastAnswer=null, currentView=null, archived=null, archiveRequest=null, archiveProfiles={};
  let selectedStance="", savedMessage="", persistence=true;
  const database=globalThis.EMSE_DATABASE;
  try {
    const loaded=database?JSON.stringify(database.state):localStorage.getItem(key);
    if(loaded)state=JSON.parse(loaded);
    else {
      const legacy=localStorage.getItem(legacyKey);
      if(legacy){
        const prior=JSON.parse(legacy);
        state.codebook=prior.codebook||[];
        if(prior.profiles?.[1])state.profiles[1]=prior.profiles[1];
      }
    }
  } catch {persistence=false;}
  const orderedAnswers=[...study.answers].sort((a,b)=>a.case.localeCompare(b.case)||EMSE.arms.indexOf(a.condition)-EMSE.arms.indexOf(b.condition));
  const expected=orderedAnswers.flatMap(answer=>study.references[answer.case].map(ref=>({answer,ref:ref.id})));
  const done=(who)=>expected.filter(({answer,ref})=>Boolean(itemRecord(who,answer.id,ref)));
  const canReveal=()=>state.phase==="consensus";
  const activeReviewer=()=>1;
  function navigate(details){
    document.dispatchEvent(new CustomEvent("emse:navigate",{detail:details}));
  }
  function workingReview(context){return context.mode==="review"&&!canReveal();}
  function saveCursor(answer,ref){
    state.profiles[1].cursor={answer,item:ref};
    store();
  }
  function nextEntry(entry,mode){
    const answer=entry.answer;
    if(mode==="review"&&!canReveal())saveCursor(answer.id,entry.ref);
    navigate({mode,case:answer.case,condition:answer.condition,item:entry.ref,round:answer.runs.find(r=>r.complete)?.round||1});
  }
  function nextIndex(context){
    return expected.findIndex(entry=>entry.answer.id===context.answer.id&&entry.ref===currentItem(context).id);
  }
  function stepItem(context,direction){
    const entry=expected[nextIndex(context)+direction];
    if(!entry)return false;
    if(entry.answer.id===context.answer.id){
      move(context.reference.findIndex(r=>r.id===entry.ref),context,true);
    }else nextEntry(entry,context.mode);
    return true;
  }
  function previousNext(context){
    const bar=element("div","",{class:"actions review-navigation"});
    const i=nextIndex(context);
    const before=plainButton("Previous item",()=>stepItem(context,-1));
    const after=plainButton("Next item",()=>stepItem(context,1));
    before.disabled=i<=0;
    after.disabled=i<0||i===expected.length-1;
    bar.append(before,paragraph(`Item ${i+1} of ${expected.length}`,"quiet"),after);
    return bar;
  }
  function store(){
    if(database){database.save(state);return;}
    try{localStorage.setItem(key,JSON.stringify(state));}
    catch{persistence=false;}
  }
  const codeButton=(text,action,pressed=false,title="")=>{
    const b=element("button",text,{type:"button",class:"choice","aria-pressed":String(pressed)});
    if(title)b.title=title;
    b.onclick=action;return b;
  };
  const plainButton=(text,action)=>{
    const b=element("button",text,{type:"button"});b.onclick=action;return b;
  };
  const label=(text,control)=>{const result=element("label",text);result.append(control);return result;};
  const section=(title,body)=>{const d=element("details");d.append(element("summary",title),body);return d;};
  const paragraph=(value,css="")=>element("p",value,css?{class:css}:{});
  const heading=value=>element("h2",value);
  const choose=(entries,value)=>{
    const select=element("select");
    for(const [key,text] of entries)select.append(element("option",text,{value:key}));
    select.value=value??"";return select;
  };
  function recordedLines(value){
    if(!Array.isArray(value))return value??"";
    return value.map(span=>Array.isArray(span)?span.join("–"):String(span)).join(", ");
  }
  function recordedField(target,label,value){
    if(value==null || !String(value).trim())return;
    const row=element("p","",{class:"recorded-field"});
    row.append(element("span",label,{class:"recorded-field-label"}),
      element("strong",String(value),{class:"recorded-value"}));
    target.append(row);
  }
  function showJudgmentFields(target,record,nextToAnswer=false){
    const lines=recordedLines(record.answer_lines_as_recorded??record.answer_lines);
    recordedField(target,"Reason",record.reason);
    recordedField(target,"Answer lines",lines);
    recordedField(target,"Evidence locator",record.evidence_locator);
    const first=parseInt(lines,10);
    if(nextToAnswer&&first>0)target.append(lineButton(first));
  }
  function markSavedInput(control,saved){
    if(saved==null || !String(saved).trim())return;
    const sync=()=>control.classList.toggle("recorded-value",control.value===String(saved));
    sync();
    control.addEventListener("input",sync);
  }
  function lineButton(number){
    return plainButton("Answer line "+number,()=>document.dispatchEvent(new CustomEvent("emse:answer-line",{detail:number})));
  }
  function sourceButton(a){
    return plainButton(a.name.split("/").at(-1)+` · lines ${a.first}–${a.last}`,()=>
      document.dispatchEvent(new CustomEvent("emse:source",{detail:a})));
  }
  function profile(){return state.profiles[selected];}
  function currentItem(context){return context.reference[active];}
  function viewProfile(who){
    return who===0?{...state.profiles[0],...archiveProfiles}:state.profiles[1];
  }
  function itemRecord(who,answer,item){return viewProfile(who).items?.[answer]?.[item];}
  function loadArchive(context){
    root.append(paragraph("Opening Reviewer A’s archived judgments…"));
    if(!archiveRequest){
      archiveRequest=new Promise((resolve,reject)=>{
        const script=element("script","",{src:"history-data.js","data-archive":"true"});
        script.onload=()=>{
          archived=EMSE_HISTORY;
          const items={}, ratings={};
          for(const [id,{data}] of Object.entries(archived)){
            items[id]=Object.fromEntries(data.item_judgments.map(r=>[r.item_id,{
              stance:r.stance,reason:r.reason,
              answer_lines:recordedLines(r.answer_lines_as_recorded),
              evidence_locator:"",
            }]));
            ratings[id]=Object.fromEntries(data.whole_answer_ratings.map(x=>[x.dimension,x]));
          }
          archiveProfiles={items,ratings};
          resolve();
        };
        script.onerror=()=>reject(new Error("Reviewer A’s archive could not be opened from this package."));
        document.head.append(script);
      });
    }
    archiveRequest.then(()=>{if(currentView===context)render(context);},
      error=>{if(currentView===context)root.append(paragraph(error.message,"missing"));});
  }
  function move(index,context,carryNotice=false){
    active=index;selectedStance="";
    if(!carryNotice)savedMessage="";
    if(workingReview(context))saveCursor(context.answer.id,currentItem(context).id);
    render(context);
  }
  function itemNavigation(context,check){
    const list=element("div","",{class:"item-nav","aria-label":"Reference items"});
    context.reference.forEach((ref,i)=>list.append(codeButton(String(i+1)+(check(ref.id)?" ✓":""),()=>move(i,context),i===active,ref.id)));
    return list;
  }
  function popNotice(text) {
    const out=root.querySelector(".resultbar"); if(out)out.textContent=text;
  }
  const scores=["0","1","2"];
  function recordedChoice(label,values,selected){
    const list=element("ul","",{class:"recorded-choices","aria-label":label});
    for(const value of values){
      const entry=element("li","",{class:"recorded-option"});
      if(value===String(selected??"")){
        entry.classList.add("recorded-selection");
        entry.append(element("span","✓",{"aria-hidden":"true"}),element("strong",value),
          element("span"," selected",{class:"visually-hidden"}));
      }else entry.append(element("span",value));
      list.append(entry);
    }
    return list;
  }
  function classification(selected){return recordedChoice("Recorded classification",Object.keys(stances),selected);}
  function recordedScore(value,headingText,empty="Pending"){
    const card=element("div","",{class:"recorded-score"});
    if(headingText)card.append(element("strong",headingText));
    if(value?.score!=null){
      card.append(recordedChoice("Recorded rating",scores,value.score));
      showJudgmentFields(card,value);
    }else card.append(paragraph(empty,"quiet"));
    return card;
  }
  function recordChoices(values,initial,pick) {
    const controls=element("div","",{class:"choice-list"});
    for(const [v,title] of values){
      const button=codeButton(v,()=>{
        for(const choice of controls.children)choice.setAttribute("aria-pressed","false");
        button.setAttribute("aria-pressed","true");pick(v);
      },initial===v,title);
      button.prepend(element("span","✓ ",{class:"choice-check","aria-hidden":"true"}));
      controls.append(button);
    }
    return controls;
  }
  function classificationGuide(){
    const body=element("div","",{class:"judgment-guide"});
    body.append(paragraph("Classify the answer’s stance on the complete proposition. A claim can support a proposition even when it conflicts with the code. The comparison against the study reference is a separate step."),
      paragraph("Practice proposition: The test asserts that should_retry(503) returns true.","quiet"));
    const options=element("dl","",{class:"decision-guide"});
    for(const [code,meaning] of Object.entries(stances)){
      const entry=element("dd",meaning);
      entry.append(paragraph(stanceExamples[code],"quiet"));
      options.append(element("dt",code),entry);
    }
    body.append(options);
    return section("When to choose each classification",body);
  }
  function ratingGuide(dimension){
    const body=element("div","",{class:"judgment-guide"});
    body.append(paragraph("Working anchors for the whole-answer scale. Apply the scale to this dimension separately.","quiet"));
    const options=element("dl","",{class:"decision-guide"});
    for(const score of scores)options.append(element("dt",score),element("dd",scoreAnchors[dimension][score]));
    body.append(options);
    return section("When to give 0, 1 or 2",body);
  }
  function anchorGroup(ref){
    const box=element("div","",{class:"actions"});
    ref.anchors.forEach(a=>box.append(sourceButton(a)));
    return box;
  }
  function saveReviewerB(){
    const p=state.profiles[1];
    const records=orderedAnswers.map(answer=>{
      const items=Object.entries(p.items[answer.id]||{}).map(([item_id,x])=>({item_id,stance:x.stance,reason:x.reason,
        answer_lines_as_recorded:x.answer_lines,evidence_locator:x.evidence_locator}));
      const ratings=Object.entries(p.ratings[answer.id]||{}).map(([dimension,r])=>({dimension,...r}));
      return {answer_id:answer.id,repository_case:answer.case,repository:answer.repository,
        condition:answer.condition,original_assessment_slot:null,complete_positions_with_identical_answer:
          answer.runs.filter(x=>x.complete).map(x=>x.slot),item_judgments:items,whole_answer_ratings:ratings,
        qualitative_findings:p.findings[answer.id]||[],qualitative_review_complete:p.complete.includes(answer.id)};
    });
    const output={schema:"emse-rq3-review-round/v1",corpus:study.corpus,
      reviewer:{id:"B",name:"Reviewer B",origin:"independent portal evaluation"},
      status:canReveal()?"complete":"draft",codebook:state.codebook,answers:records};
    saveFile("Reviewer_B_"+output.status+".json",JSON.stringify(output,null,2)+"\n","application/json");
  }
  function exportButtons(){
    const actions=element("div","",{class:"actions"});
    const exposed=canReveal() ? [0,1] : currentView?.author ? [0] : [activeReviewer()];
    if(exposed.includes(1))actions.append(plainButton("Save Reviewer B judgments (JSON)",saveReviewerB));
    if(exposed.includes(0))actions.append(link(reviewerAFile,"Reviewer A original judgments JSON"));
    actions.append(plainButton("Download review records",()=>{
      const out={schema:"emse-rq3-workbench/v1",corpus:study.corpus,phase:state.phase,
                 reviewers:exposed.map(i=>reviewers[i]),codebook:state.codebook,
                 records:exposed.map(viewProfile),adjudication:canReveal()?(state.adjudication||{}):{},
                 finding_adjudication:canReveal()?(state.findingAdjudication||{}):{}};
      saveFile("emse-rq3-review-records.json",JSON.stringify(out,null,2)+"\n","application/json");
    }));
    actions.append(plainButton("Download item decisions CSV",()=>{
      const rows=exposed.flatMap(i=>Object.entries(viewProfile(i).items||{}).flatMap(([answer,items])=>
        Object.entries(items).map(([item,value])=>({reviewer:reviewers[i],answer,item,...value}))));
      const fields=["reviewer","answer","item","stance","answer_lines","evidence_locator","reason"];
      saveFile("emse-rq3-item-decisions.csv",csv(fields,rows),"text/csv;charset=utf-8");
    }));
    return actions;
  }
  function reviewerReport(who){
    return plainButton("Generate Reviewer "+(who===0?"A":"B")+" report (HTML)",()=>{
      EMSE_REPORTS.downloadIndividual(reviewers[who],viewProfile(who),state.codebook,who===0||canReveal());
    });
  }
  function comparisonReports(){
    const tools=element("div","",{class:"actions report-actions"});
    const profiles=()=>[viewProfile(0),viewProfile(1)];
    tools.append(plainButton("Generate comparison report (HTML)",()=>{
      EMSE_REPORTS.downloadComparison(profiles(),reviewers,state.codebook,state.adjudication||{},state.findingAdjudication||{});
    }),plainButton("Download comparison items (CSV)",()=>{
      EMSE_REPORTS.downloadComparisonCsv(profiles(),state.adjudication||{});
    }));
    return tools;
  }
  function offlineRecovery(context){
    const scope=context.mode==="compare"&&canReveal()?"comparison":context.author?"reviewer-a":"reviewer-b";
    const tools=element("div");
    const actions=element("div","",{class:"actions report-actions"});
    const notice=paragraph("","quiet");
    notice.setAttribute("role","status");
    if(!persistence)notice.textContent="Browser storage is unavailable. Keep a portable backup.";
    const backup=plainButton("Save portable backup (JSON)",()=>{
      const payload={schema:EMSE_RECOVERY.format,corpus:study.corpus,scope,codebook:state.codebook};
      if(scope!=="reviewer-b")payload.a=state.profiles[0];
      if(scope!=="reviewer-a"){
        payload.b=state.profiles[1];payload.sealed=canReveal();
      }
      if(scope==="comparison"){
        payload.adjudication=state.adjudication||{};
        payload.findingAdjudication=state.findingAdjudication||{};
      }
      saveFile("EMSE_Backup_"+scope+".json",JSON.stringify(payload,null,2)+"\n","application/json");
    });
    const restore=plainButton("Open saved backup from this device",()=>{
      const picker=element("input","",{type:"file",accept:".json,application/json"});
      picker.onchange=async()=>{
        if(!picker.files.length)return;
        try{
          const patch=EMSE_RECOVERY.readBackup(JSON.parse(await picker.files[0].text()));
          if(scope==="reviewer-a"&&patch.scope!=="reviewer-a"||scope!=="reviewer-a"&&patch.scope==="reviewer-a"){
            throw new Error("Open Reviewer A to restore an A backup, or Reviewer B to restore a B backup.");
          }
          const book=patch.scope==="comparison"?patch.codebook:EMSE_RECOVERY.mergeCodebook(state.codebook,patch.codebook);
          const exists=p=>Object.keys(p.items||{}).length||Object.keys(p.drafts||{}).length||Object.keys(p.ratings||{}).length||
            Object.keys(p.findings||{}).length||p.complete.length;
          if((patch.a&&exists(state.profiles[0])||patch.b&&exists(state.profiles[1]))&&
              !confirm("Replace the matching local review with the selected backup?"))return;
          state.codebook=book;
          if(patch.a)state.profiles[0]=patch.a;
          if(patch.b){
            state.profiles[1]=patch.b;state.phase=patch.sealed?"consensus":"b";
            state.adjudication=patch.adjudication||{};state.findingAdjudication=patch.findingAdjudication||{};
          }
          store();
          savedMessage=patch.sealed?"Completed review restored. The comparison is available.":"Review restored from the selected file.";
          if(context.mode==="compare"&&canReveal())navigate({mode:"compare"});
          else {render(context);root.querySelector(".offline-notice").textContent=savedMessage;}
        }catch(error){notice.textContent=error.message;}
      };
      picker.click();
    });
    actions.append(backup,restore);
    if(!database&&scope==="reviewer-b"){
      actions.append(plainButton("Reset the local test round",()=>{
        if(!confirm("Clear this browser’s Reviewer B decisions, ratings and drafts? Export a backup first if you need these records."))return;
        const fresh=makeState();
        state.phase=fresh.phase;
        state.profiles[1]=fresh.profiles[1];
        state.adjudication=fresh.adjudication;
        state.findingAdjudication=fresh.findingAdjudication;
        store();
        navigate({mode:"review"});
        root.querySelector(".offline-notice").textContent="The local test round is reset.";
      }));
    }
    tools.append(paragraph("A portable backup records saved evaluations and any draft item fields so you can continue in another copy of this portal. A Reviewer B judgments JSON can also be opened here.","quiet"),
      actions,notice);
    const panel=section("Offline backups and recovery",tools);
    panel.className="offline-recovery";
    notice.classList.add("offline-notice");
    return panel;
  }
  function ratings(context){
    const {id}=context.answer, profileData=profile();
    const box=element("div");
    const selections={...profileData.ratings[id]};
    for(const dimension of ordinals){
      const field=element("fieldset");field.append(element("legend",dimension[0].toUpperCase()+dimension.slice(1)));
      const saved=String(selections[dimension]?.score??"");
      const cue=paragraph(saved?scoreAnchors[dimension][saved]:"Use the guide to choose a score for this dimension.","choice-cue");
      cue.setAttribute("role","status");
      field.append(recordChoices(scores.map(n=>[n,scoreAnchors[dimension][n]]),saved,n=>{
        const note=field.querySelector("textarea");
        selections[dimension]={score:Number(n),reason:note.value};
        cue.textContent=scoreAnchors[dimension][n];
      }),cue,ratingGuide(dimension));
      const reason=element("textarea");reason.value=selections[dimension]?.reason||"";reason.rows=2;
      reason.oninput=()=>{if(selections[dimension])selections[dimension].reason=reason.value;};
      markSavedInput(reason,profileData.ratings[id]?.[dimension]?.reason);
      field.append(label("Reason",reason));box.append(field);
    }
    box.append(plainButton("Save whole-answer ratings",()=>{
      profileData.ratings[id]=selections;store();popNotice("Whole-answer ratings saved for "+reviewers[selected]+".");
    }));
    return section("Whole-answer ratings",box);
  }
  const relationLabels={
    explicit:"Explicit in supplied material",
    relationship:"Requires relating sources",
    contradicted:"Contradicted by supplied evidence",
    unresolved:"Unresolved",
  };
  function recordedFinding(target,answer,finding){
    const category=state.codebook.find(x=>x.id===finding.category_id);
    const part=answer.parts.find(x=>x.part===finding.request_part);
    recordedField(target,"Category",category?.label||finding.category_id);
    recordedField(target,"Answer lines or omission",finding.lines);
    recordedField(target,"Evidence part",part?part.role+" · "+part.path.split("/").at(-1):finding.request_part);
    recordedField(target,"Source locator",finding.evidence_locator);
    recordedField(target,"Relationship to evidence",relationLabels[finding.evidence_relation]||finding.evidence_relation);
    recordedField(target,"Reason",finding.reason);
  }
  const relationRationales={
    explicit:"Choose when the material directly states the claim.",
    relationship:"Choose when linking passages or artifacts is necessary to reach the claim.",
    contradicted:"Choose when the supplied evidence is incompatible with the claim.",
    unresolved:"Choose when the supplied evidence leaves the claim open.",
  };
  function findings(context){
    const {id}=context.answer, box=element("div");
    const list=element("div");
    function renderList(){
      list.replaceChildren();
      for(const item of profile().findings[id]||[]){
        const wrap=element("div","",{class:"finding"});
        recordedFinding(wrap,context.answer,item);
        wrap.append(plainButton("Remove",()=>{
          if(!confirm("Remove this reasoning finding?"))return;
          profile().findings[id]=profile().findings[id].filter(x=>x.id!==item.id);store();renderList();
        }));
        list.append(wrap);
      }
    }
    renderList();box.append(list);
    const category=choose([["","Choose a category"],...state.codebook.map(c=>[c.id,c.label])],"");
    const evidence=choose([["","No linked artifact"],...context.answer.parts.map(p=>[String(p.part),p.role+" · "+p.path.split("/").at(-1)])],"");
    const range=element("input","",{placeholder:"e.g. 32–51 or omission"});
    const locator=element("input","",{placeholder:"e.g. source lines 34–39 or P02"});
    const relationship=choose([["","Choose if relevant"],...Object.entries(relationLabels)],"");
    const reason=element("textarea","",{rows:"2"});
    const form=element("div","",{class:"grid"});
    form.append(label("Reasoning category",category),label("Answer lines or omission",range),
        label("Evidence part",evidence),label("Source locator",locator),label("Relationship to evidence",relationship));
    const relationCue=paragraph("Use this field to explain how the claim relates to the supplied material.","choice-cue");
    relationCue.setAttribute("role","status");
    relationship.addEventListener("change",()=>{
      relationCue.textContent=relationRationales[relationship.value]||"Use this field to explain how the claim relates to the supplied material.";
    });
    box.append(form,relationCue,label("Reason for the finding",reason),plainButton("Record reasoning finding",()=>{
      if(!category.value||!range.value.trim()||!reason.value.trim()){popNotice("Choose a category and record its location and reason.");return;}
      const record={id:globalThis.crypto?.randomUUID?.()||String(Date.now()),category_id:category.value,lines:range.value.trim(),
        request_part:evidence.value?Number(evidence.value):null,evidence_locator:locator.value.trim(),
        evidence_relation:relationship.value,reason:reason.value.trim()};
      (profile().findings[id]??=[]).push(record);store();renderList();reason.value="";popNotice("Reasoning finding saved.");
    }));
    const codes=element("div");
    const cid=element("input","",{placeholder:"e.g. CATEGORY-01"});
    const cname=element("input");
    const definition=element("textarea","",{rows:"2"});
    codes.append(label("Category ID",cid),label("Name",cname),label("Definition",definition),plainButton("Add category",()=>{
      if(!cid.value.trim()||!cname.value.trim()||!definition.value.trim()){popNotice("Enter the category ID, name and definition.");return;}
      if(state.codebook.some(c=>c.id===cid.value.trim())){popNotice("This category ID already exists.");return;}
      const entry={id:cid.value.trim(),label:cname.value.trim(),definition:definition.value.trim()};
      state.codebook.push(entry);store();category.append(element("option",entry.label,{value:entry.id}));
      category.value=entry.id;cid.value=cname.value=definition.value="";popNotice("Category added to the local codebook.");
    }));
    const book=element("div");
    for(const entry of state.codebook) book.append(element("strong",entry.id+" · "+entry.label),paragraph(entry.definition));
    if(currentView?.author||state.phase==="b")book.append(codes);
    else if(!state.codebook.length)book.append(paragraph("No additional reasoning categories have been entered."));
    box.append(section("Reasoning categories from the agreed codebook",book));
    if(profile().complete.includes(id)){
      box.append(plainButton("Reopen qualitative review",()=>{
        profile().complete=profile().complete.filter(x=>x!==id);store();render(context);
      }));
    }else box.append(plainButton("Mark qualitative review complete",()=>{
      profile().complete.push(id);store();render(context);
    }));
    const details=section("Reasoning findings and evidence use",box);
    details.open=context.hint==="review-reasoning";return details;
  }
  function renderCompletedB(context){
    const {answer}=context;
    const status=element("div","",{class:"review-progress"});
    status.append(element("strong","Review completed"),
      paragraph("Reviewer B’s decisions are saved. Open Agreement to compare them with Reviewer A’s archive.","quiet"),
      plainButton("Save Reviewer B judgments (JSON)",saveReviewerB),
      plainButton("Open agreement",()=>navigate({mode:"compare"})));
    root.append(heading("Reviewer B · Recorded judgments"),status,reviewerReport(1),offlineRecovery(context));
    if(!answer){root.append(paragraph("This position has no complete answer or judgment.","missing"));return;}
    const p=viewProfile(1),ref=currentItem(context),record=itemRecord(1,answer.id,ref.id);
    root.append(previousNext(context),itemNavigation(context,id=>Boolean(itemRecord(1,answer.id,id))));
    const card=element("div","",{class:"review-card"});
    card.append(element("h3",ref.id),paragraph(ref.proposition),anchorGroup(ref));
    if(record){
      card.append(classification(record.stance));
      showJudgmentFields(card,record,true);
    }else card.append(paragraph("No item judgment was saved.","quiet"));
    root.append(card,classificationGuide());
    const scores=element("div");
    for(const [dimension,value] of Object.entries(p.ratings[answer.id]||{}))
      scores.append(element("h3",dimension[0].toUpperCase()+dimension.slice(1)),recordedScore(value),ratingGuide(dimension));
    if(!scores.childElementCount)scores.append(paragraph("No whole-answer ratings were recorded."));
    const findingsList=element("div");
    for(const finding of p.findings[answer.id]||[]){
      const block=element("div","",{class:"finding"});
      recordedFinding(block,answer,finding);
      findingsList.append(block);
    }
    if(!findingsList.childElementCount)findingsList.append(paragraph("No reasoning findings were recorded for this answer."));
    root.append(section("Whole-answer ratings",scores),section("Recorded reasoning findings",findingsList));
  }
  function renderReview(context){
    const {answer,reference}=context, ref=currentItem(context);
    if(canReveal()){renderCompletedB(context);return;}
    selected=activeReviewer();
    const top=element("div","",{class:"section-head"});
    top.append(heading("Record judgment"));root.append(top);
    const completed=done(selected).length;
    const progress=element("div","",{class:"review-progress"});
    progress.append(element("strong",reviewers[selected]+" · Independent round"),
      element("progress","",{max:String(expected.length),value:String(completed),"aria-label":"Reference item decisions recorded"}),
      paragraph(`${completed} / ${expected.length} item decisions · ${profile().complete.length} / ${study.answers.length} qualitative reviews closed`,"quiet"));
    if(!completed)progress.append(paragraph("No judgments have been recorded for Reviewer B in this browser.","quiet"));
    const remaining=expected.find(entry=>!itemRecord(selected,entry.answer.id,entry.ref));
    const pendingQualitative=orderedAnswers.find(answer=>!profile().complete.includes(answer.id));
    if(remaining){
      progress.append(plainButton("Go to next pending item",()=>nextEntry(remaining,"review")));
    }else if(pendingQualitative){
      progress.append(plainButton("Continue qualitative review",()=>navigate({mode:"review",case:pendingQualitative.case,
        condition:pendingQualitative.condition,hint:"review-reasoning"})));
    }else{
      const finish=plainButton("Finish B and save judgments (JSON)",async()=>{
        finish.disabled=true;
        state.phase="consensus";
        store();
        if(database&&!await database.confirmed()){
          state.phase="b";
          finish.disabled=false;
          return;
        }
        savedMessage="";
        saveReviewerB();
        navigate({mode:"review"});
      });
      progress.append(finish);
    }
    progress.append(plainButton("Save judgments (JSON)",saveReviewerB),reviewerReport(1));
    const cursor=profile().cursor;
    const prior=cursor&&expected.find(entry=>entry.answer.id===cursor.answer&&entry.ref===cursor.item);
    if(prior&&(prior.answer.id!==answer?.id||prior.ref!==ref.id))progress.append(plainButton("Resume last item",()=>nextEntry(prior,"review")));
    root.append(progress,offlineRecovery(context));
    if(!answer){root.append(paragraph("This position has no complete answer to judge.","missing"));return;}
    const saved=itemRecord(selected,answer.id,ref.id);
    const n=Object.keys(profile().items[answer.id]||{}).length;
    root.append(paragraph(`${n} of ${reference.length} items recorded · ${answer.id}`,"quiet"),
      previousNext(context),itemNavigation(context,id=>Boolean(itemRecord(selected,answer.id,id))));
    const card=element("div","",{class:"review-card"});
    card.append(element("h3",ref.id),paragraph(ref.proposition),anchorGroup(ref));root.append(card);
    const datum=profile().drafts?.[answer.id]?.[ref.id]||saved||{};
    let stance=datum.stance||selectedStance;
    root.append(element("h3","How does the answer treat this proposition?"));
    const cue=paragraph(stance?stances[stance]:"Read the proposition and the answer’s exact wording before choosing.","choice-cue");
    cue.setAttribute("role","status");
    const controls=recordChoices(Object.entries(stances),stance,v=>{stance=v;selectedStance=v;cue.textContent=stances[v];checkpoint();});
    root.append(controls,cue,classificationGuide());
    const lines=element("input","",{placeholder:"e.g. 28–30"});
    lines.value=datum.answer_lines||"";
    const loc=element("input","",{placeholder:"e.g. test lines 77–86; P04"});
    loc.value=datum.evidence_locator||"";
    const fields=element("div","",{class:"grid"});
    fields.append(label("Answer lines",lines),label("Evidence locator",loc));
    const reason=element("textarea","",{class:"reason",rows:"3"});
    reason.value=datum.reason||"";
    function checkpoint(){
      ((profile().drafts??={})[answer.id]??={})[ref.id]={stance,reason:reason.value,answer_lines:lines.value,evidence_locator:loc.value};
      saveCursor(answer.id,ref.id);
    }
    markSavedInput(lines,saved?.answer_lines);
    markSavedInput(loc,saved?.evidence_locator);
    markSavedInput(reason,saved?.reason);
    for(const input of [lines,loc,reason])input.addEventListener("input",checkpoint);
    root.append(fields,label("Reason for judgment",reason));
    const status=paragraph(savedMessage || (!persistence?"Browser storage is unavailable. Download the draft before closing.":""),"resultbar");
    status.setAttribute("role","status");
    const save=element("button","Save and next",{class:"primary",type:"button"});
    save.onclick=()=>{
      if(!stance||!reason.value.trim()){status.textContent="Choose a classification and give a reason.";return;}
      (profile().items[answer.id]??={})[ref.id]={stance,reason:reason.value.trim(),answer_lines:lines.value.trim(),
        evidence_locator:loc.value.trim()};
      if(profile().drafts?.[answer.id])delete profile().drafts[answer.id][ref.id];
      saveCursor(answer.id,ref.id);savedMessage=`${ref.id} saved for ${reviewers[selected]}.`;
      if(!stepItem(context,1))render(context);
    };
    top.append(save);
    root.append(status,ratings(context),findings(context),section("Download review data",exportButtons()));
  }
  function renderHistory(context){
    const ref=currentItem(context),answer=context.answer;
    root.append(heading("Reviewer A · Bento"),
      paragraph("29 answers · 221 item decisions · 116 whole-answer ratings from the original study.","quiet"),
      link(reviewerAFile,"Save original Reviewer A judgments (JSON)"));
    if(!answer){root.append(paragraph("This position has no complete answer or original judgment.","missing"));return;}
    if(!archived){loadArchive(context);return;}
    const h=archived[answer.id], byId=Object.fromEntries(h.data.item_judgments.map(x=>[x.item_id,x]));
    const agreements=context.reference.filter(r=>byId[r.id].stance===r.label.toUpperCase()).length;
    root.append(reviewerReport(0));
    if(context.author)root.append(offlineRecovery(context));
    root.append(paragraph(`${agreements} of ${context.reference.length} item judgments match the reference`,"resultbar"),
      previousNext(context),itemNavigation(context,id=>byId[id].stance===context.reference.find(r=>r.id===id).label.toUpperCase()));
    const old=byId[ref.id];
    const card=element("div","",{class:"review-card"});
    card.append(element("h3",ref.id),paragraph(ref.proposition),classification(old.stance),
      paragraph(`Reference: ${ref.label.toUpperCase()}`,"quiet"));
    showJudgmentFields(card,old,true);
    card.append(anchorGroup(ref));
    root.append(card,classificationGuide());
    const values=element("div");
    h.data.whole_answer_ratings.forEach(r=>values.append(
      element("h3",r.dimension[0].toUpperCase()+r.dimension.slice(1)),recordedScore(r),ratingGuide(r.dimension)));
    root.append(section("Original whole-answer ratings",values),link(h.path,"Open original assessment record"));
    if(context.author){
      selected=0;
      root.append(paragraph("You can record an additional RQ3 reading separately from your published assessment.","quiet"),
        findings(context),section("Download Reviewer A records",exportButtons()));
    }
  }
  function renderCompare(context) {
    const answer=context.answer;
    if(!canReveal()){
      const total=done(1).length;
      root.append(heading("Agreement is pending"),
        paragraph("Finish and save Reviewer B’s round to compare both sets of decisions."),
        paragraph(`${total} / ${expected.length} item decisions · ${state.profiles[1].complete.length} / ${study.answers.length} qualitative reviews closed`,"resultbar"),
        plainButton("Open Reviewer B",()=>navigate({mode:"review"})),offlineRecovery(context));
      return;
    }
    root.append(heading("Consensus round"));
    if(!archived){loadArchive(context);return;}
    const differences=expected.filter(({answer,ref})=>{
      const a=itemRecord(0,answer.id,ref),b=itemRecord(1,answer.id,ref);
      return a&&b&&a.stance!==b.stance;
    });
    const resolved=differences.filter(({answer,ref})=>Boolean(state.adjudication?.[answer.id]?.[ref]));
    const next=differences.find(({answer,ref})=>!state.adjudication?.[answer.id]?.[ref]);
    const categoryDisagreements=study.answers.flatMap(a=>state.codebook
      .filter(c=>Boolean(state.profiles[0].findings[a.id]?.some(x=>x.category_id===c.id)) !==
        Boolean(state.profiles[1].findings[a.id]?.some(x=>x.category_id===c.id)))
      .map(category=>({answer:a,category})));
    const findingsDone=categoryDisagreements.filter(({answer,category})=>state.findingAdjudication?.[answer.id]?.[category.id]);
    const findingNext=categoryDisagreements.find(({answer,category})=>!state.findingAdjudication?.[answer.id]?.[category.id]);
    const info=element("div","",{class:"review-progress"});
    info.append(element("strong","Discuss the independent decisions together"),
      paragraph(`${resolved.length} / ${differences.length} item discrepancies discussed across the corpus`,"quiet"),
      paragraph(`${findingsDone.length} / ${categoryDisagreements.length} category discrepancies discussed`,"quiet"));
    if(next)info.append(plainButton("Go to next item discrepancy",()=>nextEntry(next,"compare")));
    if(findingNext)info.append(plainButton("Go to next category discrepancy",()=>navigate({mode:"compare",case:findingNext.answer.case,
      condition:findingNext.answer.condition,hint:findingNext.category.id})));
    info.append(plainButton("Save Reviewer B judgments (JSON)",saveReviewerB),
      link(reviewerAFile,"Reviewer A original JSON"));
    root.append(info,comparisonReports(),offlineRecovery(context));
    if(!answer){root.append(paragraph("This position has no complete answer to compare.","missing"));return;}
    root.append(previousNext(context));
    const checked=context.reference.filter(r=>reviewers.every((_,i)=>itemRecord(i,answer.id,r.id)));
    const matches=checked.filter(r=>itemRecord(0,answer.id,r.id).stance===itemRecord(1,answer.id,r.id).stance);
    root.append(paragraph(`${matches.length} agreements in ${checked.length} jointly judged items · ${context.reference.length} items in this case`,"resultbar"));
    const table=element("table");const header=element("tr");
    for(const labelText of ["Item","Reviewer A · original","Reviewer B","Agreement"])header.append(element("th",labelText));
    const head=element("thead");head.append(header);table.append(head);
    const body=element("tbody");
    for(const [i,r] of context.reference.entries()){
      const x= itemRecord(0,answer.id,r.id), y=itemRecord(1,answer.id,r.id);
      const tr=element("tr");const first=element("td");
      first.append(codeButton(r.id,()=>move(i,context),i===active));tr.append(first);
      for(const judgment of [x,y]){
        const cell=element("td");
        if(judgment)cell.append(element("strong",judgment.stance,{class:"recorded-selection"}));
        else cell.textContent="Pending";
        tr.append(cell);
      }
      tr.append(element("td",x&&y?(x.stance===y.stance?"Match":"Different"):"Pending"));
      body.append(tr);
    }
    table.append(body);
    const scroll=element("div","",{class:"scroll"});scroll.append(table);root.append(scroll);
    const ref=currentItem(context);root.append(element("h3",ref.id),paragraph(ref.proposition),anchorGroup(ref));
    const reviewCards=element("div","",{class:"compare-pair"});
    for(const [i,name] of reviewers.entries()){
      const judgment=itemRecord(i,answer.id,ref.id),card=element("div","",{class:"review-card"});
      card.append(element("strong",name));
      if(judgment){
        card.append(classification(judgment.stance));
        showJudgmentFields(card,judgment,true);
      }else card.append(paragraph("Pending","quiet"));
      reviewCards.append(card);
    }
    root.append(reviewCards,classificationGuide());
    const scoreBox=element("div");
    const oldScores=archiveProfiles.ratings[answer.id]||{}, newScores=state.profiles[1].ratings[answer.id]||{};
    for(const dimension of ordinals){
      const a=oldScores[dimension],b=newScores[dimension];
      const pair=element("div","",{class:"compare-pair"});
      pair.append(recordedScore(a,"Reviewer A","Unavailable"),recordedScore(b,"Reviewer B"));
      scoreBox.append(element("h3",dimension[0].toUpperCase()+dimension.slice(1)),pair,ratingGuide(dimension));
    }
    root.append(section("Whole-answer ratings from A and B",scoreBox));
    if(reviewers.every((_,i)=>itemRecord(i,answer.id,ref.id))){
      const box=element("div");
      const adjudicated=state.adjudication?.[answer.id]?.[ref.id];
      const choice=choose([["","Choose a final code"],...Object.keys(stances).map(c=>[c,c]),["UNRESOLVED_IN_DISCUSSION","Unresolved after discussion"]],adjudicated?.stance||"");
      const note=element("textarea","",{rows:"2"});note.value=adjudicated?.reason||"";
      markSavedInput(choice,adjudicated?.stance);
      markSavedInput(note,adjudicated?.reason);
      const message=paragraph("","quiet");
      box.append(label("Adjudicated code",choice),label("Reason for the adjudication",note),plainButton("Save adjudication",()=>{
        if(!choice.value||!note.value.trim()){message.textContent="Choose a final code and record the reason.";return;}
        ((state.adjudication??={})[answer.id]??={})[ref.id]={stance:choice.value,reason:note.value.trim()};
        store();render(context);
      }),message);
      const record=section("Adjudication for "+ref.id,box);
      record.open=Boolean(adjudicated) || itemRecord(0,answer.id,ref.id).stance!==itemRecord(1,answer.id,ref.id).stance;
      if(adjudicated)message.textContent="Discussion decision saved beside the two independent records.";
      root.append(record);
    }
    const findingsAgreement=element("div");
    if(state.profiles.every(p=>p.complete.includes(answer.id))){
      if(!state.codebook.length)findingsAgreement.append(paragraph("No reasoning categories have been entered.","quiet"));
      for(const category of state.codebook){
        const findings=state.profiles.map(p=>(p.findings[answer.id]||[]).filter(x=>x.category_id===category.id));
        const match=(findings[0].length>0)===(findings[1].length>0);
        const card=element("div","",{class:"review-card"});
        card.append(element("h3",category.label+" · "+(match?"Match":"Different")));
        for(const [i,entry] of findings.entries()){
          card.append(element("strong",reviewers[i]));
          if(!entry.length)card.append(paragraph("No finding recorded","quiet"));
          for(const item of entry)recordedFinding(card,answer,item);
        }
        if(!match){
          const recorded=state.findingAdjudication?.[answer.id]?.[category.id];
          const decision=choose([["","Choose a consensus result"],["PRESENT","Present"],["ABSENT","Absent"],
            ["UNRESOLVED","Unresolved after discussion"]],recorded?.decision||"");
          const reason=element("textarea","",{rows:"2"});reason.value=recorded?.reason||"";
          markSavedInput(decision,recorded?.decision);
          markSavedInput(reason,recorded?.reason);
          const msg=paragraph(recorded?"Discussion decision saved.":"","quiet");
          card.append(label("Consensus on "+category.label,decision),label("Discussion reason",reason),
            plainButton("Save category discussion",()=>{
              if(!decision.value||!reason.value.trim()){msg.textContent="Choose an outcome and record the reason.";return;}
              ((state.findingAdjudication??={})[answer.id]??={})[category.id]={decision:decision.value,reason:reason.value.trim()};
              store();render(context);
            }),msg);
        }
        findingsAgreement.append(card);
      }
    }else findingsAgreement.append(paragraph("Both evaluators must mark the qualitative review complete to compare category presence.","quiet"));
    const findingsPanel=section("Reasoning category agreement for this answer",findingsAgreement);
    findingsPanel.open=Boolean(context.hint);
    root.append(findingsPanel);
    const saved=element("div");
    const comparisons=[["C0","C1-T"],["C1-T","C1-V"],["C0","C2"]];
    for(const [i, name] of reviewers.entries()){
      const p=state.profiles[i];
      saved.append(element("h3",name));
      for(const [left,right] of comparisons){
        const a=context.repository+"-"+left,b=context.repository+"-"+right;
        if(!Object.hasOwn(EMSE.answerById,a)||!Object.hasOwn(EMSE.answerById,b)){
          saved.append(paragraph(`${left} → ${right}: missing complete text in the archived corpus.`,"quiet"));continue;
        }
        if(!p.complete.includes(a)||!p.complete.includes(b)){
          saved.append(paragraph(`${left} → ${right}: both qualitative reviews must be marked complete.`,"quiet"));continue;
        }
        const categories=new Set((p.findings[a]||[]).concat(p.findings[b]||[]).map(x=>x.category_id));
        const rows=[...categories].map(id=>{
          const L=(p.findings[a]||[]).some(x=>x.category_id===id), R=(p.findings[b]||[]).some(x=>x.category_id===id);
          return id+" "+(L&&R?"persists":L?"disappears":"emerges");
        });
        saved.append(paragraph(`${left} → ${right} — ${rows.join("; ")||"No category recorded on either completed review."}`));
      }
    }
    root.append(section("Reasoning category transitions for this repository",saved),section("Download review data",exportButtons()));
  }
  function render({item:targetItem,...context}){
    currentView=context;
    const current=context.answer?.id||context.repository;
    if(lastAnswer!==current){active=0;selectedStance="";savedMessage="";lastAnswer=current;}
    if(targetItem){
      const index=context.reference.findIndex(x=>x.id===targetItem);
      if(index>=0){active=index;selectedStance="";}
    }
    root.replaceChildren();
    if(context.mode==="review")renderReview(context);
    else if(context.mode==="history")renderHistory(context);
    else if(context.mode==="compare")renderCompare(context);
  }
  globalThis.EMSE_JUDGMENTS={render,canReveal};
})();
