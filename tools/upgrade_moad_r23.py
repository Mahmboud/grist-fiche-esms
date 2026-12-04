"""Add the public insertion directory page, preserving all existing tables and ACLs."""
import sys,json,pathlib,hashlib
from offline_grist import load,records,act,export,objtypes
src,dst=sys.argv[1:];assert pathlib.Path(src).resolve()!=pathlib.Path(dst).resolve();e=load(src)
def rr(t):return records(e,t)
before={r['tableId']:rr(r['tableId']) for r in rr('_grist_Tables')};metadata={t:rr(t) for t in ['_grist_Tables','_grist_Tables_column','_grist_ACLResources','_grist_ACLRules','_grist_Views','_grist_Views_section','_grist_Pages','_grist_TabBar']}
tref=next(t['id'] for t in rr('_grist_Tables') if t['tableId']=='FINESS_ACCES_PAGE');created=act(e,['CreateViewSection',tref,0,'custom',None,None]).retValues[0];vid,sid=created['viewRef'],created['sectionRef'];name='Offre d’insertion sociale et professionnelle'
options={'customView':json.dumps(dict(mode='url',url='https://mahmboud.github.io/grist-fiche-esms/widgets/moad-20261204-r23/insertion.html',access='full',renderAfterReady=False,columnsMapping=None))}
act(e,['UpdateRecord','_grist_Views',vid,{'name':name,'layoutSpec':json.dumps({'leaf':sid,'collapsed':[]})}],['UpdateRecord','_grist_Views_section',sid,{'title':name,'options':json.dumps(options)}])
for t,col in [('_grist_Pages','pagePos'),('_grist_TabBar','tabPos')]:
    r=next(r for r in rr(t) if r['viewRef']==vid);act(e,['UpdateRecord',t,r['id'],{col:5.75}])
for t,rows in before.items():
    now={r['id']:r for r in rr(t)};assert len(now)==len(rows),t
    tr=next(r['id'] for r in rr('_grist_Tables') if r['tableId']==t);physical=[c['colId'] for c in rr('_grist_Tables_column') if c['parentId']==tr and not c['isFormula']]
    for r in rows:
        for k in physical:assert objtypes.equal_encoding(r[k],now[r['id']][k]),(t,r['id'],k)
for t,rows in metadata.items():
    now={r['id']:r for r in rr(t)}
    for r in rows:assert r==now[r['id']],(t,r['id'])
assert len(rr('_grist_Pages'))==len(metadata['_grist_Pages'])+1
assert min(rr('_grist_Pages'),key=lambda r:r['pagePos'])['viewRef']==20
export(e,src,dst)
fixture={t:rr(t) for t in ['FINESS_ACCES_PAGE','FINESS_CATALOGUE','GristHidden_UGECAM','GristHidden_SITES','DEMANDES_ACCES']};pathlib.Path(dst).with_suffix('.ui-fixture.json').write_text(json.dumps(fixture,ensure_ascii=False,default=objtypes.encode_object))
report=dict(source=pathlib.Path(src).name,output=pathlib.Path(dst).name,view=vid,section=sid,new_tables=0,new_pages=1,business_cells_preserved=True,existing_metadata_and_acl_preserved=True,gate='FINESS_ACCES_PAGE',sha256=hashlib.sha256(pathlib.Path(dst).read_bytes()).hexdigest());pathlib.Path(dst).with_suffix('.verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2))
