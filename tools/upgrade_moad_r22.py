"""Add aggregated Airmes indicators in a copy; all existing business cells preserved."""
import sys,json,pathlib,gzip,base64,hashlib
from offline_grist import load,records,act,export,objtypes
from migrate_moad_dev import table,bulk
from predicate_formula import parse_predicate_formula
from import_indicateurs_airmes import parse,excluded
src,dst,xlsx=sys.argv[1:];assert pathlib.Path(src).resolve()!=pathlib.Path(dst).resolve();e=load(src)
def rr(t):return records(e,t)
def new_acl(name,rules):
    resource=act(e,['AddRecord','_grist_ACLResources',None,{'tableId':name,'colIds':'*'}]).retValues[0]
    # Omit PositionNumber: append rules in order. Inserting repeatedly at 1/2/3
    # would place the catch-all before the allow rules in this existing document.
    for formula,permissions in rules:
        act(e,['AddRecord','_grist_ACLRules',None,dict(resource=resource,aclFormula=formula,aclFormulaParsed=json.dumps(parse_predicate_formula(formula)) if formula else '',permissionsText=permissions)])
before={r['tableId']:rr(r['tableId']) for r in rr('_grist_Tables')}
oldmeta={t:rr(t) for t in ['_grist_ACLResources','_grist_ACLRules','_grist_Views','_grist_Views_section','_grist_Pages','_grist_TabBar']}
pack=parse(xlsx,before['ARBORESCENCE_AIRMES'],1);assert pack['organisation']=='UGECAM BFC'
data='GristHidden_INDICATEURS_AIRMES';gate='GristHidden_INDICATEURS_PAGE'
table(e,data,[(k,t,'') for k,t in [('CLE','Text'),('SOURCE_LIBELLE','Text'),('FINESS_EXPORT','Text'),('TYPE_PERIODE','Choice'),('DEBUT','Date'),('FIN','Date'),('AIRMES_ID','Text'),('SITE','Ref:GristHidden_SITES'),('UGECAM','Ref:GristHidden_UGECAM'),('STATUT_RATTACHEMENT','Text'),('AIRMES_ID_PROPOSE','Text'),('METRIQUES_JSON','Text'),('SOURCE_FICHIER','Text'),('SOURCE_SHA256','Text'),('SOURCE_PRODUCTION','Text'),('SOURCE_LIGNE','Int')]])
import datetime
def timestamp(s):return int(datetime.datetime.fromisoformat(s).replace(tzinfo=datetime.timezone.utc).timestamp())
entries=[]
for i,r in enumerate(pack['rows'],1):
    entries.append(dict(id=i,CLE='|'.join([str(r['ug']),r['name'],r['finess'],r['kind'],r['start'],r['end']]),SOURCE_LIBELLE=r['name'],FINESS_EXPORT=r['finess'],TYPE_PERIODE=r['kind'],DEBUT=timestamp(r['start']),FIN=timestamp(r['end']),AIRMES_ID=str(r['node']) if r['node'] else '',SITE=r['site'],UGECAM=r['ug'],STATUT_RATTACHEMENT=r['status'],AIRMES_ID_PROPOSE=str(r['suggested_node']) if r['suggested_node'] else '',METRIQUES_JSON=json.dumps(r['metrics'],ensure_ascii=False),SOURCE_FICHIER=pack['filename'],SOURCE_SHA256=pack['sha256'],SOURCE_PRODUCTION=pack['production'],SOURCE_LIGNE=r['line']))
