"use strict";
(() => {
  const {study,answerById}=EMSE;
  const stances=["SUPPORTED","CONTRADICTED","INDETERMINATE","ABSENT","UNRATABLE"];
  const dimensions=["traceability","fidelity","coverage","clarity"];
  const format="emse-study-offline-backup/v1";
  function check(value,message){if(!value)throw new Error(message);}
  const object=value=>value!==null&&typeof value==="object"&&!Array.isArray(value);
  const text=value=>typeof value==="string"?value:"";
  const entries=value=>Object.entries(object(value)?value:{});
  function answer(id){
    check(Object.hasOwn(answerById,id),"The backup refers to an unknown answer.");
    return answerById[id];
  }
  function validItem(id,ref){
    return study.references[answer(id).case].some(x=>x.id===ref);
  }
  function normalizeLines(value){
    return Array.isArray(value)?value.map(span=>Array.isArray(span)?span.join("–"):span).join(", "):text(value);
  }
  function decisionMap(value,draft=false){
    return Object.fromEntries(entries(value).map(([id,items])=>[answer(id).id,Object.fromEntries(entries(items).map(([ref,item])=>{
      check(validItem(id,ref)&&object(item),"The backup contains an unknown item or invalid decision.");
      const stance=text(item.stance);
      check(stances.includes(stance)||(draft&&stance===""),"The backup contains an invalid classification.");
      const reason=text(item.reason);
      check(draft||Boolean(reason.trim()),"A recorded item in the backup has no reason.");
      return [ref,{stance,reason,answer_lines:normalizeLines(item.answer_lines??item.answer_lines_as_recorded),
        evidence_locator:text(item.evidence_locator)}];
    }))]));
  }
  function ratingMap(value){
    return Object.fromEntries(entries(value).map(([id,ratings])=>[answer(id).id,Object.fromEntries(entries(ratings).map(([name,rating])=>{
      check(dimensions.includes(name)&&object(rating)&&[0,1,2].includes(rating.score),"The backup contains an invalid rating.");
      return [name,{score:rating.score,reason:text(rating.reason)}];
    }))]));
  }
  function findingMap(value){
    return Object.fromEntries(entries(value).map(([id,findings])=>{
      answer(id);
      check(Array.isArray(findings),"The backup contains invalid findings.");
      return [id,findings.map((finding)=>{
        check(object(finding)&&text(finding.id)&&text(finding.category_id),"The backup contains an invalid finding.");
        const part=finding.request_part;
        check(part==null||answer(id).parts.some(p=>p.part===part),"The backup contains an unknown evidence part.");
        return {id:finding.id,category_id:finding.category_id,lines:text(finding.lines),reason:text(finding.reason),
          request_part:part??null,evidence_locator:text(finding.evidence_locator),evidence_relation:text(finding.evidence_relation)};
      })];
    }));
  }
  function profile(value){
    check(object(value),"The backup does not contain a valid review.");
    const complete=Array.isArray(value.complete)?[...new Set(value.complete.map(id=>answer(id).id))]:[];
    let cursor=null;
    if(object(value.cursor)){
      check(validItem(value.cursor.answer,value.cursor.item),"The saved navigation position is invalid.");
      cursor={answer:value.cursor.answer,item:value.cursor.item};
    }
    return {items:decisionMap(value.items),ratings:ratingMap(value.ratings),findings:findingMap(value.findings),
      complete,drafts:decisionMap(value.drafts,true),cursor};
  }
  function categories(data){
    check(Array.isArray(data),"The backup’s codebook is invalid.");
    const result=data.map(value=>{
      check(object(value)&&text(value.id)&&text(value.label),"The backup contains an invalid category.");
      return {id:value.id,label:value.label,definition:text(value.definition)};
    });
    check(new Set(result.map(x=>x.id)).size===result.length,"The backup contains duplicate category IDs.");
    return result;
  }
  function consensus(value,qualitative=false){
    const allowed=qualitative?["PRESENT","ABSENT","UNRESOLVED"]:[...stances,"UNRESOLVED_IN_DISCUSSION"];
    const field=qualitative?"decision":"stance";
    return Object.fromEntries(entries(value).map(([id,map])=>[answer(id).id,Object.fromEntries(entries(map).map(([code,data])=>{
      check((qualitative||validItem(id,code))&&object(data)&&allowed.includes(data[field]),"The backup contains an invalid consensus decision.");
      return [code,{[field]:data[field],reason:text(data.reason)}];
    }))]));
  }
  function finished(working){
    return study.answers.every(a=>working.complete.includes(a.id)&&study.references[a.case].every(r=>working.items[a.id]?.[r.id]));
  }
  function roundB(payload){
    check(payload.reviewer?.id==="B"&&Array.isArray(payload.answers),"Select a Reviewer B export or a portable backup.");
    const items={},ratings={},findings={},complete=[],seen=new Set();
    for(const row of payload.answers){
      check(object(row),"Invalid answer in the selected file.");
      const a=answer(row.answer_id);
      check(!seen.has(a.id)&&a.condition===row.condition,"An answer is duplicated or has a mismatched condition.");
      seen.add(a.id);
      check(Array.isArray(row.item_judgments)&&Array.isArray(row.whole_answer_ratings),"The export is missing item judgments or ratings.");
      const record=Object.fromEntries(row.item_judgments.map(r=>[r.item_id,r]));
      const scores=Object.fromEntries(row.whole_answer_ratings.map(r=>[r.dimension,r]));
      check(Object.keys(record).length===row.item_judgments.length&&Object.keys(scores).length===row.whole_answer_ratings.length,"An item or rating appears twice.");
      items[a.id]=record;ratings[a.id]=scores;findings[a.id]=row.qualitative_findings||[];
      if(row.qualitative_review_complete===true)complete.push(a.id);
    }
    return profile({items,ratings,findings,complete});
  }
  function readBackup(value){
    check(object(value)&&value.corpus===study.corpus,"This file does not match the study corpus in this package.");
    const codebook=categories(value.codebook||[]);
    if(value.schema==="emse-rq3-review-round/v1"){
      const b=roundB(value);
      if(value.status==="complete")check(finished(b),"The file is marked complete but some decisions or qualitative reviews are missing.");
      return {scope:"reviewer-b",codebook,b,sealed:value.status==="complete"};
    }
    check(value.schema===format,"Select a portable backup or a Reviewer B judgments JSON from this portal.");
    if(value.scope==="reviewer-a")return {scope:value.scope,codebook,a:profile(value.a)};
    check(["reviewer-b","comparison"].includes(value.scope),"Unknown backup scope.");
    const b=profile(value.b);
    if(value.sealed)check(finished(b),"The backup is marked complete but some decisions or qualitative reviews are missing.");
    if(value.scope==="reviewer-b")return {scope:value.scope,codebook,b,sealed:value.sealed===true};
    check(value.sealed===true,"A comparison backup needs a completed Reviewer B round.");
    return {scope:value.scope,codebook,a:profile(value.a),b,sealed:true,
      adjudication:consensus(value.adjudication),findingAdjudication:consensus(value.findingAdjudication,true)};
  }
  function mergeCodebook(existing,incoming){
    const merged=new Map(existing.map(c=>[c.id,c]));
    for(const c of incoming){
      const old=merged.get(c.id);
      check(!old||(old.label===c.label&&text(old.definition)===c.definition),
        "A category ID has a different definition in this browser. Restore in a fresh browser profile to keep both versions.");
      merged.set(c.id,c);
    }
    return [...merged.values()];
  }
  globalThis.EMSE_RECOVERY={format,readBackup,mergeCodebook};
})();
