// Explainer diagrams for the Ripper documentary, drawn on aged paper in ink with one red accent.
// Each takes absolute time T plus the narration times it should build on.
import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import { AMBER, CREAM, INK, MONO, PAPER, RED, SANS, SERIF, ease, fade, lerp, ramp } from './engine';

const PaperBg: React.FC<{ children: React.ReactNode; dark?: boolean }> = ({ children, dark }) => (
  <AbsoluteFill style={{ background: dark ? 'radial-gradient(ellipse at 50% 40%, #2a221b 0%, #120e0b 100%)' : `radial-gradient(ellipse at 50% 40%, #f3ead6 0%, ${PAPER} 60%, #d9cbb0 100%)`, color: dark ? CREAM : INK }}>
    {children}
  </AbsoluteFill>
);
const Title: React.FC<{ text: string; sub?: string; a?: number; dark?: boolean }> = ({ text, sub, a = 1, dark }) => (
  <div style={{ position: 'absolute', left: 0, right: 0, top: 130, textAlign: 'center', opacity: ease(a), color: dark ? CREAM : INK }}>
    <div style={{ fontFamily: SERIF, fontSize: 132, fontWeight: 600 }}>{text}</div>
    {sub ? <div style={{ fontFamily: SANS, fontSize: 54, marginTop: 10, opacity: 0.7 }}>{sub}</div> : null}
  </div>
);
const appear = (T: number, t0: number, d = 0.6) => ease(ramp(T, t0, d));

// ---------------------------------------------------------------- the ten weeks
export const TenWeeks: React.FC<{ T: number; ts: number[]; tBr: number; title?: boolean }> = ({ T, ts, tBr, title = true }) => {
  const days = [30, 38, 59, 59, 99]; // days after 1 Aug: 31 Aug, 8 Sep, 30 Sep, 30 Sep, 9 Nov
  const names = ['Mary Ann Nichols', 'Annie Chapman', 'Elizabeth Stride', 'Catherine Eddowes', 'Mary Jane Kelly'];
  const dates = ['31 Aug', '8 Sep', '30 Sep', '30 Sep', '9 Nov'];
  const X = (d: number) => 360 + (d / 106) * 3120;
  const Y = 1150;
  const months = [['AUG', 0], ['SEP', 31], ['OCT', 61], ['NOV', 92]] as const;
  return (
    <PaperBg>
      {title ? <Title text="Autumn 1888" sub="Five murders in about ten weeks" a={appear(T, ts[0] - 1.5)} /> : null}
      <svg width={3840} height={2160} style={{ position: 'absolute' }}>
        <line x1={X(0)} x2={X(106)} y1={Y} y2={Y} stroke={INK} strokeWidth={10} />
        {months.map(([m, d]) => (
          <g key={m}>
            <line x1={X(d)} x2={X(d)} y1={Y - 30} y2={Y + 30} stroke={INK} strokeWidth={8} />
            <text x={X(d) + 20} y={Y + 110} fontFamily={SANS} fontWeight={700} fontSize={64} fill={INK} opacity={0.75}>{m}</text>
          </g>
        ))}
        {Array.from({ length: 107 }, (_, d) => d).filter((d) => d % 7 === 3).map((d) => <line key={d} x1={X(d)} x2={X(d)} y1={Y - 14} y2={Y + 14} stroke={INK} strokeWidth={4} opacity={0.5} />)}
        {days.map((d, i) => {
          const a = appear(T, ts[i]);
          const up = i % 2 === 0;
          const yy = up ? Y - 300 - (i === 2 ? 0 : 0) : Y + 300;
          const xx = i === 3 ? X(d) + 0 : X(d);
          return a > 0 ? (
            <g key={i} opacity={a}>
              <line x1={xx} x2={xx} y1={Y} y2={yy + (up ? 60 : -60)} stroke={RED} strokeWidth={6} />
              <circle cx={X(d)} cy={Y} r={30} fill={RED} stroke={CREAM} strokeWidth={8} />
            </g>
          ) : null;
        })}
        {tBr > 0 && T > tBr ? (
          <g opacity={appear(T, tBr)}>
            <path d={`M${X(30)},${Y + 520} L${X(30)},${Y + 560} L${X(99)},${Y + 560} L${X(99)},${Y + 520}`} stroke={INK} strokeWidth={8} fill="none" />
            <text x={(X(30) + X(99)) / 2} y={Y + 660} textAnchor="middle" fontFamily={SERIF} fontStyle="italic" fontSize={96} fill={INK}>about ten weeks</text>
          </g>
        ) : null}
      </svg>
      {days.map((d, i) => {
        const a = appear(T, ts[i]);
        const up = i % 2 === 0;
        const dx = i === 2 ? -260 : i === 3 ? 260 : 0;
        return a > 0 ? (
          <div key={i} style={{ position: 'absolute', left: X(d) + dx, top: up ? Y - 300 : Y + 300, transform: `translate(-50%, ${up ? '-100%' : '0'})`, opacity: a, textAlign: 'center', fontFamily: SANS, whiteSpace: 'nowrap' }}>
            <div style={{ fontSize: 62, fontWeight: 800 }}>{names[i]}</div>
            <div style={{ fontSize: 50, fontWeight: 600, color: RED }}>{dates[i]}</div>
          </div>
        ) : null;
      })}
    </PaperBg>
  );
};

