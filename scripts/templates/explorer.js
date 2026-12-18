"use strict";
(() => {
const data = window.AIRISP;
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = n => n.toLocaleString("en-US");
if (!data) { $("load").textContent = "The patterns could not be loaded."; return; }

const term = location.hash.slice(1);
if (/^[A-Za-z_]\w*$/.test(term) && !$(term)) {
  location.replace(data.contexts[term] ? `airisp/${term}.html` : `ontology.html#${term}`);
  return;
}

const KINDS = ["architecture", "application", "combination"];
const CATALOGUES = {ibm: "IBM AI Risk Atlas", mit: "MIT AI Risk Repository", owasp: "OWASP Top 10 for LLM applications"};
const PRESETS = {
  specific: {specific: true},
  all: {},
  arch10: {kinds: ["architecture"], minSupport: 10},
  owasp: {catalogues: ["owasp"], minLift: 2},
};
const PER = 50;
const G = data.groups, P = data.patterns, R = data.risks;
const ident = i => `${P[G[i].p].id}/${G[i].r}`;
const rowOf = new Map(G.map((_, i) => [ident(i), i]));
const AB = {ContentGeneration:"generation",Prediction:"prediction",Planning:"planning",Ranking:"ranking",Guardrail:"guardrail",SpecialCategoryPersonalData:"special cat.",SensitivePersonalData:"sensitive",PersonalData:"personal",GenerativeModel:"generative",ToolInvocation:"tool call",ConfidentialData:"confidential",Retrieval:"retrieval",PretrainedModel:"pretrained",AIAgent:"AI agent"};
const PROC = new Set(["Process","Infer","Transform","Generate","Train","Engineer"]);
function graph(p) {
  const n = {}, e = [];
  p.L.forEach((l, i) => n["p" + (i + 1)] = [l.split("[")[0], l.includes("[") ? l.slice(0, -1).split("[")[1] : "", PROC.has(l.split("[")[0]) ? 1 : 0]);
  for (const [a, rel, b] of p.E) e.push(rel === "participatedIn" ? ["p" + (a + 1), "p" + (b + 1), "by"] : ["p" + (b + 1), "p" + (a + 1), rel]);
  return {n, e};
}
const W=108,H=34,CW=136,RH=48,PAD=8;
function wf(g){
 const N=g.n,ids=Object.keys(N);if(!ids.length)return"";
 const P=ids.filter(i=>N[i][2]),out={},ins={},col={};
 for(const[a,p,rel]of g.e){if(rel==="produces")out[a]=p;else(ins[p]=ins[p]||[]).push([a,rel])}
 const kind=i=>N[i][0];
 const main=i=>!N[i][2]&&kind(i)!=="Agent"&&!(kind(i)==="Model"&&!out[i]);
 for(let k=0;k<20;k++)for(const p of P){let c=1;for(const[a,rel]of ins[p]||[])if(rel==="uses"&&main(a))c=Math.max(c,(out[a]?col[out[a]]+1:0)+1);col[p]=c}
 for(const i of ids)if(!N[i][2]){if(out[i])col[i]=col[out[i]]+1;else if(main(i)){const u=g.e.find(e=>e[0]===i);col[i]=u?col[u[1]]-1:0}}
 for(const i of ids)if(col[i]===undefined||isNaN(col[i])){const u=g.e.find(e=>e[0]===i);col[i]=u&&!isNaN(col[u[1]])?col[u[1]]:0}
 const band=i=>main(i)||N[i][2]?1:kind(i)==="Agent"?2:0,cnt={};
 for(const i of ids){const k=col[i]+"|"+band(i);(cnt[k]=cnt[k]||[]).push(i)}
 let top=0,mid=0,bot=0;for(const k in cnt){const n=cnt[k].length,b=+k.split("|")[1];if(b===0)top=Math.max(top,n);else if(b===1)mid=Math.max(mid,n);else bot=Math.max(bot,n)}
 const cy=PAD+top*RH+mid*RH/2,pos={};
 for(const k in cnt){const[c,b]=k.split("|").map(Number),L=cnt[k];L.forEach((i,j)=>{const x=PAD+c*CW+W/2;
  pos[i]=[x,b===1?cy+(j-(L.length-1)/2)*RH:b===0?cy-mid*RH/2-RH/2-j*RH:cy+mid*RH/2+RH/2+j*RH]})}
 const minc=Math.min(...ids.map(i=>col[i]));for(const i of ids)pos[i][0]-=minc*CW;
 const cols=Math.max(...ids.map(i=>col[i]))-minc+1,w=PAD*2+(cols-1)*CW+W,h=PAD*2+(top+mid+bot)*RH;
 const edge=(a,b,rel)=>{const[x1,y1]=pos[a],[x2,y2]=pos[b];let p,q;
  if(Math.abs(x1-x2)<1){p=[x1,y1+(y2>y1?H/2:-H/2)];q=[x2,y2+(y2>y1?-H/2:H/2)]}else{const d=x2>x1?1:-1;p=[x1+d*W/2,y1];q=[x2-d*W/2,y2]}
  return`<line class="${rel==="by"?"by":""}" x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" ${rel==="by"?"":'marker-end="url(#ah)"'}/>`};
 let s="";for(const[a,p,rel]of g.e)s+=rel==="produces"?edge(p,a,rel):edge(a,p,rel);
 for(const i of ids){const[k,m,isP]=N[i],[x,y]=pos[i],t=esc(k)+(m?" · "+esc(m.split(",").map(z=>AB[z]||z).join(", ")):"");
  const c=isP?"pr":k==="Agent"?"ag":k==="Model"?"mo":"da",x0=x-W/2,y0=y-H/2;
  const shape=c==="mo"?`<polygon points="${x0+10},${y0} ${x0+W-10},${y0} ${x0+W},${y} ${x0+W-10},${y0+H} ${x0+10},${y0+H} ${x0},${y}"/>`:`<rect x="${x0}" y="${y0}" width="${W}" height="${H}" rx="${c==="pr"||c==="ag"?H/2:2}"/>`;
  s+=`<g class="${c} ${/Personal/.test(m)?"pers":""} ${/Generative/.test(m)?"gen":""}">${shape}<text x="${x}" y="${y+4}" text-anchor="middle">${t.length>19?`<tspan font-size="10">${t}</tspan>`:t}</text></g>`}
 return`<svg class="wf" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="workflow diagram"><defs><marker id="ah" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8z" style="fill:var(--mute)"/></marker></defs>${s}</svg>`}
const ctx = p => p.C.length ? `<div class="ctx">${p.C.map(([c, , , v]) => `<a href="airisp/${esc(v)}.html"><i>${esc(c)}</i> ${esc(v)}</a>`).join("")}</div>` : "";
const figure = p => wf(graph(p)) + ctx(p);
const riskLink = id => `<a href="risk/${esc(id)}.html">${esc(R[id].name)}</a>`;
const incidentLink = i => data.urls[i] ? `<a href="${esc(data.urls[i])}" target="_blank" rel="noopener">${esc(i)}</a>` : esc(i);
const incidents = (g, open) => `<details class="inc"${open ? " open" : ""}><summary>${g.f.length} incident${g.f.length === 1 ? "" : "s"} naming the risk</summary>${g.f.map(incidentLink).join(" ")}</details>`;

const riskBase = data.base.replace(/data\/$/, "risk/");
function target(iri) {
  if (iri.startsWith(riskBase)) return `risk/${iri.slice(riskBase.length)}.html`;
  if (!iri.startsWith(data.base)) return iri;
  const rest = iri.slice(data.base.length), pattern = rest.match(/^pattern\/(.+)$/), found = rest.match(/^case\/([^/]+)\//);
  if (pattern && rowOf.has(pattern[1])) return "#" + pattern[1];
  return found ? data.urls[found[1]] : undefined;
}
const turtle = text => esc(text).replace(/&lt;(https?:\/\/.*?)&gt;|\bairisp:(\w+)/g, (all, iri, name) => {
  const href = name ? (data.contexts[name] ? `airisp/${name}.html` : `ontology.html#${name}`) : target(iri);
  return href ? `<a href="${href}">${all}</a>` : all;
});

const EMPTY = {specific: false, kinds: [], catalogues: [], risks: [], contexts: [], minSupport: 0, minReporting: 0, minLift: 0};
const state = {...EMPTY, specific: true, find: "", sort: "lift"};
let chosen = [], shown = [], page = 0, current = null;

const LISTS = {kind: ["kinds", KINDS], catalogue: ["catalogues", Object.keys(CATALOGUES)], risk: ["risks", Object.keys(R)], context: ["contexts", Object.keys(data.contexts)]};
const NUMBERS = {incidents: "minSupport", naming: "minReporting", lift: "minLift"};
function readUrl() {
  const q = new URLSearchParams(location.search);
  Object.assign(state, EMPTY, {specific: q.has("specific") || ![...q.keys()].some(k => k !== "find" && k !== "sort"), find: q.get("find") || "", sort: q.get("sort") || "lift"});
  for (const [k, [field, known]] of Object.entries(LISTS)) state[field] = [...new Set(q.getAll(k))].filter(v => known.includes(v));
  for (const [k, field] of Object.entries(NUMBERS)) state[field] = Math.max(0, parseFloat(q.get(k)) || 0);
  if (!["lift", "k", "s", "id"].includes(state.sort)) state.sort = "lift";
}
function writeUrl(hash, push) {
  const q = new URLSearchParams();
  for (const [k, [field]] of Object.entries(LISTS)) state[field].forEach(v => q.append(k, v));
  for (const [k, field] of Object.entries(NUMBERS)) if (state[field]) q.set(k, state[field]);
  if (state.specific && q.size) q.set("specific", "1");
  if (!state.specific && !q.size) q.set("all", "1");
  if (state.find) q.set("find", state.find);
  if (state.sort !== "lift") q.set("sort", state.sort);
  const url = location.pathname + (q.size ? "?" + q : "") + hash;
  try { history[push ? "pushState" : "replaceState"](null, "", url); } catch (e) { if (push) location.hash = hash; }
}

function readForm() {
  state.specific = $("specific").checked;
  state.kinds = KINDS.filter(k => $("k-" + k).checked);
  state.catalogues = Object.keys(CATALOGUES).filter(c => $("c-" + c).checked);
  state.minSupport = Math.max(0, parseInt($("minSupport").value) || 0);
  state.minReporting = Math.max(0, parseInt($("minReporting").value) || 0);
  state.minLift = Math.max(0, parseFloat($("minLift").value) || 0);
  state.find = $("find").value.trim().toLowerCase();
  state.sort = $("sort").value;
}
function writeForm() {
  $("specific").checked = state.specific;
  KINDS.forEach(k => $("k-" + k).checked = state.kinds.includes(k));
  Object.keys(CATALOGUES).forEach(c => $("c-" + c).checked = state.catalogues.includes(c));
  for (const field of Object.values(NUMBERS)) $(field).value = state[field] || "";
  $("find").value = state.find;
  $("sort").value = state.sort;
}

const withContexts = query => state.contexts.length
  ? query.replace("?p a airisp:RiskPattern ; airisp:support", `?p airisp:requiresContext ${state.contexts.map(v => "airisp:" + v).join(", ")} .\n  ?p a airisp:RiskPattern ; airisp:support`)
  : query;
const same = p => Object.keys(EMPTY).every(k => JSON.stringify(p[k] ?? EMPTY[k]) === JSON.stringify(state[k]));
const chips = (box, field, name) => $(box).innerHTML = state[field].map(v =>
  `<button type="button" class="chip" data-field="${field}" data-v="${esc(v)}" aria-label="Remove ${esc(name(v))}">${esc(name(v))} ×</button>`).join("");

function update(keepPage) {
  chosen = RPS.select(data, state);
  if (state.contexts.length) chosen = chosen.filter(i => state.contexts.every(v => P[G[i].p].C.some(c => c[3] === v)));
  const warn = chosen.filter(i => G[i].spec).length;
  $("nSel").textContent = fmt(chosen.length);
  $("fPat").textContent = fmt(new Set(chosen.map(i => G[i].p)).size);
  $("fRisk").textContent = fmt(new Set(chosen.map(i => G[i].r)).size);
  $("fWarn").textContent = fmt(warn);
  $("fInfo").textContent = fmt(chosen.length - warn);
  const per = Object.fromEntries(KINDS.map(k => [k, [0, 0]]));
  G.forEach(g => per[P[g.p].kind][1]++);
  chosen.forEach(i => per[P[G[i].p].kind][0]++);
  $("bars").innerHTML = KINDS.map(k => `<div class="bar" title="${fmt(per[k][0])} of ${fmt(per[k][1])}"><span>${k[0].toUpperCase() + k.slice(1)}</span><i><span style="width:${(100 * per[k][0] / per[k][1]).toFixed(2)}%"></span></i><em>${fmt(per[k][0])}</em></div>`).join("");
  $("qSel").textContent = withContexts(RPS.selectionQuery(state));
  $("qDeact").textContent = withContexts(RPS.deactivateQuery(state));
  document.querySelectorAll("#presets button").forEach(b => b.setAttribute("aria-pressed", String(same(PRESETS[b.dataset.p]))));
  ["saveShapes", "savePatterns", "copyShapes", "copyPatterns"].forEach(id => $(id).disabled = !chosen.length);
  chips("riskChips", "risks", v => R[v].name);
  chips("contextChips", "contexts", v => data.contexts[v][1]);
  table(keepPage);
}

function table(keepPage) {
  const q = state.find;
  shown = q ? chosen.filter(i => `${P[G[i].p].id} ${G[i].r} ${R[G[i].r].name} ${P[G[i].p].d}`.toLowerCase().includes(q)) : chosen.slice();
  const key = {lift: i => -parseFloat(G[i].lift), k: i => -G[i].k, s: i => -P[G[i].p].s, id: i => i}[state.sort];
  shown.sort((a, b) => key(a) - key(b) || a - b);
  if (!keepPage) page = 0;
  const last = Math.max(0, Math.ceil(shown.length / PER) - 1);
  page = Math.min(page, last);
  $("rows").innerHTML = shown.slice(page * PER, page * PER + PER).map(i => {
    const g = G[i], p = P[g.p];
    return `<tr data-i="${i}" aria-selected="${i === current}"><td><a href="#${esc(ident(i))}"><b>${esc(p.id)}</b></a>${figure(p)}<details class="inc"><summary>As text</summary>${esc(p.d)}</details></td>` +
      `<td><b>${riskLink(g.r)}</b><small>${esc(CATALOGUES[R[g.r].cat])}</small>${incidents(g)}</td><td class="n" data-l="Naming / with pattern">${fmt(g.k)} / ${fmt(p.s)}</td><td class="n" data-l="Lift">${esc(g.lift1)}</td>` +
      `<td data-l="Severity"><span class="sev ${g.spec ? "w" : "i"}">${g.spec ? "Warning" : "Info"}</span></td></tr>`;
  }).join("") || `<tr><td colspan="5">No pattern passes these filters.</td></tr>`;
  $("page").textContent = shown.length ? `${fmt(page * PER + 1)}–${fmt(Math.min(shown.length, page * PER + PER))} of ${fmt(shown.length)}` : "";
  $("prev").disabled = page === 0;
  $("next").disabled = page >= last;
}

function preview(i) {
  current = i;
  const g = G[i], p = P[g.p], r = R[g.r], [pat, shape] = RPS.render(data, [i]);
  $("pvTitle").textContent = `${p.id} and ${r.name}`;
  $("pvNote").textContent = `Incidents with this ${p.kind} pattern: ${fmt(p.s)}, of which ${fmt(g.k)} name the risk. Among all ${fmt(data.incidents)} incidents, ${fmt(r.n)} name${r.n === 1 ? "s" : ""} it. Lift ${g.lift1}, so the shape reports ${g.spec ? "a warning" : "for information"}.`;
  $("pvIri").innerHTML = `${esc(data.base)}pattern/${esc(ident(i))} · <a href="data/pattern/${esc(ident(i))}.ttl">Turtle</a>`;
  $("pvFig").innerHTML = figure(p) + `<p class="inc">Risk: <b>${riskLink(g.r)}</b> (${esc(CATALOGUES[r.cat])})</p>` + incidents(g, true);
  $("pvPat").innerHTML = turtle(pat.slice(RPS.HEADER_PATTERNS.length));
  $("pvShape").innerHTML = turtle(shape.slice(RPS.headerShapes(data.specific).length));
  document.querySelectorAll("#rows tr").forEach(t => t.setAttribute("aria-selected", String(+t.dataset.i === i)));
}

function openHash() {
  const id = decodeURIComponent(location.hash.slice(1));
  if (!id) return false;
  const i = rowOf.get(id) ?? G.findIndex(g => P[g.p].id === id);
  if (i < 0) { say(`There is no risk pattern ${id}.`); return false; }
  preview(i);
  $("preview").scrollIntoView();
  return true;
}
function route(keepPage) {
  readUrl();
  writeForm();
  update(keepPage);
  return openHash();
}

const say = t => $("status").textContent = t;
async function copy(text, what) {
  try { await navigator.clipboard.writeText(text); say(`Copied ${what}.`); }
  catch (e) { say("The browser refused to copy; use Download instead."); }
}
const files = () => RPS.render(data, chosen.slice().sort((a, b) => a - b));
function save(name, text) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], {type: "text/turtle"}));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  say(`Saved ${name} with ${fmt(chosen.length)} entries.`);
}
const changed = keepPage => { update(keepPage); writeUrl(location.hash); };

