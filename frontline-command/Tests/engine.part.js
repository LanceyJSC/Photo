/* ---------- engine (pure state + serialisable actions, ready for multiplayer) ---------- */
function rnd(S){let t=S.seed=(S.seed+0x6D2B79F5)|0;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);return((t^(t>>>14))>>>0)/4294967296}
function shuf(S,a){for(let i=a.length-1;i>0;i--){const j=Math.floor(rnd(S)*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function lg(S,m){if(S.sim)return;S.log.push(m);if(S.log.length>120)S.log.shift()}
function pn(S,p){return NAT[S.pl[p].nat].s}
function C(e){return DB[e.id]}
function newGame(n0,n1,first,seed){
 const S={v:1,seed:seed|0,turn:0,act:first,first,ph:'mull',front:[],fo:null,pl:[],log:[],win:null,uid:1};
 [n0,n1].forEach((nat,p)=>{const deck=[];for(const r of CARDS)if(r[1]===nat)for(let i=0;i<r[11];i++)deck.push(r[0]);shuf(S,deck);S.pl.push({nat,deck,hand:[],sup:[{u:'H'+p,hq:1,owner:p}],cms:[],kr:0,mk:0,hq:HQD,fat:0,mul:0})});
 S.pl.forEach((P,p)=>{for(let i=0;i<(p===first?4:5);i++)draw(S,p)});
 lg(S,`${pn(S,first)} goes first. ${pn(S,1-first)} starts with an extra card.`);
 return S}
function over(S,w){if(S.win===null){S.win=w;S.ph='over'}}
function draw(S,p){const P=S.pl[p];if(!P.deck.length){P.fat++;P.hq-=P.fat;lg(S,`${pn(S,p)} is out of cards: HQ takes ${P.fat} damage.`);if(P.hq<=0)over(S,1-p);return}const id=P.deck.pop();if(P.hand.length>=HAND){lg(S,`${pn(S,p)}'s hand is full: ${DB[id].n} is discarded.`);return}P.hand.push({h:'c'+S.uid++,id})}
function units(S,p){return[...S.pl[p].sup.filter(e=>!e.hq),...(S.fo===p?S.front:[])]}
function allU(S){return[...S.pl[0].sup,...S.pl[1].sup,...S.front].filter(e=>!e.hq)}
function find(S,u){for(const[line,arr]of[['s0',S.pl[0].sup],['s1',S.pl[1].sup],['f',S.front]]){const i=arr.findIndex(e=>e.u===u);if(i>=0)return{e:arr[i],arr,i,line}}return null}
function ready(S,e){return !e.hq&&e.owner===S.act&&S.ph==='play'&&!e.pin&&(!e.dep||!!C(e).k.blitz)}
const TGT=new Set(['dmgTank','dmgUnit','dmgAny','pin','buff']);
function mkUnit(S,A,p){return{u:'u'+S.uid++,id:A.id,owner:p,a:A.a,d:A.d,md:A.d,dep:1,mv:0,at:0,pin:0,smoke:!!A.k.smoke}}
function canMove(S,e){const A=C(e),p=e.owner,P=S.pl[p];if(!ready(S,e)||(A.t!=='inf'&&A.t!=='tank'))return false;if(!P.sup.includes(e)||e.mv)return false;if(A.t==='inf'&&e.at)return false;return S.fo!==1-p&&S.front.length<FRONT&&P.kr>=A.o}
function guarded(S,x){const L=find(S,x.u);if(!L)return false;return[L.arr[L.i-1],L.arr[L.i+1]].some(n=>n&&!n.hq&&n.owner===x.owner&&C(n).k.guard)}
function atkTargets(S,e){const A=C(e),p=e.owner,q=1-p,L=find(S,e.u);let c=[];
 if(A.t==='inf'||A.t==='tank'){if(L.line==='s'+p){if(S.fo===q)c=S.front.slice()}else if(L.line==='f')c=S.pl[q].sup.slice()}
 else c=[...S.pl[q].sup,...(S.fo===q?S.front:[])];
 c=c.filter(x=>x.hq||!x.smoke);
 if(A.t!=='art'&&A.t!=='bmb')c=c.filter(x=>!guarded(S,x));
 if(A.t==='bmb'){const sup=S.pl[q].sup;if(sup.some(x=>!x.hq&&C(x).t==='ftr'))c=c.filter(x=>!sup.includes(x)||(!x.hq&&C(x).t==='ftr'))}
 return c}
function maxAtk(e){return C(e).k.fury?2:1}
function canAttack(S,e){const A=C(e);if(!ready(S,e)||e.a<=0||e.at>=maxAtk(e))return false;if(A.t==='inf'&&e.mv)return false;if(S.pl[e.owner].kr<A.o)return false;return atkTargets(S,e).length>0}
function fxTargets(S,p,A){const q=1-p,en=units(S,q).filter(x=>!x.smoke);switch(A.f){case'dmgTank':return en.filter(x=>C(x).t==='tank');case'dmgUnit':return en;case'dmgAny':return[...en,S.pl[q].sup.find(x=>x.hq)];case'pin':return en.filter(x=>!x.pin);case'buff':return units(S,p)}return null}
function deployPos(S,p,A){const r=[],P=S.pl[p];if(P.sup.length<SUP)for(let i=0;i<=P.sup.length;i++)r.push(i);if(A.k.para&&S.fo!==1-p&&S.front.length<FRONT)r.push('f');return r}
function canPlay(S,p,hc){if(S.ph!=='play'||S.act!==p)return false;const A=DB[hc.id],P=S.pl[p];if(P.kr<A.c)return false;if(UNIT.has(A.t))return deployPos(S,p,A).length>0;if(A.t==='cm')return P.cms.length<CMS;if(TGT.has(A.f))return fxTargets(S,p,A).length>0;if(A.f==='summon')return P.sup.length<SUP;return true}
function whyNot(S,p,hc){const A=DB[hc.id],P=S.pl[p];if(P.kr<A.c)return `You need ${A.c} Kredits for ${A.n}.`;if(UNIT.has(A.t))return 'Your support line is full.';if(A.t==='cm')return `You can only have ${CMS} countermeasures set.`;return A.f==='summon'?'Your support line is full.':'There is no valid target.'}
function hit(S,e,n,fromUnit,ev){const h=fromUnit?(C(e).k.ha||0):0;const d=Math.max(0,n-h);e.d-=d;ev.push({k:'dmg',u:e.u,n:d})}
function hqDmg(S,q,n,ev){S.pl[q].hq-=n;ev.push({k:'dmg',u:'H'+q,n});if(S.pl[q].hq<=0){lg(S,`${pn(S,q)} HQ destroyed.`);over(S,1-q)}}
function clean(S,ev){for(const arr of[S.pl[0].sup,S.pl[1].sup,S.front])for(let i=arr.length-1;i>=0;i--){const e=arr[i];if(!e.hq&&e.d<=0){ev.push({k:'die',u:e.u});lg(S,`${C(e).n} destroyed.`);arr.splice(i,1)}}if(!S.front.length)S.fo=null}
function cm(S,q,f,e,ev){if(S.sim)return;const P=S.pl[q];const i=P.cms.findIndex(id=>DB[id].f===f);if(i<0)return;const id=P.cms.splice(i,1)[0];lg(S,`Countermeasure: ${DB[id].n} hits ${C(e).n} for ${DB[id].v}.`);ev.push({k:'cm',p:q,id});hit(S,e,DB[id].v,0,ev)}
function fx(S,p,A,T,ev){const q=1-p;switch(A.f){
 case'dmgTank':case'dmgUnit':case'dmgAny':if(T){if(T.hq)hqDmg(S,q,A.v,ev);else hit(S,T,A.v,0,ev)}break;
 case'aoeFront':if(S.fo===q)for(const x of S.front.slice())hit(S,x,A.v,0,ev);break;
 case'draw':for(let i=0;i<A.v;i++)draw(S,p);break;
 case'hq':S.pl[p].hq+=A.v;ev.push({k:'heal',u:'H'+p,n:A.v});break;
 case'pin':if(T){T.pin=1;ev.push({k:'pin',u:T.u});lg(S,`${C(T).n} is pinned.`)}break;
 case'buff':if(T){T.a+=A.v;T.d+=A.v;T.md+=A.v;ev.push({k:'buff',u:T.u,n:A.v})}break;
 case'summon':{const P=S.pl[p],tk=DB[P.nat==='cn'?'cnT':'cnT'];for(let i=0;i<A.v&&P.sup.length<SUP;i++){const e=mkUnit(S,tk,p);P.sup.push(e);ev.push({k:'deploy',u:e.u})}lg(S,`${pn(S,p)} calls up reserves.`);break}}}
function start(S){const p=S.act,P=S.pl[p];S.turn++;P.mk=Math.min(MAXK,P.mk+1);P.kr=P.mk;for(const e of allU(S))if(e.owner===p){e.dep=0;e.mv=0;e.at=0;if(e.pin===2)e.pin=0;else if(e.pin===1)e.pin=2}lg(S,`Turn ${Math.ceil(S.turn/2)}: ${pn(S,p)}.`);if(S.turn>1)draw(S,p)}
function apply(S,a){const ev=[],p=a.p,q=1-p,P=S.pl[p];if(!P)return null;
 if(a.t==='mull'){if(S.ph!=='mull'||P.mul)return null;const hs=new Set(a.hs||[]);const keep=[],back=[];for(const c of P.hand)(hs.has(c.h)?back:keep).push(c);P.hand=keep;for(const c of back)P.deck.push(c.id);shuf(S,P.deck);for(let i=0;i<back.length;i++)draw(S,p);P.mul=1;if(back.length)lg(S,`${pn(S,p)} replaced ${back.length} card${back.length>1?'s':''}.`);if(S.pl.every(x=>x.mul)){S.ph='play';start(S);ev.push({k:'turn',p:S.act})}return ev}
 if(S.ph!=='play'||S.act!==p)return null;
 if(a.t==='end'){lg(S,`${pn(S,p)} ends the turn.`);S.act=q;start(S);ev.push({k:'turn',p:q});return ev}
 if(a.t==='deploy'||a.t==='play'){const hi=P.hand.findIndex(c=>c.h===a.h);if(hi<0)return null;const hc=P.hand[hi],A=DB[hc.id];if(!canPlay(S,p,hc))return null;
  const isU=UNIT.has(A.t);if(isU!==(a.t==='deploy'))return null;if(isU&&!deployPos(S,p,A).includes(a.pos))return null;
  const tg=fxTargets(S,p,A);let T=null;if(tg&&tg.length){T=tg.find(x=>x.u===a.tgt);if(!T)return null}
  P.kr-=A.c;P.hand.splice(hi,1);
  if(isU){const e=mkUnit(S,A,p);
   if(a.pos==='f'){S.front.push(e);S.fo=p}else P.sup.splice(a.pos,0,e);
   lg(S,`${pn(S,p)} deploys ${A.n}${a.pos==='f'?' straight into the frontline':''}.`);ev.push({k:'deploy',u:e.u});
   fx(S,p,A,T,ev);if(a.pos==='f')cm(S,q,'cmMine',e,ev)}
  else if(A.t==='cm'){P.cms.push(A.id);lg(S,`${pn(S,p)} sets a countermeasure.`);ev.push({k:'set',p})}
  else{lg(S,`${pn(S,p)} plays ${A.n}.`);ev.push({k:'order',p,id:A.id});fx(S,p,A,T,ev)}
  clean(S,ev);return ev}
 if(a.t==='move'){const L=find(S,a.u);if(!L||L.e.owner!==p||!canMove(S,L.e))return null;const e=L.e,A=C(e);P.kr-=A.o;L.arr.splice(L.i,1);S.front.push(e);S.fo=p;e.mv=1;e.smoke=false;lg(S,`${pn(S,p)} moves ${A.n} into the frontline.`);ev.push({k:'move',u:e.u});cm(S,q,'cmMine',e,ev);clean(S,ev);return ev}
 if(a.t==='attack'){const L=find(S,a.u);if(!L||L.e.owner!==p||!canAttack(S,L.e))return null;const e=L.e,A=C(e);const T=atkTargets(S,e).find(x=>x.u===a.tgt);if(!T)return null;
  P.kr-=A.o;e.at++;e.smoke=false;ev.push({k:'atk',u:e.u,t:T.u});
  lg(S,`${A.n} attacks ${T.hq?pn(S,q)+' HQ':C(T).n}.`);
  if(AIR.has(A.t)){cm(S,q,'cmAir',e,ev);if(e.d<=0){clean(S,ev);return ev}}
  if(T.hq)hqDmg(S,q,e.a,ev);
  else{const B=C(T);const ret=A.t!=='art'&&!(A.t==='bmb'&&B.t!=='ftr')&&B.t!=='bmb'&&!A.k.shock&&T.a>0;const ta=T.a,ea=e.a;
   if(ret&&B.k.ambush){lg(S,`Ambush! ${B.n} fires first.`);hit(S,e,ta,1,ev);if(e.d>0)hit(S,T,ea,1,ev)}
   else{hit(S,T,ea,1,ev);if(ret)hit(S,e,ta,1,ev)}}
  clean(S,ev);return ev}
 return null}
function legal(S,p){const r=[];if(S.ph!=='play'||S.act!==p)return r;const P=S.pl[p];
 for(const hc of P.hand){if(!canPlay(S,p,hc))continue;const A=DB[hc.id];const tg=fxTargets(S,p,A);const ts=tg&&tg.length?tg.map(x=>x.u):[null];
  if(UNIT.has(A.t)){for(const pos of deployPos(S,p,A))for(const t of ts)r.push({t:'deploy',p,h:hc.h,pos,tgt:t})}
  else for(const t of ts)r.push({t:'play',p,h:hc.h,tgt:t})}
 for(const e of[...P.sup,...S.front]){if(e.hq||e.owner!==p)continue;if(canMove(S,e))r.push({t:'move',p,u:e.u});if(canAttack(S,e))for(const x of atkTargets(S,e))r.push({t:'attack',p,u:e.u,tgt:x.u})}
 return r}

/* ---------- computer opponent ---------- */
function uv(S,e){const A=C(e);return (e.pin?-e.a*.6:0)+1+e.a*1.1+e.d*0.9+(A.k.ha||0)*1.2+(A.k.guard?1:0)+(e.smoke?1:0)+(A.k.fury?e.a*.5:0)+(S.front.includes(e)?.6:0)}
function score(S,p){if(S.win===p)return 1e4;if(S.win===1-p)return -1e4;let s=0;for(const side of[p,1-p]){const P=S.pl[side];let v=6*Math.sqrt(Math.max(P.hq,0))+P.hand.length+P.cms.length*2;for(const e of units(S,side))v+=uv(S,e);if(S.fo===side)v+=1.5;s+=side===p?v:-v}return s}
function aiPick(S,p){const base=score(S,p);let best=null,bs=base+0.3;for(const a of legal(S,p)){const c=structuredClone(S);c.sim=1;if(!apply(c,a))continue;const v=score(c,p)+Math.random()*.25;if(v>bs){bs=v;best=a}}return best}
function aiMull(S,p){return S.pl[p].hand.filter(c=>DB[c.id].c>=5).map(c=>c.h)}
window.FC={newGame,apply,legal,aiPick,aiMull,score,DB,CARDS};

