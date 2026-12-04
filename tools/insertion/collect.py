"""Prepare immutable public data·inclusion index/detail files. No Grist access."""
import argparse,datetime,gzip,hashlib,json,pathlib,re,urllib.request,shutil
import pyarrow.parquet as pq
DATASET='https://www.data.gouv.fr/api/1/datasets/referentiel-de-loffre-dinsertion-sociale-et-professionnelle-data-inclusion/'
SOURCE='https://www.data.gouv.fr/datasets/referentiel-de-loffre-dinsertion-sociale-et-professionnelle-data-inclusion'
def js(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),sort_keys=True,allow_nan=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,path):
    if path.exists():return
    temp=path.with_suffix(path.suffix+'.part')
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'MOAD-public-insertion/1.0'}),timeout=120) as inp,temp.open('wb') as out:
            count=0
            while chunk:=inp.read(1024*1024):
                count+=len(chunk)
                if count>300*1024*1024:raise ValueError('Ressource trop volumineuse')
                out.write(chunk)
        temp.replace(path)
    finally:
        if temp.exists():temp.unlink()
def dept(code):
    code=str(code or '').upper()
    return code[:3] if code.startswith(('97','98')) else code[:2] if re.fullmatch(r'[0-9A-Z]{5}',code) else 'inconnu'
def safeurl(v):
    v=str(v or '').strip()
    return v if v.startswith(('https://','http://')) else ''
