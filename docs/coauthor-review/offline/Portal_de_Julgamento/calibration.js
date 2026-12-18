"use strict";
(() => {
  const items=[
    {claim:"The test expects should_retry(503) to return true.", answer:"SUPPORTED",
     why:"Answer line 1 supports the complete proposition. Test line 2 is the written expectation."},
    {claim:"The test proves that the next network attempt succeeded.", answer:"SUPPORTED",
     why:"Answer line 2 supports the proposition as written. The source-based reference is CONTRADICTED because the test checks a Boolean return and contains no network attempt. The item records the answer’s stance, which the evaluator then compares with the reference."},
    {claim:"The function returns false for status 429.", answer:"ABSENT",
     why:"The implementation allows that inference from line 2. The sample answer omits status 429, so its stance for this item is ABSENT."},
  ];
  const codes=["SUPPORTED","CONTRADICTED","INDETERMINATE","ABSENT","UNRATABLE"];
  const $=id=>document.getElementById(id);
  let current=0,picked="",checked=false;
  function render(){
    const item=items[current];
    $("cal-item").textContent=`Practice item ${current+1} of ${items.length} · ${item.claim}`;
    $("cal-reason").value="";$("cal-feedback").textContent="";$("cal-explanation").textContent="";
    $("cal-next").hidden=true;$("cal-check").disabled=false;checked=false;picked="";
    $("cal-codes").replaceChildren(...codes.map(code=>{
      const b=document.createElement("button");b.type="button";b.textContent=code;b.className="choice";b.setAttribute("aria-pressed","false");
      b.onclick=()=>{if(checked)return;for(const button of $("cal-codes").children)button.setAttribute("aria-pressed","false");b.setAttribute("aria-pressed","true");picked=code;};
      return b;
    }));
  }
  $("cal-check").onclick=()=>{
    if(!picked||!$("cal-reason").value.trim()){$("cal-feedback").textContent="Choose a classification and write a short reason.";return;}
    const item=items[current];
    $("cal-feedback").textContent=`Your code: ${picked} · Practice key: ${item.answer}`;
    $("cal-explanation").textContent=item.why;
    $("cal-next").hidden=false;$("cal-next").textContent=current===items.length-1?"Finish practice":"Next practice item";
    $("cal-check").disabled=true;checked=true;
  };
  $("cal-next").onclick=()=>{
    if(current<items.length-1){current++;render();return;}
    $("cal-item").textContent="Practice complete.";
    const next=document.createElement("a");next.href="INDEX.html?mode=review";next.textContent="Start or continue Reviewer B";
    $("cal-item").append(document.createElement("br"),next);
    $("cal-codes").replaceChildren();$("cal-reason").disabled=true;$("cal-next").hidden=true;
    $("cal-feedback").textContent="The practice results are separate from the study decisions.";
  };
  render();
})();
