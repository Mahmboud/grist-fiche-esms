"""Build an additive HAS item analysis release; never rewrite published widgets."""
import pathlib,json,sqlite3,shutil,hashlib,sys
import openpyxl
root=pathlib.Path(__file__).resolve().parents[1]
bundle=root/'widgets/moad-20261203-r21'
old=root/'widgets/moad-20261125-r18'
# Freeze the exact R18 dependencies in the new release directory.
for name in ['has-core.js','has-config.js','moad-api.js','public-sync.js']:
    assert (bundle/name).read_bytes()==(old/name).read_bytes(),name
groups=[]
groups.extend(dict(group='Chapitres',code='Chapitre '+str(k),key='cotation_chapitre_'+str(k),label=label) for k,label in [(1,'La personne'),(2,'Les professionnels'),(3,'L’ESSMS')])
themes=[('0.1','Bientraitance et éthique'),('0.2','Droits de la personne accompagnée'),('0.4','Expression et participation de la personne accompagnée'),('0.3','Coconstruction et personnalisation du projet d’accompagnement'),('0.5','Accompagnement à l’autonomie'),('0.6','Accompagnement à la santé'),('0.7','Continuité et fluidité des parcours'),('0.8','Politique ressources humaines'),('0.9','Démarche qualité et gestion des risques')]
groups.extend(dict(group='Thématiques',code='Thématique '+code,key='cotation_globale_thematique_'+code,label=label) for code,label in themes)
workbook=openpyxl.load_workbook(root.parent/'deliverables/r18/dictionnaire_variables.xlsx',read_only=True,data_only=True)
for r in workbook['open_data_par_essms'].iter_rows(values_only=True):
    key=str(r[0] or '')
    if key.startswith('cotation_objectif_'):
        groups.append(dict(group='Objectifs',code='Objectif '+key.removeprefix('cotation_objectif_'),key=key,label=str(r[2]).strip()))
