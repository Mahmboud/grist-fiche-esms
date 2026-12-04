"""R25: stable-ID hierarchy update and scoped aggregate professional usage snapshot.
Run on a copy only. No account names, logins, IPs or password/security fields imported.
"""
import sys,json,pathlib,datetime,hashlib,collections,re,openpyxl
from offline_grist import load,records,act,export,objtypes
from migrate_moad_dev import table,col,bulk
from predicate_formula import parse_predicate_formula
from usages_airmes_r25 import path,excluded,prepare,zipped
src,dst,arboxlsx,loginxlsx=sys.argv[1:];assert pathlib.Path(src).resolve()!=pathlib.Path(dst).resolve();e=load(src)
def rr(t):return records(e,t)
def update(t,i,**kw):act(e,['UpdateRecord',t,i,kw])
def updates(t,rows):
 if not rows:return
 keys=set().union(*(r.keys() for r in rows))-{'id'}
 act(e,['BulkUpdateRecord',t,[r['id'] for r in rows],{k:[r[k] for r in rows] for k in keys}])
def acl(t,rules):
 rid=act(e,['AddRecord','_grist_ACLResources',None,dict(tableId=t,colIds='*')]).retValues[0]
 for f,p in rules:act(e,['AddRecord','_grist_ACLRules',None,dict(resource=rid,aclFormula=f,aclFormulaParsed=json.dumps(parse_predicate_formula(f)) if f else '',permissionsText=p)])
def hide(t):
 tr=next(r for r in rr('_grist_Tables') if r['tableId']==t)
 if tr['primaryViewId']:update('_grist_Tables',tr['id'],primaryViewId=0);act(e,['RemoveView',tr['primaryViewId']])
before={r['tableId']:rr(r['tableId']) for r in rr('_grist_Tables')};metabefore={t:rr(t) for t in ['_grist_ACLRules','_grist_ACLResources','_grist_Views_section','_grist_Pages','_grist_TabBar']}
oldraw=before['ARBORESCENCE_AIRMES'];oldbyid={str(r['ID_service']):r for r in oldraw if str(r['ID_service']).isdigit()};sites=before['GristHidden_SITES'];sitebyair={str(s['AIRMES_ID']):s for s in sites if s['AIRMES_ID']}
ugbyair={str(r['ID_service']):r['UGECAM_SCOPE'] for r in oldraw if r['NIVEAU_NUM']==1};ugs=before['GristHidden_UGECAM']
book=list(openpyxl.load_workbook(arboxlsx,read_only=True,data_only=True).active.values);incoming={str(r[11]):dict(zip(book[0],r)) for r in book[1:]};assert len(incoming)==len(book)-1
current={k:r for k,r in incoming.items() if not excluded(path(r['import_path']))};assert all(not r['parent_id'] or str(r['parent_id']) in current for r in current.values())
# Full immutable old hierarchy snapshot in an already owner-only archive.
act(e,['AddRecord','ARCHIVES_MIGRATION',None,dict(TABLE_ORIGINE='ARBORESCENCE_AIRMES',TYPE='Arborescence avant mise à jour du 04/12/2026',SCHEMA_JSON=json.dumps(dict(source=pathlib.Path(arboxlsx).name,sha256=hashlib.sha256(pathlib.Path(arboxlsx).read_bytes()).hexdigest())),DONNEES_JSON=json.dumps(oldraw,ensure_ascii=False),NB_LIGNES=len(oldraw))])
print('Hierarchy loaded',flush=True)
siteupdates=[]
for ident,r in current.items():
 if int(r['level'])==2:
  assert ident in sitebyair,'Unexpected new site requiring explicit mapping: '+ident
  siteupdates.append(dict(id=sitebyair[ident]['id'],NOM=path(r['import_path'])[-1]))
