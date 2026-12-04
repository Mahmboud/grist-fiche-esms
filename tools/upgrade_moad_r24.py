"""Add owner-only batch imports and import the supplied exports into a copy."""
import sys,json,pathlib,subprocess,datetime,base64,gzip
from offline_grist import load,records,act,export,objtypes
from migrate_moad_dev import table,col
from predicate_formula import parse_predicate_formula
src,dst,*files=sys.argv[1:];assert pathlib.Path(src).resolve()!=pathlib.Path(dst).resolve();e=load(src)
def rr(t):return records(e,t)
before={r['tableId']:rr(r['tableId']) for r in rr('_grist_Tables')};metadata={t:rr(t) for t in ['_grist_ACLResources','_grist_ACLRules','_grist_Views','_grist_Views_section','_grist_Pages','_grist_TabBar']}
data='GristHidden_INDICATEURS_AIRMES';journal='GristHidden_INDICATEURS_IMPORTS';gate='GristHidden_INDICATEURS_PAGE'
col(e,data,'FINESS_EXPORT_BRUT','Text')
table(e,journal,[(k,t,'') for k,t in [('SHA256','Text'),('FICHIER','Text'),('UGECAM','Ref:GristHidden_UGECAM'),('DATE_IMPORT','Text'),('DATE_PRODUCTION','Text'),('PERIODES_JSON','Text'),('BILAN_JSON','Text')]])
resource=act(e,['AddRecord','_grist_ACLResources',None,dict(tableId=journal,colIds='*')]).retValues[0]
for formula,permissions in [('user.Access == OWNER','+CRUD'),('','-CRUD')]:act(e,['AddRecord','_grist_ACLRules',None,dict(resource=resource,aclFormula=formula,aclFormulaParsed=json.dumps(parse_predicate_formula(formula)) if formula else '',permissionsText=permissions)])
t=next(t for t in rr('_grist_Tables') if t['tableId']==journal)
if t['primaryViewId']:act(e,['UpdateRecord','_grist_Tables',t['id'],{'primaryViewId':0}],['RemoveView',t['primaryViewId']])
column=next(c for c in rr('_grist_Tables_column') if c['parentId']==next(t['id'] for t in rr('_grist_Tables') if t['tableId']==gate) and c['colId']=='DONNEES_GZIP');formula=column['formula'];old='finess=r.FINESS_EXPORT,';assert old in formula
act(e,['ModifyColumn',gate,'DONNEES_GZIP',{'formula':formula.replace(old,'finess=r.FINESS_EXPORT,finess_raw=r.FINESS_EXPORT_BRUT or r.FINESS_EXPORT,')}])
out=pathlib.Path(dst);fixture=out.with_suffix('.before.json');planfile=out.with_suffix('.import-plan.json')
fixture.write_text(json.dumps({t:rr(name) for t,name in [('UGECAM','GristHidden_UGECAM'),('ARBORESCENCE_AIRMES','ARBORESCENCE_AIRMES'),(data,data),(journal,journal)]},ensure_ascii=False,default=objtypes.encode_object))
root=pathlib.Path(__file__).resolve().parents[1]
subprocess.run(['node',str(root/'tools/prepare_indicateurs_r24.cjs'),str(fixture),str(planfile),*files],check=True)
prepared=json.loads(planfile.read_text());act(e,*prepared['plan']['actions'])
for section,filename in [(212,'administration-sauvegardes.html'),(287,'indicateurs.html')]:
    r=next(r for r in rr('_grist_Views_section') if r['id']==section);options=json.loads(r['options']);view=json.loads(options['customView']);view['url']='https://mahmboud.github.io/grist-fiche-esms/widgets/moad-20261204-r24/'+filename;options['customView']=json.dumps(view,ensure_ascii=False);act(e,['UpdateRecord','_grist_Views_section',section,{'options':json.dumps(options,ensure_ascii=False)}])
for t,rows in before.items():
    now={r['id']:r for r in rr(t)}
    if t!=data:assert len(now)==len(rows),t
    tr=next(r['id'] for r in rr('_grist_Tables') if r['tableId']==t);physical=[c['colId'] for c in rr('_grist_Tables_column') if c['parentId']==tr and not c['isFormula'] and c['colId']!='FINESS_EXPORT_BRUT']
    for r in rows:
        for k in physical:assert objtypes.equal_encoding(r[k],now[r['id']][k]),(t,r['id'],k)
for t,rows in metadata.items():
    now={r['id']:r for r in rr(t)}
    for r in rows:
        if t=='_grist_Views_section' and r['id'] in [212,287]:assert all(r[k]==now[r['id']][k] for k in r if k!='options')
        else:assert r==now[r['id']],(t,r['id'])
assert len(rr('_grist_Pages'))==len(metadata['_grist_Pages'])
projection=json.loads(gzip.decompress(base64.b64decode(rr(gate)[0]['DONNEES_GZIP'])))
assert len(projection['rows'])==1056
assert sum(r['kind']=='MENSUEL' for r in projection['rows'])==264
assert any(r['finess_raw']=='ETEFINESS' and not r['finess'] for r in projection['rows'])
assert len(rr(journal))==9
export(e,src,dst)
out.with_suffix('.ui-fixture.json').write_text(json.dumps({t:rr(t) for t in [data,journal,gate,'FINESS_ACCES_PAGE','GristHidden_UGECAM','GristHidden_SITES','ARBORESCENCE_AIRMES','ESMS','DEMANDES_ACCES']},ensure_ascii=False,default=objtypes.encode_object))
report=dict(source=pathlib.Path(src).name,output=out.name,files=9,ugecam=sorted({p['organisation'] for p in prepared['packs']}),monthly=264,annual=792,total=1056,old_business_cells_preserved=True,old_acl_preserved=True,new_source_pages=0,summary=prepared['plan']['summary'])
out.with_suffix('.verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2))
