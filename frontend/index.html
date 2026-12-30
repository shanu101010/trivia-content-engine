<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box;margin:0;font-family:system-ui,sans-serif}
#game{height:660px;border-radius:32px;background:#ff5a0a;color:#fff;padding:22px;display:flex;flex-direction:column;gap:12px;overflow:hidden}
h1{font-size:3.6rem;line-height:.98;letter-spacing:-2px;margin-top:24px}
p{font-size:1.05rem;font-weight:600}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:auto}
button{padding:14px;border:0;border-radius:18px;background:#fff;color:#2b1204;font-size:1rem;font-weight:700;cursor:pointer;box-shadow:0 5px 0 #b33c00}
button:active:enabled{transform:translateY(4px);box-shadow:none}
.tile{height:112px;font-size:1.15rem}.tile span{display:block;font-size:2.2rem}
header{display:flex;justify-content:space-between;font-weight:800;font-size:1.1rem}
.time{height:10px;border-radius:9px;background:#b33c00;overflow:hidden}
.time i{display:block;height:100%;background:#fff}
#card{flex:1;background:#fff;color:#2b1204;border-radius:28px;padding:22px;display:grid;place-items:center;text-align:center;font-size:1.4rem;font-weight:800;line-height:1.35;touch-action:none;animation:in .35s}
.ok{background:#12a15e;color:#fff;animation:pop .3s}.no{background:#2b1204;color:#fff;animation:shake .3s}
.center{margin:auto;text-align:center}.center b{display:block;font-size:6rem}
.spin{width:70px;height:70px;border:9px solid #ffffff55;border-top-color:#fff;border-radius:50%;margin:0 auto 24px;animation:turn 1s linear infinite}
@keyframes in{from{opacity:0;transform:translateY(40px) rotate(4deg)}}
@keyframes pop{50%{transform:scale(1.04)}}
@keyframes shake{25%{transform:translateX(-9px)}75%{transform:translateX(9px)}}
@keyframes turn{to{transform:rotate(360deg)}}
</style></head><body><div id="game"></div><script>
const game=document.getElementById('game');
const send=(type,data={})=>parent.postMessage({isStreamlitMessage:true,type:'streamlit:'+type,...data},'*');
let qs=[],i,score,right,liked=[],disliked=[],topic,seen=null,timer;
function el(tag,cls,text,to=game){const e=document.createElement(tag);e.className=cls;e.textContent=text;to.appendChild(e);return e}
function start(t){
  topic=t;clearInterval(timer);game.innerHTML='';
  const c=el('div','center','');el('div','spin','',c);el('h2','','Cooking your '+t+' round',c);el('p','','Writing and checking. This can take a minute.',c);
  send('setComponentValue',{value:{id:Date.now(),topic:t,liked,disliked},dataType:'json'});
  liked=[];disliked=[];
}
function home(error){
  game.innerHTML='';el('h1','','Think fast. Swipe faster.');
  el('p','',error||'Pick a topic to start. You get 20 seconds a question.');
  const g=el('div','grid','');
  [['🏏','Cricket'],['🎬','Bollywood'],['♟️','Chess'],['🚀','Indian space programme']].forEach(([icon,name])=>{
    const b=el('button','tile','',g);el('span','',icon,b);b.append(name==='Indian space programme'?'Space':name);b.onclick=()=>start(name);
  });
}
function show(){
  clearInterval(timer);game.innerHTML='';
  if(i>=qs.length){
    const c=el('div','center','');el('h2','','Round done',c);el('b','',right+'/'+qs.length,c);el('p','',score+' points',c);
    el('button','','Play '+(topic==='Indian space programme'?'space':topic)+' again').onclick=()=>start(topic);
    el('button','','Change topic').onclick=()=>home();return;
  }
  const q=qs[i];let left=20,done=false,x=null;
  const h=el('header','','');el('span','','Question '+(i+1)+' of '+qs.length,h);const pts=el('span','','⭐ '+score,h);
  const fill=el('i','','',el('div','time',''));fill.style.width='100%';
  const card=el('div','',q.question);card.id='card';
  const opts=q.options.map(o=>{const b=el('button','',o);b.onclick=()=>answer(o,b);return b});
  const rate=el('div','grid','');rate.style.cssText='margin:0;visibility:hidden';
  el('button','','👎 Skip',rate).onclick=()=>next(false);el('button','','👍 More like this',rate).onclick=()=>next(true);
  function answer(o,b){
    done=true;clearInterval(timer);
    if(o===q.answer){right++;score+=100+Math.round(left)*5;pts.textContent='⭐ '+score}else if(b)b.className='no';
    opts.forEach(c=>{c.disabled=true;if(c.textContent===q.answer)c.className='ok'});
    rate.style.visibility='visible';
  }
  timer=setInterval(()=>{left-=.1;fill.style.width=left*5+'%';if(left<=0)answer(null)},100);
  card.onpointerdown=e=>{x=e.clientX;card.setPointerCapture(e.pointerId)};
  card.onpointermove=e=>{if(x!==null&&done){const d=e.clientX-x;card.style.transform=`translateX(${d}px) rotate(${d/18}deg)`}};
  card.onpointerup=e=>{const d=e.clientX-x;x=null;if(done&&Math.abs(d)>80)next(d>0);else card.style.transform=''};
}
function next(like){(like?liked:disliked).push(qs[i].question);i++;show()}
addEventListener('message',e=>{
  if(e.data.type!=='streamlit:render')return;
  const a=e.data.args;if(a.reply===seen)return;seen=a.reply;
  if(a.questions.length){qs=a.questions;i=score=right=0;show()}else home(a.error);
});
send('componentReady',{apiVersion:1});send('setFrameHeight',{height:670});
</script></body></html>
