"""Read Airmes account assignments; publish aggregate-only, independently scoped payloads."""
import collections,datetime,json,gzip,base64,re,unicodedata
REFERENCE='2026-12-04T12:13:27'
def norm(s):return re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',str(s or '')).encode('ascii','ignore').decode().lower())
def path(s):return tuple(x.strip() for x in str(s or '').split('/') if x.strip())
def excluded(p):return any(norm(x) in ['soclebfc','soclesbfc','socleocc','soclesocc'] for x in p)
def zipped(o):return base64.b64encode(gzip.compress(json.dumps(o,ensure_ascii=False,separators=(',',':')).encode(),mtime=0)).decode()
def prepare(rows,nodes,sites,ugs,esms):
    bypath={tuple(n['path']):n for n in nodes};bypath[('Général',)]={'id':'7117','ug':0,'site':0};byid={n['id']:n for n in nodes};ugnames={norm(u['UGECAM']):u['id'] for u in ugs};ugnames['ugecamidf']=10
    sitepath={tuple(n['path']):n['site'] for n in nodes if n['level']==2}
    # Old site labels are exact known aliases, not approximate matching.
    sitepath[('Général','UGECAM BFC','IME - SESSAD 39')]=113
    sitepath[('Général','UGECAM BFC','IME-SESSAD Villeneuve')]=139
    users={};assign=[];seen=set();excluded_rows=0
    for r in rows:
        p=path(r[0]);uid=str(r[8]);assert uid and uid!='None'
        if excluded(p):excluded_rows+=1;continue
        last=str(r[9] or '').replace(' ','T');count=int(r[10] or 0)
        account=dict(COMPTE=uid,SPECIALITE=str(r[4] or 'Non renseignée'),DERNIERE_CONNEXION=last,CONNEXIONS_CUMULEES=count)
        if uid in users:assert users[uid]==account
        users[uid]=account
        node=bypath.get(p);ug=node['ug'] if node else ugnames.get(norm(p[1] if len(p)>1 else ''),0);site=node['site'] if node else sitepath.get(p[:3],0)
        key=(uid,p,str(r[5] or 'Non renseigné'))
        if key in seen:continue
        seen.add(key);assign.append(dict(COMPTE=uid,CHEMIN=' / '.join(p),PROFIL=str(r[5] or 'Non renseigné'),AIRMES_ID=node['id'] if node else '',SITE=site,UGECAM=ug,SERVICE_PAR_DEFAUT=bool(r[7])))
    userids={u:i+1 for i,u in enumerate(sorted(users,key=int))};accountrows=[dict(id=userids[u],**a) for u,a in users.items()]
    for i,a in enumerate(assign,1):a['id']=i;a['COMPTE']=userids[a['COMPTE']]
    indexed={userids[u]:a for u,a in users.items()};ref=datetime.datetime.fromisoformat(REFERENCE)
    def summary(aa):
        keys={a['COMPTE'] for a in aa};profiles=collections.defaultdict(set)
        for a in aa:profiles[a['PROFIL']].add(a['COMPTE'])
        specialties=collections.Counter(indexed[k]['SPECIALITE'] for k in keys);lastdays=collections.Counter(indexed[k]['DERNIERE_CONNEXION'][:10] for k in keys if indexed[k]['DERNIERE_CONNEXION']);active={}
        for d in [7,30,90,180]:
            active[str(d)]=sum(bool(indexed[k]['DERNIERE_CONNEXION']) and datetime.timedelta(0)<=ref-datetime.datetime.fromisoformat(indexed[k]['DERNIERE_CONNEXION'])<=datetime.timedelta(days=d) for k in keys)
        return dict(total=len(keys),active=active,never=sum(not indexed[k]['DERNIERE_CONNEXION'] for k in keys),specialties=dict(specialties),profiles={k:len(v) for k,v in profiles.items()},last_days=dict(sorted(lastdays.items())),unmatched=len({a['CHEMIN'] for a in aa if not a['AIRMES_ID']}))
    ancestors={}
    for n in nodes:
        out=[];cur=n;seenids=set()
        while cur and cur['id'] not in seenids:out.append(cur['id']);seenids.add(cur['id']);cur=byid.get(cur['parent'])
        ancestors[n['id']]=set(out)
    projections=[]
    for scope,ident in [('NATIONAL',0)]+[('UGECAM',u['id']) for u in ugs if any(n['ug']==u['id'] for n in nodes) or any(s['UGECAM']==u['id'] for s in sites)]+[('SITE',s['id']) for s in sites]:
        aa=[a for a in assign if scope=='NATIONAL' or (a['UGECAM']==ident if scope=='UGECAM' else a['SITE']==ident)]
        ns=[n for n in nodes if scope=='NATIONAL' or (n['ug']==ident if scope=='UGECAM' else n['site']==ident)]
        ss=[s for s in sites if scope=='NATIONAL' or (s['UGECAM']==ident if scope=='UGECAM' else s['id']==ident)]
        node_data=[]
        for n in ns:
            # Include unresolved service paths only at their unambiguous site/UG root.
            subset=[a for a in aa if (a['AIRMES_ID'] and n['id'] in ancestors.get(a['AIRMES_ID'],set())) or (not a['AIRMES_ID'] and ((n['level']==2 and a['SITE']==n['site']) or (n['level']==1 and a['UGECAM']==n['ug'])))]
            node_data.append({**n,'summary':summary(subset)})
        site_data=[dict(id=s['id'],name=s['NOM'],ug=s['UGECAM'],summary=summary([a for a in aa if a['SITE']==s['id']])) for s in ss]
        label='Groupe UGECAM' if scope=='NATIONAL' else next(u['UGECAM'] for u in ugs if u['id']==ident) if scope=='UGECAM' else next(s['NOM'] for s in sites if s['id']==ident)
        esms_data=[dict(id=r['id'],name=r['RAISON_SOCIALE'],site=r['SITE'],ug=r['UGECAM'],finess=r['FINESS'],node=str(r['AIRMES_ID']),summary=next((n['summary'] for n in node_data if n['id']==str(r['AIRMES_ID'])),None)) for r in esms if any(s['id']==r['SITE'] for s in ss)]
        payload=dict(esms=esms_data,schema=1,reference=REFERENCE,label=label,scope=scope,summary=summary(aa),nodes=node_data,sites=site_data,ugecam=[dict(id=u['id'],name=u['UGECAM']) for u in ugs if any(n['ug']==u['id'] for n in ns) or any(s['UGECAM']==u['id'] for s in ss)])
        ug=ident if scope=='UGECAM' else next(s['UGECAM'] for s in sites if s['id']==ident) if scope=='SITE' else 0
        projections.append(dict(PERIMETRE=scope,UGECAM=ug,SITE=ident if scope=='SITE' else 0,LIBELLE=label,DONNEES_GZIP=zipped(payload)))
    return accountrows,assign,projections,dict(accounts=len(users),assignments=len(assign),excluded_rows=excluded_rows,unmatched_paths=len({a['CHEMIN'] for a in assign if not a['AIRMES_ID']}),unmatched_assignments=sum(not a['AIRMES_ID'] for a in assign))