// ---------------------------------------------------------------- lodging houses: numbers, prices, and what happened if you couldn't pay
export const Lodging: React.FC<{ T: number; tHouses: number; tPeople: number; tSingle: number; tDouble: number; tDaily: number; tPay: number; tWork: number; tStones: number; tStreets: number }> = (p) => {
  const { T } = p;
  const stage2 = T >= p.tSingle - 0.4, stage3 = T >= p.tPay - 0.4;
  const big = (v: string, label: string, a: number, x: number) => (
    <div style={{ position: 'absolute', left: x, top: 700, width: 1500, textAlign: 'center', opacity: a, transform: `translateY(${(1 - a) * 30}px)` }}>
      <div style={{ fontFamily: SERIF, fontSize: 330, fontWeight: 600, lineHeight: 1 }}>{v}</div>
      <div style={{ fontFamily: SANS, fontSize: 70, fontWeight: 600, marginTop: 20 }}>{label}</div>
    </div>
  );
  if (!stage2) {
    return (
      <PaperBg>
        <Title text="Common lodging houses" sub="Whitechapel, police count, 1888" a={appear(T, p.tHouses - 1)} />
        {big('233', 'lodging houses', appear(T, p.tHouses), 320)}
        {big('8,530', 'people sleeping in them', appear(T, p.tPeople), 2020)}
      </PaperBg>
    );
  }
  if (!stage3) {
    const bed = (x: number, label: string, price: string, n: number, a: number) => (
      <div style={{ position: 'absolute', left: x, top: 560, width: 1300, textAlign: 'center', opacity: a }}>
        <svg width={900} height={420} viewBox="0 0 900 420">
          <rect x={60} y={200} width={780} height={110} fill="#c9b48e" stroke={INK} strokeWidth={10} />
          <rect x={60} y={150} width={180} height={60} rx={18} fill={CREAM} stroke={INK} strokeWidth={8} />
          {n > 1 ? <rect x={250} y={150} width={180} height={60} rx={18} fill={CREAM} stroke={INK} strokeWidth={8} /> : null}
          <line x1={80} x2={80} y1={310} y2={390} stroke={INK} strokeWidth={14} />
          <line x1={820} x2={820} y1={310} y2={390} stroke={INK} strokeWidth={14} />
          <line x1={60} x2={60} y1={120} y2={310} stroke={INK} strokeWidth={14} />
        </svg>
        <div style={{ fontFamily: SANS, fontSize: 76, fontWeight: 700 }}>{label}</div>
        <div style={{ fontFamily: SERIF, fontSize: 200, fontWeight: 600, color: RED, lineHeight: 1.1 }}>{price}</div>
      </div>
    );
    return (
      <PaperBg>
        <Title text="The price of a bed" sub="paid every night, in advance" a={1} />
        {bed(400, 'Single bed', '4d', 1, appear(T, p.tSingle))}
        {bed(2140, 'Double bed', '8d', 2, appear(T, p.tDouble))}
        <div style={{ position: 'absolute', left: 0, right: 0, top: 1660, textAlign: 'center', fontFamily: SERIF, fontStyle: 'italic', fontSize: 100, opacity: appear(T, p.tDaily) }}>
          Every single day, the money had to be found again.
        </div>
        <div style={{ position: 'absolute', left: 0, right: 0, top: 1830, textAlign: 'center', fontFamily: SANS, fontSize: 48, opacity: 0.6 * appear(T, p.tSingle) }}>4d = fourpence, in old pence</div>
      </PaperBg>
    );
  }
  // stage 3: no money, two choices
  const box = (x: number, y: number, w: number, a: number, head: string, lines: string[], accent = INK) => (
    <div style={{ position: 'absolute', left: x, top: y, width: w, opacity: a, transform: `translateY(${(1 - a) * 30}px)`, background: 'rgba(255,250,238,0.7)', border: `8px solid ${accent}`, padding: '44px 60px' }}>
      <div style={{ fontFamily: SANS, fontSize: 70, fontWeight: 800, color: accent }}>{head}</div>
      {lines.map((l, i) => <div key={i} style={{ fontFamily: SANS, fontSize: 56, fontWeight: 500, marginTop: 18 }}>{l}</div>)}
    </div>
  );
  return (
    <PaperBg>
      <Title text="No fourpence for a bed?" a={1} />
      <svg width={3840} height={2160} style={{ position: 'absolute' }}>
        <path d="M1920,430 L1920,520 L1100,520 L1100,600" stroke={INK} strokeWidth={10} fill="none" opacity={appear(T, p.tWork)} />
        <path d="M1920,520 L2760,520 L2760,600" stroke={INK} strokeWidth={10} fill="none" opacity={appear(T, p.tStreets)} />
      </svg>
      {box(300, 640, 1640, appear(T, p.tWork), 'The workhouse casual ward', ['A bath, bread and gruel,', 'and a hard bed for the night'])}
      {box(300, 1180, 1640, appear(T, p.tStones), 'Next morning: work to pay', ['Break stones, or pick oakum.', 'No leaving until the work was done.'], RED)}
      {box(2100, 640, 1340, appear(T, p.tStreets), 'Or walk the streets', ['Keep moving until dawn,', 'then try again for 4d'])}
    </PaperBg>
  );
};