updates('GristHidden_SITES',siteupdates)
def scope(r):
 cur=r;seen=set();ug=site=0
 while cur:
  ident=str(cur['id']);assert ident not in seen;seen.add(ident)
  if int(cur['level'])==2:site=sitebyair[ident]['id']
  if int(cur['level'])==1:ug=ugbyair[ident]
  cur=current.get(str(cur['parent_id']))
 return ug,site
rawids={};nodes=[];rawupdates=[];rawadds=[];newid=max(r['id'] for r in oldraw)
for ident,r in current.items():
 p=path(r['import_path']);ug,site=scope(r);level=int(r['level']);values={f'NIVEAU{i}':str(r.get(str(i)) or '').strip() for i in range(10)};values['NIVEAU1']=str(ug) if ug else ''
 values.update(ARBORESCENCE=' / '.join(p),IS_ENTITE=bool(r['is_entite']),type_prestation_name=str(r['type_prestation.name'] or ''),ID_service=ident,parent_id=str(r['parent_id'] or ''),LEVEL=str(level),UGECAM_LIBELLE=p[1] if len(p)>1 else '',UGECAM_SCOPE=ug,SITE_SCOPE=site,NIVEAU_NUM=level)
 if ident in oldbyid:rid=oldbyid[ident]['id'];rawupdates.append(dict(id=rid,**values))
 else:newid+=1;rid=newid;rawadds.append(dict(id=rid,**values))
 rawids[ident]=rid
 if ug:nodes.append(dict(id=ident,parent=values['parent_id'],name=p[-1],path=p,ug=ug,site=site,level=level))
updates('ARBORESCENCE_AIRMES',rawupdates);bulk(e,'ARBORESCENCE_AIRMES',rawadds)
print('Hierarchy updated',flush=True)
gone=[r['id'] for r in oldraw if str(r['ID_service']) not in current];assert not any(s['SOURCE_LIGNE'] in gone for s in sites)
assert not any(r['SOURCE_LIGNE'] in gone for r in before['ESMS'])
if gone:act(e,['BulkRemoveRecord','ARBORESCENCE_AIRMES',gone])
# Preserve FINESS and other business attributes. Update only current labels/site for existing IDs.
existing={str(r['AIRMES_ID']):r for r in before['ESMS'] if r['AIRMES_ID']};newesms=[];esupdates=[]
for ident,r in current.items():
 if int(r['level'])<3:continue
 ug,site=scope(r);p=path(r['import_path'])
 if ident in existing:esupdates.append(dict(id=existing[ident]['id'],RAISON_SOCIALE=p[-1],SITE=site))
 elif r['is_entite']:
  newesms.append(act(e,['AddRecord','ESMS',None,dict(RAISON_SOCIALE=p[-1],SITE=site,AIRMES_ID=ident,SOURCE_LIGNE=rawids[ident],TYPOLOGIE=str(r['type_prestation.name'] or ''),ORIGINE_DONNEES='Airmes — arborescence du 04/12/2026')]).retValues[0])
