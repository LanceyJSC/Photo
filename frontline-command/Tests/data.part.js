/* ---------- data ---------- */
const NAT={
 us:{n:'United States',s:'USA',hq:'US Forward Command',sig:'Abrams, F-35A, HIMARS, Apache',pic:'us_abrams'},
 uk:{n:'United Kingdom',s:'UK',hq:'UK Joint Headquarters',sig:'Challenger 2, Typhoon, SAS, M270',pic:'uk_chally'},
 ru:{n:'Russia',s:'Russia',hq:'Russian Field Command',sig:'T-90M, Su-57, TOS-1A, Ka-52',pic:'ru_t90'},
 cn:{n:'China',s:'China',hq:'PLA Theater Command',sig:'Type 99A, J-20, H-6K, Z-10',pic:'cn_type99'}
};
const TY={inf:'Infantry',tank:'Tank',art:'Artillery',ftr:'Fighter',bmb:'Bomber',ord:'Order',cm:'Countermeasure'};
const KW={blitz:['Blitz','Can move or attack on the turn it is deployed.'],fury:['Fury','Can attack twice each turn.'],guard:['Guard','Units next to it, and your HQ if it is adjacent, can\'t be attacked by infantry, tanks or fighters.'],ha:['Heavy Armor','Takes this much less damage from units.'],smoke:['Smokescreen','Can\'t be targeted until it moves or attacks.'],ambush:['Ambush','When attacked, it strikes first. If the attacker is destroyed, it takes no damage.'],shock:['Shock','Takes no retaliation damage when it attacks.'],para:['Airborne','Can be deployed straight into the frontline if the enemy does not hold it.']};
// id, nation, type, name, cost, operation cost, attack, defense, keywords, effect, art, copies, short name
const CARDS=[
['us1','us','inf','Army Infantry Squad',1,1,1,2,'','','us_inf',4,'Infantry'],
['us2','us','inf','Marine Rifle Squad',2,1,1,3,'guard','','us_marines',3,'Marines'],
['us3','us','inf','75th Ranger Regiment',2,1,2,2,'blitz','','us_rangers',2,'Rangers'],
['us4','us','inf','82nd Airborne',3,1,2,3,'para','','us_82nd',3,'82nd Airborne'],
['us5','us','inf','Javelin Team',3,1,2,2,'','dmgTank:3','us_javelin',3,'Javelin'],
['us6','us','inf','Delta Force',4,1,3,3,'smoke ambush','','us_delta',1,'Delta Force'],
['us7','us','tank','M2A3 Bradley',3,1,3,3,'','buff:1','us_bradley',3,'Bradley'],
['us8','us','tank','M1A2 Abrams',6,2,5,7,'ha1','','us_abrams',2,'Abrams'],
['us9','us','art','M109A7 Paladin',3,1,2,4,'','','us_paladin',3,'Paladin'],
['us10','us','art','M142 HIMARS',5,2,4,3,'','','us_himars',2,'HIMARS'],
['us11','us','ftr','F-16C Fighting Falcon',3,1,3,3,'','','us_f16',3,'F-16C'],
['us12','us','ftr','F-35A Lightning II',6,2,4,4,'smoke','','us_f35',2,'F-35A'],
['us13','us','bmb','AH-64E Apache',5,2,4,3,'','','apache',2,'Apache'],
['us14','us','bmb','MQ-9 Reaper',3,1,2,2,'smoke','draw:1','us_reaper',1,'Reaper'],
['us15','us','bmb','B-1B Lancer',7,3,6,4,'','','us_b1b',1,'B-1B'],
['us16','us','ord','Tomahawk Strike',4,0,0,0,'','dmgAny:4','us_tomahawk',2,'Tomahawk'],
['us17','us','ord','Rapid Deployment',2,0,0,0,'','draw:2','us_rapid',1,'Rapid Deploy'],
['us18','us','cm','Patriot Battery',2,0,0,0,'','cmAir:4','us_patriot',2,'Patriot'],
['uk1','uk','inf','Rifles Section',1,1,1,2,'','','uk_inf',4,'Rifles'],
['uk2','uk','inf','Grenadier Guards',2,1,1,3,'guard','','uk_guards',2,'Grenadiers'],
['uk3','uk','inf','Royal Marines Commando',2,1,2,2,'blitz','','uk_commando',2,'Commando'],
['uk4','uk','inf','Parachute Regiment',3,1,2,3,'para','','uk_paras',3,'Paras'],
['uk5','uk','inf','NLAW Team',2,1,1,2,'','dmgTank:2','uk_nlaw',2,'NLAW'],
['uk6','uk','inf','SAS Patrol',4,1,3,3,'smoke shock','','uk_sas',2,'SAS'],
['uk7','uk','tank','Warrior IFV',3,1,2,4,'','buff:1','uk_warrior',3,'Warrior'],
['uk8','uk','tank','Ajax',4,1,3,4,'blitz','','uk_ajax',2,'Ajax'],
['uk9','uk','tank','Challenger 2',6,2,4,7,'ha2','','uk_chally',2,'Challenger 2'],
['uk10','uk','art','AS-90',3,1,2,2,'','pin:1','uk_as90',3,'AS-90'],
['uk11','uk','art','M270 MLRS',5,2,3,3,'','dmgUnit:2','uk_m270',2,'M270'],
['uk12','uk','ftr','Typhoon FGR4',4,1,3,3,'','','uk_typhoon',3,'Typhoon'],
['uk13','uk','ftr','F-35B Lightning II',6,2,4,4,'smoke','','uk_f35b',1,'F-35B'],
['uk14','uk','bmb','Apache AH-64E',5,2,4,3,'','','apache',2,'Apache'],
['uk15','uk','ord','Storm Shadow',4,0,0,0,'','dmgAny:4','uk_storm',2,'Storm Shadow'],
['uk16','uk','ord','Logistics Resupply',2,0,0,0,'','draw:2','uk_resupply',2,'Resupply'],
['uk17','uk','ord','Fortify HQ',3,0,0,0,'','hq:5','uk_fort',1,'Fortify HQ'],
['uk18','uk','cm','Sky Sabre',2,0,0,0,'','cmAir:4','uk_skysabre',2,'Sky Sabre'],
['ru1','ru','inf','Motor Rifle Squad',1,1,1,2,'','','ru_inf',4,'Motor Rifles'],
['ru2','ru','inf','Naval Infantry',2,1,1,3,'guard','','ru_naval',3,'Naval Infantry'],
['ru3','ru','inf','VDV Paratroopers',3,1,2,3,'para','','ru_vdv',3,'VDV'],
['ru4','ru','inf','Kornet ATGM Team',3,1,2,2,'','dmgTank:3','ru_kornet',3,'Kornet'],
['ru5','ru','inf','Spetsnaz',3,1,3,2,'smoke ambush','','ru_spetsnaz',2,'Spetsnaz'],
['ru6','ru','tank','BMP-3',3,1,3,3,'','','ru_bmp3',3,'BMP-3'],
['ru7','ru','tank','T-90M Proryv',5,2,4,5,'ha1','','ru_t90',3,'T-90M'],
['ru8','ru','tank','T-14 Armata',7,2,6,7,'ha2','','ru_t14',1,'T-14 Armata'],
['ru9','ru','art','2S19 Msta-S',3,1,2,3,'','pin:1','ru_msta',3,'Msta-S'],
['ru10','ru','art','TOS-1A',6,2,3,3,'','aoeFront:2','ru_tos',1,'TOS-1A'],
['ru11','ru','ftr','Su-35S Flanker',4,1,3,4,'','','ru_su35',3,'Su-35S'],
['ru12','ru','ftr','Su-57 Felon',6,2,4,4,'fury','','ru_su57',1,'Su-57'],
['ru13','ru','bmb','Ka-52 Alligator',5,2,4,3,'','','ru_ka52',2,'Ka-52'],
['ru14','ru','bmb','Lancet Drone',2,1,2,1,'','dmgUnit:1','ru_lancet',2,'Lancet'],
['ru15','ru','ord','Iskander-M Strike',5,0,0,0,'','dmgAny:5','ru_iskander',2,'Iskander'],
['ru16','ru','ord','Rocket Barrage',3,0,0,0,'','aoeFront:2','ru_barrage',1,'Barrage'],
['ru17','ru','cm','S-400 Triumf',2,0,0,0,'','cmAir:4','ru_s400',2,'S-400'],
['ru18','ru','cm','Minefield',2,0,0,0,'','cmMine:3','ru_mines',1,'Minefield'],
['cn1','cn','inf','PLA Infantry Squad',1,1,1,3,'','','cn_inf',4,'PLA Infantry'],
['cn2','cn','inf','PLA Marine Corps',2,1,1,3,'guard','','cn_marines',3,'PLA Marines'],
['cn3','cn','inf','Airborne Corps',3,1,2,3,'para','','cn_airborne',2,'Airborne'],
['cn4','cn','inf','HJ-12 ATGM Team',3,1,2,2,'','dmgTank:3','cn_hj12',3,'HJ-12'],
['cn5','cn','inf','PLA Special Operations',3,1,2,2,'smoke ambush','','cn_snow',2,'Special Ops'],
['cn6','cn','tank','ZBD-04A',3,1,3,3,'','buff:1','cn_zbd04',3,'ZBD-04A'],
['cn7','cn','tank','Type 15 Light Tank',4,1,3,4,'blitz','','cn_type15',2,'Type 15'],
['cn8','cn','tank','Type 99A',6,2,5,7,'ha1','','cn_type99',2,'Type 99A'],
['cn9','cn','art','PLZ-05 Howitzer',3,1,2,3,'','pin:1','cn_pcl181',3,'PLZ-05'],
['cn10','cn','art','PHL-16',6,2,4,4,'','dmgUnit:2','cn_phl16',1,'PHL-16'],
['cn11','cn','ftr','J-10C',3,1,3,4,'','','cn_j10',3,'J-10C'],
['cn12','cn','ftr','J-20 Mighty Dragon',6,2,4,4,'smoke','','cn_j20',2,'J-20'],
['cn13','cn','bmb','Z-10 Attack Helicopter',5,2,4,3,'','','cn_z10',2,'Z-10'],
['cn14','cn','bmb','Wing Loong II',3,1,2,2,'smoke','','cn_wingloong',2,'Wing Loong'],
['cn15','cn','bmb','H-6K',7,3,6,4,'','','cn_h6k',1,'H-6K'],
['cn16','cn','ord','Rocket Force Strike',4,0,0,0,'','dmgAny:4','cn_rocket',2,'Rocket Force'],
['cn17','cn','ord','Mass Mobilisation',2,0,0,0,'','summon:2','cn_mobilise',1,'Mobilise'],
['cn18','cn','cm','HQ-9 Battery',2,0,0,0,'','cmAir:4','cn_hq9',2,'HQ-9'],
['cnT','cn','inf','PLA Reservists',1,1,1,1,'','','cn_inf',0,'Reservists']
];
const DB={};
for(const r of CARDS){const[id,nat,t,n,c,o,a,d,kw,fx,art,cp,s]=r;const k={};for(const w of kw.split(' ').filter(Boolean)){const m=/^ha(\d)$/.exec(w);if(m)k.ha=+m[1];else k[w]=1}const[f,v]=fx?fx.split(':'):[null,'0'];DB[id]={id,nat,t,n,c,o,a,d,k,f,v:+v,art,cp,s}}
const UNIT=new Set(['inf','tank','art','ftr','bmb']);
const AIR=new Set(['ftr','bmb']);
const MAXK=12,HAND=9,SUP=5,FRONT=5,CMS=2,HQD=20;

