(function(root){'use strict';
const TABLE='GristHidden_INDICATEURS_AIRMES',LOG='GristHidden_INDICATEURS_IMPORTS';
const norm=v=>String(v??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]/g,'');
const excluded=v=>['soclebfc','soclesbfc','socleocc','soclesocc'].includes(norm(v));
const aliases={ugecamidf:'ugecamiledefrance'};
const canonical=v=>aliases[norm(v)]||norm(v);
const stable=v=>JSON.stringify(v,(_,value)=>value&&typeof value==='object'&&!Array.isArray(value)?Object.fromEntries(Object.keys(value).sort().map(k=>[k,value[k]])):value);
const metricsLabels={'Nombre de dossiers actifs':'DUI_ACTIFS','Nombre d’identités numériques qualifiées':'IDENTITES_QUALIFIEES','Nombre d’identités numériques validées':'IDENTITES_VALIDEES','Nombre d’identités INS':'IDENTITES_INS','Nombre de doublons de matricules INS':'DOUBLONS_INS','Nombre de dossiers ouverts sur la période':'DOSSIERS_OUVERTS','Nombre de dossiers informatisés sur la période':'DOSSIERS_INFORMATISES'};
const labels=Object.fromEntries(Object.entries(metricsLabels).map(([k,v])=>[norm(k),v]));
function day(s){const m=/^(\d{2})\/(\d{2})\/(\d{4})$/.exec(s);if(!m)throw Error('Date non reconnue : '+s);const t=Date.UTC(+m[3],+m[2]-1,+m[1]),d=new Date(t);if(d.getUTCFullYear()!==+m[3]||d.getUTCMonth()!==+m[2]-1||d.getUTCDate()!==+m[1])throw Error('Date invalide : '+s);return t/1000;}
function period(value){const m=/^(\d{2}\/\d{2}\/\d{4}) au (\d{2}\/\d{2}\/\d{4})$/.exec(String(value||'').trim());if(!m)throw Error('Période non reconnue : '+value);const start=day(m[1]),end=day(m[2]),a=new Date(start*1000),b=new Date(end*1000);let kind='';if(a.getUTCMonth()===0&&a.getUTCDate()===1&&b.getUTCFullYear()===a.getUTCFullYear()&&b.getUTCMonth()===11&&b.getUTCDate()===31)kind='ANNUEL';else if(a.getUTCDate()===1&&end===Date.UTC(a.getUTCFullYear(),a.getUTCMonth()+1,0)/1000)kind='MENSUEL';if(!kind)throw Error('Période mensuelle ou annuelle complète attendue : '+value);return {kind,start,end};}
function produced(v){const m=/^Le (\d{2}\/\d{2}\/\d{4}) à (\d{2}):(\d{2}):(\d{2})$/.exec(String(v||'').trim());if(!m||+m[2]>23||+m[3]>59||+m[4]>59)throw Error('Date de production Airmes non reconnue : '+v);return day(m[1])+(+m[2])*3600+(+m[3])*60+(+m[4]);}
function fin(v){const raw=String(v??'').trim().toUpperCase(),s=raw.replace(/[\s.-]/g,'');const code=/^\d{8}$/.test(s)?'0'+s:s;return {raw,code:/^[0-9][0-9A-Z][0-9]{7}$/.test(code)&&code!=='000000000'?code:''};}
function number(v,line){if(v===null||v===undefined||v==='')return null;if(typeof v==='string'&&v.trim().toLowerCase()==='nc')return null;if(typeof v!=='number'||!Number.isFinite(v)||v<0)throw Error('Valeur numérique invalide, ligne '+line);return v;}
function iso(v){if(typeof v==='number')return new Date(v*1000).toISOString().slice(0,10);return String(v||'').slice(0,10)}
function sourceKey(r){return stable([+r.UGECAM,norm(r.SOURCE_LIBELLE),r.FINESS_EXPORT||String(r.FINESS_EXPORT_BRUT||'').trim().toUpperCase()]);}
function key(r){return stable([sourceKey(r),r.TYPE_PERIODE,iso(r.DEBUT),iso(r.FIN)]);}
function comparable(v){const obj=typeof v==='string'?JSON.parse(v||'{}'):v;return stable(Object.fromEntries(Object.entries(obj).map(([k,m])=>[k,{label:m.label,n:m.n??null,den:m.den??null,rate:m.rate??null,nc:!!m.nc}])));}
function parse(input,file,ugs,arbo){
 if(!Array.isArray(input)||input.length>100000)throw Error('Nombre de lignes non autorisé');
 const organisation=String(input.find(r=>r[0]==='Entité déclarante')?.[1]||'').trim(),production=String(input.find(r=>r[0]==='Date de production')?.[1]||'').trim();produced(production);
 const matches=ugs.filter(u=>canonical(u.UGECAM)===canonical(organisation));if(matches.length!==1)throw Error('UGECAM non reconnue ou ambiguë : '+organisation);const ug=matches[0];
 const nodes=arbo.filter(r=>+r.UGECAM_SCOPE===+ug.id&&!Array.from({length:10},(_,i)=>r['NIVEAU'+i]).some(excluded));
 const label=r=>{for(let i=9;i>=2;i--){const v=String(r['NIVEAU'+i]??'').trim();if(v)return v}return ug.UGECAM;};
 const groups=new Map(),ignored=new Set();let name='',f={raw:'',code:''},dates=null;
 for(let i=0;i<input.length;i++){const [a,b,,d,e,g]=input[i],line=i+1;if(a==='Structure'){name=String(b||'').trim();dates=null;f={raw:'',code:''};continue}if(a==='FINESS géographique'){f=fin(b);continue}if(a==='ID'){dates=period(d);continue}if(!name||!dates||b==null)continue;if(excluded(name)){ignored.add(name);continue}
  let id=String(a||'').startsWith('IESMS.')?String(a):labels[norm(b)];if(/^Nombre de dossiers ouverts en \d{4}$/.test(String(b))){id='DOSSIERS_OUVERTS_ANNEE';if(!String(b).endsWith(iso(dates.start).slice(0,4)))throw Error('Année du libellé et période différentes, ligne '+line)}
  if(!id){if(d!=null)throw Error('Indicateur non reconnu, ligne '+line+' : '+b);continue}
  if(id.startsWith('IESMS.')&&!['IESMS.01','IESMS.02','IESMS.03','IESMS.04','IESMS.05'].includes(id))throw Error('Indicateur ESMS non reconnu : '+id);
  const row={UGECAM:+ug.id,SOURCE_LIBELLE:name,FINESS_EXPORT:f.code,FINESS_EXPORT_BRUT:f.raw,TYPE_PERIODE:dates.kind,DEBUT:dates.start,FIN:dates.end};const k=key(row);if(!groups.has(k))groups.set(k,{...row,metrics:{},SOURCE_LIGNE:line});const r=groups.get(k);
  const metric={label:String(b),n:number(d,line),den:number(e,line),rate:number(g,line),nc:typeof g==='string'&&g.trim().toLowerCase()==='nc',source_line:line};
  if([metric.n,metric.den].some(v=>v!==null&&!Number.isInteger(v)))throw Error('Effectif non entier, ligne '+line);
  if(r.metrics[id])throw Error('Indicateur répété pour un même libellé, FINESS et période, ligne '+line+' ; rattachement non déterminable');r.metrics[id]=metric;
 }
 const rows=[...groups.values()];if(!rows.length)throw Error('Aucun indicateur exploitable dans ce fichier');
 for(const r of rows){const required=r.TYPE_PERIODE==='ANNUEL'?['DOSSIERS_OUVERTS_ANNEE']:['IESMS.01','IESMS.02','IESMS.03','IESMS.04','IESMS.05'];if(required.some(k=>!r.metrics[k]))throw Error('Tableau incomplet pour '+r.SOURCE_LIBELLE+' / '+iso(r.DEBUT));
  const candidates=nodes.filter(n=>norm(label(n))===norm(r.SOURCE_LIBELLE)),generic=['ime','itep','pmo','pcpe','sessad'].includes(norm(r.SOURCE_LIBELLE));let target=null;
  if(canonical(r.SOURCE_LIBELLE)===canonical(organisation)){const roots=nodes.filter(n=>!+n.SITE_SCOPE&&canonical(label(n))===canonical(organisation));if(roots.length===1)target=roots[0]}
  else if(candidates.length===1&&!generic)target=candidates[0];
  r.AIRMES_ID=target?String(target.ID_service):'';r.SITE=target?+target.SITE_SCOPE||0:0;r.STATUT_RATTACHEMENT=target?'Libellé exact unique':'Rattachement à confirmer';r.AIRMES_ID_PROPOSE='';r.METRIQUES_JSON=JSON.stringify(r.metrics);delete r.metrics;
  Object.assign(r,{CLE:key(r),SOURCE_FICHIER:file.name,SOURCE_SHA256:file.sha256,SOURCE_PRODUCTION:production});
 }
 return {file:file.name,sha256:file.sha256,ug:+ug.id,organisation,production,rows,excluded:[...ignored],invalid_finess:[...new Set(rows.filter(r=>!r.FINESS_EXPORT&&r.FINESS_EXPORT_BRUT).map(r=>r.FINESS_EXPORT_BRUT))]};
}
function plan(packs,existing,logs,arbo,when=new Date().toISOString()){
 const old=new Map();for(const r of existing){const k=key(r);if(old.has(k))throw Error('Doublon existant à vérifier dans les indicateurs');old.set(k,r)}
 const nodes=new Map(arbo.filter(n=>!Array.from({length:10},(_,i)=>n['NIVEAU'+i]).some(excluded)).map(n=>[String(n.ID_service),n]));
 const confirmed=new Map();for(const r of existing)if(r.AIRMES_ID&&r.STATUT_RATTACHEMENT==='Confirmé par le propriétaire'){const k=sourceKey(r);if(!confirmed.has(k))confirmed.set(k,new Set());confirmed.get(k).add(String(r.AIRMES_ID))}
 const incoming=new Map(),shaSeen=new Set();for(const p of packs){if(shaSeen.has(p.sha256))continue;shaSeen.add(p.sha256);for(const r of p.rows){const k=key(r),prev=incoming.get(k);if(prev){const a=produced(prev.SOURCE_PRODUCTION),b=produced(r.SOURCE_PRODUCTION);if(a===b&&comparable(prev.METRIQUES_JSON)!==comparable(r.METRIQUES_JSON))throw Error('Deux exports contradictoires datés à l’identique : '+r.SOURCE_LIBELLE+' / '+iso(r.DEBUT));if(a>=b)continue}incoming.set(k,{...r})}}
 const added=[],updated=[],unchanged=[],older=[],provenance=[];
 for(const [k,r] of incoming){const previous=old.get(k);if(previous){const a=produced(previous.SOURCE_PRODUCTION),b=produced(r.SOURCE_PRODUCTION);if(b<a){older.push(r);continue}const equal=comparable(previous.METRIQUES_JSON)===comparable(r.METRIQUES_JSON);if(b===a&&!equal)throw Error('Résultats contradictoires avec la base, même date de production : '+r.SOURCE_LIBELLE);if(equal&&b===a){unchanged.push(r);continue}
   // Preserve the owner's existing correspondence, including unresolved cases.
   Object.assign(r,{AIRMES_ID:previous.AIRMES_ID||'',SITE:+previous.SITE||0,STATUT_RATTACHEMENT:previous.STATUT_RATTACHEMENT,AIRMES_ID_PROPOSE:previous.AIRMES_ID_PROPOSE||''});if(equal)provenance.push([previous.id,r]);else updated.push([previous.id,r]);
  }else{const mapped=confirmed.get(sourceKey(r));if(mapped?.size===1){const n=nodes.get([...mapped][0]);if(n&&+n.UGECAM_SCOPE===+r.UGECAM)Object.assign(r,{AIRMES_ID:String(n.ID_service),SITE:+n.SITE_SCOPE||0,STATUT_RATTACHEMENT:'Confirmé par le propriétaire'})}added.push(r)}
 }
 // Do not silently attach a second perimeter to an already occupied node/month.
 const occupied=new Map();for(const r of existing)if(r.AIRMES_ID)occupied.set(stable([String(r.AIRMES_ID),r.TYPE_PERIODE,iso(r.DEBUT),iso(r.FIN)]),key(r));
 for(const r of added)if(r.AIRMES_ID){const slot=stable([r.AIRMES_ID,r.TYPE_PERIODE,iso(r.DEBUT),iso(r.FIN)]);if(occupied.has(slot)&&occupied.get(slot)!==key(r))Object.assign(r,{AIRMES_ID:'',SITE:0,STATUT_RATTACHEMENT:'Rattachement à confirmer — plusieurs périmètres'});else occupied.set(slot,key(r))}
 const actions=[];function bulk(kind,values){if(!values.length)return;const rows=kind==='BulkAddRecord'?values:values.map(x=>x[1]),ids=kind==='BulkAddRecord'?rows.map(()=>null):values.map(x=>x[0]),cols=[...new Set(rows.flatMap(r=>Object.keys(r)))];if(kind==='BulkAddRecord')actions.push(['BulkAddOrUpdateRecord',TABLE,{CLE:rows.map(r=>r.CLE)},Object.fromEntries(cols.filter(k=>k!=='CLE').map(k=>[k,rows.map(r=>r[k]??null)])),{add:true,update:false,on_many:'none'}]);else actions.push([kind,TABLE,ids,Object.fromEntries(cols.map(k=>[k,rows.map(r=>r[k]??null)]))])}bulk('BulkAddRecord',added);bulk('BulkUpdateRecord',[...updated,...provenance]);
 const knownHashes=new Set(logs.map(r=>r.SHA256)),files=[];for(const p of packs){if(files.some(f=>f.sha256===p.sha256))continue;files.push(p);if(!knownHashes.has(p.sha256)){actions.push(['AddOrUpdateRecord',LOG,{SHA256:p.sha256},{FICHIER:p.file,UGECAM:p.ug,DATE_IMPORT:when,DATE_PRODUCTION:p.production,PERIODES_JSON:JSON.stringify([...new Set(p.rows.map(r=>r.TYPE_PERIODE+' '+iso(r.DEBUT)+' / '+iso(r.FIN)))]),BILAN_JSON:JSON.stringify({lignes:p.rows.length,exclus:p.excluded,finess_invalides:p.invalid_finess})},{add:true,update:false,on_many:'none'}]);knownHashes.add(p.sha256)}}
 return {actions,summary:{files:files.length,added:added.length,updated:updated.length,provenance:provenance.length,unchanged:unchanged.length,older:older.length,unlinked:added.filter(r=>!r.AIRMES_ID).length,excluded:[...new Set(files.flatMap(p=>p.excluded))],invalid_finess:[...new Set(files.flatMap(p=>p.invalid_finess))]},added,updated};
}
const api={TABLE,LOG,parse,plan,period,produced,fin,excluded,norm,stable,key,sourceKey,iso};root.MoadIndicateursImport=api;if(typeof module!=='undefined'&&module.exports)module.exports=api;
})(globalThis);
