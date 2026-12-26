'use strict';
const $ = id=>document.getElementById(id);
const teams={chatgpt:['ChatGPT','mint'],claude:['Claude','red'],deepseek:['DeepSeek','blue']};
const photo=document.createElement('canvas'), view=$('preview');
photo.width=photo.height=960;
let worker,ready=false,waiting=false,timer,round=0,source,n,mix,rotated,results,canStart=false;
function status(s){$('status').textContent=s}
function preview(){
 n=Number(document.querySelector('[name=n]:checked').value);
 const size=n*96;
 view.width=view.height=size;
 const ctx=view.getContext('2d',{willReadFrequently:true});
 ctx.drawImage(photo,0,0,size,size);
 source=ctx.getImageData(0,0,size,size).data;
 ctx.fillStyle='rgba(13,25,51,.68)';
 for(let i=1;i<n;i++){
  ctx.fillRect(i*96-1,0,2,size);ctx.fillRect(0,i*96-1,size,2)
 }
}
let loadId=0;
async function choose(file){
 const token=++loadId;
 $('go').disabled=true;status('');
 try{
  if(file&&(!/^image\/(jpeg|png|webp|avif)$/.test(file.type)||file.size>20*1024**2))throw Error();
  const img=new Image();
  img.src=file?URL.createObjectURL(file):'pinguino.png';
  try{await img.decode()}finally{if(file)URL.revokeObjectURL(img.src)}
  if(token!==loadId)return;
  const w=img.naturalWidth,h=img.naturalHeight,d=Math.min(w,h);
  if(!d||w*h>65000000)throw Error();
  const ctx=photo.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,960,960);
  ctx.drawImage(img,(w-d)/2,(h-d)/2,d,d,0,0,960,960);
  $('reset').hidden=!file;preview();canStart=true;
 }catch{if(token===loadId)status('Prueba con una foto JPG, PNG, WebP o AVIF de hasta 20 MB.')}
 finally{if(token===loadId)$('go').disabled=!canStart}
}
$('pick').onclick=()=>$('file').click();
$('file').onchange=e=>{const file=e.target.files[0];if(file)choose(file);e.target.value=''};
$('reset').onclick=()=>choose();
document.querySelectorAll('[name=n]').forEach(x=>x.onchange=preview);
function shuffle(){
 const arr=Array.from({length:n*n},(_,i)=>i);
 for(let i=arr.length-1;i>0;i--){
  const j=Math.floor(Math.random()*(i+1));[arr[i],arr[j]]=[arr[j],arr[i]]
 }
 return arr
}
function renderTiles(ids,canvas){
 const size=n*96,buffer=canvas?null:new Uint8Array(size*size*3);
 let ctx,image;
 if(canvas){
  canvas.width=canvas.height=size;ctx=canvas.getContext('2d');image=ctx.createImageData(size,size)
 }
 ids.forEach((tile,pos)=>{
  const src=mix[tile],flip=rotated.has(tile);
  for(let i=0;i<9216;i++){
   const at=flip?9215-i:i;
   const from=4*((Math.floor(src/n)*96+Math.floor(at/96))*size+src%n*96+at%96);
   if(canvas){
    const to=4*((Math.floor(pos/n)*96+Math.floor(i/96))*size+pos%n*96+i%96);
    for(let k=0;k<4;k++)image.data[to+k]=source[from+k]
   }else{
    const to=3*(pos*9216+i);
    for(let k=0;k<3;k++)buffer[to+k]=source[from+k]
   }
  }
 });
 if(canvas)ctx.putImageData(image,0,0);
 return buffer
}
function stop(){
 clearTimeout(timer);worker?.terminate();worker=null;ready=false;waiting=false
}
function fail(msg){
 stop();$('headline').textContent='Se pausó el reto';status(msg);$('again').disabled=false
}
function boot(){
 worker=new Worker('worker.js');
 worker.onerror=()=>fail('No cargó el motor. Revisa tu conexión e inténtalo otra vez.');
 worker.onmessage=({data})=>{
  if(data.type==='ready'){ready=true;if(waiting)run();return}
  if(data.type==='error'){fail(data.message);return}
  if(data.type!=='result'||!waiting)return;
  data.score=data.order?.reduce((sum,x,i)=>sum+Number(mix[x]===i&&!rotated.has(x)),0)??-1;
  results.push(data);
  $('headline').textContent='Armando… '+results.length+' de 3';
  if(results.length===3){clearTimeout(timer);waiting=false;replay()}
 }
}
function run(){
 clearTimeout(timer);$('headline').textContent='Armando…';$('rule').textContent='Cada programa tiene su turno. Enseguida verás la carrera.';
 const pixels=renderTiles(mix.map((_,i)=>i));
 timer=setTimeout(()=>fail('Esta mezcla tardó demasiado. Intenta con menos piezas.'),35000);
 worker.postMessage({pixels,n},[pixels.buffer])
}
function start(){
 ++round;waiting=true;results=[];mix=shuffle();
 rotated=new Set($('twist').checked?shuffle().slice(0,n*n/2):[]);
 $('studio').hidden=true;$('race').hidden=false;$('again').disabled=true;status('');
 $('round').textContent=n*n+' piezas · '+(rotated.size?rotated.size+' giradas':'sin giros');
 $('lanes').replaceChildren();
 for(const [id,[name,color]] of Object.entries(teams)){
  const lane=document.createElement('button');lane.id=id;lane.className='lane';lane.disabled=true;
  lane.style.setProperty('--team','var(--'+color+')');
  lane.innerHTML='<b>'+name+'</b><canvas></canvas><output>En espera</output>';
  $('lanes').append(lane);renderTiles(mix.map((_,i)=>i),lane.querySelector('canvas'));
  lane.onclick=()=>{
   const d=document.querySelector('dialog');d.querySelector('h3').textContent=name;
   d.querySelector('p').textContent=lane.querySelector('output').textContent;
   renderTiles(results.find(r=>r.id===id).order,d.querySelector('canvas'));d.showModal()
  }
 }
 scrollTo(0,0);
 if(ready)return run();
 $('headline').textContent='Preparando la pista…';
 $('rule').textContent='La primera vez descargamos Python y NumPy. Tu foto sigue aquí.';
 timer=setTimeout(()=>fail('No terminó la descarga. Revisa la conexión y vuelve a intentarlo.'),75000);
 try{boot()}catch{fail('Abre la página en un navegador actualizado.')}
}
function replay(){
 const current=round;
 results.sort((a,b)=>b.score-a.score||a.ms-b.ms);
 const top=results[0],limit=Math.max(1,...results.map(r=>r.ms));
 const duration=matchMedia('(prefers-reduced-motion: reduce)').matches?0:2300;
 $('headline').textContent='¡Van!';
 $('rule').textContent='Repetición a escala · tiempo real debajo de cada foto';
 for(const r of results){
  const lane=$(r.id),label=lane.querySelector('output');
  label.textContent='Armando…';lane.style.setProperty('--duration',duration*r.ms/limit+'ms');lane.classList.add('running');
  setTimeout(()=>{
   if(current!==round)return;
   lane.classList.remove('running');if(!r.order){label.textContent='Se atoró';return}
   renderTiles(r.order,lane.querySelector('canvas'));lane.disabled=false;
   label.textContent=r.score+'/'+n*n+' bien · '+(r.ms<1000?r.ms.toFixed(1)+' ms':(r.ms/1000).toFixed(2)+' s')
  },duration*r.ms/limit)
 }
 setTimeout(()=>{
  if(current!==round)return;
  const winners=results.filter(r=>r.score===top.score&&r.ms===top.ms);
  if(top.score>0)for(const r of winners)$(r.id).classList.add('won');
  $('headline').textContent=top.score<1?'Nadie se llevó la ronda':winners.length>1?'¡Empate!':'¡Ganó '+teams[top.id][0]+'!';
  $('rule').textContent=(rotated.size?'Solo podían mover piezas, no girarlas. ':'')+'Gana quien acierta más. El tiempo desempata. Toca una foto para ampliarla.';
  $('again').disabled=false
 },duration+60)
}
$('go').onclick=$('again').onclick=start;
$('back').onclick=()=>{++round;if(waiting)stop();$('race').hidden=true;$('studio').hidden=false;status('');scrollTo(0,0)};
choose();