addEventListener("input", e => {
  if (["riskInput", "contextInput"].includes(e.target.id) || !e.target.closest("aside,.tools")) return;
  readForm();
  changed();
});
for (const [input, field] of [["riskInput", "risks"], ["contextInput", "contexts"]])
  $(input).addEventListener("change", e => {
    const id = e.target.value.trim().split(" · ")[0];
    if (!(field === "risks" ? R : data.contexts)[id] || state[field].includes(id)) return;
    state[field].push(id);
    e.target.value = "";
    changed();
  });
$("presets").addEventListener("click", e => {
  const b = e.target.closest("[data-p]");
  if (!b) return;
  Object.assign(state, structuredClone(EMPTY), PRESETS[b.dataset.p]);
  writeForm();
  changed();
});
$("rows").addEventListener("click", e => {
  const t = e.target.closest("tr[data-i]");
  if (!t || e.target.closest("a,summary,details")) return;
  writeUrl("#" + ident(+t.dataset.i), true);
  openHash();
});
document.addEventListener("click", e => {
  const chip = e.target.closest("[data-field]"), b = e.target.closest("[data-copy]");
  if (chip) { state[chip.dataset.field] = state[chip.dataset.field].filter(v => v !== chip.dataset.v); changed(); }
  if (b) copy($(b.dataset.copy).textContent, "the text");
});
$("prev").addEventListener("click", () => { page--; table(true); $("list").scrollIntoView(); });
$("next").addEventListener("click", () => { page++; table(true); $("list").scrollIntoView(); });
$("copyPatterns").addEventListener("click", () => copy(files()[0], `${fmt(chosen.length)} risk patterns`));
$("copyShapes").addEventListener("click", () => copy(files()[1], `${fmt(chosen.length)} shapes`));
$("savePatterns").addEventListener("click", () => save("risk-patterns.ttl", files()[0]));
$("saveShapes").addEventListener("click", () => save("risk-pattern-shapes.ttl", files()[1]));
addEventListener("popstate", () => route(true));

