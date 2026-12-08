'use strict';
(()=>{
const agents=[
 {id:'coord',name:'Koordinator',role:'Koordinator IBME',color:'#488f7f',pos:[0,-22],description:'Membagi langkah simulasi dan menggabungkan bukti dari agen. Logika prototipe memakai alur yang telah ditentukan.'},
 {id:'bim',name:'BIM & WBS',role:'Agen model aset',color:'#6290b8',pos:[-17,-14],description:'Menghubungkan temuan dengan identitas elemen model. Model saat ini adalah geometri konseptual, belum impor IFC.'},
 {id:'uav',name:'Drone Route',role:'Agen akuisisi citra',color:'#bf9b53',pos:[17,-14],description:'Memeriksa cakupan inspeksi dan menyiapkan usulan misi UAV. Citra, pose, dan rute masih berupa simulasi.'},
 {id:'tls',name:'Scanner TLS',role:'Agen data geometri',color:'#8b7bb1',pos:[-17,16],description:'Menampilkan point cloud ilustratif. Deviasi belum merupakan hasil registrasi atau pengukuran scanner nyata.'},
 {id:'assess',name:'NK & Risiko',role:'Agen penilaian kondisi',color:'#c7806d',pos:[17,16],description:'Menyusun temuan skenario berdasarkan parameter simulasi. Belum menjalankan model deteksi kerusakan terlatih.'},
 {id:'maint',name:'Tindak lanjut',role:'Agen rekomendasi',color:'#568992',pos:[0,23],description:'Mengusulkan tindak lanjut dan menyiapkan verifikasi inspektur. Rekomendasi saat ini bersifat ilustratif, belum diverifikasi terhadap SOP penelitian.'}
];
const elements=[{id:'G-01',name:'Girder bentang 1',x:-8.7,z:0},{id:'G-02',name:'Girder bentang 2',x:0,z:0},{id:'G-03',name:'Girder bentang 3',x:8.7,z:0},{id:'P-01',name:'Pilar 1',x:-4.35,z:0},{id:'P-02',name:'Pilar 2',x:4.35,z:0},{id:'D-01',name:'Deck jembatan',x:0,z:2.3}];

const canvas=document.getElementById('scene'),ctx=canvas.getContext('2d');
let state={agentStatus:Object.fromEntries(agents.map(a=>[a.id,'ready'])),phase:'idle',finding:null,progress:0},view='office',zoom=1,cloud=false,selected=null,hitTargets=[],lastFrame=0;
function select(id){selected=id;document.dispatchEvent(new CustomEvent('agent-scene-select',{detail:id}));}
// Functional isometric geometry: independent procedural model, no imported artwork.
let W=900,H=430,S=10,polys=[],worldLabels=[],labelBounds=[];
function project(x,y,z){return {x:W/2+(x-z)*.78*S,y:H*.50+(x+z)*.37*S-y*S};}
function shade(hex,m){const v=parseInt(hex.slice(1),16),r=Math.min(255,Math.max(0,(v>>16)*m)),g=Math.min(255,Math.max(0,((v>>8)&255)*m)),b=Math.min(255,Math.max(0,(v&255)*m));return 'rgb('+Math.round(r)+','+Math.round(g)+','+Math.round(b)+')';}
function poly(vertices,color,stroke){polys.push({vertices,color,stroke,depth:vertices.reduce((a,v)=>a+v[0]+v[2],0)/vertices.length,alt:vertices.reduce((a,v)=>a+v[1],0)/vertices.length});}
function box(x,y,z,w,h,d,color){const x0=x-w/2,x1=x+w/2,z0=z-d/2,z1=z+d/2,y1=y+h;poly([[x0,y,z1],[x1,y,z1],[x1,y1,z1],[x0,y1,z1]],shade(color,.76));poly([[x1,y,z0],[x1,y,z1],[x1,y1,z1],[x1,y1,z0]],shade(color,.64));poly([[x0,y1,z0],[x1,y1,z0],[x1,y1,z1],[x0,y1,z1]],color);}
function line3(a,b,color,width=1){const p=project(...a),q=project(...b);ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();}
function label(x,y,z,text,color='#456158',id){worldLabels.push({x,y,z,text,color,id});}
function roundRect(x,y,w,h,r){ctx.beginPath();ctx.roundRect(x,y,w,h,r);}
function drawLabel(l){const p=project(l.x,l.y,l.z);ctx.font='600 '+(view==='bridge'?12:Math.max(10,Math.min(12,W/85)))+'px system-ui';const w=ctx.measureText(l.text).width+20;let y=p.y;for(let attempt=0;attempt<8&&labelBounds.some(b=>p.x-w/2<b.x+b.w+4&&p.x+w/2>b.x-4&&y-11<b.y+27&&y+12>b.y-4);attempt++)y+=27;labelBounds.push({x:p.x-w/2,y:y-11,w});if(y!==p.y){ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(p.x,y-11);ctx.strokeStyle='#8fa79a';ctx.lineWidth=.7;ctx.stroke();}roundRect(p.x-w/2,y-11,w,23,5);ctx.fillStyle='#fffffff2';ctx.fill();ctx.strokeStyle='#d8e4df';ctx.lineWidth=1;ctx.stroke();ctx.fillStyle=l.color;ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(l.text,p.x,y+1);if(l.id)hitTargets.push({id:l.id,x:p.x,y:y+1,r:Math.max(23,w/2)});}
function makePod(a,t){const [x,z]=a.pos;const status=state.agentStatus[a.id],accent=status==='working'?'#d89b45':status==='waiting'?'#9a7dce':a.color;box(x,-.2,z,10,.45,7,'#f8fbf9');box(x,.25,z-3.4,10,1.8,.25,'#d4e2d9');box(x-4.9,.25,z,.22,1.8,7,'#dce8e0');for(const offset of [-2.5,2.5]){box(x+offset,.4,z,2.9,1.7,1.6,'#bfad8c');box(x+offset,2.1,z-.35,1.6,.12,1,'#e0d8c6');box(x+offset,2.2,z-.65,1.15,.85,.12,'#4a6063');box(x+offset,2.27,z-.55,.94,.63,.02,accent);box(x+offset,1,z+1.9,1.4,.4,1.1,'#718b7a');box(x+offset,1.4,z+2.45,1.4,1.1,.2,'#91a48f');const lift=status==='working'?Math.sin(t*3+offset)*.07:0;box(x+offset,1.45+lift,z+1.9,.62,.95,.55,a.color);box(x+offset,2.4+lift,z+1.9,.5,.52,.48,'#d2a984');}box(x+4,.25,z-2.6,.9,.7,.9,'#baaa8a');box(x+4,.9,z-2.6,1.3,1.4,1.3,'#86a27e');label(x,4.5,z-1.3,state.agentNames?.[a.id]||a.name,accent,a.id);}
function bridge(){box(0,-.8,0,30,.6,9,'#80b8b2');for(let i=-2;i<=2;i++)poly([[i*6-1,-.18,-4],[i*6,-.18,-4],[i*6+3,-.18,4],[i*6+2,-.18,4]],'#96c5bc');for(const x of [-13,-4.35,4.35,13]){box(x,-.1,0,2.1,.6,5.5,'#bcc5c0');box(x,.5,0,1.25,3.4,2,'#c7cfc9');box(x,3.9,0,2.2,.6,5.1,'#b5c1b7');}for(const e of elements.slice(0,3)){const c=selected===e.id?'#80c7b0':state.finding?.element===e.id?'#d7b074':(state.elementColors?.[e.id]||'#bfc7c0');box(e.x,4.5,0,8.6,.6,4.5,c);}for(const z of [-2.4,2.4]){box(0,5.2,z,27,.28,.24,'#869c8d');for(let x=-13;x<=13;x+=2)box(x,5.1,z,.1,.9,.1,'#8fa496');box(0,6,z,27,.11,.14,'#c6d3c8');}box(0,5.12,0,26.8,.04,.13,'#eaece2');if(view==='bridge'){for(const e of elements.slice(0,3))label(e.x,7.3,-1,e.id+' · '+e.name,'#4f776a',e.id);label(-4.35,2.1,3.6,'P-01','#527469','P-01');label(4.35,2.1,3.6,'P-02','#527469','P-02');label(0,5.3,6,'D-01 · Deck','#527469','D-01');}else label(0,7.6,0,(state.bridgeName||'MODEL BRIMMS'),'#4c7e6c','G-02');if(state.finding){const e=elements.find(e=>e.id===state.finding.element);const y=e.id.startsWith('P')?2.3:5.9;box(e.x,y,1.5,.45,.6,.45,'#d68748');label(e.x,y+2.8,3,state.phase==='complete'?'Temuan tercatat':'Temuan · '+e.id,'#bd7338',e.id);}for(const e of elements){const p=project(e.x,e.id.startsWith('P')?2.8:5.2,e.z);hitTargets.push({id:e.id,x:p.x,y:p.y,r:20});}}
function drone(t){if(!['mission','running','reinspect'].includes(state.phase))return;const moving=state.phase==='mission',p=moving?state.progress/100:((t*.05)%1);const x=-13+26*p,z=-4+Math.sin(p*Math.PI*2)*2,y=8+Math.sin(t*2)*.15;line3([-13,8,-4],[13,8,-4],'#a1b4a7',1);const a=project(x,y,z);ctx.strokeStyle='#466c69';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(a.x-12,a.y-5);ctx.lineTo(a.x+12,a.y+5);ctx.moveTo(a.x-12,a.y+5);ctx.lineTo(a.x+12,a.y-5);ctx.stroke();for(const [dx,dy] of [[-12,-5],[12,5],[-12,5],[12,-5]]){ctx.beginPath();ctx.ellipse(a.x+dx,a.y+dy,6,3,0,0,Math.PI*2);ctx.stroke();}ctx.fillStyle='#327967';ctx.beginPath();ctx.arc(a.x,a.y,4,0,Math.PI*2);ctx.fill();if(moving){ctx.strokeStyle='#3e9b7840';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(a.x,a.y);const q=project(x,5,0);ctx.lineTo(q.x-14,q.y);ctx.lineTo(q.x+14,q.y);ctx.closePath();ctx.stroke();}}
let paused=false,pausedAt=0,sceneTime=0;
function person(x,z,t,color,human=false){
 const walk=Math.sin(t*7)*.3;
 box(x,.15,z,.35,1.05,.35,'#435b6b');
 box(x-.23,.15,z+walk,.22,.9,.24,'#435b6b');box(x+.23,.15,z-walk,.22,.9,.24,'#435b6b');
 box(x,1.1,z,.85,1.05,.55,color);box(x,2.2,z,.6,.65,.55,'#d8b08a');
 box(x,2.8,z,.76,.2,.7,human?'#f3bc4c':color);
 box(x-.6,1.2,z+walk,.22,.75,.22,color);box(x+.6,1.2,z-walk,.22,.75,.22,color);
}
function movingPeople(t){
 for(let index=0;index<agents.length;index++){
  const a=agents[index],active=state.agentStatus[a.id]==='working',waiting=state.agentStatus[a.id]==='waiting';
  const cycle=active?(Math.sin(t*.8+index)+1)/2:.12+.06*Math.sin(t*.4+index);
  const x=a.pos[0]*(1-cycle)+Math.sin(index)*2,z=a.pos[1]*(1-cycle);
  person(x,z,t*(active?1:.3),a.color);
  if(active)label(x,4.3,z,'Memproses · '+(state.agentNames?.[a.id]||a.name),a.color,a.id);
 }
 const reviewing=state.phase==='review',z=reviewing?9+Math.sin(t*.4)*.4:13;
 person(9,z,t*(reviewing?.2:0),'#d59b4a',true);
 box(12,.2,13,5,1.7,2.5,'#c0aa86');box(12,2,13,3,.12,2,'#eadcc3');
 label(9,5,z,(state.reviewerName||'Pemeriksa')+(reviewing?' · Menunggu keputusan':' · Human in the loop'),'#a66f20','human');
}
function draw(t){const rect=canvas.getBoundingClientRect(),dpr=Math.min(devicePixelRatio||1,2);W=rect.width;H=rect.height;if(canvas.width!==Math.round(W*dpr)||canvas.height!==Math.round(H*dpr)){canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr);}ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);S=Math.min(W/(view==='bridge'?39:75),H/(view==='bridge'?26:48))*zoom;polys=[];worldLabels=[];hitTargets=[];ctx.fillStyle='#e9efec';ctx.fillRect(0,0,W,H);const range=view==='bridge'?22:36;for(let g=-range;g<=range;g+=3){line3([g,-1,-range],[g,-1,range],'#d7e2db',.6);line3([-range,-1,g],[range,-1,g],'#d7e2db',.6);}if(view==='office'){for(const a of agents){line3([a.pos[0],.1,a.pos[1]],[0,.1,0],state.agentStatus[a.id]==='working'?'#aaa274':'#c5d9ce',state.agentStatus[a.id]==='working'?2:1);makePod(a,t);}movingPeople(t);}bridge();polys.sort((a,b)=>a.depth-b.depth||a.alt-b.alt);for(const p of polys){ctx.beginPath();p.vertices.forEach((v,i)=>{const q=project(...v);if(i===0)ctx.moveTo(q.x,q.y);else ctx.lineTo(q.x,q.y);});ctx.closePath();ctx.fillStyle=p.color;ctx.fill();ctx.strokeStyle='#72877818';ctx.lineWidth=.5;ctx.stroke();}if(cloud){ctx.fillStyle='#469e8390';for(let i=0;i<450;i++){const x=((i*13.271)%26)-13,z=((i*7.117)%4.3)-2.15,y=5.25+Math.sin(i)*.08;const p=project(x,y,z);ctx.fillRect(p.x,p.y,1.5,1.5);}}drone(t);worldLabels.forEach(drawLabel);if(view==='bridge'&&state.finding){const e=elements.find(e=>e.id===state.finding.element),p=project(e.x,4.6,1.5);ctx.strokeStyle='#bc743e';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(p.x-8,p.y-7);ctx.lineTo(p.x-2,p.y-2);ctx.lineTo(p.x-5,p.y+3);ctx.lineTo(p.x+3,p.y+9);ctx.stroke();}}
canvas.onclick=e=>{const rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;let best=null,dist=Infinity;for(const target of hitTargets){const d=Math.hypot(target.x-x,target.y-y);if(d<target.r&&d<dist){best=target;dist=d;}}if(best)select(best.id);};
canvas.onmousemove=e=>{const r=canvas.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;canvas.style.cursor=hitTargets.some(t=>Math.hypot(t.x-x,t.y-y)<t.r)?'pointer':'default';};
function frame(ts){if(ts-lastFrame>40){labelBounds=[];if(!paused)sceneTime=ts/1000;draw(sceneTime);lastFrame=ts;}requestAnimationFrame(frame);}requestAnimationFrame(frame);


window.AgentScene={update(next){state={...state,...next};if(next.selected!==undefined)selected=next.selected;},setView(v){view=v;},setCloud(v){cloud=v;},setPaused(v){paused=v;},setZoom(v){zoom=v;}};
})();
