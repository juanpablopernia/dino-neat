const $=id=>document.getElementById(id);
let latest=null, pending=false, rosterKey="";
const fmt=n=>Number(n||0).toLocaleString("es-CL",{maximumFractionDigits:1});
const colors={green:"#57e3bd",violet:"#ae9afc",yellow:"#ffd580",muted:"#90a8bc",red:"#ff8585"};
function controls(v){fetch("/control",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(v)}).catch(console.error)}
$("pause").onclick=()=>{if(latest)controls({paused:!latest.paused})};
$("speed").onchange=e=>controls({speed:Number(e.target.value)});
function context(id){let c=$(id),x=c.getContext("2d");x.clearRect(0,0,c.width,c.height);return [x,c.width,c.height]}
function arena(s){
 const [c,w,h]=context("arena"),scale=1.3,ground=222,origin=120;
 c.fillStyle="#112d3c";c.fillRect(0,0,w,h);
 c.fillStyle="#163a49";c.beginPath();c.moveTo(0,ground);for(let x=0;x<=w;x+=100)c.lineTo(x,ground-35-Math.sin(x/120)*26);c.lineTo(w,ground);c.fill();
 c.fillStyle="#173e3b";c.fillRect(0,ground,w,h-ground);c.strokeStyle="#428d83";c.beginPath();c.moveTo(0,ground);c.lineTo(w,ground);c.stroke();
 c.strokeStyle="#2b625e";for(let x=-(s.distance*.7%65);x<w;x+=65){c.beginPath();c.moveTo(x,ground+36);c.lineTo(x+24,ground+36);c.stroke()}
 for(const o of s.obstacles){let x=origin+o.x*scale,y=ground-(140-o.y)*scale,ow=o.w*scale,oh=o.h*scale;if(o.kind==="rock"){c.fillStyle="#e3a979";c.beginPath();c.moveTo(x,y+oh);c.lineTo(x+ow*.12,y+oh*.2);c.lineTo(x+ow*.55,y);c.lineTo(x+ow*.93,y+oh*.23);c.lineTo(x+ow,y+oh);c.closePath();c.fill();}else{c.fillStyle="#eeaf6a";c.beginPath();c.moveTo(x,y+oh*.55);c.lineTo(x+ow*.26,y);c.lineTo(x+ow*.5,y+oh*.3);c.lineTo(x+ow*.76,y);c.lineTo(x+ow,y+oh*.55);c.lineTo(x+ow*.5,y+oh);c.closePath();c.fill()}}
 const living=s.agents.filter(a=>a.alive).sort((a,b)=>Number(a.id===s.leader)-Number(b.id===s.leader));
 for(const a of living){let dx=a.id===s.leader?0:((a.id%9)-4)*1.6,x=origin+dx,y=ground-(140-a.y)*scale,aw=a.w*scale,ah=a.h*scale;c.globalAlpha=a.id===s.leader?1:.33;c.fillStyle=a.id===s.leader?colors.yellow:a.action===2?colors.violet:colors.green;c.beginPath();c.moveTo(x-12,y+ah*.65);c.lineTo(x+4,y+ah*.4);c.lineTo(x+aw*.55,y+ah*.35);c.lineTo(x+aw*.7,y+ah*.06);c.lineTo(x+aw,y+ah*.05);c.lineTo(x+aw,y+ah*.45);c.lineTo(x+aw*.72,y+ah*.48);c.lineTo(x+aw*.57,y+ah*.84);c.lineTo(x+aw*.6,y+ah);c.lineTo(x+aw*.38,y+ah);c.lineTo(x+aw*.35,y+ah*.75);c.lineTo(x+aw*.2,y+ah*.9);c.closePath();c.fill();c.fillStyle="#102029";c.fillRect(x+aw*.85,y+ah*.18,3,3)}
 c.globalAlpha=1;c.fillStyle=colors.muted;c.font="13px system-ui";c.fillText("VELOCIDAD "+fmt(s.speed)+" · "+living.length+" AGENTES EN LA MISMA PISTA",18,25);
 c.fillStyle=colors.yellow;c.fillText("LÍDER #"+s.leader,origin-13,ground+21)
}
function network(s){
 const [c,w,h]=context("network");if(!s.network)return;
 const p={},ids=[-1,-2,-3,-4,-5,-6,-7],names=["Distancia","Velocidad","Ancho","Altura","Pos. obst.","Pos. agente","Vel. vertical"],hidden=s.network.nodes.filter(n=>n.id>=3);
 ids.forEach((id,i)=>p[id]=[115,22+i*42]);[0,1,2].forEach((id,i)=>p[id]=[w-110,55+i*90]);hidden.forEach((n,i)=>p[n.id]=[w*.5+(i%3-1)*30,18+(Math.floor(i/3)+.5)*(h-36)/Math.max(1,Math.ceil(hidden.length/3))]);
 for(const l of s.network.links){if(!p[l.from]||!p[l.to])continue;c.strokeStyle=l.weight>=0?colors.green:colors.red;c.globalAlpha=.22+Math.min(.65,Math.abs(l.weight)/8);c.lineWidth=.7+Math.min(3,Math.abs(l.weight)/4);c.beginPath();c.moveTo(...p[l.from]);c.lineTo(...p[l.to]);c.stroke()}
 c.globalAlpha=1;c.font="12px system-ui";c.textBaseline="middle";
 for(const [id,[x,y]] of Object.entries(p)){c.fillStyle=Number(id)<0?"#52a7db":Number(id)<3?colors.green:colors.violet;c.beginPath();c.arc(x,y,7,0,Math.PI*2);c.fill();c.fillStyle="#c3d6e4";if(Number(id)<0)c.fillText(names[-Number(id)-1],8,y);else if(Number(id)<3)c.fillText(["Correr","Saltar","Agacharse"][Number(id)],x+13,y)}
 $("leader").textContent="Genoma #"+s.leader+" · "+hidden.length+" ocultas · "+s.network.links.length+" conexiones"
}
function history(s){const [c,w,h]=context("history"),a=s.history||[];if(!a.length){c.fillStyle=colors.muted;c.font="14px system-ui";c.fillText("Esperando la primera generación completa…",30,h/2);return}
 let max=Math.max(1,...a.map(x=>x.record)),left=50,bottom=h-30,width=w-left-20,height=h-50;c.font="11px system-ui";c.fillStyle=colors.muted;c.strokeStyle="#2b4252";for(let i=0;i<=4;i++){let y=bottom-height*i/4;c.fillText(fmt(max*i/4),6,y+3);c.beginPath();c.moveTo(left,y);c.lineTo(w-15,y);c.stroke()}
 for(const [key,color] of [["avg",colors.violet],["best",colors.green],["record",colors.yellow]]){c.strokeStyle=color;c.lineWidth=2;c.beginPath();a.forEach((x,i)=>{let xx=left+width*i/Math.max(1,a.length-1),yy=bottom-height*x[key]/max;i?c.lineTo(xx,yy):c.moveTo(xx,yy);if(a.length===1)c.lineTo(xx+3,yy)});c.stroke()}
 c.fillText("Gen "+a[0].gen,left,h-9);c.textAlign="right";c.fillText("Gen "+a.at(-1).gen,w-14,h-9);c.textAlign="left"
}
async function poll(){if(pending)return;pending=true;try{let res=await fetch("/state",{cache:"no-store"}),s=await res.json();latest=s;$("status").textContent=s.paused?"En pausa":s.status;$("pause").textContent=s.paused?"Reanudar":"Pausar";if(document.activeElement!==$("speed"))$("speed").value=s.pace;if(!s.agents)return;$("gen").textContent=s.generation;$("ancestry").textContent=s.ancestry?"Origen V2: "+s.ancestry+" generaciones":"";$("alive").textContent=s.alive+" / "+s.total;$("survival").style.width=(100*s.alive/s.total)+"%";$("points").textContent=fmt(s.score);$("record").textContent=fmt(s.record);$("episode").textContent="Partida "+s.episode+" de "+s.episodes;$("species").textContent=s.species?"Especies: "+s.species:"";$("step").textContent="Paso "+s.step+" / "+s.max_steps+" · "+fmt(s.step*.05)+" s simulados";arena(s);network(s);history(s);let key=s.agents.map(a=>a.id+":"+a.alive+":"+a.action).join(",")+s.leader;if(key!==rosterKey){rosterKey=key;$("roster").innerHTML=s.agents.map((a,i)=>'<div class="agent '+(!a.alive?'dead':a.id===s.leader?'leader':a.action===2?'duck':'')+'" title="Agente '+a.id+' · '+a.score+' pts">'+(i+1)+'</div>').join("")}}catch(e){$("status").textContent="Sin conexión"}finally{pending=false}}
poll();setInterval(poll,100);