// ---------------------------------------------------------------- a constable's watch: 15 minutes round the beat
export const Clock: React.FC<{ x: number; y: number; r: number; min: number; label?: string; a?: number }> = ({ x, y, r, min, label, a = 1 }) => {
  const ang = (min / 60) * 2 * Math.PI - Math.PI / 2;
  const hang = ((1 + min / 60) / 12) * 2 * Math.PI - Math.PI / 2;
  return (
    <div style={{ position: 'absolute', left: x - r, top: y - r, opacity: ease(a) }}>
      <svg width={r * 2} height={r * 2 + (label ? 120 : 0)} style={{ overflow: 'visible' }}>
        <circle cx={r} cy={r} r={r - 6} fill={CREAM} stroke={INK} strokeWidth={12} />
        {Array.from({ length: 12 }, (_, i) => { const q = (i / 12) * 2 * Math.PI; return <line key={i} x1={r + Math.cos(q) * r * 0.78} y1={r + Math.sin(q) * r * 0.78} x2={r + Math.cos(q) * r * 0.9} y2={r + Math.sin(q) * r * 0.9} stroke={INK} strokeWidth={8} />; })}
        <path d={`M${r},${r} L${r + Math.cos(-Math.PI / 2) * r * 0.86},${r + Math.sin(-Math.PI / 2) * r * 0.86} A${r * 0.86},${r * 0.86} 0 ${min > 30 ? 1 : 0} 1 ${r + Math.cos(ang) * r * 0.86},${r + Math.sin(ang) * r * 0.86} Z`} fill={RED} opacity={0.28} />
        <line x1={r} y1={r} x2={r + Math.cos(hang) * r * 0.45} y2={r + Math.sin(hang) * r * 0.45} stroke={INK} strokeWidth={16} strokeLinecap="round" />
        <line x1={r} y1={r} x2={r + Math.cos(ang) * r * 0.72} y2={r + Math.sin(ang) * r * 0.72} stroke={RED} strokeWidth={10} strokeLinecap="round" />
        <circle cx={r} cy={r} r={14} fill={INK} />
      </svg>
      {label ? <div style={{ textAlign: 'center', fontFamily: SANS, fontSize: 56, fontWeight: 800, color: INK, marginTop: -100, background: 'rgba(246,239,224,0.9)', padding: '6px 10px' }}>{label}</div> : null}
    </div>
  );
};

// ---------------------------------------------------------------- the night of 30 September, minute by minute
export const NightLog: React.FC<{ T: number; rows: { t: number; time: string; text: string; hot?: boolean }[]; x?: number; w?: number; y?: number }> = ({ T, rows, x = 2480, w = 1220, y = 170 }) => (
  <div style={{ position: 'absolute', left: x, top: y, width: w, background: 'rgba(20,16,12,0.9)', color: CREAM, padding: '50px 60px', boxShadow: '0 30px 80px rgba(0,0,0,0.5)' }}>
    <div style={{ fontFamily: SANS, fontSize: 46, letterSpacing: 8, fontWeight: 700, color: AMBER, marginBottom: 26 }}>30 SEPTEMBER 1888</div>
    {rows.map((r, i) => {
      const a = appear(T, r.t);
      return (
        <div key={i} style={{ display: 'flex', gap: 40, marginTop: 26, opacity: a > 0 ? 0.35 + 0.65 * a : 0.18 }}>
          <div style={{ fontFamily: MONO, fontSize: 64, fontWeight: 700, width: 230, color: r.hot ? '#ff8a7a' : AMBER }}>{r.time}</div>
          <div style={{ fontFamily: SANS, fontSize: 52, fontWeight: 600, lineHeight: 1.2, flex: 1 }}>{r.text}</div>
        </div>
      );
    })}
  </div>
);