updates('ESMS',esupdates)
print('ESMS updated',flush=True)
# Historical organisation of existing statistics stays available and default in the new widget.
gate='GristHidden_INDICATEURS_PAGE';col(e,gate,'ARBO_HISTORIQUE_JSON','Text');update(gate,1,ARBO_HISTORIQUE_JSON=json.dumps(oldraw,ensure_ascii=False))
cc=next(c for c in rr('_grist_Tables_column') if c['parentId']==next(t['id'] for t in rr('_grist_Tables') if t['tableId']==gate) and c['colId']=='DONNEES_GZIP');formula=cc['formula'];assert 'dict(schema=1,rows=rows)' in formula
act(e,['ModifyColumn',gate,'DONNEES_GZIP',{'formula':formula.replace('dict(schema=1,rows=rows)','dict(schema=1,rows=rows,arbo_history=json.loads($ARBO_HISTORIQUE_JSON or "[]"))')}])
# Minimal source snapshot: no names, emails, logins, IPs, password or 2FA fields.
rawaccounts='GristHidden_USAGES_COMPTES';rawassign='GristHidden_USAGES_AFFECTATIONS';page='GristHidden_USAGES_PAGE'
table(e,rawaccounts,[(k,t,'') for k,t in [('COMPTE','Text'),('SPECIALITE','Text'),('DERNIERE_CONNEXION','Text'),('CONNEXIONS_CUMULEES','Int')]])
table(e,rawassign,[(k,t,'') for k,t in [('COMPTE','Ref:'+rawaccounts),('CHEMIN','Text'),('PROFIL','Text'),('AIRMES_ID','Text'),('SITE','Ref:GristHidden_SITES'),('UGECAM','Ref:GristHidden_UGECAM'),('SERVICE_PAR_DEFAUT','Bool')]])
table(e,page,[(k,t,'') for k,t in [('PERIMETRE','Text'),('UGECAM','Ref:GristHidden_UGECAM'),('SITE','Ref:GristHidden_SITES'),('LIBELLE','Text'),('DONNEES_GZIP','Text')]])
login=list(openpyxl.load_workbook(loginxlsx,read_only=True,data_only=True).active.values)
print('Preparing account aggregates',flush=True)
accounts,assignments,projections,stats=prepare(login[1:],nodes,rr('GristHidden_SITES'),ugs,rr('ESMS'));print('Aggregates prepared',stats,flush=True);bulk(e,rawaccounts,accounts);bulk(e,rawassign,assignments);bulk(e,page,projections)
for t in [rawaccounts,rawassign]:acl(t,[('user.Access == OWNER','+CRUD'),('','-CRUD')]);hide(t)
formula="user.IsLoggedIn is True and user.demande_acces.STATUT == 'Validé' and user.droits_supp.ACCES is True and (user.droits_supp.DNGU is True or (user.droits_supp.SIEGE is True and rec.PERIMETRE in ['UGECAM', 'SITE'] and user.droits_supp.UGECAM == rec.UGECAM) or (user.droits_supp.SIEGE != True and user.droits_supp.DNGU != True and rec.PERIMETRE == 'SITE' and rec.SITE != 0 and (user.droits_supp.SITE_PRINCIPAL == rec.SITE or rec.SITE in user.droits_supp.SITES_RESP_AIRMES)))"
acl(page,[('user.Access == OWNER','+CRUD'),(formula,'+R-CUD'),('','-CRUD')]);hide(page)
created=act(e,['CreateViewSection',next(t['id'] for t in rr('_grist_Tables') if t['tableId']==page),0,'custom',None,None]).retValues[0];vid,sid=created['viewRef'],created['sectionRef'];name='Usages Airmes'
url='https://mahmboud.github.io/grist-fiche-esms/widgets/moad-20261204-r25/usages.html'
options={'customView':json.dumps(dict(mode='url',url=url,access='full',renderAfterReady=False,columnsMapping=None))}
act(e,['UpdateRecord','_grist_Views',vid,{'name':name,'layoutSpec':json.dumps({'leaf':sid,'collapsed':[]})}],['UpdateRecord','_grist_Views_section',sid,{'title':name,'options':json.dumps(options)}])
for t,c in [('_grist_Pages','pagePos'),('_grist_TabBar','tabPos')]:
 row=next((r for r in rr(t) if r['viewRef']==vid),None)
 if row:update(t,row['id'],**{c:5.3})
 else:act(e,['AddRecord',t,None,dict(viewRef=vid,**{c:5.3})])
# Keep the registration fallback catalogue aligned with renamed sites.
r=next(r for r in rr('_grist_Views_section') if r['id']==205);o=json.loads(r['options']);v=json.loads(o['customView']);w=v.get('widgetOptions') or {};catalog=w.get('inscriptionReferentiel') or {}
if catalog:
 catalog['sites']=[dict(id=s['id'],NOM=s['NOM'],UGECAM=s['UGECAM']) for s in rr('GristHidden_SITES')];w['inscriptionReferentiel']=catalog;v['widgetOptions']=w;o['customView']=json.dumps(v,ensure_ascii=False);update('_grist_Views_section',205,options=json.dumps(o,ensure_ascii=False))
