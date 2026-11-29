"""Fase 6 - Explicabilidad: matriz de verificacion Requirement -> Evidence -> Normalization -> Decision.

Genera CSV, XLSX y una pagina HTML autocontenida (filtros por expediente, oferente y decision)."""
import html
import json
from pathlib import Path

import pandas as pd

COLS = ["expediente", "offer_id", "req_id", "item", "type", "requisito", "operator", "value", "unit",
        "pred", "final", "confidence", "normalization", "evidence_text", "evidence_doc", "evidence_page", "rule"]

DECISION_ES = {"COMPLIANT": "Cumple", "NON_COMPLIANT": "No cumple", "NOT_FOUND": "No encontrado",
               "AMBIGUOUS": "Ambiguo", "HUMAN_REVIEW": "Revisión humana"}


def build_matrix(pred_df, req_df):
    r = req_df.rename(columns={"texto": "requisito"})[["req_id", "item", "requisito", "operator", "value", "unit"]]
    m = pred_df.merge(r, on="req_id", how="left")
    return m[[c for c in COLS if c in m.columns] + [c for c in ("gold",) if c in m.columns]]


def write_outputs(matrix, out_dir, stem="matriz_verificacion", title="TenderVision AI — Matriz de verificación"):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    matrix.to_csv(out / f"{stem}.csv", index=False)
    try:
        matrix.to_excel(out / f"{stem}.xlsx", index=False)
    except Exception:
        pass
    (out / f"{stem}.html").write_text(to_html(matrix, title), encoding="utf-8")
    return out / f"{stem}.html"


def to_html(matrix, title):
    data = matrix.fillna("").astype(str).to_dict("records")
    return TEMPLATE.replace("__TITLE__", html.escape(title)).replace("__DATA__", json.dumps(data, ensure_ascii=False))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#fcfcfb;--panel:#fff;--ink:#0b0b0b;--ink2:#52514e;--muted:#8a8984;--line:#e6e4df;--accent:#2a78d6;
