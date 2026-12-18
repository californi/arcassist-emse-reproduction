"use strict";
(() => {
  const study = globalThis.EMSE_STUDY;
  const arms = ["C0", "C1-T", "C1-V", "C2"];
  const contrasts = [["C0", "C1-T"], ["C1-T", "C1-V"], ["C0", "C2"]];
  const levels = ["explicit", "requires_source_relationship", "contradicted", "unresolved", ""];
  const answerById = Object.fromEntries(study.answers.map(a => [a.id, a]));
  const known = (id) => Object.hasOwn(answerById, id);
  const clean = (v) => typeof v === "string" ? v.trim() : "";
  const pathFor = (path) => "../" + path.split("/").map(encodeURIComponent).join("/");
  function requireValue(condition, message) {
    if (!condition) throw new Error(message);
  }
  function element(tag, text = "", props = {}) {
    const node = document.createElement(tag);
    node.textContent = text;
    for (const [key, value] of Object.entries(props)) node.setAttribute(key, value);
    return node;
  }
  function link(path, label) {
    return element("a", label, {href: pathFor(path), target: "_blank", rel: "noopener"});
  }
  function labelForKind(v) {
    return {
      explicit: "Explicit in a supplied artifact",
      requires_source_relationship: "Requires relating sources",
      contradicted: "Contradicted by the supplied evidence",
      unresolved: "Unresolved from the supplied evidence",
      "": "Not recorded",
    }[v];
  }
  function codebook(source) {
    requireValue(source && Array.isArray(source.categories), "The codebook needs a categories array.");
    const version = clean(source.version);
    requireValue(version, "Give the codebook a version.");
    const categories = source.categories.map(category => {
      const fields = ["id", "label", "definition", "include", "exclude"];
      const item = Object.fromEntries(fields.map(field => [field, clean(category[field])]));
      requireValue(item.id && item.label && item.definition, "Each category needs an ID, a label and a definition.");
      return item;
    });
    requireValue(new Set(categories.map(x => x.id)).size === categories.length, "Category IDs must be unique.");
    return {version, categories};
  }
  function decision(raw, book) {
    const item = {
      id: clean(raw.id), answer_id: clean(raw.answer_id), category_id: clean(raw.category_id),
      unit: clean(raw.unit), line_start: raw.line_start ?? null, line_end: raw.line_end ?? null,
      reference_item: clean(raw.reference_item), request_part: raw.request_part ?? null,
      evidence_relation: clean(raw.evidence_relation), evidence_locator: clean(raw.evidence_locator), reason: clean(raw.reason),
    };
    requireValue(item.id && known(item.answer_id), "Choose an answer from the corpus.");
    const answer = answerById[item.answer_id];
    requireValue(book.categories.some(c => c.id === item.category_id), "Choose a category from the codebook.");
    requireValue(item.reason, "Record the reason for the decision.");
    requireValue(item.unit === "claim" || item.unit === "omission", "Choose claim or omission.");
    if (item.unit === "claim") {
      requireValue(Number.isInteger(item.line_start) && Number.isInteger(item.line_end) &&
        item.line_start >= 1 && item.line_end >= item.line_start && item.line_end <= answer.lines.length,
        "Use a valid inclusive answer-line range.");
    } else {
      item.line_start = item.line_end = null;
    }
    requireValue(!item.reference_item || study.references[answer.case].some(x => x.id === item.reference_item),
      "The linked reference item must belong to this repository.");
    requireValue(item.request_part === null || answer.parts.some(p => p.part === item.request_part),
      "The selected evidence part must be in the recorded request.");
    requireValue(levels.includes(item.evidence_relation), "Unknown evidence relationship.");
    return item;
  }
  function review(source) {
    requireValue(source && source.schema === "emse-rq3-review/v1" && source.corpus === study.corpus,
      "Select an evaluation JSON from this portal and study corpus.");
    const evaluator = clean(source.evaluator);
    requireValue(evaluator, "Enter an evaluator ID.");
    const book = codebook(source.codebook);
    requireValue(Array.isArray(source.decisions) && Array.isArray(source.completed_answers), "Invalid evaluation records.");
    const decisions = source.decisions.map(d => decision(d, book));
    requireValue(new Set(decisions.map(x => x.id)).size === decisions.length, "Duplicate decision IDs in the evaluation.");
    const completed_answers = [...new Set(source.completed_answers)];
    requireValue(completed_answers.every(known), "Unknown reviewed answer ID.");
    return {schema: "emse-rq3-review/v1", corpus: study.corpus, evaluator, codebook: book, decisions, completed_answers};
  }
  function assessment(a, b) {
    requireValue(a.evaluator.toLowerCase() !== b.evaluator.toLowerCase(), "Use two different evaluator IDs.");
    const ordered = (book) => JSON.stringify({...book, categories: [...book.categories].sort((x, y) => x.id.localeCompare(y.id))});
    requireValue(ordered(a.codebook) === ordered(b.codebook), "The evaluators must use the same codebook and version for this comparison.");
    const common = a.completed_answers.filter(x => b.completed_answers.includes(x));
    const disagreements = [];
    const summary = a.codebook.categories.map(c => {
      const sets = [a, b].map(reviewer => new Set(reviewer.decisions.filter(x => x.category_id === c.id).map(d => d.answer_id)));
      let both = 0, onlyA = 0, onlyB = 0, neither = 0;
      for (const id of common) {
        const inA = sets[0].has(id), inB = sets[1].has(id);
        if (inA && inB) both++;
        else if (inA || inB) {
          if (inA) onlyA++; else onlyB++;
          disagreements.push({answer_id: id, category_id: c.id, evaluator_a_present: inA,
            evaluator_b_present: inB, adjudicated_presence: "", adjudication_reason: ""});
        } else neither++;
      }
      return {category: c.id, both, onlyA, onlyB, neither, agreement: common.length ? (both + neither) / common.length : null};
    });
    return {common, summary, disagreements};
  }
  function transitions(reviewer) {
    const reviewed = new Set(reviewer.completed_answers);
    return contrasts.flatMap(([left, right]) => {
      const pairs = Object.keys(study.references).flatMap(caseId => {
        const a = `${caseId}-${left}`, b = `${caseId}-${right}`;
        return reviewed.has(a) && reviewed.has(b) ? [[a, b]] : [];
      });
      return reviewer.codebook.categories.map(category => {
        const present = new Set(reviewer.decisions.filter(d => d.category_id === category.id).map(d => d.answer_id));
        const counts = {persist: 0, disappear: 0, emerge: 0, neither: 0};
        for (const [a, b] of pairs) {
          const key = present.has(a) ? (present.has(b) ? "persist" : "disappear") : (present.has(b) ? "emerge" : "neither");
          counts[key]++;
        }
        return {left, right, category_id: category.id, pairs: pairs.length, ...counts};
      });
    });
  }
  function saveFile(name, body, mime) {
    const url = URL.createObjectURL(new Blob([body], {type: mime}));
    const anchor = element("a", "", {href: url, download: name});
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 3000);
  }
  function csv(headers, rows) {
    function cell(value) {
      const raw = String(value ?? "");
      const safe = /^[=+\-@\t\r]/.test(raw) ? "'" + raw : raw;
      return '"' + safe.replaceAll('"', '""') + '"';
    }
    return [headers, ...rows.map(row => headers.map(key => row[key]))].map(row => row.map(cell).join(",")).join("\r\n") + "\r\n";
  }
  globalThis.EMSE = {study, arms, contrasts, answerById, pathFor, element, link, labelForKind, levels,
    codebook, decision, review, assessment, transitions, saveFile, csv};
})();
