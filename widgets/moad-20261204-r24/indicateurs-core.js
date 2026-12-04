(function(root){'use strict';
const norm=v=>String(v??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]/g,'');
const excluded=v=>['soclebfc','soclesbfc','socleocc','soclesocc'].includes(norm(v));
function tree(raw,ug){
 const nodes=new Map();
 for(const r of raw){if(+r.id<=1||!r.UGECAM_SCOPE||!r.ID_service)continue;const path=[];for(let i=0;i<10;i++){let x=i===1?ug.find(u=>+u.id===+r.UGECAM_SCOPE)?.UGECAM:r['NIVEAU'+i];x=String(x??'').trim();if(x&&x!=='0')path.push(x)}if(path.some(excluded)||!path.length)continue;
  const id=String(r.ID_service);if(nodes.has(id))throw Error('Identifiant Airmes dupliqué : '+id);nodes.set(id,{id,parent:String(r.parent_id||''),name:path.at(-1),path,site:+r.SITE_SCOPE||0,ug:+r.UGECAM_SCOPE,children:[],raw:r});
 }
 for(const n of nodes.values()){if(nodes.has(n.parent))nodes.get(n.parent).children.push(n.id)}
 for(const n of nodes.values())n.children.sort((a,b)=>nodes.get(a).name.localeCompare(nodes.get(b).name,'fr',{sensitivity:'base',numeric:true}));
 return nodes;
}
function isWithin(nodes,id,ancestor){let seen=new Set(),n=nodes.get(String(id));while(n&&!seen.has(n.id)){if(n.id===String(ancestor))return true;seen.add(n.id);n=nodes.get(n.parent)}return false}
const metric=(r,id)=>r?.metrics?.[id]||null;
function select(rows,nodes,{node,kind,start}){return rows.filter(r=>!excluded(r.name)&&r.kind===kind&&r.start.slice(0,10)===start&&r.node&&isWithin(nodes,r.node,node))}
function exact(rows,node,kind,start){const matches=rows.filter(r=>String(r.node)===String(node)&&r.kind===kind&&r.start.slice(0,10)===start&&!excluded(r.name));return matches.length===1?matches[0]:null}
function mappingActions(rows,nodeIds,nodes,target){
 const node=nodes.get(String(target));if(!node)throw Error('Service Airmes inconnu');
 const selected=rows.filter(r=>nodeIds.includes(r.id));if(!selected.length)throw Error('Aucun résultat à rattacher');
 if(selected.some(r=>+r.ug!==node.ug||excluded(r.name)))throw Error('Rattachement hors UGECAM ou exclu');
 for(const r of selected)if(rows.some(other=>!nodeIds.includes(other.id)&&String(other.node)===node.id&&other.kind===r.kind&&other.start===r.start&&other.end===r.end))throw Error('Ce service possède déjà un résultat pour cette période. Vérifiez la correspondance existante.');
 return selected.map(r=>['UpdateRecord','GristHidden_INDICATEURS_AIRMES',r.id,{AIRMES_ID:node.id,SITE:node.site,UGECAM:node.ug,STATUT_RATTACHEMENT:'Confirmé par le propriétaire'}]);
}
const api={norm,excluded,tree,isWithin,metric,select,exact,mappingActions};root.MoadIndicateurs=api;if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(globalThis);
