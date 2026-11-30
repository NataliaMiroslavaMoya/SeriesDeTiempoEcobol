
let anChart=null,methodChart=null,coChart=null;
async function loadAnom(){
 const table=document.getElementById("tabla-anomalias");
 try{
  const d=await apiEco("/anomalias");
  const rows=Array.isArray(d.anomalias)?d.anomalias:(findRows(d)||[]);
  document.getElementById("n-observados").textContent=numberText(d.total_registros??d.registros_observados??rows.length);
  const flags=rows.filter(r=>r.es_anomalia===true||r.es_anomalia===1||r.es_anomalia==="true");
  document.getElementById("n-anomalias").textContent=numberText(flags.length);
  const labels=rows.map(r=>r.periodo||r.fecha||"");
  const vals=rows.map(r=>r.cantidad_alertas==null?null:Number(r.cantidad_alertas));
  const anomalyVals=rows.map(r=>(r.es_anomalia===true||r.es_anomalia===1||r.es_anomalia==="true")?(r.cantidad_alertas==null?null:Number(r.cantidad_alertas)):null);
  anChart=new Chart(document.getElementById("chart-anomalias"),{type:"line",data:{labels,datasets:[
   {label:"Alertas registradas",data:vals,borderColor:"#477cae",backgroundColor:"#477cae15",fill:true,tension:.2,pointRadius:2.5,spanGaps:false},
   {label:"Mes marcado como anomalía",data:anomalyVals,borderColor:"#d9783e",backgroundColor:"#d9783e",showLine:false,pointRadius:7,pointHoverRadius:9,pointStyle:"triangle"}
  ]},options:{responsive:true,maintainAspectRatio:false,interaction:{mode:"index",intersect:false},plugins:{legend:{position:"top",align:"end"}},scales:{x:{grid:{display:false},ticks:{maxTicksLimit:14}},y:{beginAtZero:true,grid:{color:"#edf1ed"}}}}});
  const methods=[
   {label:"Z-Score",key:"anomalia_zscore"},
   {label:"Isolation Forest",key:"anomalia_isolation_forest"},
   {label:"LOF",key:"anomalia_lof"}
  ];
  const counts=methods.map(m=>rows.filter(r=>r[m.key]===true||r[m.key]===1||r[m.key]==="true").length);
  methodChart=new Chart(document.getElementById("chart-metodos"),{type:"bar",data:{labels:methods.map(m=>m.label),datasets:[{label:"Registros señalados",data:counts,backgroundColor:["#79a987","#7198bd","#dca16c"],borderRadius:7}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{display:false}},scales:{y:{beginAtZero:true,ticks:{precision:0}}}}});
  const coincidencias=rows.reduce((a,r)=>{const n=Number(r.cantidad_metodos??0);a[n]=(a[n]||0)+1;return a;},{});
  coChart=new Chart(document.getElementById("chart-coincidencias"),{type:"doughnut",data:{labels:Object.keys(coincidencias).map(k=>`${k} método(s)`),datasets:[{data:Object.values(coincidencias),backgroundColor:["#dce9df","#8db69a","#477cae","#dc9250"]}]},options:{responsive:true,maintainAspectRatio:false,plugins:{legend:{position:"bottom"}}}});
  table.innerHTML=makeTable([
   {key:"periodo",label:"Periodo"},
   {key:"cantidad_alertas",label:"Alertas",render:numberText},
   {key:"superficie_alertas_ha",label:"Superficie (ha)",render:numberText},
   {key:"anomalia_zscore",label:"Z-Score",render:v=>v===true||v===1?'<span class="pill warn">Detectada</span>':'No'},
   {key:"anomalia_isolation_forest",label:"Isolation Forest",render:v=>v===true||v===1?'<span class="pill warn">Detectada</span>':'No'},
   {key:"anomalia_lof",label:"LOF",render:v=>v===true||v===1?'<span class="pill warn">Detectada</span>':'No'},
   {key:"cantidad_metodos",label:"Coincidencias",render:numberText}
  ],flags);
 }catch(e){table.innerHTML=`<div class="error">${esc(e.message)}</div>`;}
}
document.addEventListener("DOMContentLoaded",loadAnom);
