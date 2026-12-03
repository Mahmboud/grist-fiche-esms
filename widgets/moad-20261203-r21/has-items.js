(function(root){'use strict';
const H=root.MoadHas;
// Analyse des seules cotations harmonisées du fichier HAS par ESSMS.
// Une démarche regroupée a le même poids qu'une démarche mono-ESSMS.
function aggregate(rows,key){
 const groups=new Map();
 for(const r of rows){
  if(!groups.has(r.ug))groups.set(r.ug,{ug:r.ug,rows:[],evaluations:new Map()});
  const g=groups.get(r.ug);g.rows.push(r);
  if(!r.ev?.eval_code)continue;
  const id=String(r.ev.eval_code);
  if(!g.evaluations.has(id))g.evaluations.set(id,{id,rows:[],values:new Set()});
  const e=g.evaluations.get(id);e.rows.push(r);const v=key==='cotation_critere_imperatif_3.6.2'&&r.ev['3.6.2_nc']===true?null:H.score(r.ev[key]);
  if(v!==null)e.values.add(v);
 }
 return [...groups.values()].map(g=>{
  const evaluations=[...g.evaluations.values()].map(e=>({...e,value:e.values.size===1?[...e.values][0]:null,conflict:e.values.size>1}));
  const included=evaluations.filter(e=>e.value!==null),values=included.map(e=>e.value);
  return {...g,evaluations,n:values.length,missing:evaluations.filter(e=>e.values.size===0).length,conflicts:evaluations.filter(e=>e.conflict).length,mean:values.length?values.reduce((a,b)=>a+b,0)/values.length:null,min:values.length?Math.min(...values):null,max:values.length?Math.max(...values):null,published:g.rows.filter(r=>r.ev).length};
 });
}
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=v=>v===null?'—':v.toLocaleString('fr-FR',{minimumFractionDigits:2,maximumFractionDigits:2});
const compare=(a,b)=>a.localeCompare(b,'fr',{sensitivity:'base',numeric:true});
function create({openDetail}){
 const $=id=>document.getElementById(id),items=root.MoadHasItems,groups=[...new Set(items.map(i=>i.group))];
 let selected=items[0].key,group=items[0].group,selectedUg='',lastRows=[],lastUg=[],view='establishments';
 function select(key){const item=items.find(i=>i.key===key);if(!item)return;selected=key;group=item.group;render(lastRows,lastUg);}
 function setView(next){view=next;for(const name of ['establishments','items']){$('tab-'+name).setAttribute('aria-selected',String(name===view));$(name+'-view').hidden=name!==view;}}
 function render(rows,ug){
  lastRows=rows;lastUg=ug;const item=items.find(i=>i.key===selected),ugName=id=>ug.find(u=>+u.id===+id)?.UGECAM||'UGECAM non renseignée';
  const stats=aggregate(rows,selected).sort((a,b)=>compare(ugName(a.ug),ugName(b.ug)));
  if(selectedUg!==''&&!stats.some(g=>String(g.ug)===selectedUg))selectedUg='';
  $('item-select').innerHTML=groups.map(g=>`<optgroup label="${esc(g)}">${items.filter(i=>i.group===g).map(i=>`<option value="${esc(i.key)}" ${i.key===selected?'selected':''}>${esc(i.code+' — '+i.label)}</option>`).join('')}</optgroup>`).join('');
  $('item-nav').innerHTML=groups.map(g=>`<button type="button" class="item-group ${g===group?'selected':''}" aria-pressed="${g===group}" data-item-group="${esc(g)}">${esc(g)}<small>${items.filter(i=>i.group===g).length} items</small></button>`).join('');
  $('item-nav').querySelectorAll('[data-item-group]').forEach(b=>b.onclick=()=>select(items.find(i=>i.group===b.dataset.itemGroup).key));
  $('item-buttons').innerHTML=items.filter(i=>i.group===group).map(i=>`<button type="button" class="item-link ${i.key===selected?'selected':''}" aria-pressed="${i.key===selected}" data-item="${esc(i.key)}">${esc(i.code)} · ${esc(i.label)}</button>`).join('');
  $('item-buttons').querySelectorAll('[data-item]').forEach(b=>b.onclick=()=>select(b.dataset.item));
  $('item-title').textContent=item.code+' — '+item.label;
  $('item-sample').textContent=stats.reduce((n,g)=>n+g.n,0)+' démarches avec cotation · '+stats.reduce((n,g)=>n+g.missing,0)+' sans cotation · '+rows.filter(r=>!r.ev).length+' FINESS sans résultat publié';
  $('item-chart').innerHTML=stats.map(g=>`<tr><th scope="row"><button type="button" data-breakdown="${g.ug}" aria-label="Voir le détail de ${esc(ugName(g.ug))}">${esc(ugName(g.ug))}</button></th><td><div class="item-bar"><span style="width:${g.mean===null?0:g.mean*25}%"></span></div></td><td class="item-average">${fmt(g.mean)}${g.mean===null?'':' / 4'}</td><td>${g.n}</td><td>${g.missing}${g.conflicts?' · '+g.conflicts+' incohérente(s) exclue(s)':''}</td><td>${g.published} / ${g.rows.length}</td></tr>`).join('')||'<tr><td colspan="6" class="empty">Aucun établissement dans ce périmètre.</td></tr>';
  $('item-chart').querySelectorAll('[data-breakdown]').forEach(b=>b.onclick=()=>{selectedUg=b.dataset.breakdown;render(lastRows,lastUg);$('item-breakdown').scrollIntoView?.({behavior:'smooth',block:'start'});});
  $('item-ugecam').innerHTML='<option value="">Toutes les UGECAM</option>'+stats.map(g=>`<option value="${g.ug}">${esc(ugName(g.ug))}</option>`).join('');$('item-ugecam').value=selectedUg;
  $('item-details').innerHTML=stats.filter(g=>selectedUg===''||String(g.ug)===selectedUg).flatMap(g=>g.evaluations.map(e=>`<tr><td>${esc(ugName(g.ug))}</td><td>${esc(e.id)}${e.rows[0].ev.multi_essms?'<small>Évaluation regroupée</small>':''}</td><td>${e.rows.map(r=>`<button type="button" class="item-finess" data-item-open="${r.code}">${esc(r.name)} · ${r.code}</button>`).join('')}</td><td>${fmt(e.value)}${e.value===null?'':' / 4'}${e.conflict?'<small>Cotations incohérentes : exclue du calcul</small>':e.value===null?'<small>Absente / non applicable : exclue du calcul</small>':''}</td></tr>`)).join('')||'<tr><td colspan="4" class="empty">Aucune évaluation publiée dans ce périmètre.</td></tr>';
  $('item-details').querySelectorAll('[data-item-open]').forEach(b=>b.onclick=()=>openDetail(b.dataset.itemOpen));
 }
 $('item-select').onchange=e=>select(e.target.value);
 $('item-ugecam').onchange=e=>{selectedUg=e.target.value;render(lastRows,lastUg)};
 $('tab-establishments').onclick=()=>setView('establishments');$('tab-items').onclick=()=>setView('items');
 setView(view);return {render};
}
root.MoadHasAnalysis={aggregate,create};if(typeof module!=='undefined'&&module.exports)module.exports=root.MoadHasAnalysis;
})(globalThis);
