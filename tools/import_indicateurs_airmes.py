"""Read an aggregated Airmes export without summing services or changing FINESS."""
import re,calendar,datetime,hashlib,collections,json,unicodedata,pathlib
import openpyxl

def norm(v):
    return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',str(v or '')).encode('ascii','ignore').decode().lower())
def excluded(v):return norm(v) in {'soclebfc','soclesbfc','socleocc','soclesocc'}
def finess(v):
    v=str(v or '').strip().upper()
    if re.fullmatch(r'\d{8}',v):v='0'+v
    if not re.fullmatch(r'[0-9][0-9A-Z][0-9]{7}',v):raise ValueError('FINESS invalide : '+v)
    return v
def period(v):
    match=re.fullmatch(r'(\d{2}/\d{2}/\d{4}) au (\d{2}/\d{2}/\d{4})',str(v or ''))
    if not match:raise ValueError('Période inconnue : '+str(v))
    a,b=[datetime.datetime.strptime(s,'%d/%m/%Y').date() for s in match.groups()]
    if b<a:raise ValueError('Période inversée')
    if a.month==1 and a.day==1 and b==datetime.date(a.year,12,31):kind='ANNUEL'
    elif a.day==1 and b==datetime.date(a.year,a.month,calendar.monthrange(a.year,a.month)[1]):kind='MENSUEL'
    else:raise ValueError('Période ni mensuelle ni annuelle complète : '+str(v))
    return kind,a.isoformat(),b.isoformat()
METRICS={'Nombre de dossiers actifs':'DUI_ACTIFS','Nombre d’identités numériques qualifiées':'IDENTITES_QUALIFIEES','Nombre d’identités numériques validées':'IDENTITES_VALIDEES','Nombre d’identités INS':'IDENTITES_INS','Nombre de doublons de matricules INS':'DOUBLONS_INS','Nombre de dossiers ouverts sur la période':'DOSSIERS_OUVERTS','Nombre de dossiers informatisés sur la période':'DOSSIERS_INFORMATISES'}
def parse(path,arbo,ug_id):
    wb=openpyxl.load_workbook(path,read_only=True,data_only=True);groups={};source=None;fin=None;dates=None;production='';organisation='';ignored=[];last_parent=None
    nodes=[r for r in arbo if r.get('UGECAM_SCOPE')==ug_id and not any(excluded(r.get('NIVEAU'+str(i))) for i in range(10))]
    def label(r):return next((str(r.get('NIVEAU'+str(i),'')).strip() for i in range(9,-1,-1) if str(r.get('NIVEAU'+str(i),'')).strip()),'')
    for line,values in enumerate(wb.active.iter_rows(values_only=True),1):
        a,b,c,d,e,f=(list(values)+[None]*6)[:6]
        if a=='Date de production':production=str(b)
        if a=='Entité déclarante':organisation=str(b)
        if a=='Structure':source=str(b).strip();fin=None;dates=None;continue
        if a=='FINESS géographique':fin=finess(b);continue
        if a=='ID':dates=period(d);continue
        if not source or not fin or not dates or b is None or d is None:continue
        if excluded(source):
            if source not in ignored:ignored.append(source)
            continue
        key=a if a and str(a).startswith('IESMS.') else METRICS.get(str(b))
        if re.fullmatch(r'Nombre de dossiers ouverts en \d{4}',str(b)):key='DOSSIERS_OUVERTS_ANNEE'
        if not key:continue
        k=(source,fin,*dates)
        if k not in groups:groups[k]={'name':source,'finess':fin,'kind':dates[0],'start':dates[1],'end':dates[2],'line':line,'metrics':{}}
        def value(x):
            if x is None:return None
            if isinstance(x,str) and x.lower().strip()=='nc':return None
            if isinstance(x,bool) or not isinstance(x,(int,float)):raise ValueError('Valeur non numérique à la ligne '+str(line))
            if x<0:raise ValueError('Valeur négative à la ligne '+str(line))
            return x
        m=dict(label=str(b),n=value(d),den=value(e),rate=value(f),nc=isinstance(f,str) and f.lower().strip()=='nc',source_line=line)
        if key in groups[k]['metrics'] and groups[k]['metrics'][key]!=m:raise ValueError('Indicateur en double contradictoire : '+str(k))
        groups[k]['metrics'][key]=m
    # Exact unique labels only. No fuzzy matches or use of FINESS as a service identifier.
    for g in groups.values():
        matches=[r for r in nodes if norm(label(r))==norm(g['name'])]
        if norm(g['name'])==norm(organisation):
            matches=[r for r in nodes if not r.get('SITE_SCOPE') and norm(str(r.get('ARBORESCENCE','')).strip(' /').split('/')[-1])==norm(organisation)]
        generic=norm(g['name']) in {'ime','itep','pmo','pcpe','sessad'}
        if len(matches)==1 and not generic:
            r=matches[0];g.update(node=int(r['ID_service']),site=r.get('SITE_SCOPE') or 0,status='Libellé exact unique')
        else:g.update(node=0,site=0,status='Rattachement à confirmer')
        g['ug']=ug_id
    # Generic service names require a unique enclosing site established by the
    # nearest preceding unambiguous entry in the monthly export. Leave as proposals.
    monthly=sorted([g for g in groups.values() if g['kind']=='MENSUEL'],key=lambda g:g['line'])
    last_site=0
    for g in monthly:
        if g['site']:last_site=g['site']
        elif norm(g['name']) in {'pcpe','sessad','itep'} and last_site:
            candidates=[r for r in nodes if r.get('SITE_SCOPE')==last_site and norm(label(r))==norm(g['name'])]
            if len(candidates)==1:g['suggested_node']=int(candidates[0]['ID_service'])
    suggestions={g['name']:g.get('suggested_node',0) for g in monthly}
    for g in groups.values():g['suggested_node']=suggestions.get(g['name'],0)
    return dict(schema=1,filename=pathlib.Path(path).name,sha256=hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest(),production=production,organisation=organisation,excluded=ignored,rows=list(groups.values()))
