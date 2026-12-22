// Plays games in the browser engine and prints every action and resulting state; parity.cpp replays them.
const fs=require('fs'),d=__dirname+'/';global.window={};
eval(fs.readFileSync(d+'data.part.js','utf8')+fs.readFileSync(d+'engine.part.js','utf8')+';global.T={newGame,apply,legal,aiPick,aiMull,score,DB,CARDS,fxText}');
const N=['us','uk','ru','cn'],ix=Object.fromEntries(T.CARDS.map((r,i)=>[r[0],i])),out=[];
const u=x=>x==null?0:x[0]==='H'?-1-+x[1]:+x.slice(1),pos=x=>x==='f'?-1:(x||0);
const ln=a=>a.map(e=>e.hq?'H':[u(e.u),ix[e.id],e.owner,e.a,e.d,e.md,+!!e.dep,+!!e.mv,e.at,e.pin,+!!e.smoke].join(',')).join(' ');
const act=a=>[['mull','deploy','play','move','attack','end'].indexOf(a.t),a.p,u(a.h),u(a.u),u(a.tgt),pos(a.pos)].join(',');
const dump=S=>[S.seed,S.turn,S.act,{mull:0,play:1,over:2}[S.ph],S.fo??-1,S.win??-1,S.uid,ln(S.front),...S.pl.map(P=>[P.kr,P.mk,P.hq,P.fat,P.deck.map(x=>ix[x]).join(' '),P.hand.map(c=>u(c.h)+':'+ix[c.id]).join(' '),P.cms.map(x=>ix[x]).join(' '),ln(P.sup)].join(';')),[0,1].map(p=>T.score(S,p).toFixed(6)).join(' '),T.legal(S,S.act).map(act).join(' '),S.log[S.log.length-1]].join('|');
T.CARDS.forEach(r=>out.push('T '+T.fxText(T.DB[r[0]])));
let seed=99;const R=n=>{seed=(Math.imul(seed,1103515245)+12345)>>>0;return Math.floor(seed/4294967296*n)};
for(let g=0;g<400;g++){const a=R(4),b=R(4),f=R(2),s=R(2**31),S=T.newGame(N[a],N[b],f,s);out.push(`G ${a} ${b} ${f} ${s}`,'S '+dump(S));
 for(const p of[0,1]){const hs=T.aiMull(S,p);T.apply(S,{t:'mull',p,hs});out.push(`M ${p} ${hs.map(u).join(' ')}`,'S '+dump(S))}
 for(let n=0;S.ph==='play'&&n<600;n++){const L=T.legal(S,S.act);let x=g%2?T.aiPick(S,S.act):(L.length&&R(6)?L[R(L.length)]:null);x=x||{t:'end',p:S.act};if(!T.apply(S,x))throw 'illegal';out.push('A '+act(x),'S '+dump(S))}}
process.stdout.write(out.join('\n')+'\n');
