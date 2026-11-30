
const API_ECO = "/api/analitica";
async function apiEco(path){
 const r=await fetch(API_ECO+path);
 const d=await r.json();
 if(!r.ok) throw new Error(d.error||"No se pudo consultar el servidor");
 return d;
}
function esc(v){return String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function findRows(o,depth=0){
 if(!o||depth>7)return null;
 if(Array.isArray(o)){
  if(o.length && o[0] && typeof o[0]==="object" && ("periodo" in o[0]||"fecha" in o[0]))return o;
  return null;
 }
 if(typeof o==="object")for(const v of Object.values(o)){const x=findRows(v,depth+1);if(x)return x;}
 return null;
}
function findArray(o,keys){
 if(!o||typeof o!=="object")return null;
 for(const k of keys)if(Array.isArray(o[k]))return o[k];
 for(const v of Object.values(o)){if(v&&typeof v==="object"){const x=findArray(v,keys);if(x)return x;}}
 return null;
}
function findObject(o,keys){
 if(!o||typeof o!=="object")return null;
 for(const k of keys)if(o[k]&&typeof o[k]==="object")return o[k];
 for(const v of Object.values(o)){if(v&&typeof v==="object"){const x=findObject(v,keys);if(x)return x;}}
 return null;
}
function numberText(v){return v===null||v===undefined||v===""?"—":Number(v).toLocaleString("es-BO",{maximumFractionDigits:2});}
function makeTable(headers,rows){
 if(!rows||!rows.length)return '<div class="empty">No hay registros para mostrar.</div>';
 return '<table><thead><tr>'+headers.map(h=>`<th>${esc(h.label)}</th>`).join("")+'</tr></thead><tbody>'+
 rows.map(row=>'<tr>'+headers.map(h=>`<td>${h.render?h.render(row[h.key],row):esc(row[h.key]??"—")}</td>`).join("")+'</tr>').join("")+
 '</tbody></table>';
}
document.addEventListener("DOMContentLoaded",async()=>{
 try{await apiEco("/estado");document.getElementById("estado").textContent="Servidor conectado";document.getElementById("status-dot").classList.add("ok");}
 catch(e){document.getElementById("estado").textContent="Servidor no disponible";document.getElementById("status-dot").classList.add("bad");}
});
