(function(root){'use strict';
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const norm=v=>String(v??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function timeline(summary,kind,period,reference){
 const year=+period.slice(0,4),month=+period.slice(5,7),days=summary?.last_days||{},end=reference.slice(0,10),out=[];
 const size=kind==='year'?12:new Date(Date.UTC(year,month,0)).getUTCDate();
 for(let i=1;i<=size;i++){const key=kind==='year'?`${year}-${String(i).padStart(2,'0')}`:`${period}-${String(i).padStart(2,'0')}`;const future=kind==='year'?key>end.slice(0,7):key>end;const count=Object.entries(days).filter(([d])=>d.startsWith(key)).reduce((n,[,v])=>n+v,0);out.push({key,count:future?null:count,label:kind==='year'?new Date(Date.UTC(year,i-1,15)).toLocaleDateString('fr-FR',{month:'short',timeZone:'UTC'}):String(i),partial:kind==='year'?key===end.slice(0,7):false})}return out;
}
function availablePeriods(data,kind){const days=Object.keys(data.summary.last_days||{});const years=[...new Set([...days.map(d=>d.slice(0,4)),data.reference.slice(0,4)])].sort().reverse();if(kind==='year')return years;return years.flatMap(y=>Array.from({length:12},(_,i)=>`${y}-${String(12-i).padStart(2,'0')}`)).filter(d=>d<=data.reference.slice(0,7))}
const api={esc,norm,timeline,availablePeriods};root.MoadUsages=api;if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(globalThis);