config=(bundle/'has-config.js').read_text();labels=json.loads(config.removeprefix('globalThis.MoadHasLabels=').strip().removesuffix(';'))
groups.extend(dict(group='Critères impératifs',code='Critère '+code,key='cotation_critere_imperatif_'+code,label=label) for code,label in labels.items())
assert len(groups)==72 and len({g['key'] for g in groups})==72
(bundle/'has-items-config.js').write_text('globalThis.MoadHasItems='+json.dumps(groups,ensure_ascii=False)+';\n')
html=(old/'has-results.html').read_text().replace('</head>','<link rel="stylesheet" href="has-items.css"></head>')
html=html.replace('<div id="content" hidden>','<div id="content" hidden><div class="has-tabs" role="tablist" aria-label="Vues des résultats HAS"><button type="button" id="tab-establishments" role="tab" aria-controls="establishments-view" aria-selected="true">Établissements</button><button type="button" id="tab-items" role="tab" aria-controls="items-view" aria-selected="false">Par item · moyennes par UGECAM</button></div>')
html=html.replace('<div class="panel"><div class="scroll"><table><thead>','<div class="panel" id="establishments-view" role="tabpanel" aria-labelledby="tab-establishments"><div class="scroll"><table><thead>',1)
panel='''<section id="items-view" role="tabpanel" aria-labelledby="tab-items" hidden>
<div class="item-shell"><aside class="item-side"><h2>Items de l’évaluation</h2><nav id="item-nav" aria-label="Groupes d’items HAS"></nav><div id="item-buttons" class="item-links" aria-label="Items du groupe"></div></aside><div class="item-main">
<section class="item-hero"><label>Choisir un item<select id="item-select"></select></label><h2 id="item-title"></h2><p id="item-sample"></p></section>
<div class="item-axis" aria-hidden="true"><span>Cotations harmonisées HAS</span><span>Échelle de 0 à 4</span></div>
<div class="panel"><div class="scroll"><table class="item-chart"><caption class="source-note">Moyenne de l’item par UGECAM — ordre alphabétique</caption><thead><tr><th>UGECAM</th><th>Représentation de la moyenne</th><th>Moyenne / 4</th><th>Démarches retenues</th><th>Sans cotation</th><th>FINESS avec résultat / affichés</th></tr></thead><tbody id="item-chart"></tbody></table></div></div>
<p class="notice">Moyenne arithmétique des cotations harmonisées HAS du fichier par ESSMS, sur la dernière évaluation disponible de chaque FINESS dans le périmètre filtré. Une même démarche d’évaluation ne compte qu’une fois par UGECAM, même si plusieurs FINESS sont regroupés. Les valeurs absentes, non concernées ou incohérentes sont exclues ; zéro reste une valeur. Les effectifs varient selon l’item. Cette analyse descriptive ne constitue ni une note officielle d’UGECAM ni un classement.</p>
<section id="item-breakdown" class="item-breakdown"><header><h3>Détail des résultats utilisés</h3><label>Afficher le détail d’une UGECAM<select id="item-ugecam"></select></label></header><div class="panel"><div class="scroll"><table><thead><tr><th>UGECAM</th><th>Démarche d’évaluation</th><th>Établissements / services et FINESS</th><th>Cotation harmonisée de l’item</th></tr></thead><tbody id="item-details"></tbody></table></div></div><p class="source-note">Un clic sur un FINESS ouvre la fiche existante, qui présente les cotations du rapport public. Celles-ci peuvent différer des cotations harmonisées utilisées ici, notamment pour les évaluations 2023–2024. Les filtres de la page s’appliquent aux deux vues.</p></section>
</div></div></section>'''
html=html.replace('<p class="notice">Une évaluation peut',panel+'<p class="notice">Une évaluation peut',1)
html=html.replace('<script src="has-results.js">','<script src="has-items-config.js"></script><script src="has-items.js"></script><script src="has-results.js">')
(bundle/'has-results.html').write_text(html)
js=(old/'has-results.js').read_text()
needle='function render(){const rr=visible(),published=rr.filter(r=>r.ev);'
assert needle in js
js=js.replace(needle,'const analysis=MoadHasAnalysis.create({openDetail:code=>detail(code)});\n'+needle+'analysis.render(rr,S.ug);')
(bundle/'has-results.js').write_text(js)
src,dst=map(pathlib.Path,sys.argv[1:]);assert src.resolve()!=dst.resolve();shutil.copy2(src,dst)
a=sqlite3.connect(src);b=sqlite3.connect(dst)
options=json.loads(b.execute('select options from _grist_Views_section where id=280').fetchone()[0]);view=json.loads(options['customView']);assert view['url'].endswith('/moad-20261125-r18/has-results.html')
view['url']='https://mahmboud.github.io/grist-fiche-esms/widgets/moad-20261203-r21/has-results.html';options['customView']=json.dumps(view,ensure_ascii=False)
b.execute('update _grist_Views_section set options=? where id=280',(json.dumps(options,ensure_ascii=False),));b.commit()
for (table,) in a.execute("select name from sqlite_master where type='table'"):
    suffix=' where id!=280' if table=='_grist_Views_section' else ''
    assert a.execute('select * from "'+table+'"'+suffix).fetchall()==b.execute('select * from "'+table+'"'+suffix).fetchall(),table
before=a.execute('select * from _grist_Views_section where id=280').fetchone();after=b.execute('select * from _grist_Views_section where id=280').fetchone()
cols=[r[1] for r in b.execute('pragma table_info(_grist_Views_section)')]
assert all(x==y for k,x,y in zip(cols,before,after) if k!='options')
assert b.execute('pragma integrity_check').fetchone()[0]=='ok'
report=dict(source=src.name,output=dst.name,items=len(groups),counts={k:sum(g['group']==k for g in groups) for k in dict.fromkeys(g['group'] for g in groups)},business_data_unchanged=True,acl_unchanged=True,only_section_url_changed=280,sha256=hashlib.sha256(dst.read_bytes()).hexdigest())
dst.with_suffix('.verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2))