bulk(e,data,entries);new_acl(data,[('user.Access == OWNER','+CRUD'),('','-CRUD')])
formula="""import json,gzip,base64
def ts(v):
  return v.isoformat() if v else ''
rows=[]
for r in GristHidden_INDICATEURS_AIRMES.all:
  rows.append(dict(id=r.id,key=r.CLE,name=r.SOURCE_LIBELLE,finess=r.FINESS_EXPORT,kind=r.TYPE_PERIODE,start=ts(r.DEBUT),end=ts(r.FIN),node=r.AIRMES_ID,site=r.SITE.id,ug=r.UGECAM.id,status=r.STATUT_RATTACHEMENT,suggested_node=r.AIRMES_ID_PROPOSE,metrics=json.loads(r.METRIQUES_JSON or '{}'),filename=r.SOURCE_FICHIER,sha256=r.SOURCE_SHA256,production=r.SOURCE_PRODUCTION,line=r.SOURCE_LIGNE))
return base64.b64encode(gzip.compress(json.dumps(dict(schema=1,rows=rows),ensure_ascii=False).encode('utf-8'),mtime=0)).decode('ascii')"""
table(e,gate,[('DONNEES_GZIP','Text',formula)])
act(e,['AddRecord',gate,1,{}]);new_acl(gate,[('user.Access == OWNER','+CRUD'),("user.IsLoggedIn is True and user.demande_acces.STATUT == 'Validé'",'+R-CUD'),('','-CRUD')])
# AddTable creates a default grid page. Keep only the application page, not
# additional technical data pages; raw sections and tables remain intact.
for name in [data,gate]:
    t=next(t for t in rr('_grist_Tables') if t['tableId']==name)
    if t['primaryViewId']:
        act(e,['UpdateRecord','_grist_Tables',t['id'],{'primaryViewId':0}],['RemoveView',t['primaryViewId']])
tref=next(t['id'] for t in rr('_grist_Tables') if t['tableId']=='FINESS_ACCES_PAGE');created=act(e,['CreateViewSection',tref,0,'custom',None,None]).retValues[0];vid,sid=created['viewRef'],created['sectionRef'];name='Indicateurs ESMS Numérique'
options={'customView':json.dumps(dict(mode='url',url='https://mahmboud.github.io/grist-fiche-esms/widgets/moad-20261204-r22/indicateurs.html',access='full',renderAfterReady=False,columnsMapping=None))}
act(e,['UpdateRecord','_grist_Views',vid,{'name':name,'layoutSpec':json.dumps({'leaf':sid,'collapsed':[]})}],['UpdateRecord','_grist_Views_section',sid,{'title':name,'options':json.dumps(options)}])
for t,col in [('_grist_Pages','pagePos'),('_grist_TabBar','tabPos')]:
    r=next(r for r in rr(t) if r['viewRef']==vid);act(e,['UpdateRecord',t,r['id'],{col:5.25}])
for t,rows in before.items():
    now={r['id']:r for r in rr(t)};assert len(now)==len(rows),t
    for r in rows:
        for k,v in r.items():assert objtypes.equal_encoding(v,now[r['id']][k]),(t,r['id'],k)
for t,rows in oldmeta.items():
    now={r['id']:r for r in rr(t)}
    for r in rows:assert r==now[r['id']],(t,r['id'])
decoded=json.loads(gzip.decompress(base64.b64decode(rr(gate)[0]['DONNEES_GZIP'])));assert len(decoded['rows'])==196;assert not any(excluded(r['name']) for r in decoded['rows'])
assert sum(r['kind']=='MENSUEL' for r in decoded['rows'])==49;assert sum(r['kind']=='ANNUEL' for r in decoded['rows'])==147
assert min(rr('_grist_Pages'),key=lambda r:r['pagePos'])['viewRef']==20
assert len(rr('_grist_Pages'))==len(oldmeta['_grist_Pages'])+1
export(e,src,dst)
fixture={t:rr(t) for t in [data,gate,'FINESS_ACCES_PAGE','GristHidden_SITES','GristHidden_UGECAM','ARBORESCENCE_AIRMES','ARBO_ESMS_REFERENCES','ESMS','DEMANDES_ACCES']};fixture['CONTACTS']=[]
pathlib.Path(dst).with_suffix('.ui-fixture.json').write_text(json.dumps(fixture,ensure_ascii=False,default=objtypes.encode_object))
report=dict(source=pathlib.Path(src).name,output=pathlib.Path(dst).name,view=vid,section=sid,monthly=49,annual=147,unlinked_monthly=sum(r['kind']=='MENSUEL' and not r['node'] for r in decoded['rows']),excluded=pack['excluded'],source_sha256=pack['sha256'],business_data_and_existing_acl_unchanged=True,owner_only_source_table=data,validated_readonly_projection=gate,widget_url=json.loads(options['customView'])['url'])
pathlib.Path(dst).with_suffix('.verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));pathlib.Path(dst).with_suffix('.import.json').write_text(json.dumps(pack,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2))
