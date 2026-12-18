"use strict";
(() => {
  const {study,arms,contrasts,csv,saveFile}=EMSE;
  const answers=[...study.answers].sort((a,b)=>a.case.localeCompare(b.case)||arms.indexOf(a.condition)-arms.indexOf(b.condition));
  const byRepository=new Map();
  for(const a of answers){
    if(!byRepository.has(a.case))byRepository.set(a.case,[]);
    byRepository.get(a.case).push(a);
  }
  const dimensions=["traceability","fidelity","coverage","clarity"];
  const safe=(value)=>String(value??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
  const lines=(value)=>Array.isArray(value)?value.map(item=>Array.isArray(item)?item.join("–"):item).join(", "):value||"";
  const metric=(part,total)=>total?`${part}/${total} (${(100*part/total).toFixed(1)}%)`:"Unavailable (0 paired)";
  const item=(profile,answer,ref)=>profile.items?.[answer.id]?.[ref.id];
  const rating=(profile,answer,dimension)=>profile.ratings?.[answer.id]?.[dimension];
  const reviewed=(profile,answer)=>(profile.complete||[]).includes(answer.id);
  const findings=(profile,answer)=>profile.findings?.[answer.id]||[];
  const recordValue=(tag,value)=>value==null||value===""?"":`<div><small>${safe(tag)}</small> <strong>${safe(value)}</strong></div>`;
  const ordinalLabel=(d)=>d[0].toUpperCase()+d.slice(1);
  function formatRecord(data,value){
    if(!data)return '<span class="muted">Pending</span>';
    return `<b class="selected">${safe(value)}</b>${recordValue("Answer lines",lines(data.answer_lines_as_recorded??data.answer_lines))}
      ${recordValue("Evidence locator",data.evidence_locator)}${recordValue("Reason",data.reason)}`;
  }
  function findingCells(profile,answer,codebook){
    const categoryName=new Map(codebook.map(c=>[c.id,c.label||c.id]));
    const entries=findings(profile,answer);
    if(!entries.length)return `<p class="muted">${reviewed(profile,answer)?"Review closed with no findings.":"Review pending."}</p>`;
    return entries.map(f=>{
      const part=answer.parts.find(p=>p.part===f.request_part);
      return `<article><b class="selected">${safe(categoryName.get(f.category_id)||f.category_id)}</b>${recordValue("Answer lines or omission",f.lines)}
        ${recordValue("Evidence part",part?`${part.part} · ${part.path.split("/").at(-1)}`:f.request_part)}
        ${recordValue("Locator",f.evidence_locator)}${recordValue("Relationship",f.evidence_relation)}
        ${recordValue("Reason",f.reason)}</article>`;
    }).join("");
  }
  function individualReport(who,profile,codebook,finished){
    const n=answers.reduce((sum,a)=>sum+study.references[a.case].filter(r=>item(profile,a,r)).length,0);
    const text=answers.map(a=>{
      const list=study.references[a.case];
      const records=list.map(r=>`<tr><th scope="row">${safe(r.id)}<small>${safe(r.proposition)}</small></th>
        <td>${formatRecord(item(profile,a,r),item(profile,a,r)?.stance)}</td></tr>`).join("");
      const ratings=dimensions.map(d=>`<tr><th scope="row">${ordinalLabel(d)}</th><td>${formatRecord(rating(profile,a,d),rating(profile,a,d)?.score)}</td></tr>`).join("");
      return `<details><summary>${safe(a.repository)} · ${safe(a.condition)} · ${safe(a.id)} <span>${list.filter(r=>item(profile,a,r)).length}/${list.length} item decisions</span></summary>
        <table><thead><tr><th>Reference item</th><th>Recorded judgment</th></tr></thead><tbody>${records}</tbody></table>
        <h3>Whole-answer ratings</h3><table><tbody>${ratings}</tbody></table>
        <h3>Qualitative findings</h3>${findingCells(profile,a,codebook)}</details>`;
    }).join("");
    const title=`${who} · Individual review`;
    return documentText(title,`<p>${n} saved item decisions across ${answers.length} original answers · ${finished?"Completed":"In progress"}.</p>
      <p>This report contains the named reviewer’s saved judgments. Each answer is identified by repository, condition and answer ID.</p>${text}`);
  }
  function pooled(profiles,scope){
    let both=0,match=0;
    for(const a of scope)for(const r of study.references[a.case]){
      const [x,y]=profiles.map(p=>item(p,a,r));
      if(x&&y){both++;if(x.stance===y.stance)match++;}
    }
    return {both,match,unmatched:scope.reduce((n,a)=>n+study.references[a.case].length,0)-both};
  }
  function experimentalComparisons(profiles,names,codebook){
    const ids=new Map(codebook.map(c=>[c.id,c.label||c.id]));
    const rows=[];
    for(const cases of byRepository.values()){
      const condition=new Map(cases.map(a=>[a.condition,a]));
      const refs=study.references[cases[0].case];
      for(const [left,right] of contrasts)for(const [i,profile] of profiles.entries()){
        const before=condition.get(left),after=condition.get(right);
        let score="Unavailable",delta="—",change="Unavailable";
        if(before&&after){
          const matched=refs.filter(r=>item(profile,before,r)&&item(profile,after,r));
          if(matched.length){
            const a=matched.filter(r=>item(profile,before,r).stance===r.label.toUpperCase()).length;
            const b=matched.filter(r=>item(profile,after,r).stance===r.label.toUpperCase()).length;
            score=`${a}/${matched.length} → ${b}/${matched.length}`;
            delta=`${((b-a)*100/matched.length).toFixed(1)} pp`;
          }
          if(reviewed(profile,before)&&reviewed(profile,after)){
            const a=new Set(findings(profile,before).map(f=>f.category_id)),b=new Set(findings(profile,after).map(f=>f.category_id));
            const sets=[["Emerged",[...b].filter(c=>!a.has(c))],["Persisted",[...b].filter(c=>a.has(c))],
              ["Disappeared",[...a].filter(c=>!b.has(c))]];
            change=sets.some(([,set])=>set.length)?sets.filter(([,set])=>set.length)
              .map(([direction,set])=>direction+": "+set.map(c=>ids.get(c)||c).sort().join(", ")).join(" · ")
              :"Both reviews closed; no categories recorded";
          }else change="One or both qualitative reviews are open";
        }else change="No complete response for one or both conditions";
        rows.push([cases[0].repository,`${left} → ${right}`,names[i],score,delta,change]);
      }
    }
    return rows;
  }
  function comparisonReport(profiles,names,codebook,adjudication,findingAdjudication){
    const total=pooled(profiles,answers);
    const summaries=[...byRepository.values()].map(cases=>{
      const {both,match,unmatched}=pooled(profiles,cases);
      return [cases[0].repository,metric(match,both),both-match,unmatched];
    });
    const ratingSummary=dimensions.map(d=>{
      const pairs=answers.map(a=>profiles.map(p=>rating(p,a,d))).filter(pair=>pair.every(record=>record?.score!=null));
      return [ordinalLabel(d),metric(pairs.filter(([a,b])=>a.score===b.score).length,pairs.length)];
    });
    const entries=answers.map(answer=>{
      const list=study.references[answer.case], counts=pooled(profiles,[answer]);
      const judgmentRows=list.map(ref=>{
        const [x,y]=profiles.map(p=>item(p,answer,ref));
        const joint=adjudication[answer.id]?.[ref.id];
        const result=x&&y?(x.stance===y.stance?"Agree":"Disagree"):"Unpaired";
        return `<tr><th scope="row">${safe(ref.id)}<small>${safe(ref.proposition)}</small></th>
          <td>${formatRecord(x,x?.stance)}</td><td>${formatRecord(y,y?.stance)}</td>
          <td>${safe(result)}</td><td>${formatRecord(joint,joint?.stance)}</td></tr>`;
      }).join("");
      const ratings=dimensions.map(d=>{
        const [x,y]=profiles.map(p=>rating(p,answer,d));
        return `<tr><th scope="row">${ordinalLabel(d)}</th><td>${formatRecord(x,x?.score)}</td><td>${formatRecord(y,y?.score)}</td></tr>`;
      }).join("");
      const categoryNotes=Object.entries(findingAdjudication[answer.id]||{}).map(([category,value])=>`<article><b>${safe(category)}</b>
        ${recordValue("Decision",value.decision)}${recordValue("Reason",value.reason)}</article>`).join("");
      return `<details><summary>${safe(answer.repository)} · ${safe(answer.condition)} · ${safe(answer.id)}
        <span>${metric(counts.match,counts.both)} agreement</span></summary>
        <table><thead><tr><th>Item</th><th>${safe(names[0])}</th><th>${safe(names[1])}</th><th>Independent agreement</th><th>Consensus</th></tr></thead><tbody>${judgmentRows}</tbody></table>
        <h3>Whole-answer ratings</h3><table><thead><tr><th>Dimension</th><th>${safe(names[0])}</th><th>${safe(names[1])}</th></tr></thead><tbody>${ratings}</tbody></table>
        <h3>Qualitative findings</h3><div class="columns">${profiles.map((p,i)=>`<section><h4>${safe(names[i])}</h4>${findingCells(p,answer,codebook)}</section>`).join("")}</div>
        ${categoryNotes?`<h3>Category consensus</h3>${categoryNotes}`:""}</details>`;
    }).join("");
    return documentText("Comparison of independent judgments",
      `<p><b>${metric(total.match,total.both)}</b> exact agreement between reviewers for pairs with both classifications. Consensus decisions have their own column.</p>
      <h2>Agreement by repository</h2>${simpleTable(["Repository","Agreement","Disagreements","Unpaired items"],summaries)}
      <h2>Whole-answer rating agreement</h2>${simpleTable(["Dimension","Same score among paired ratings"],ratingSummary)}
      <h2>Prespecified condition contrasts, by reviewer</h2>
      <p>Reference matches use only corresponding items judged in both conditions for the same repository. 
        Category changes require a complete answer and a closed qualitative review on both sides.</p>
      ${simpleTable(["Repository","Conditions","Reviewer","Matches to reference","Change","Category transitions"],experimentalComparisons(profiles,names,codebook))}
      <h2>Inspect individual answers and judgments</h2>${entries}`);
  }
  function simpleTable(headers,rows){
    return `<table><thead><tr>${headers.map(h=>`<th>${safe(h)}</th>`).join("")}</tr></thead>
      <tbody>${rows.map(row=>`<tr>${row.map(v=>`<td>${safe(v)}</td>`).join("")}</tr>`).join("")}</tbody></table>`;
  }
  function documentText(title,body){
    return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${safe(title)}</title>
    <style>body{font:15px/1.5 system-ui,sans-serif;color:#242831;margin:1.5rem auto;max-width:74rem;padding:0 1rem}
    h1,h2{line-height:1.2}th,td{padding:.45rem;border-bottom:1px solid #d8dee4;text-align:left;vertical-align:top}
    table{width:100%;border-collapse:collapse;margin:.65rem 0 1.15rem}thead{background:#eef2f6}
    details{border:1px solid #d8dee4;border-radius:.4rem;padding:.75rem;margin:.55rem 0}summary{cursor:pointer;font-weight:700}
    summary span,small,.muted{color:#525a66}small{display:block;font-weight:400}.selected,strong{color:#a11824}
    article{border-bottom:1px solid #d8dee4;padding:.5rem 0}.columns{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
    @media(max-width:45rem){.columns{display:block}th,td{overflow-wrap:anywhere}}</style>
    <h1>${safe(title)}</h1>${body}</html>`;
  }
  function downloadIndividual(who,profile,codebook,finished){
    const id=who.startsWith("Reviewer A")?"A":"B";
    saveFile(`EMSE_Reviewer_${id}_Report.html`,individualReport(who,profile,codebook,finished),"text/html;charset=utf-8");
  }
  function downloadComparison(profiles,names,codebook,adjudication,findingAdjudication){
    saveFile("EMSE_Comparison_Report.html",comparisonReport(profiles,names,codebook,adjudication,findingAdjudication),"text/html;charset=utf-8");
  }
  function downloadComparisonCsv(profiles,adjudication){
    const rows=answers.flatMap(answer=>study.references[answer.case].map(ref=>{
      const [a,b]=profiles.map(p=>item(p,answer,ref));
      const final=adjudication[answer.id]?.[ref.id];
      return {repository:answer.repository,condition:answer.condition,answer_id:answer.id,item_id:ref.id,
        proposition:ref.proposition,reference:ref.label,a_code:a?.stance,a_reason:a?.reason,a_lines:lines(a?.answer_lines),
        b_code:b?.stance,b_reason:b?.reason,b_lines:lines(b?.answer_lines),b_evidence:b?.evidence_locator,
        agreement:a&&b?(a.stance===b.stance?"agree":"disagree"):"unpaired",consensus:final?.stance,consensus_reason:final?.reason};
    }));
    saveFile("EMSE_Comparison_Items.csv",csv(Object.keys(rows[0]),rows),"text/csv;charset=utf-8");
  }
  globalThis.EMSE_REPORTS={downloadIndividual,downloadComparison,downloadComparisonCsv};
})();
