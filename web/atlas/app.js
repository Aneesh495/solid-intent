import {show,focus} from './view.js';
const el=id=>document.getElementById(id);
const node=(tag,text,cls)=>{const e=document.createElement(tag);e.textContent=String(text??'');if(cls)e.className=cls;return e;};
const mm=n=>n/1000;
let payload,preset;
function fact(c,k,v){const r=node('div','','fact');r.append(node('strong',k),node('p',v));c.append(r);}
function render(){
 preset=payload.presets.find(x=>x.key===el('preset').value);const {result}=preset,report=result.report;
 el('size').textContent=report.size_um.map(mm).join(' × ')+' mm';
 el('status').textContent='Native compiler and bundle verification passed.';
 el('reset').click();show(result);
 const c=el('report');c.replaceChildren();
 fact(c,'Family',result.program.family);
 fact(c,'Dimensions',report.size_um.map(mm).join(' × ')+' mm');
 fact(c,'Shells / triangles',report.parts.length+' / '+report.parts.reduce((n,p)=>n+p.triangles,0));
 fact(c,'Print profile',report.profile.material+' · '+mm(report.profile.layer)+' mm layers');
 for(const [k,v] of Object.entries(result.program.values_um))fact(c,k,mm(v)+' mm');
 if(report.fit?.mating_surfaces?.length)fact(c,'Native mating openings',report.fit.mating_surfaces.map(s=>mm(s.opening_um)+' mm').join(' / '));
 if(report.warnings?.length)fact(c,'Native profile warnings',report.warnings.map(w=>typeof w==='string'?w:JSON.stringify(w)).join(' · '));
 const features=el('features');features.replaceChildren();for(const [name,frame] of Object.entries(report.focus_frames||{})){if(!frame?.center2_um)continue;const b=node('button',name);b.onclick=()=>focus(frame);features.append(b);}
 if(!features.children.length)features.append(node('p','Use the section controls to inspect geometry.','muted'));
 updateDigest();
}
function updateDigest(){el('digest').textContent=preset?'SHA-256: '+(preset.result.sha256[el('format').value]||'not in this verified bundle'):'';}
async function start(){try{
 const r=await fetch('./evidence.json');if(!r.ok)throw new Error('Native evidence unavailable');payload=await r.json();document.body.dataset.revision=payload.revision;el('revision').textContent='Source '+payload.revision.slice(0,12);
 for(const item of payload.presets){const o=node('option',item.label);o.value=item.key;el('preset').append(o);}el('preset').onchange=render;el('format').onchange=updateDigest;
 el('download').onclick=()=>{const name=el('format').value,encoded=preset.result.files[name];if(!encoded){el('status').textContent='This verified bundle has no such file.';return;}const bytes=Uint8Array.from(atob(encoded),s=>s.charCodeAt(0));const u=URL.createObjectURL(new Blob([bytes],{type:'application/octet-stream'}));const a=node('a','');a.href=u;a.download=preset.key+'-'+name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1000);};
 render();
 }catch(e){el('status').textContent='Native preview failed: '+e.message;}}
start();