function fxText(A){const s=fxText0(A);return s?s[0].toUpperCase()+s.slice(1):s}
function fxText0(A){const v=A.v,pre=UNIT.has(A.t)?'Deploy: ':'';switch(A.f){
 case'dmgTank':return pre+`deal ${v} damage to an enemy tank.`;
 case'dmgUnit':return pre+`deal ${v} damage to an enemy unit.`;
 case'dmgAny':return pre+`deal ${v} damage to an enemy unit or HQ.`;
 case'aoeFront':return pre+`deal ${v} damage to every enemy unit in the frontline.`;
 case'draw':return pre+(v>1?`draw ${v} cards.`:'draw a card.');
 case'pin':return pre+'pin an enemy unit. It can\'t move or attack on its next turn.';
 case'buff':return pre+`give a friendly unit +${v} attack and +${v} defense.`;
 case'summon':return `Deploy ${v} PLA Reservists (1 attack, 1 defense) to your support line.`;
 case'hq':return `Give your HQ +${v} defense.`;
 case'cmAir':return `Hidden. When an enemy fighter or bomber attacks, deal ${v} damage to it first.`;
 case'cmMine':return `Hidden. When an enemy unit enters the frontline, deal ${v} damage to it.`}return ''}
function kwText(A){return Object.keys(A.k).map(k=>k==='ha'?`Heavy Armor ${A.k.ha}`:KW[k][0])}



