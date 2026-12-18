"use strict";
(() => {
  const {study, arms, element, link, answerById} = EMSE;
  const data = EMSE_CATALOG;
  const $ = id => document.getElementById(id);
  const parameters = new URLSearchParams(location.search);
  const author = parameters.get("role")==="author";
  const hash = /^(CASE\d+)-(C0|C1-T|C1-V|C2)$/.exec(location.hash.slice(1));
  let repository = parameters.get("case") || hash?.[1] || "CASE03";
  if (!Object.hasOwn(data.repositories, repository)) repository = "CASE03";
  let arm = parameters.get("condition") || hash?.[2] || "C0";
  if (!arms.includes(arm)) arm = "C0";
  let round = Math.min(3,Math.max(1, Number(parameters.get("round")) || 1));
  const defaultPane = () => arm==="C1-V" ? "supplements" : "files";
  let pane = ["request","files","items","supplements"].includes(parameters.get("pane")) ? parameters.get("pane") : defaultPane();
  let firstReference = parameters.get("ref"), firstLine = Number(parameters.get("line")) || null;
  let mode = ["evidence","review","history","compare"].includes(parameters.get("mode")) ? parameters.get("mode") : "evidence";
  let reader = pane==="request"?"sources":"answer", targetItem=null, panelHint=null;
  const labels = {"C0":"Baseline","C1-T":"Text table","C1-V":"Images","C2":"Architecture"};
  const missing = {
    ORIGINAL_VALIDATOR_REFUSED:"Preparation did not pass the study checks. No request was generated.",
    PREPARER_CONTEXT_LIMIT:"Preparation exceeded the recorded context limit. No request was generated.",
    INTERRUPTED_NO_RESPONSE:"The execution returned no complete answer.",
  };
  const menu = $("repository-list"), list = $("condition-list"), files = $("source-list"), preview = $("source-preview");
  function button(label, callback, className = "") {
    const b = element("button", label, {type:"button",class:className}); b.onclick=callback; return b;
  }
  function jump(targetMode) {
    return "INDEX.html?" + new URLSearchParams({case:repository,condition:arm,round,mode:targetMode,...(author?{role:"author"}:{})});
  }
  function selectReader(kind) {
    reader = kind;
    const reviewing = mode !== "evidence";
    $("case-columns").classList.toggle("judging",reviewing);
    $("reader-controls").hidden=!reviewing;
    document.querySelector(".reading").hidden=reviewing && kind!=="answer";
    document.querySelector(".source-panel").hidden=reviewing && kind!=="sources";
    $("show-answer").setAttribute("aria-pressed",String(kind==="answer"));
    $("show-evidence").setAttribute("aria-pressed",String(kind==="sources"));
  }
  function lineView(lines, range = null) {
    const list = element("ol","",{class:"line-view"});
    for (const [number,content] of lines) {
      const line = element("li","", {id:"line-"+number});
      if (range && range[0] <= number && number <= range[1]) line.classList.add("highlight");
      line.append(element("span",String(number),{class:"n"}),element("span",content,{class:"line"}));
      list.append(line);
    }
    return list;
  }
  function showSource(path, start, end) {
    preview.replaceChildren();
    if (!path) return;
    const name = path.split("/").at(-1);
    preview.append(element("h3", name),link(path,"Open original file"));
    if (path.endsWith(".png")) {
      preview.append(element("img","",{src:EMSE.pathFor(path),alt:"Original visual evidence",class:"preview"})); return;
    }
    let body = study.textFiles[path];
    if (typeof body !== "string") return;
    if (path.endsWith(".html")) {
      preview.append(element("p","Open the original HTML table or select a proposition below.")); return;
    }
    let numbered = body.split(/\r?\n/).map((str,i)=>[i+1,str]);
    if (path.endsWith(".selected-lines.json")) {
      const structured = JSON.parse(body);
      numbered = structured.selected_lines.map(row=>[row.line,String(Object.entries(row).find(([k])=>k!=="line")[1])]);
    }
    const selected = start && end ? numbered.filter(([i])=>i>=start-3 && i<=end+3) : numbered.slice(0,120);
    if (numbered.length > selected.length) preview.append(element("p",start ? `Repository lines ${start}–${end} highlighted` : `Preview of ${selected.length} lines`,{class:"muted"}));
    preview.append(lineView(selected,start && end ? [start,end] : null));
    preview.scrollIntoView({block:"nearest"});
  }
  function anchorButton(path, start, end, label) {
    return path ? button(label,()=>showSource(path,start,end),"anchor-btn") : element("small","Source locator is retained in the attachment.");
  }
  function renderFiles(r) {
    let parts = r.request_path ? r.request_parts_in_order : data.runs[repository].C0[0].request_parts_in_order;
    if (!r.request_path) {
      files.append(element("p","Showing shared BASE files from the baseline. This condition has no request.",{class:"missing"}));
      parts = parts.filter(x=>x.path.includes("/Common_By_Repository/"));
    }
    for (const part of parts) {
      const card=element("div","",{class:"file-card"});
      const name=part.path.split("/").at(-1);
      card.append(button(name,()=>showSource(part.path),"source-open"),element("small",`Part ${part.part} · ${part.role}`));
      files.append(card);
    }
  }
  function renderItems() {
    for (const ref of data.references[repository]) {
      const d=element("details","",{class:"evidence-card",id:"ref-"+ref.id});
      d.append(element("summary",`${ref.id} · ${ref.label}`),element("p",ref.proposition));
      ref.anchors.forEach(a=>d.append(anchorButton(a.path,a.first,a.last,`${a.name.split("/").at(-1)} · lines ${a.first}–${a.last}`)));
      files.append(d);
      if(firstReference===ref.id) {
        d.open=true;
        const anchor=ref.anchors[0];
        if(anchor) requestAnimationFrame(()=>showSource(anchor.path,anchor.first,anchor.last));
      }
    }
    files.append(link(data.repositories[repository].reference,"Open the full reference card"));
    firstReference=null;
  }
  function visualParts(r) {
    return r.request_parts_in_order.filter(part=>part.path.endsWith(".png"));
  }
  function renderSupplements(r) {
    if (!r.request_path || arm==="C0") {
      files.append(element("p",arm==="C0" ? "Baseline uses the shared evidence files." : "No attachment an answer-generating request could use."));return;
    }
    if (arm==="C1-T") {
      const t=data.tables[repository];files.append(link(t.path,"Original proposition table"));
      for (const p of t.items) {
        const d=element("details","",{class:"evidence-card"});
        d.append(element("summary",p.id),element("p",p.statement),anchorButton(p.source,p.first,p.last,`${p.name.split("/").at(-1)} · ${p.label}`));
        files.append(d);
      }
    } else if (arm==="C1-V") {
      const imgs=element("div","",{class:"thumb-list"});
      const matching=data.tables[repository].items, images=visualParts(r);
      if(!images.length){
        files.append(element("p","This request has no archived image attachments.",{class:"missing"}));
        return;
      }
      files.append(element("h3","Original images supplied to the model"),
        element("p",`1 overview and ${images.length-1} detail images. Select an image to open the original.`,{class:"quiet"}));
      images.forEach((p,i)=>{
        const detail=matching[i-1];
        const d=element("div");
        const title=i===0?"Original overview":`${detail?.id||i} · original detail`;
        const a=link(p.path,title);
        a.prepend(element("img","",{src:EMSE.pathFor(p.path),alt:title,loading:"lazy"}));
        d.append(a);
        if(detail?.source) d.append(anchorButton(detail.source,detail.first,detail.last,`${detail.name.split("/").at(-1)} · ${detail.label}`));
        imgs.append(d);
      });
      files.append(imgs);
    } else {
      const p=data.preparations[repository];
      files.append(link(p.path,"Original ArcAssist JSON"));
      for(const item of [...p.components,...p.relations]){
        const d=element("details","",{class:"evidence-card"});
        d.append(element("summary",item.name),element("p",item.description));
        for(const id of item.facts){
          const fact=p.facts.find(x=>x.id===id); if(!fact)continue;
          const range=fact.first&&fact.last?` · ${fact.first}–${fact.last}`:"";
          d.append(anchorButton(fact.path,fact.first,fact.last,fact.name.split("/").at(-1)+range));
          d.append(element("small",fact.id));
        }
        files.append(d);
      }
    }
  }
  function requestText(value){
    return element("pre",value,{class:"request-text"});
  }
  function requestDetail(label){
    const section=element("details","",{class:"request-detail"});
    section.append(element("summary",label));
    return section;
  }
  function renderRequest(r){
    files.append(element("h3","What the model received"));
    if(!r.request_path){
      files.append(element("p","No model request was sent for this round.",{class:"missing"}));
      return;
    }
    const request=EMSE_REQUESTS[r.slot];
    files.append(element("p",`${r.slot} · ${r.request_parts_in_order.length} user-message parts in transmitted order.`,{class:"quiet"}),
      link(r.request_path,"Open original request JSON"));
    const system=requestDetail("1. System message");
    system.open=true;
    system.append(requestText(request.system));
    files.append(system,element("h3","2. User message"));
    for(const part of r.request_parts_in_order){
      const name=part.path.split("/").at(-1);
      const item=requestDetail(`Part ${part.part} · ${part.role} · ${name}`);
      item.open=part.role==="Test question and case instructions";
      if(part.path.endsWith(".png")){
        const original=link(part.path,"Open original image");
        original.prepend(element("img","",{class:"request-image",src:EMSE.pathFor(part.path),alt:name,loading:"lazy"}));
        item.append(original);
      }else{
        item.append(requestText(part.request_label+"\n"+study.textFiles[part.path]),link(part.path,"Open original artifact"));
      }
      files.append(item);
    }
    const config=requestDetail("Request settings");
    config.append(requestText(JSON.stringify(request.parameters,null,2)));
    files.append(config);
  }
  function renderSources(r) {
    files.replaceChildren();preview.replaceChildren();
    for(const b of $("resource-tabs").querySelectorAll("button")){
      b.setAttribute("aria-pressed",String(b.dataset.pane===pane));
      if(b.dataset.pane==="supplements")b.textContent=arm==="C1-V"?"C1-V images":"Condition material";
    }
    if(pane==="request")renderRequest(r);
    else if(pane==="items")renderItems();
    else if(pane==="supplements")renderSupplements(r);
    else renderFiles(r);
  }
  function render() {
    const meta=data.repositories[repository];
    const group=data.runs[repository][arm];
    const r=group.find(x=>x.round===round);
    const a=r.answer_id ? answerById[r.answer_id] : null;
    if(author && mode==="review") mode="history";
    if(!EMSE_JUDGMENTS.canReveal() && mode==="history" && !author) mode="review";
    history.replaceState(null,"","?"+new URLSearchParams({case:repository,condition:arm,round,mode,...(author?{role:"author"}:{})}));
    for(const a of document.querySelectorAll("[data-mode]")){
      a.href=jump(a.dataset.mode);
      a.hidden=(a.dataset.mode==="review"&&author) ||
        (!EMSE_JUDGMENTS.canReveal() && (a.dataset.mode==="compare" || (a.dataset.mode==="history"&&!author)));
      if(a.dataset.mode===mode)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");
    }
    selectReader(reader);
    menu.replaceChildren();list.replaceChildren();$("rounds").replaceChildren();
    for(const [id, item] of Object.entries(data.repositories)){
      const b=button(item.name,()=>{repository=id;round=1;pane=defaultPane();firstLine=null;render();},"repo");
      b.append(element("small","PR #"+item.episode.split("#").at(-1)));
      b.setAttribute("aria-pressed",String(id===repository));menu.append(b);
    }
    for(const c of arms){
      const b=button(c+" · "+labels[c],()=>{arm=c;round=1;pane=defaultPane();firstLine=null;render();},"condition");
      b.setAttribute("aria-pressed",String(c===arm));list.append(b);
    }
    for(const r of group){
      const b=button("R"+r.round,()=>{round=r.round;firstLine=null;render();});
      b.setAttribute("aria-pressed",String(round===r.round));$("rounds").append(b);
    }
    $("episode").textContent=meta.episode;$("case-title").textContent=meta.name;$("case-scope").textContent=meta.scope;
    $("base-revision").textContent=meta.base;
    $("run-status").replaceChildren(element("p",r.slot+" · "+(r.status==="COMPLETE"?"Complete answer":missing[r.preparation_gap||r.status])));
    if(r.request_path)$("run-status").append(link(r.request_path,"Exact request JSON"));
    const actions=$("actions");actions.replaceChildren();
    if(r.request_path)actions.append(button("View model request",()=>{
      pane="request";
      selectReader("sources");
      renderSources(r);
      const title=files.querySelector("h3");
      if(title){title.tabIndex=-1;title.focus();}
    }));
    const images=arm==="C1-V"?visualParts(r):[];
    if(images.length){
      actions.append(button(`View C1-V images (${images.length})`,()=>{
        pane="supplements";
        selectReader("sources");
        renderSources(r);
        const title=files.querySelector("h3");
        if(title){title.tabIndex=-1;title.focus();}
      }));
    }
    if(a && mode==="evidence") actions.append(button(author?"View Reviewer A archive":"Record judgment",()=>{
      mode=author?"history":"review";render();
    },"primary"));
    $("test-question").textContent=meta.question;
    const shared=data.runs[repository].C0[0];
    $("brief-links").replaceChildren(link(r.test_question_and_instructions_path||shared.test_question_and_instructions_path,"Original case brief"),
        link(r.system_instructions_path||shared.system_instructions_path,"System instruction"));
    $("answer-link").replaceChildren();$("answer-body").replaceChildren();
    if(a) {
      $("answer-link").append(link(a.path,"Open raw answer"));
      const lines=lineView(a.lines.map((text,i)=>[i+1,text]),firstLine?[firstLine,firstLine]:null);
      $("answer-body").append(lines);
      if(firstLine)requestAnimationFrame(()=>lines.querySelector(".highlight")?.scrollIntoView({block:"nearest"}));
    }else $("answer-body").append(element("p",missing[r.preparation_gap||r.status],{class:"missing"}));
    renderSources(r);
    $("judgment-panel").hidden=mode==="evidence";
    if(mode!=="evidence") EMSE_JUDGMENTS.render({mode,author,repository,condition:arm,run:r,answer:a,reference:data.references[repository],item:targetItem,hint:panelHint});
    targetItem=null;panelHint=null;
  }
  document.addEventListener("emse:navigate", e=>{
    const d=e.detail;
    if(d.case) repository=d.case;
    if(d.condition) arm=d.condition;
    if(d.mode) mode=d.mode;
    if(d.case||d.condition) round=d.round||1;
    if(d.item) targetItem=d.item;
    if(d.hint) panelHint=d.hint;
    reader="answer";pane=defaultPane();render();
  });
  for(const link of document.querySelectorAll("[data-mode]")){
    link.onclick=event=>{event.preventDefault();mode=link.dataset.mode;reader="answer";render();};
  }
  $("show-answer").onclick=()=>selectReader("answer");
  $("show-evidence").onclick=()=>selectReader("sources");
  document.addEventListener("emse:source", e=>{
    const detail=e.detail; pane="files"; selectReader("sources");
    renderSources(data.runs[repository][arm].find(x=>x.round===round));
    showSource(detail.path,detail.first,detail.last);
  });
  document.addEventListener("emse:answer-line", e=>{
    selectReader("answer");
    const line=$("answer-body").querySelector("#line-"+e.detail);
    if(line){ $("answer-body").querySelectorAll(".highlight").forEach(node=>node.classList.remove("highlight"));
      line.classList.add("highlight"); line.scrollIntoView({block:"nearest"}); }
  });
  $("resource-tabs").onclick=e=>{
    if(!e.target.dataset.pane)return;
    pane=e.target.dataset.pane;renderSources(data.runs[repository][arm].find(x=>x.round===round));
  };
  render();
})();