// ---------------------------------------------------------------- the size of the inquiry: one dot = 10 people
export const Inquiry: React.FC<{ T: number; t1: number; t2: number; t3: number }> = ({ T, t1, t2, t3 }) => {
  const rows = [
    { n: 200, label: 'More than 2,000', sub: 'interviewed', t: t1, c: INK },
    { n: 30, label: 'Over 300', sub: 'investigated', t: t2, c: '#7a4b2a' },
    { n: 8, label: 'About 80', sub: 'held', t: t3, c: RED },
  ];
  return (
    <PaperBg>
      <Title text="The house-to-house inquiry" sub="One dot = 10 people" a={appear(T, t1 - 4)} />
      {rows.map((r, i) => {
        const a = ramp(T, r.t, 1.4);
        const shown = Math.round(r.n * ease(a));
        return (
          <div key={i} style={{ position: 'absolute', left: 280, top: 560 + i * 470, opacity: a > 0 ? 1 : 0 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 80 }}>
              <div style={{ width: 860 }}>
                <div style={{ fontFamily: SERIF, fontSize: 130, fontWeight: 600, color: r.c, lineHeight: 1 }}>{r.label}</div>
                <div style={{ fontFamily: SANS, fontSize: 64, fontWeight: 600 }}>{r.sub}</div>
              </div>
              <svg width={2400} height={300}>
                {Array.from({ length: shown }, (_, k) => <circle key={k} cx={20 + (k % 50) * 47} cy={30 + Math.floor(k / 50) * 60} r={17} fill={r.c} />)}
              </svg>
            </div>
          </div>
        );
      })}
    </PaperBg>
  );
};

// ---------------------------------------------------------------- what the police didn't have
export const Tools: React.FC<{ T: number; tAll: number; marks: { t: number; year: number; label: string; sub: string }[] }> = ({ T, tAll, marks }) => {
  const X = (y: number) => 380 + ((y - 1880) / 110) * 3080;
  const Y = 1180;
  return (
    <PaperBg>
      <Title text="What detectives didn't have in 1888" a={appear(T, tAll - 0.5)} />
      <svg width={3840} height={2160} style={{ position: 'absolute' }}>
        <line x1={X(1880)} x2={X(1990)} y1={Y} y2={Y} stroke={INK} strokeWidth={10} />
        {[1880, 1900, 1920, 1940, 1960, 1980].map((y) => (
          <g key={y}><line x1={X(y)} x2={X(y)} y1={Y - 26} y2={Y + 26} stroke={INK} strokeWidth={7} /><text x={X(y)} y={Y + 100} textAnchor="middle" fontFamily={SANS} fontWeight={600} fontSize={52} fill={INK} opacity={0.6}>{y}</text></g>
        ))}
        <rect x={X(1888) - 12} y={Y - 280} width={24} height={280} fill={RED} opacity={appear(T, tAll)} />
      </svg>
      <div style={{ position: 'absolute', left: X(1888), top: Y - 380, transform: 'translateX(-50%)', fontFamily: SANS, fontSize: 64, fontWeight: 800, color: RED, opacity: appear(T, tAll), whiteSpace: 'nowrap' }}>1888</div>
      {marks.map((m, i) => {
        const a = appear(T, m.t);
        const up = i % 2 === 1;
        return (
          <div key={i} style={{ position: 'absolute', left: X(m.year), top: up ? Y - 120 : Y + 170, transform: `translate(-50%, ${up ? '-100%' : '0'})`, opacity: a, textAlign: 'center', whiteSpace: 'nowrap' }}>
            <div style={{ fontFamily: SERIF, fontSize: 84, fontWeight: 600 }}>{m.label}</div>
            <div style={{ fontFamily: SANS, fontSize: 50, fontWeight: 600, color: RED }}>{m.sub}</div>
          </div>
        );
      })}
    </PaperBg>
  );
};

// ---------------------------------------------------------------- witness statements
export const Statement: React.FC<{ a: number; x: number; who: string; where: string; when: string; lines: string[]; photo?: string; photoCredit?: string; T: number; tLines: number[] }> = ({ a, x, who, where, when, lines, photo, T, tLines }) => (
  <div style={{ position: 'absolute', left: x, top: 300, width: 1560, opacity: ease(a), transform: `translateY(${(1 - ease(a)) * 40}px)`, background: '#f7f0df', color: INK, padding: '70px 80px 80px', boxShadow: '0 30px 80px rgba(0,0,0,0.5)' }}>
    <div style={{ display: 'flex', gap: 60, alignItems: 'flex-start' }}>
      {photo ? <Img src={staticFile(photo)} style={{ width: 330, height: 400, objectFit: 'cover', filter: 'grayscale(1) contrast(1.1)', border: `8px solid ${INK}` }} /> : null}
      <div>
        <div style={{ fontFamily: SANS, fontSize: 44, fontWeight: 700, letterSpacing: 6, color: RED }}>WITNESS</div>
        <div style={{ fontFamily: SERIF, fontSize: 104, fontWeight: 600, lineHeight: 1.05 }}>{who}</div>
        <div style={{ fontFamily: SANS, fontSize: 50, fontWeight: 600, marginTop: 12 }}>{where}</div>
        <div style={{ fontFamily: SANS, fontSize: 50, fontWeight: 500, opacity: 0.7 }}>{when}</div>
      </div>
    </div>
    <div style={{ height: 6, background: INK, opacity: 0.25, margin: '50px 0 30px' }} />
    <div style={{ fontFamily: SANS, fontSize: 44, fontWeight: 700, letterSpacing: 5, opacity: 0.6 }}>THE MAN THEY DESCRIBED</div>
    {lines.map((l, i) => <div key={i} style={{ fontFamily: MONO, fontSize: 84, fontWeight: 700, marginTop: 26, opacity: ease(ramp(T, tLines[i] ?? 0, 0.5)) }}>— {l}</div>)}
  </div>
);