r=next(r for r in rr('_grist_Views_section') if r['id']==287);o=json.loads(r['options']);v=json.loads(o['customView']);v['url']='https://mahmboud.github.io/grist-fiche-esms/widgets/moad-20261204-r25/indicateurs.html';o['customView']=json.dumps(v);update('_grist_Views_section',287,options=json.dumps(o))
# Existing site IDs, access requests, contact rights, answers and public results must survive intact.
allowed={'ARBORESCENCE_AIRMES','GristHidden_SITES','ESMS','ARCHIVES_MIGRATION','GristHidden_INDICATEURS_PAGE','FINESS_ACCES_PAGE'}
physical={t['tableId']:[c['colId'] for c in rr('_grist_Tables_column') if c['parentId']==t['id'] and not c['isFormula']] for t in rr('_grist_Tables')}
for t,rows in before.items():
 if t in allowed:continue
 now={r['id']:r for r in rr(t)};assert len(now)==len(rows),t
 for r in rows:
  for k in physical[t]:assert objtypes.equal_encoding(r.get(k),now[r['id']].get(k)),(t,r['id'],k)
for t,allow in [('GristHidden_SITES',{'NOM'}),('ESMS',{'RAISON_SOCIALE','SITE'})]:
 now={r['id']:r for r in rr(t)}
 for r in before[t]:
  assert r['id'] in now
  for k in physical[t]:
   if k not in allow:assert objtypes.equal_encoding(r[k],now[r['id']][k]),(t,r['id'],k)
for t in ['_grist_ACLRules','_grist_ACLResources']:
 now={r['id']:r for r in rr(t)}
 for r in metabefore[t]:assert r==now[r['id']],(t,r['id'])
assert min(rr('_grist_Pages'),key=lambda r:r['pagePos'])['viewRef']==20
assert len(rr('_grist_Pages'))==len(metabefore['_grist_Pages'])+1
assert len(rr('GristHidden_SITES'))==len(sites)
assert len(rr('ARBORESCENCE_AIRMES'))==len(current)
assert not any(excluded(path(r['ARBORESCENCE'])) for r in rr('ARBORESCENCE_AIRMES'))
assert next(r for r in rr('ESMS') if r['AIRMES_ID']=='10561')['SITE']==next(s['id'] for s in sites if str(s['AIRMES_ID'])=='8620')
# Projection payloads contain aggregates only, with no stable account identifiers.
import gzip,base64
for p in rr(page):
 payload=json.loads(gzip.decompress(base64.b64decode(p['DONNEES_GZIP'])))
 assert payload['schema']==1 and 'COMPTE' not in json.dumps(payload)
 if p['PERIMETRE']=='SITE':assert all(n['site']==p['SITE'] for n in payload['nodes'])
 if p['PERIMETRE']=='UGECAM':assert all(n['ug']==p['UGECAM'] for n in payload['nodes'])
print('Verification passed; exporting',flush=True)
export(e,src,dst)
out=pathlib.Path(dst)
fixture={t:rr(t) for t in [rawaccounts,rawassign,page,gate,'GristHidden_SITES','GristHidden_UGECAM','ARBORESCENCE_AIRMES','ESMS','FINESS_ACCES_PAGE','_grist_ACLResources','_grist_ACLRules']}
out.with_suffix('.ui-fixture.json').write_text(json.dumps(fixture,ensure_ascii=False,default=objtypes.encode_object))
report=dict(source=pathlib.Path(src).name,output=out.name,arbo_rows=len(current),new_esms=len(newesms),removed_raw_archived=len(gone),sites_preserved=len(sites),existing_acl_preserved=True,answers_contacts_access_requests_preserved=True,historical_indicators_preserved=True,**stats,view=vid,section=sid,widget_url=url,reference='2026-12-04T12:13:27',source_sha256={pathlib.Path(p).name:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() for p in [arboxlsx,loginxlsx]})
out.with_suffix('.verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2))