def text(v):return str(v or '').strip()
def array(v):return sorted({str(x) for x in v or [] if x})
def build(metadata,structures,services,out):
    used={str(r['structure_id']) for r in services};sm={str(r['id']):r for r in structures if str(r['id']) in used};assert len(sm)==sum(str(r['id']) in used for r in structures),'Structure ID dupliqué'
    index=[];shards={};seen=set();orphan=0
    for r in services:
        id=text(r['id']);assert id and id not in seen,'Service ID dupliqué';seen.add(id)
        st=sm.get(str(r['structure_id']))
        if st is None:orphan+=1;st={}
        def place(k):return r.get(k) if r.get(k) not in (None,'') else st.get(k)
        code=text(place('code_insee'));d=dept(code)
        quality=r.get('score_qualite')
        if quality is not None and not 0<=quality<=1:raise ValueError('Score de qualité hors bornes')
        siret=re.sub(r'\D','',text(st.get('siret')));siret=siret if len(siret)==14 else ''
        summary=dict(id=id,structure_id=str(r['structure_id']),nom=text(r.get('nom')),structure=text(st.get('nom')),siret=siret,source=text(r.get('source')),commune=text(place('commune')),code_postal=text(place('code_postal')),code_insee=code,departement=d,type=text(r.get('type')),thematiques=array(r.get('thematiques')),publics=array(r.get('publics')),modes_accueil=array(r.get('modes_accueil')),frais=text(r.get('frais')),score_qualite=quality,date_maj=text(r.get('date_maj')))
        index.append(summary)
        # Deliberately omit emails, telephone numbers and named contacts. The
        # official service link remains available for current contact details.
        detail=dict(summary,**{k:text(r.get(k)) for k in ['description','conditions_acces','frais_precisions','publics_precisions','mobilisation_precisions']},adresse=text(place('adresse')),complement_adresse=text(place('complement_adresse')),horaires_accueil=text(place('horaires_accueil')),lien_source=safeurl(r.get('lien_source')),lien_mobilisation=safeurl(r.get('lien_mobilisation')),structure_lien_source=safeurl(st.get('lien_source')),structure_site_web=safeurl(st.get('site_web')),structure_description=text(st.get('description')),modes_mobilisation=array(r.get('modes_mobilisation')),mobilisable_par=array(r.get('mobilisable_par')),zone_eligibilite=array(r.get('zone_eligibilite')),volume_horaire_hebdomadaire=r.get('volume_horaire_hebdomadaire'),nombre_semaines=r.get('nombre_semaines'))
        shards.setdefault(d,[]).append(detail)
    if not index or orphan>len(index)*0.01:raise ValueError('Jointure structures/services trop incomplète : '+str(orphan))
    index.sort(key=lambda r:r['id'])
    source=dict(url=SOURCE,publishedAt=metadata['publishedAt'],resources=metadata['resources'],structures=len(sm),services=len(index),services_sans_structure=orphan,licence='Licence Ouverte 2.0',schema='data·inclusion v1')
    pack=dict(schema=1,source=source,services=index)
    content=js(pack).encode();digest=sha(content);target=out/('snapshot-'+digest[:20]);target.mkdir(parents=True,exist_ok=True)
    def write(name,obj):
        data=gzip.compress(js(obj).encode(),mtime=0);(target/name).write_bytes(data);return dict(file=target.name+'/'+name,sha256=sha(data),bytes=len(data))
    manifest=dict(schema=1,source=source,index=write('index.json.gz',pack),departements={d:write('details-'+d+'.json.gz',dict(schema=1,services=sorted(rr,key=lambda r:r['id']))) for d,rr in sorted(shards.items())})
    (target/'manifest.json').write_text(js(manifest))
    previous=out/'latest.json'
    if previous.exists() and json.loads(previous.read_text()).get('source',{}).get('publishedAt','')>source['publishedAt']:raise ValueError('Extraction plus ancienne que celle publiée')
    if previous.exists() and len(index)<json.loads(previous.read_text()).get('source',{}).get('services',0)*0.75:raise ValueError('Baisse de volume anormale ; publication précédente conservée')
    pointer=dict(schema=1,manifest=target.name+'/manifest.json',sha256=sha(js(manifest).encode()),source=source)
    tmp=out/'latest.json.part';tmp.write_text(js(pointer));tmp.replace(previous)
    others=sorted([p for p in out.glob('snapshot-*') if p!=target and (p/'manifest.json').exists()],key=lambda p:json.loads((p/'manifest.json').read_text())['source']['publishedAt'],reverse=True)
    for p in others[2:]:shutil.rmtree(p)
    return dict(snapshot=target.name,services=len(index),structures=len(sm),departements=len(shards),index_bytes=manifest['index']['bytes'],total_bytes=sum(p.stat().st_size for p in target.iterdir()))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--cache',type=pathlib.Path,required=True);ap.add_argument('--output',type=pathlib.Path,required=True);ap.add_argument('--metadata',type=pathlib.Path);a=ap.parse_args();a.cache.mkdir(parents=True,exist_ok=True);a.output.mkdir(parents=True,exist_ok=True)
    data=json.loads(a.metadata.read_text()) if a.metadata else json.load(urllib.request.urlopen(DATASET,timeout=60))
    candidates={k:[r for r in data['resources'] if r['title'].startswith(k+'-inclusion-') and r['title'].endswith('.parquet')] for k in ['structures','services']}
    editions=[{re.search(r'\d{4}-\d{2}-\d{2}',r['title']).group() for r in rr} for rr in candidates.values()]
    common=set.intersection(*editions)
    if not common:raise ValueError('Aucune édition commune structures/services')
    edition=max(common)
    selected={k:max([r for r in rr if edition in r['title']],key=lambda r:str(r.get('last_modified') or '')) for k,rr in candidates.items()}
    dates=[re.search(r'\d{4}-\d{2}-\d{2}',r['title']).group() for r in selected.values()];assert len(set(dates))==1,'Millésimes incohérents'
    tables={};resources=[]
    for k,r in selected.items():
        path=a.cache/(sha(r['url'].encode())[:12]+'-'+r['title']);get(r['url'],path);tables[k]=pq.read_table(path).to_pylist();resources.append(dict(type=k,url=r['url'],title=r['title'],sha256=sha(path.read_bytes())))
    result=build(dict(publishedAt=dates[0],resources=resources),tables['structures'],tables['services'],a.output);print(js(result))
if __name__=='__main__':main()