// ---------------------------------------------------------------- a suspect file
export const SuspectFile: React.FC<{ T: number; t0: number; name: string; role: string; photo?: string; noPhoto?: string; docCrop?: { src: string; iw: number; ih: number; x: number; y: number; w: number; h: number; label: string }; fors: string[]; againsts: string[]; tFor: number; tAgainst: number; verdict: string; tVerdict: number }> = (p) => {
  const { T } = p;
  const a = appear(T, p.t0, 0.7);
  return (
    <AbsoluteFill style={{ background: 'radial-gradient(ellipse at 50% 40%, #2b241d 0%, #110d0a 100%)' }}>
      <div style={{ position: 'absolute', left: 260, top: 200, width: 3320, height: 1600, background: '#f4ecd9', color: INK, boxShadow: '0 40px 100px rgba(0,0,0,0.6)', opacity: a, transform: `translateY(${(1 - a) * 40}px)` }}>
        {p.docCrop ? (() => { const d = p.docCrop; const k = 740 / d.w;
          const top = Math.min(0, Math.max(860 - d.ih * k, -d.y * k + (860 - d.h * k) / 2));
          const r0 = top + d.y * k, r1 = r0 + d.h * k; return (
          <div style={{ position: 'absolute', left: 100, top: 110, width: 760, height: 980, background: '#1d1916', border: `10px solid ${INK}`, overflow: 'hidden' }}>
            <Img src={staticFile(d.src)} style={{ position: 'absolute', width: d.iw * k, maxWidth: 'none', left: -d.x * k, top, filter: 'contrast(1.1)' }} />
            <div style={{ position: 'absolute', left: 0, right: 0, top: 0, height: Math.max(0, r0), background: 'rgba(20,16,12,0.62)' }} />
            <div style={{ position: 'absolute', left: 0, right: 0, top: r1, height: Math.max(0, 860 - r1), background: 'rgba(20,16,12,0.62)' }} />
            <div style={{ position: 'absolute', left: 6, right: 6, top: r0, height: r1 - r0, border: `6px solid ${AMBER}` }} />
            <div style={{ position: 'absolute', left: 0, right: 0, bottom: 0, height: 120, background: '#1d1916', color: CREAM, fontFamily: SANS, fontSize: 40, fontWeight: 600, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>{d.label}</div>
          </div>); })() : null}
        {!p.docCrop && (p.photo || p.noPhoto) ? <div style={{ position: 'absolute', left: 100, top: 110, width: 760, height: 980, background: '#ddd2bb', border: `10px solid ${INK}`, overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          {p.photo ? <Img src={staticFile(p.photo)} style={{ width: '100%', height: '100%', objectFit: 'cover', objectPosition: '50% 20%', filter: 'grayscale(1) contrast(1.08)' }} /> : <div style={{ fontFamily: SANS, fontSize: 56, fontWeight: 600, textAlign: 'center', opacity: 0.6, padding: 60 }}>{p.noPhoto}</div>}
        </div> : null}
        <div style={{ position: 'absolute', left: p.photo || p.noPhoto || p.docCrop ? 980 : 140, top: 110, right: 100 }}>
          <div style={{ fontFamily: SANS, fontSize: 46, fontWeight: 700, letterSpacing: 8, color: RED }}>SUSPECT</div>
          <div style={{ fontFamily: SERIF, fontSize: 150, fontWeight: 600, lineHeight: 1 }}>{p.name}</div>
          <div style={{ fontFamily: SANS, fontSize: 60, fontWeight: 600, marginTop: 14, opacity: 0.75 }}>{p.role}</div>
          <div style={{ display: 'flex', gap: 80, marginTop: 90 }}>
            <div style={{ flex: 1, opacity: appear(T, p.tFor) }}>
              <div style={{ fontFamily: SANS, fontSize: 56, fontWeight: 800, letterSpacing: 4, borderBottom: `6px solid ${INK}`, paddingBottom: 12 }}>WHY HE WAS NAMED</div>
              {p.fors.map((f, i) => <div key={i} style={{ fontFamily: SANS, fontSize: 56, fontWeight: 500, marginTop: 30, lineHeight: 1.25 }}>{f}</div>)}
            </div>
            <div style={{ flex: 1, opacity: appear(T, p.tAgainst) }}>
              <div style={{ fontFamily: SANS, fontSize: 56, fontWeight: 800, letterSpacing: 4, borderBottom: `6px solid ${RED}`, color: RED, paddingBottom: 12 }}>THE PROBLEM</div>
              {p.againsts.map((f, i) => <div key={i} style={{ fontFamily: SANS, fontSize: 56, fontWeight: 500, marginTop: 30, lineHeight: 1.25 }}>{f}</div>)}
            </div>
          </div>
        </div>
        <div style={{ position: 'absolute', right: 140, bottom: 110, fontFamily: SANS, fontWeight: 800, fontSize: 92, color: RED, border: `10px solid ${RED}`, padding: '10px 40px', transform: `rotate(-6deg) scale(${lerp(1.4, 1, appear(T, p.tVerdict, 0.3))})`, opacity: appear(T, p.tVerdict, 0.3) }}>{p.verdict}</div>
      </div>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- mitochondrial DNA: passed down the female line
export const MtDNA: React.FC<{ T: number; tTree: number; tLine: number; tLive: number; tCmp1: number; tCmp2: number; tMatch: number }> = (p) => {
  const { T } = p;
  // four generations; mothers pass the same mtDNA (red) to every child; fathers don't pass theirs on
  type N = { x: number; y: number; f: boolean; red: boolean; g: number };
  const nodes: N[] = [
    { x: 1700, y: 420, f: true, red: true, g: 0 }, { x: 2140, y: 420, f: false, red: false, g: 0 },
    { x: 1260, y: 820, f: true, red: true, g: 1 }, { x: 1920, y: 820, f: false, red: true, g: 1 }, { x: 2580, y: 820, f: true, red: true, g: 1 },
    { x: 860, y: 1220, f: true, red: true, g: 2 }, { x: 1460, y: 1220, f: false, red: true, g: 2 }, { x: 2380, y: 1220, f: false, red: true, g: 2 }, { x: 2900, y: 1220, f: true, red: true, g: 2 },
    { x: 860, y: 1620, f: true, red: true, g: 3 }, { x: 1460, y: 1620, f: false, red: false, g: 3 }, { x: 2900, y: 1620, f: false, red: true, g: 3 },
  ];
  const edges: [number, number, boolean][] = [[0, 2, true], [0, 3, true], [0, 4, true], [2, 5, true], [2, 6, true], [4, 7, true], [4, 8, true], [5, 9, true], [6, 10, false], [8, 11, true]];
  const gA = (g: number) => appear(T, p.tTree + g * 0.7);
  const lineA = appear(T, p.tLine, 1.2);
  return (
    <PaperBg>
      <div style={{ position: 'absolute', left: 140, top: 140, width: 1000 }}>
        <div style={{ fontFamily: SERIF, fontSize: 110, fontWeight: 600, lineHeight: 1 }}>Mitochondrial DNA</div>
        <div style={{ fontFamily: SANS, fontSize: 54, fontWeight: 500, marginTop: 24, lineHeight: 1.3 }}>A mother passes it to all her children. Only daughters pass it on again.</div>
      </div>
      <svg width={3840} height={2160} style={{ position: 'absolute' }}>
        {edges.map(([a, b, red], i) => {
          const A = nodes[a], B = nodes[b];
          const op = gA(B.g);
          return <path key={i} d={`M${A.x},${A.y + 60} L${A.x},${(A.y + B.y) / 2} L${B.x},${(A.y + B.y) / 2} L${B.x},${B.y - 60}`} fill="none" stroke={red && lineA > 0 ? RED : INK} strokeWidth={red && lineA > 0 ? 12 : 7} opacity={op * (red ? 1 : 0.5)} />;
        })}
        {nodes.map((n, i) => {
          const op = gA(n.g);
          const fill = n.red && lineA > 0 ? RED : '#bfae90';
          return n.f
            ? <circle key={i} cx={n.x} cy={n.y} r={60} fill={fill} stroke={INK} strokeWidth={8} opacity={op} />
            : <rect key={i} x={n.x - 56} y={n.y - 56} width={112} height={112} fill={fill} stroke={INK} strokeWidth={8} opacity={op} />;
        })}
      </svg>
      <div style={{ position: 'absolute', left: 140, top: 1820, display: 'flex', gap: 80, fontFamily: SANS, fontSize: 50, fontWeight: 600, opacity: gA(0) }}>
        <span>● woman</span><span>■ man</span><span style={{ color: RED, opacity: lineA }}>red = the same mitochondrial DNA</span>
      </div>
      <div style={{ position: 'absolute', left: 3000, top: 1700, fontFamily: SANS, fontSize: 56, fontWeight: 800, color: RED, opacity: appear(T, p.tLive), whiteSpace: 'nowrap' }}>a living relative</div>
      {T > p.tCmp1 - 0.5 ? (
        <div style={{ position: 'absolute', left: 140, top: 700, width: 640, fontFamily: SANS, opacity: appear(T, p.tCmp1) }}>
          <div style={{ background: '#f7f0df', border: `8px solid ${INK}`, padding: '40px 46px', fontSize: 52, fontWeight: 600, lineHeight: 1.3 }}>
            Shawl sample 1<br />vs a descendant of <b>Eddowes</b>
            <div style={{ marginTop: 30, opacity: appear(T, p.tCmp2) }}>Shawl sample 2<br />vs a descendant of <b>Kosminski's sister</b></div>
            <div style={{ marginTop: 34, color: RED, fontWeight: 800, fontSize: 64, opacity: appear(T, p.tMatch) }}>"Both matched"</div>
          </div>
        </div>
      ) : null}
    </PaperBg>
  );
};

// ---------------------------------------------------------------- three problems
export const Problems: React.FC<{ T: number; t0: number; ts: number[]; tOpen: number }> = ({ T, t0, ts, tOpen }) => {
  const items = [
    ['No paper trail', 'No record links the shawl to Eddowes or to Mitre Square.'],
    ['Handled for over a century', 'Many people touched it over the years, so DNA on it could come from anyone.'],
    ['Not unique', 'Many unrelated people share the same mitochondrial type. A match can\'t point to one man.'],
  ];
  return (
    <PaperBg>
      <Title text="Three big problems" a={appear(T, t0)} />
      {items.map(([h, b], i) => {
        const a = appear(T, ts[i]);
        return (
          <div key={i} style={{ position: 'absolute', left: 240 + i * 1140, top: 520, width: 1000, height: 1100, opacity: a, transform: `translateY(${(1 - a) * 40}px)`, background: '#f7f0df', border: `8px solid ${INK}`, padding: 70, boxShadow: '0 20px 50px rgba(0,0,0,0.2)' }}>
            <div style={{ fontFamily: SERIF, fontSize: 220, fontWeight: 600, color: RED, lineHeight: 1 }}>{i + 1}</div>
            <div style={{ fontFamily: SANS, fontSize: 80, fontWeight: 800, marginTop: 30, lineHeight: 1.1 }}>{h}</div>
            <div style={{ fontFamily: SANS, fontSize: 58, fontWeight: 500, marginTop: 40, lineHeight: 1.3 }}>{b}</div>
          </div>
        );
      })}
      <div style={{ position: 'absolute', left: 0, right: 0, top: 1760, textAlign: 'center', fontFamily: SERIF, fontStyle: 'italic', fontSize: 120, color: RED, opacity: appear(T, tOpen) }}>The case is still open.</div>
    </PaperBg>
  );
};

// ---------------------------------------------------------------- the women, remembered
export const Names: React.FC<{ T: number; ts: number[]; tOut?: number; title?: string }> = ({ T, ts, title }) => {
  const names = [['Mary Ann Nichols', '1845 – 1888'], ['Annie Chapman', '1840 – 1888'], ['Elizabeth Stride', '1843 – 1888'], ['Catherine Eddowes', '1842 – 1888'], ['Mary Jane Kelly', 'c. 1863 – 1888']];
  return (
    <PaperBg dark>
      {title ? <div style={{ position: 'absolute', left: 0, right: 0, top: 220, textAlign: 'center', fontFamily: SANS, fontSize: 52, letterSpacing: 16, fontWeight: 600, color: AMBER, opacity: appear(T, ts[0] - 0.8) }}>{title}</div> : null}
      {names.map(([n, d], i) => {
        const a = appear(T, ts[i], 0.9);
        return (
          <div key={i} style={{ position: 'absolute', left: 0, right: 0, top: 440 + i * 300, textAlign: 'center', opacity: a }}>
            <span style={{ fontFamily: SERIF, fontSize: 150, fontWeight: 500 }}>{n}</span>
            <span style={{ fontFamily: SANS, fontSize: 54, fontWeight: 500, opacity: 0.6, marginLeft: 50 }}>{d}</span>
          </div>
        );
      })}
    </PaperBg>
  );
};

// ---------------------------------------------------------------- a fact card (for the shawl, the memo, the legacy)
export const FactCard: React.FC<{ T: number; t0: number; kicker: string; title: string; rows: { t: number; text: string }[]; dark?: boolean }> = ({ T, t0, kicker, title, rows, dark = true }) => (
  <PaperBg dark={dark}>
    <div style={{ position: 'absolute', left: 300, top: 300, width: 3240, opacity: appear(T, t0) }}>
      <div style={{ fontFamily: SANS, fontSize: 52, letterSpacing: 14, fontWeight: 700, color: AMBER }}>{kicker}</div>
      <div style={{ fontFamily: SERIF, fontSize: 170, fontWeight: 500, lineHeight: 1.05, marginTop: 20 }}>{title}</div>
      <div style={{ height: 6, width: 600, background: AMBER, margin: '60px 0 40px' }} />
      {rows.map((r, i) => <div key={i} style={{ fontFamily: SANS, fontSize: 70, fontWeight: 500, marginTop: 34, opacity: appear(T, r.t), transform: `translateX(${(1 - appear(T, r.t)) * -30}px)` }}>{r.text}</div>)}
    </div>
  </PaperBg>
);
export { fade };

// ---------------------------------------------------------------- a short life card for each of the five women
export const Profile: React.FC<{ T: number; t0: number; name: string; dates: string; facts: { t: number; text: string }[] }> = ({ T, t0, name, dates, facts }) => {
  const a = appear(T, t0, 0.8);
  return (
    <PaperBg dark>
      <div style={{ position: 'absolute', left: 300, top: 360, width: 1500, opacity: a }}>
        <div style={{ fontFamily: SANS, fontSize: 50, letterSpacing: 14, fontWeight: 700, color: AMBER }}>REMEMBERED</div>
        <div style={{ fontFamily: SERIF, fontSize: 190, fontWeight: 500, lineHeight: 1.02, marginTop: 26 }}>{name}</div>
        <div style={{ fontFamily: SANS, fontSize: 64, fontWeight: 500, marginTop: 30, opacity: 0.7 }}>{dates}</div>
      </div>
      <div style={{ position: 'absolute', left: 1980, top: 300, width: 5, height: 1500, background: AMBER, opacity: 0.6 * a }} />
      <div style={{ position: 'absolute', left: 2140, top: 420, width: 1450 }}>
        {facts.map((f, i) => {
          const b = appear(T, f.t);
          return <div key={i} style={{ fontFamily: SERIF, fontSize: 92, lineHeight: 1.15, marginBottom: 64, opacity: b, transform: `translateX(${(1 - b) * 30}px)` }}>{f.text}</div>;
        })}
      </div>
    </PaperBg>
  );
};

// ---------------------------------------------------------------- Charles Booth's colour key (the categories of his 1889 map)
export const BOOTH = [
  ['#f2c230', 'Upper-middle and upper classes. Wealthy.'],
  ['#d6382c', 'Middle class. Well-to-do.'],
  ['#e9a2a8', 'Fairly comfortable. Good ordinary earnings.'],
  ['#8a5a9e', 'Mixed. Some comfortable, others poor.'],
  ['#8fb6de', 'Poor.'],
  ['#2a4f9a', 'Very poor, casual. Chronic want.'],
  ['#111111', 'Lowest class.'],
] as const;
export const BoothKey: React.FC<{ T: number; t0: number; tWell: number; tPoor: number; tVery: number; tBlack: number; x?: number; y?: number; compact?: boolean }> = ({ T, t0, tWell, tPoor, tVery, tBlack, x = 2280, y = 360, compact }) => {
  const when = [tWell, tWell, t0, t0, tPoor, tVery, tBlack];
  const hot = (i: number) => (i <= 1 && T >= tWell && T < tPoor) || (i === 4 && T >= tPoor && T < tVery) || (i === 5 && T >= tVery && T < tBlack) || (i === 6 && T >= tBlack);
  return (
    <div style={{ position: 'absolute', left: x, top: y, width: compact ? 1200 : 1380, background: 'rgba(247,240,223,0.97)', color: INK, padding: '56px 64px', boxShadow: '0 30px 80px rgba(0,0,0,0.5)', opacity: appear(T, t0 - 0.6) }}>
      <div style={{ fontFamily: SERIF, fontSize: 78, fontWeight: 600, marginBottom: 30 }}>Booth's colour key</div>
      {BOOTH.map(([c, label], i) => (
        <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 36, marginTop: 22, opacity: Math.max(0.35, appear(T, when[i])), transform: `scale(${hot(i) ? 1.04 : 1})`, transformOrigin: 'left center' }}>
          <div style={{ width: 110, height: 64, background: c, border: `5px solid ${INK}`, flexShrink: 0 }} />
          <div style={{ fontFamily: SANS, fontSize: 50, fontWeight: hot(i) ? 800 : 500 }}>{label}</div>
        </div>
      ))}
    </div>
  );
};

// ---------------------------------------------------------------- a small closed parcel (the box stays closed)
export const Parcel: React.FC<{ T: number; t0: number; date?: string; tDate?: number }> = ({ T, t0, date, tDate = 0 }) => (
  <PaperBg dark>
    <svg width={3840} height={2160} style={{ position: 'absolute', opacity: appear(T, t0, 1) }}>
      <g transform="translate(1920,1020)">
        <path d="M-520,-120 L0,-330 L520,-120 L0,90 Z" fill="#c7ad82" stroke={CREAM} strokeWidth={8} />
        <path d="M-520,-120 L0,90 L0,470 L-520,260 Z" fill="#a98d63" stroke={CREAM} strokeWidth={8} />
        <path d="M520,-120 L0,90 L0,470 L520,260 Z" fill="#8f7550" stroke={CREAM} strokeWidth={8} />
        <path d="M-260,-225 L260,-15 M260,-225 L-260,-15 M-260,-15 L-260,365 M260,-15 L260,365" stroke="#5b4630" strokeWidth={14} opacity={0.7} />
      </g>
    </svg>
    {date ? <div style={{ position: 'absolute', left: 0, right: 0, top: 1700, textAlign: 'center', fontFamily: SANS, fontSize: 70, fontWeight: 700, color: AMBER, opacity: appear(T, tDate) }}>{date}</div> : null}
  </PaperBg>
);
