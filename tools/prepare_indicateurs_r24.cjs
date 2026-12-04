// Local migration helper. The Excel files and output plan remain private.
const fs=require('fs'),path=require('path'),crypto=require('crypto'),{JSDOM}=require('../../ui-runtime/node_modules/jsdom');
global.DOMParser=new JSDOM('').window.DOMParser;global.fflate=require('../widgets/moad-20261204-r24/fflate-0.8.3.js');
const X=require('../widgets/moad-20261204-r24/xlsx-rows.js'),I=require('../widgets/moad-20261204-r24/indicateurs-import-core.js');
const [fixture,output,...files]=process.argv.slice(2),data=JSON.parse(fs.readFileSync(fixture));
const packs=files.map(file=>{const bytes=fs.readFileSync(file);return I.parse(X.read(bytes),{name:path.basename(file),sha256:crypto.createHash('sha256').update(bytes).digest('hex')},data.UGECAM,data.ARBORESCENCE_AIRMES)});
const plan=I.plan(packs,data.GristHidden_INDICATEURS_AIRMES,data.GristHidden_INDICATEURS_IMPORTS,data.ARBORESCENCE_AIRMES);
fs.writeFileSync(output,JSON.stringify({packs,plan}));console.log(JSON.stringify(plan.summary,null,2));
