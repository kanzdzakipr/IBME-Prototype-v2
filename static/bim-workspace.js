/* Progressive layout only: reuse all module forms and server permissions. */
(()=>{'use strict';if(!document.querySelector('#bimWorkspace'))return;
const $=s=>document.querySelector(s),dock=$('#bimModuleDock'),frame=$('#bimDockFrame'),mapFrame=$('#bimMapFrame');
const toolbar=$('.viewer-toolbar'),slot=$('#workspaceBimTools');if(toolbar&&slot)slot.append(toolbar);
const available=new Set(['/evidence-lab','/drone-route','/laser-scanner','/agent-office','/ai-decision','/risk-register','/year-simulation','/innovation-evaluation','/laporan']);
function resize(){window.dispatchEvent(new Event('resize'));}
function embedUrl(route){const u=new URL(route,location.origin);u.searchParams.set('embed','1');const bridge=$('#jembatanSelector');if(bridge?.value)u.searchParams.set('jid',bridge.value);return u;}
function syncFrameContext(el){
 if(!el.contentWindow||!el.contentDocument)return;
 const bridge=$('#jembatanSelector')?.value;if(!bridge)return;
 const doc=el.contentDocument;
 doc.querySelectorAll('#droneJid,#scanJid,#aoBridge,#bridgeSelect,#ysBridge,#yearBridge,#ylBridge,#dlBridge,#aiJembatanSel,#laporanJid,#filterBridge').forEach(selector=>{
 if(Array.from(selector.options||[]).some(o=>o.value===bridge)&&selector.value!==bridge){selector.value=bridge;selector.dispatchEvent(new el.contentWindow.Event('change',{bubbles:true}));}
 });
}
function showMap(on){document.body.classList.toggle('ibme-split-map',on);document.querySelectorAll('[data-bim-action="map"]').forEach(b=>b.setAttribute('aria-pressed',String(on)));document.querySelectorAll('.ibme-view-tab[data-bim-action]').forEach(b=>b.classList.toggle('is-active',on?b.dataset.bimAction==='map':b.dataset.bimAction==='model'));if(on&&!mapFrame.getAttribute('src'))mapFrame.src=embedUrl('/drone-route');requestAnimationFrame(resize);}
function saveDockHidden(hidden){try{const parsed=JSON.parse(localStorage.getItem('ibme.workspace.v1')||'{}');const saved=parsed&&typeof parsed==='object'&&!Array.isArray(parsed)?parsed:{};saved.dock=hidden;localStorage.setItem('ibme.workspace.v1',JSON.stringify(saved));}catch{}}
function syncDockControls(){const visible=!dock.hidden&&!document.body.classList.contains('ibme-hide-dock')&&!document.body.classList.contains('ibme-focus-mode');document.querySelectorAll('[data-panel-toggle="dock"]').forEach(b=>{b.setAttribute('aria-pressed',String(visible));b.setAttribute('aria-expanded',String(visible));b.title=(visible?'Sembunyikan':'Tampilkan')+' panel hasil';b.setAttribute('aria-label',b.title);});}
function openDock(route){if(!available.has(route))return;dock.hidden=false;document.body.classList.remove('ibme-hide-dock');document.body.classList.remove('ibme-focus-mode');saveDockHidden(false);syncDockControls();
 document.querySelectorAll('.ibme-dock-tab').forEach(b=>b.classList.toggle('is-active',b.dataset.bimDock===route));
 const next=embedUrl(route);if(frame.getAttribute('src')!==next.pathname+next.search)frame.setAttribute('src',next.pathname+next.search);
 $('#bimDockOpenFull').href=route;resize();}
document.querySelectorAll('[data-bim-action]').forEach(b=>b.addEventListener('click',()=>showMap(b.dataset.bimAction==='map')));
document.querySelectorAll('[data-bim-dock]').forEach(b=>b.addEventListener('click',()=>openDock(b.dataset.bimDock)));
$('#bimDockClose')?.addEventListener('click',()=>{document.body.classList.add('ibme-hide-dock');saveDockHidden(true);syncDockControls();resize();});
document.querySelectorAll('[data-panel-toggle="dock"]').forEach(b=>b.addEventListener('click',()=>{if(dock.hidden&&!document.body.classList.contains('ibme-hide-dock'))openDock('/evidence-lab');else syncDockControls();}));
$('#bimDockHeight')?.addEventListener('input',e=>{document.body.style.setProperty('--ibme-dock-height',`${e.target.value}px`);resize();});
frame.addEventListener('load',()=>syncFrameContext(frame));mapFrame.addEventListener('load',()=>syncFrameContext(mapFrame));
if(!document.body.classList.contains('ibme-hide-dock'))openDock('/evidence-lab');
else syncDockControls();
$('#jembatanSelector')?.addEventListener('change',()=>{if(mapFrame.getAttribute('src')){mapFrame.src=embedUrl('/drone-route');}if(frame.getAttribute('src')){const u=new URL(frame.src);frame.src=embedUrl(u.pathname);}});
})();