const options = rows => rows.map(([id, name]) => `<option value="${esc(`${id} · ${name}`)}"></option>`).join("");
$("riskList").innerHTML = options(Object.entries(R).map(([id, r]) => [id, r.name]));
$("contextList").innerHTML = options(Object.entries(data.contexts).map(([id, [cls, name]]) => [id, `${name} (${cls})`]));
$("nAll").textContent = fmt(G.length);
$("load").textContent = `${fmt(G.length)} risk patterns from ${fmt(data.incidents)} incident and assessment profiles; ${Object.keys(R).length} risks.`;
$("lg").innerHTML = wf({n:{a:["Data","",0],b:["Model","GenerativeModel",0],p:["Infer","",1],o:["Data","PersonalData",0],h:["Agent","",0]},e:[["a","p","uses"],["b","p","uses"],["o","p","produces"],["h","p","by"]]}) +
  "<span>Filled: process. Box: data. Hexagon: model. Dashed: agent (a person or organisation; “AI agent” marks an AI one). Outlined in orange: personal data or a generative model. Grey labels: required context values. Click a row for its risk pattern and shape.</span>";
if (!route()) {
  const first = G.findIndex(g => P[g.p].id === "CO-265" && g.spec);
  preview(chosen.includes(first) ? first : shown[0] ?? 0);
}
})();