--ok:#1f7a4d;--okbg:#e7f4ec;--nc:#b4352a;--ncbg:#fbe9e6;--nf:#5c5b57;--nfbg:#efeeea;--am:#8a5a00;--ambg:#fdf2d9;--hr:#5b45c9;--hrbg:#eeebfb}
@media (prefers-color-scheme:dark){:root{--bg:#1a1a19;--panel:#222220;--ink:#f0efec;--ink2:#c3c2b7;--muted:#8f8e86;--line:#353532;
--okbg:#173527;--ok:#7fd3a5;--ncbg:#3d1e1a;--nc:#f29b8f;--nfbg:#2c2c29;--nf:#c3c2b7;--ambg:#3a2e12;--am:#f0c065;--hrbg:#2a2547;--hr:#b5a9f5}}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--ink)}
header{padding:20px 28px 8px}h1{font-size:20px;margin:0 0 4px}header p{margin:0;color:var(--ink2);font-size:13px}
.bar{display:flex;flex-wrap:wrap;gap:10px;align-items:end;padding:12px 28px;position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);z-index:2}
label{font-size:11px;color:var(--muted);display:flex;flex-direction:column;gap:3px;text-transform:uppercase;letter-spacing:.04em}
select,input{font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--ink);min-width:170px}
.tiles{display:flex;gap:10px;padding:14px 28px;flex-wrap:wrap}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:10px 14px;min-width:120px;cursor:pointer}
.tile b{display:block;font-size:22px}.tile span{font-size:12px;color:var(--ink2)}.tile.on{outline:2px solid var(--accent)}
.wrap{padding:0 28px 40px;overflow-x:auto}table{border-collapse:collapse;width:100%;background:var(--panel);border:1px solid var(--line);border-radius:10px}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top;font-size:13px}
th{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);background:var(--panel);position:sticky;top:58px}
tr:hover td{background:color-mix(in srgb,var(--accent) 5%,transparent)}
.pill{display:inline-flex;gap:5px;align-items:center;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap}
.COMPLIANT{background:var(--okbg);color:var(--ok)}.NON_COMPLIANT{background:var(--ncbg);color:var(--nc)}
.NOT_FOUND{background:var(--nfbg);color:var(--nf)}.AMBIGUOUS{background:var(--ambg);color:var(--am)}.HUMAN_REVIEW{background:var(--hrbg);color:var(--hr)}
.ev{color:var(--ink2);font-size:12px;max-width:420px}.norm{font-family:ui-monospace,Menlo,monospace;font-size:12px}
.meta{color:var(--muted);font-size:11px}.empty{padding:30px;text-align:center;color:var(--muted)}
</style></head><body>
<header><h1>__TITLE__</h1>
<p>Requisito → Evidencia → Normalización → Decisión. Herramienta de apoyo: no adjudica ni reemplaza la revisión del ingeniero clínico.</p></header>
<div class="bar">
<label>Expediente<select id="fExp"></select></label>
<label>Oferente<select id="fOff"></select></label>
<label>Tipo<select id="fType"></select></label>
<label>Buscar<input id="fQ" placeholder="batería, DEHP, garantía…"></label>
</div>
<div class="tiles" id="tiles"></div>
<div class="wrap"><table><thead><tr><th>Requisito</th><th>Tipo</th><th>Decisión</th><th>Normalización / regla</th><th>Evidencia</th><th>Fuente</th></tr></thead><tbody id="tb"></tbody></table></div>
<script>
const D=__DATA__;const ES={COMPLIANT:"Cumple",NON_COMPLIANT:"No cumple",NOT_FOUND:"No encontrado",AMBIGUOUS:"Ambiguo",HUMAN_REVIEW:"Revisión humana"};
const IC={COMPLIANT:"✓",NON_COMPLIANT:"✕",NOT_FOUND:"∅",AMBIGUOUS:"?",HUMAN_REVIEW:"👁"};
let dec=null;const $=id=>document.getElementById(id);
function opts(el,vals,all){el.innerHTML=`<option value="">${all}</option>`+[...new Set(vals)].sort().map(v=>`<option>${v}</option>`).join("")}
opts($("fExp"),D.map(r=>r.expediente),"Todos");opts($("fType"),D.map(r=>r.type),"Todos");
function refreshOff(){opts($("fOff"),D.filter(r=>!$("fExp").value||r.expediente==$("fExp").value).map(r=>r.offer_id),"Todos")}refreshOff();
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function base(){const q=$("fQ").value.toLowerCase();return D.filter(r=>(!$("fExp").value||r.expediente==$("fExp").value)&&(!$("fOff").value||r.offer_id==$("fOff").value)&&(!$("fType").value||r.type==$("fType").value)&&(!q||(r.requisito+" "+r.evidence_text+" "+r.item).toLowerCase().includes(q)))}
function render(){const b=base();const cnt={};b.forEach(r=>cnt[r.final]=(cnt[r.final]||0)+1);
$("tiles").innerHTML=`<div class="tile ${dec?"":"on"}" data-d=""><b>${b.length}</b><span>Pares evaluados</span></div>`+Object.keys(ES).filter(k=>cnt[k]).map(k=>`<div class="tile ${dec==k?"on":""}" data-d="${k}"><b>${cnt[k]}</b><span><span class="pill ${k}">${IC[k]} ${ES[k]}</span></span></div>`).join("");
document.querySelectorAll(".tile").forEach(t=>t.onclick=()=>{dec=t.dataset.d||null;render()});
const rows=b.filter(r=>!dec||r.final==dec);
$("tb").innerHTML=rows.length?rows.map(r=>`<tr><td><b>${esc(r.requisito)}</b><div class="meta">${esc(r.req_id)} · ${esc(r.item)} · ${esc(r.offer_id)}</div></td><td>${esc(r.type)}</td>
<td><span class="pill ${r.final}">${IC[r.final]||""} ${ES[r.final]||r.final}</span><div class="meta">confianza ${Number(r.confidence).toFixed(2)}${r.final=="HUMAN_REVIEW"?" · sugerido: "+(ES[r.pred]||r.pred):""}${r.gold?" · GT: "+(ES[r.gold]||r.gold):""}</div></td>
<td class="norm">${esc(r.normalization)}<div class="meta">${esc(r.rule)}</div></td><td class="ev">${esc(r.evidence_text)}</td><td class="meta">${r.evidence_doc?esc(r.evidence_doc)+" · p."+esc(r.evidence_page):"—"}</td></tr>`).join(""):`<tr><td colspan="6" class="empty">Sin resultados para estos filtros</td></tr>`}
$("fExp").onchange=()=>{refreshOff();render()};["fOff","fType"].forEach(i=>$(i).onchange=render);$("fQ").oninput=render;render();
</script></body></html>"""
