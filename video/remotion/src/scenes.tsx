import React from "react";
import { AbsoluteFill, Img, OffthreadVideo, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { C, F, FPS, fmt, sticker } from "./theme";
import { Bg, Captions, Chip, Title, ease, useIn } from "./ui";
import { Scene, sceneFrames } from "./timeline";

export type Meta = {
  name: string; nim: string; kelas: string; prodi: string; dosen: string; mata_kuliah: string; universitas: string;
};

const useT = () => useCurrentFrame() / FPS;
/** Start (s) of narration line k in this scene, plus d. */
const cue = (s: Scene, k: number, d = 0) => (s.cues?.[Math.min(k, (s.cues?.length ?? 1) - 1)] ?? 0) + d;
const img = (p: string) => staticFile(p);

/* ---------- demo clip ---------- */

const CARD = { left: 160, top: 70, w: 1600, h: 900 };

const ClipScene: React.FC<{ s: Scene }> = ({ s }) => {
  const t = useT();
  const dur = sceneFrames(s) / FPS;
  const rate = s.rate ?? 1;
  const b = (CARD.w / 1920) * (s.base ?? 1.12);
  let e = 0;
  if (s.zoom) {
    const { at = 0, until = 99 } = s.zoom;
    const inE = at < 0 ? 1 : ease(t, at, at + 0.9);
    const outE = until >= dur ? 1 : ease(t, until - 0.8, until, 1, 0);
    e = Math.min(inE, outE);
  }
  const z = (1 + ((s.zoom?.s ?? 1) - 1) * e) * (s.zoom ? 1 : 1 + 0.05 * (t / dur)); // slow push-in when no explicit zoom
  const fx = 960 + ((s.zoom?.x ?? 960) - 960) * e;
  const fy = 540 + ((s.zoom?.y ?? 540) - 540) * e;
  const S = b * z;
  const tx = Math.min(0, Math.max(CARD.w - 1920 * S, CARD.w / 2 - fx * S));
  const ty = Math.min(0, Math.max(CARD.h - 1080 * S, CARD.h / 2 - fy * S));
  const digits = Number.isInteger(rate) ? 0 : Number.isInteger(rate * 10) ? 1 : 2;
  const badge = rate > 1.01 && (
    <div style={{ position: "absolute", right: CARD.left - 24, top: 30, zIndex: 20, ...sticker(C.peach), borderRadius: 999, boxShadow: `3px 3px 0 ${C.ink}`, padding: "6px 20px", fontFamily: F.head, fontWeight: 700, fontSize: 30, color: C.ink }}>
      {fmt(rate, digits)}×
    </div>
  );
  if (s.p?.phone) {
    const bob = Math.sin(t * 1.4) * 6;
    return (
      <>
        <div style={{ position: "absolute", left: 500, top: 70, width: 412, height: 893, ...sticker(C.white), borderRadius: 46, overflow: "hidden" }}>
          <OffthreadVideo src={img(`raw/${s.src}`)} trimBefore={Math.round((s.from as number) * FPS)} playbackRate={rate} muted style={{ width: 412, height: 893 }} />
        </div>
        <Img src={img("konsep/maskot-cowo.webp")} style={{ position: "absolute", left: 1120, top: 170 + bob, height: 700 }} />
        <div style={{ position: "absolute", left: 1060, top: 110, fontFamily: F.hand, fontSize: 42, color: C.mintDeep, transform: "rotate(-4deg)" }}>pas di layar HP</div>
        {badge}
      </>
    );
  }
  return (
    <>
      <div style={{ position: "absolute", left: CARD.left, top: CARD.top, width: CARD.w, height: CARD.h, ...sticker(C.white), overflow: "hidden" }}>
        <div style={{ position: "absolute", width: 1920, height: 1080, transformOrigin: "0 0", transform: `translate(${tx}px, ${ty}px) scale(${S})` }}>
          <OffthreadVideo src={img(`raw/${s.src}`)} trimBefore={Math.round((s.from as number) * FPS)} playbackRate={rate} muted style={{ width: 1920, height: 1080 }} />
        </div>
      </div>
      {badge}
      {s.sticker && <Sticker st={s.sticker} dur={dur} />}
    </>
  );
};

const Sticker: React.FC<{ st: NonNullable<Scene["sticker"]>; dur: number }> = ({ st, dur }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = spring({ frame: f - st.at * FPS, fps, config: { damping: 11, stiffness: 150 } });
  const out = ease(f, dur * FPS - 10, dur * FPS, 1, 0);
  const bob = Math.sin(f / 14) * 4;
  return (
    <div style={{ position: "absolute", left: 1655, top: 590 + bob, zIndex: 25, transform: `scale(${p * out}) rotate(${(1 - p) * -14}deg)`, transformOrigin: "50% 100%" }}>
      <div style={{ position: "absolute", right: 70, top: -64, whiteSpace: "nowrap", ...sticker(C.butter), borderRadius: 20, boxShadow: `3px 3px 0 ${C.ink}`, padding: "4px 18px", fontFamily: F.hand, fontSize: 36, color: C.ink, transform: "rotate(-4deg)" }}>{st.text}</div>
      <Img src={img(`konsep/${st.art}`)} style={{ height: 340 }} />
    </div>
  );
};

/* ---------- Ken Burns figure panel ---------- */

type Step = { at: number; rect: number[]; title?: string; body?: string };

const KenBurns: React.FC<{ src: string; iw: number; ih: number; steps: Step[]; x: number; y: number; w: number; h: number; outline?: boolean; maxS?: number }> = ({ src, iw, ih, steps, x, y, w, h, outline, maxS = 1 }) => {
  const t = useT();
  let i = 0;
  steps.forEach((st, k) => { if (t >= st.at) i = k; });
  const prev = steps[Math.max(0, i - 1)].rect;
  const cur = steps[i].rect;
  const m = i === 0 ? 1 : ease(t, steps[i].at, steps[i].at + 1.3);
  const r = cur.map((v, k) => prev[k] + (v - prev[k]) * m);
  const S = Math.min(maxS, Math.min(w / (r[2] - r[0]), h / (r[3] - r[1])) * 0.94);
  const cx = (r[0] + r[2]) / 2;
  const cy = (r[1] + r[3]) / 2;
  const left = w / 2 - cx * S;
  const top = h / 2 - cy * S;
  const hl = outline && i > 0 ? ease(t, steps[i].at + 1.1, steps[i].at + 1.6) : 0;
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, ...sticker(C.white), overflow: "hidden" }}>
      <Img src={img(src)} style={{ position: "absolute", left, top, width: iw * S, height: ih * S }} />
      {hl > 0 && (
        <div style={{ position: "absolute", left: left + cur[0] * S - 8, top: top + cur[1] * S - 8, width: (cur[2] - cur[0]) * S + 16, height: (cur[3] - cur[1]) * S + 16, border: `5px solid ${C.mintDeep}`, borderRadius: 22, opacity: hl, boxShadow: `0 0 0 9999px rgba(255,248,241,${0.45 * hl})` }} />
      )}
    </div>
  );
};

const ArchScene: React.FC<{ s: Scene }> = ({ s }) => {
  const t = useT();
  const steps = ((s.p?.steps ?? []) as (Step & { line: number })[]).map((st) => ({ ...st, at: st.line === 0 ? 0 : cue(s, st.line) }));
  let i = 0;
  steps.forEach((st, k) => { if (t >= st.at) i = k; });
  return (
    <>
      <KenBurns src="fig/arsitektur.png" iw={2756} ih={2786} steps={steps} x={80} y={110} w={1130} h={840} outline maxS={0.7} />
      <div style={{ position: "absolute", left: 1260, top: 110, width: 590, display: "flex", flexDirection: "column", gap: 14 }}>
        {steps.map((st, k) => {
          const active = k === i;
          const seen = t >= st.at;
          const a = ease(t, st.at, st.at + 0.5);
          return (
            <div key={k} style={{ ...sticker(active ? C.mint : C.white), borderRadius: 20, boxShadow: active ? `5px 5px 0 ${C.ink}` : `3px 3px 0 ${C.ink}`, padding: active ? "18px 24px" : "10px 22px", opacity: seen ? (active ? 1 : 0.55) : 0.25, transform: `translateX(${active ? (1 - a) * 20 : 0}px)` }}>
              <div style={{ fontFamily: F.head, fontWeight: 600, fontSize: active ? 34 : 26, color: C.ink }}>{st.title}</div>
              {active && <div style={{ fontFamily: F.body, fontWeight: 600, fontSize: 25, lineHeight: 1.35, color: C.ink, marginTop: 6, opacity: a }}>{st.body}</div>}
            </div>
          );
        })}
      </div>
    </>
  );
};

const FlowScene: React.FC<{ s: Scene }> = ({ s }) => {
  const t = useT();
  const dur = sceneFrames(s) / FPS;
  const pts = [
    [cue(s, 1), "Data berlabel kotak jauh lebih banyak: 1.674 gambar latih dengan 21.651 kotak."],
    [cue(s, 2), "Label jenis lesi hanya sekitar 930 foto dari satu sumber."],
    [cue(s, 2, 3), "Classifier melihat potongan lesi yang diperbesar, jadi detail kecil lebih jelas."],
  ] as const;
  return (
    <>
      <KenBurns src="fig/alur_analisis.png" iw={2134} ih={2664} x={80} y={110} w={1130} h={840}
        steps={[[0, 0, 1300, 960], [0, 1000, 1300, 1960], [0, 1700, 1300, 2660], [1050, 1050, 2134, 1850], [1050, 1800, 2134, 2664]].map((rect, k) => ({ at: (k * dur) / 5, rect }))} />
      <div style={{ position: "absolute", left: 1260, top: 110, width: 590 }}>
        <div style={{ fontFamily: F.hand, fontSize: 36, color: C.mintDeep }}>kenapa dua tahap?</div>
        <div style={{ fontFamily: F.head, fontWeight: 700, fontSize: 46, color: C.ink, lineHeight: 1.1, marginBottom: 22 }}>Detektor 1 kelas → classifier 5 jenis</div>
        {pts.map(([at, txt], k) => {
          const a = ease(t, at, at + 0.6);
          return (
            <div key={k} style={{ ...sticker([C.sky, C.butter, C.pink][k]), borderRadius: 20, padding: "16px 22px", marginBottom: 18, fontFamily: F.body, fontWeight: 700, fontSize: 27, lineHeight: 1.3, color: C.ink, opacity: a, transform: `translateY(${(1 - a) * 18}px)` }}>{txt}</div>
          );
        })}
      </div>
    </>
  );
};

/* ---------- opening / problem / goals ---------- */

const TitleScene: React.FC<{ meta: Meta; s: Scene }> = ({ meta, s }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pop = spring({ frame: f - 3, fps, config: { damping: 11, stiffness: 120 } });
  const t1 = useIn(14);
  const t2 = useIn(24);
  const card = useIn(Math.round(cue(s, 0, 2.6) * FPS));
  const lumi = useIn(20);
  const bob = Math.sin(f / 22) * 6;
  return (
    <>
      <div style={{ position: "absolute", left: 150, top: 120, display: "flex", alignItems: "center", gap: 34 }}>
        <Img src={img("konsep/logo.webp")} style={{ width: 170, height: 177, transform: `scale(${pop}) rotate(${(1 - pop) * -12}deg)` }} />
        <div style={{ opacity: t1, transform: `translateY(${(1 - t1) * 24}px)` }}>
          <div style={{ fontFamily: F.hand, fontSize: 40, color: C.mintDeep }}>UAS {meta.mata_kuliah}</div>
          <div style={{ fontFamily: F.head, fontWeight: 700, fontSize: 132, color: C.ink, lineHeight: 0.95 }}>Dermora</div>
        </div>
      </div>
      <div style={{ position: "absolute", left: 150, top: 350, width: 1150, fontFamily: F.head, fontWeight: 500, fontSize: 54, lineHeight: 1.15, color: C.ink, opacity: t2, transform: `translateY(${(1 - t2) * 20}px)` }}>
        Analisis Jerawat dengan <span style={{ background: C.mint, padding: "0 10px", borderRadius: 12 }}>Computer Vision</span> dan <span style={{ background: C.pink, padding: "0 10px", borderRadius: 12 }}>Sistem Pakar</span>
      </div>
      <div style={{ position: "absolute", left: 150, top: 560, width: 1060, ...sticker(C.white), padding: "28px 36px", opacity: card, transform: `translateY(${(1 - card) * 30}px)` }}>
        <div style={{ fontFamily: F.head, fontWeight: 600, fontSize: 44, color: C.ink }}>{meta.name}</div>
        <div style={{ fontFamily: F.body, fontWeight: 700, fontSize: 30, color: C.ink, marginTop: 6 }}>NIM {meta.nim} · Kelas {meta.kelas}</div>
        <div style={{ fontFamily: F.body, fontWeight: 600, fontSize: 27, color: C.muted, marginTop: 10 }}>
          {meta.mata_kuliah} · {meta.prodi} · {meta.universitas}
        </div>
        {<div style={{ fontFamily: F.body, fontWeight: 600, fontSize: 25, color: C.muted, marginTop: 6 }}>Dosen pengampu: {meta.dosen}</div>}
      </div>
      <Img src={img("konsep/maskot-cewe.webp")} style={{ position: "absolute", right: 170, top: 120 + bob + (1 - lumi) * 120, height: 760, opacity: lumi }} />
    </>
  );
};

const Card3: React.FC<{ at: number; art: string; title: string; body: string; src?: string; bg: string; x: number }> = ({ at, art, title, body, src, bg, x }) => {
  const t = useT();
  const a = ease(t, at, at + 0.7);
  return (
    <div style={{ position: "absolute", left: x, top: 230, width: 520, height: 520, ...sticker(bg), padding: 30, opacity: a, transform: `translateY(${(1 - a) * 40}px) rotate(${(1 - a) * -2}deg)` }}>
      <Img src={img(`konsep/${art}`)} style={{ height: 160 }} />
      <div style={{ fontFamily: F.head, fontWeight: 600, fontSize: 40, color: C.ink, marginTop: 14, lineHeight: 1.1 }}>{title}</div>
      <div style={{ fontFamily: F.body, fontWeight: 600, fontSize: 28, lineHeight: 1.35, color: C.ink, marginTop: 12 }}>{body}</div>
      {src && <div style={{ position: "absolute", bottom: 22, left: 30, fontFamily: F.hand, fontSize: 28, color: C.muted }}>{src}</div>}
    </div>
  );
};

const ProblemScene: React.FC<{ s: Scene }> = ({ s }) => {
  const t = useT();
  const b = ease(t, cue(s, 3), cue(s, 3, 0.7));
  return (
    <>
      <Title kicker="latar belakang">Kenapa Dermora?</Title>
      <Card3 x={120} at={cue(s, 0)} bg={C.white} art="jenis-papule.webp" title="Jerawat sangat umum" body="Dialami sekitar 9,4% populasi dunia, peringkat ke-8 penyakit dengan prevalensi tertinggi." src="Tan & Bhate, 2015" />
      <Card3 x={700} at={cue(s, 1)} bg={C.white} art="jenis-blackhead.webp" title="Swamedikasi & misinformasi" body="Dari 300 unggahan komunitas skincare daring, sebagian besar saran tidak didukung bukti." src="Reddy, 2021" />
      <Card3 x={1280} at={cue(s, 2)} bg={C.white} art="jenis-pustule.webp" title="Perlu alat yang bisa dijelaskan" body="Sistem pakar butuh pengguna mengenali lesi; deep learning sulit dijelaskan." src="BAB I" />
      <div style={{ position: "absolute", left: 120, top: 800, width: 1680, ...sticker(C.mint), borderRadius: 22, padding: "16px 30px", display: "flex", alignItems: "center", gap: 20, opacity: b, transform: `scale(${0.96 + 0.04 * b})` }}>
        <Img src={img("konsep/logo.webp")} style={{ height: 56 }} />
        <div style={{ fontFamily: F.head, fontWeight: 600, fontSize: 36, color: C.ink }}>Computer vision (objektif) + sistem pakar (bisa dijelaskan) = Dermora</div>
      </div>
    </>
  );
};

const GoalRow: React.FC<{ at: number; n: number; bg: string; title: string; body: string; tag: string }> = ({ at, n, bg, title, body, tag }) => {
  const t = useT();
  const a = ease(t, at, at + 0.7);
  return (
    <div style={{ ...sticker(C.white), display: "flex", alignItems: "center", gap: 30, padding: "24px 30px", marginBottom: 26, opacity: a, transform: `translateX(${(1 - a) * -40}px)` }}>
      <div style={{ width: 92, height: 92, borderRadius: "50%", background: bg, border: `2px solid ${C.ink}`, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: F.head, fontWeight: 700, fontSize: 50, color: C.ink, flexShrink: 0 }}>{n}</div>
      <div style={{ flex: 1 }}>
        <div style={{ fontFamily: F.head, fontWeight: 600, fontSize: 40, color: C.ink }}>{title}</div>
        <div style={{ fontFamily: F.body, fontWeight: 600, fontSize: 28, color: C.ink, marginTop: 4 }}>{body}</div>
      </div>
      <div style={{ fontFamily: F.hand, fontSize: 30, color: C.muted, flexShrink: 0 }}>{tag}</div>
    </div>
  );
};

const GoalsScene: React.FC<{ s: Scene }> = ({ s }) => {
  const lumi = useIn(8);
  return (
    <>
      <Title kicker="rumusan masalah → tujuan">Tiga tujuan proyek</Title>
      <div style={{ position: "absolute", left: 120, top: 270, width: 1320 }}>
        <GoalRow at={cue(s, 1)} n={1} bg={C.mint} title="Detektor YOLO11s" body="Akurasi deteksi lesi (mAP50) dan keparahan Hayashi (quadratic weighted kappa)" tag="ACNE04 + osman" />
        <GoalRow at={cue(s, 2)} n={2} bg={C.sky} title="Classifier EfficientNet-B0" body="Kinerja klasifikasi 5 jenis lesi: macro-F1 dan ROC-AUC" tag="transfer learning" />
        <GoalRow at={cue(s, 3)} n={3} bg={C.pink} title="Sistem pakar forward chaining + CF" body="Kesesuaian keluaran dengan hasil yang diharapkan pada skenario uji" tag="ditetapkan di awal" />
      </div>
      <Img src={img("konsep/duo.webp")} style={{ position: "absolute", right: 60, bottom: 150, width: 420, opacity: lumi, transform: `translateY(${(1 - lumi) * 60}px)` }} />
    </>
  );
};

/* ---------- knowledge base & inference ---------- */

const Counter: React.FC<{ to: number; at: number; label: string; bg: string; x: number }> = ({ to, at, label, bg, x }) => {
  const t = useT();
  const a = ease(t, at, at + 0.6);
  const v = Math.round(to * ease(t, at, at + 1.6));
  return (
    <div style={{ position: "absolute", left: x, top: 250, width: 480, height: 340, ...sticker(bg), display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", opacity: a, transform: `scale(${0.85 + 0.15 * a})` }}>
      <div style={{ fontFamily: F.head, fontWeight: 700, fontSize: 170, color: C.ink, lineHeight: 1 }}>{v}</div>
      <div style={{ fontFamily: F.head, fontWeight: 600, fontSize: 46, color: C.ink }}>{label}</div>
    </div>
  );
};

const CountersScene: React.FC<{ s: Scene }> = ({ s }) => {
  const t = useT();
  const r1 = ease(t, cue(s, 1), cue(s, 1, 0.7));
  const r2 = ease(t, cue(s, 1, 2), cue(s, 1, 2.7));
  const pill = (o: number, bg: string): React.CSSProperties => ({ ...sticker(bg), borderRadius: 20, padding: "16px 26px", fontFamily: F.body, fontWeight: 700, fontSize: 29, color: C.ink, opacity: o, transform: `translateY(${(1 - o) * 16}px)` });
  return (
    <>
      <Title kicker="knowledge_base.json">Basis pengetahuan</Title>
      <Counter x={160} at={cue(s, 0, 0.3)} to={24} label="fakta" bg={C.mint} />
      <Counter x={720} at={cue(s, 0, 0.9)} to={38} label="aturan" bg={C.sky} />
      <Counter x={1280} at={cue(s, 0, 1.5)} to={13} label="kesimpulan" bg={C.pink} />
      <div style={{ position: "absolute", left: 160, top: 640, width: 1600, display: "flex", gap: 24 }}>
        <div style={pill(r1, C.white)}>Computer vision → fakta visual (CF = keyakinan model × kualitas foto)</div>
        <div style={pill(r1, C.white)}>Kuesioner → jawaban “ya” = 1,0</div>
      </div>
      <div style={{ position: "absolute", left: 160, top: 760, width: 1600, display: "flex", gap: 24 }}>
        <div style={pill(r2, C.butter)}>+ 5 fakta antara · bobot CF aturan dari literatur dermatologi</div>
      </div>
    </>
  );
};

const typed = (txt: string, t: number, at: number, cps = 38) => txt.slice(0, Math.max(0, Math.floor((t - at) * cps)));

const FormulaScene: React.FC<{ s: Scene }> = ({ s }) => {
  const t = useT();
  const forms = [
    [cue(s, 0), "CF premis = min(CF fakta premis)"],
    [cue(s, 1), "CF hasil = CF premis × CF aturan"],
    [cue(s, 2), "CF gabungan = CF1 + CF2 × (1 − CF1)"],
  ] as const;
  const ex = [
    "R03: 0,950 × 0,9 = 0,855",
    "R04: 0,394 × 0,95 = 0,374",
    "0,855 + 0,374 × (1 − 0,855) = 0,909",
    "R05: + 0,191 → CF(H02) = 0,927",
  ];
  const exA = ease(t, cue(s, 3), cue(s, 3, 0.6));
  const res = ease(t, cue(s, 4), cue(s, 4, 0.7));
  return (
    <>
      <KenBurns src="fig/alur_inferensi.png" iw={1951} ih={2724} x={80} y={110} w={700} h={840}
        steps={[{ at: 0, rect: [100, 0, 1200, 1250] }, { at: cue(s, 0, 0.3), rect: [100, 1250, 1200, 1950] }, { at: cue(s, 2), rect: [100, 1850, 1200, 2724] }, { at: cue(s, 4, 2), rect: [0, 0, 1951, 2724] }]} />
      <div style={{ position: "absolute", left: 840, top: 110, width: 1000 }}>
        {forms.map(([at, f], k) => {
          const a = ease(t, at, at + 0.4);
          return (
            <div key={k} style={{ ...sticker([C.mint, C.sky, C.pink][k]), borderRadius: 20, padding: "16px 26px", marginBottom: 16, height: 76, opacity: Math.max(0.25, a), fontFamily: F.mono, fontWeight: 700, fontSize: 33, color: C.ink, whiteSpace: "nowrap" }}>
              {typed(f, t, at)}
            </div>
          );
        })}
        <div style={{ ...sticker(C.white), borderRadius: 20, padding: "18px 26px", marginTop: 8, opacity: exA, transform: `translateY(${(1 - exA) * 20}px)` }}>
          <div style={{ fontFamily: F.head, fontWeight: 600, fontSize: 30, color: C.ink, marginBottom: 8 }}>Contoh skenario S2 · fakta antara H02</div>
          {ex.map((l, k) => (
            <div key={k} style={{ fontFamily: F.mono, fontSize: 28, lineHeight: 1.55, color: C.ink, height: 43 }}>{typed(l, t, cue(s, 3, 0.6 + k * 1.1), 45)}</div>
          ))}
        </div>
        <div style={{ display: "flex", gap: 14, marginTop: 22, opacity: res, transform: `translateY(${(1 - res) * 16}px)` }}>
          {[["K02 papulopustular", "83,7%", C.mint], ["K13 ke dokter kulit", "77,0%", C.peach], ["K10 parah", "74,9%", C.butter]].map(([a, b, bg]) => (
            <div key={a} style={{ ...sticker(bg), borderRadius: 18, padding: "10px 18px", fontFamily: F.body, fontWeight: 800, fontSize: 26, color: C.ink }}>{a} <span style={{ fontFamily: F.head, fontSize: 32 }}>{b}</span></div>
          ))}
        </div>
      </div>
    </>
  );
};

/* ---------- code walkthrough ---------- */

type Line = { n: number; c: string } | null;
const CODE: { file: string; note: string; size: number; lines: Line[]; hl: [number, number[]][] }[] = [
  {
    file: "app/expert/engine.py",
    note: "combine() = rumus kombinasi MYCIN · baris pencatat trace tidak ditampilkan",
    size: 29,
    lines: [
      { n: 85, c: "def combine(cf1: float, cf2: float) -> float:" },
      { n: 86, c: '    """MYCIN combination for two positive CFs."""' },
      { n: 87, c: "    return cf1 + cf2 * (1 - cf1)" },
      null,
      { n: 185, c: "for r in agenda:  # rules are listed in id order in the KB" },
      { n: 186, c: '    pcf = min(wm[c] for c in r["if"])' },
      { n: 187, c: '    res = pcf * r["cf"]' },
      { n: 188, c: '    fired.add(r["id"])' },
      { n: 191, c: '    old = wm.get(r["then"])' },
      { n: 192, c: "    if old is None:" },
      { n: 193, c: '        wm[r["then"]] = res' },
      { n: 195, c: "    else:" },
      { n: 196, c: '        wm[r["then"]] = combine(old, res)' },
    ],
    hl: [[0.5, [4]], [4, [5]], [7.6, [6]], [11.2, [9, 10]], [14.8, [11, 12, 2]]],
  },
  {
    file: "app/vision/pipeline.py",
    note: "SEG_SKIN_MIN = 0.7 → kotak harus minimal 70% kulit · hayashi(): 0–5 ringan, 6–20 sedang, 21–50 parah, >50 sangat parah",
    size: 24,
    lines: [
      { n: 138, c: "def _seg_reason(seg: np.ndarray, b) -> str | None:" },
      { n: 139, c: '    """Reason to drop box b (normalized x1,y1,x2,y2) by the segmentation mask, or None if mostly skin."""' },
      { n: 140, c: "    h, w = seg.shape" },
      { n: 141, c: "    sub = seg[int(b[1] * h):max(int(b[1] * h) + 1, int(np.ceil(b[3] * h)))," },
      { n: 142, c: "              int(b[0] * w):max(int(b[0] * w) + 1, int(np.ceil(b[2] * w)))]" },
      { n: 143, c: "    counts = np.bincount(sub.ravel(), minlength=6)" },
      { n: 144, c: "    if counts[list(SEG_SKIN)].sum() >= SEG_SKIN_MIN * sub.size:" },
      { n: 145, c: "        return None" },
      { n: 146, c: "    counts[list(SEG_SKIN)] = 0" },
      { n: 147, c: '    return SEG_NAMES.get(int(counts.argmax()), "bukan kulit")' },
      null,
      { n: 214, c: "half_count = max(sides.values()) if face else total" },
      { n: 215, c: "grade = hayashi(half_count)" },
    ],
    hl: [[0.5, [0]], [4.2, [3, 4, 5]], [8, [6, 7]], [11.6, [8, 9]], [15.4, [11, 12]]],
  },
];

const TOK = /(#.*$)|("""[^]*?"""|"[^"]*"|'[^']*')|\b(def|return|for|in|if|else|is|None|not|and|or)\b|\b(\d+(?:\.\d+)?)\b|([A-Za-z_]\w*)(?=\()/g;
const highlight = (code: string) => {
  const out: React.ReactNode[] = [];
  let last = 0;
  let m: RegExpExecArray | null;
  TOK.lastIndex = 0;
  while ((m = TOK.exec(code))) {
    if (m.index > last) out.push(code.slice(last, m.index));
    const color = m[1] ? "#8a8494" : m[2] ? "#21855f" : m[3] ? "#c2417a" : m[4] ? "#c76b2a" : "#2b6cb0";
    out.push(<span key={m.index} style={{ color, fontStyle: m[1] ? "italic" : undefined, fontWeight: m[3] ? 700 : undefined }}>{m[0]}</span>);
    last = m.index + m[0].length;
  }
  out.push(code.slice(last));
  return out;
};

const CodeScene: React.FC<{ s: Scene }> = ({ s }) => {
  const t = useT();
  const code = CODE[s.p?.which as number];
  const rowH = code.size * 1.75;
  let active: number[] = [];
  code.hl.forEach(([, rows], k) => { if (t >= cue(s, k, -0.15)) active = rows; });
  const card = ease(t, 0, 0.6);
  return (
    <>
      <div style={{ position: "absolute", left: 140, top: 110, width: 1640, ...sticker(C.white), overflow: "hidden", opacity: card, transform: `translateY(${(1 - card) * 30}px)` }}>
        <div style={{ background: C.mint, borderBottom: `2px solid ${C.ink}`, padding: "14px 28px", display: "flex", alignItems: "center", gap: 14 }}>
          {[C.pink, C.butter, C.sky].map((c) => <div key={c} style={{ width: 18, height: 18, borderRadius: 9, background: c, border: `2px solid ${C.ink}` }} />)}
          <div style={{ fontFamily: F.mono, fontWeight: 700, fontSize: 26, color: C.ink, marginLeft: 12 }}>{code.file}</div>
        </div>
        <div style={{ padding: "18px 0 22px", position: "relative" }}>
          {code.lines.map((l, k) => {
            const a = ease(t, 0.3 + k * 0.12, 0.6 + k * 0.12);
            const on = active.includes(k);
            return (
              <div key={k} style={{ height: l ? rowH : rowH * 0.6, display: "flex", alignItems: "center", opacity: a * (active.length && !on ? 0.55 : 1), background: on ? "rgba(255,227,138,0.75)" : "transparent", borderLeft: `6px solid ${on ? C.mintDeep : "transparent"}`, transform: `translateX(${(1 - a) * 16}px)` }}>
                {l ? (
                  <>
                    <div style={{ width: 92, textAlign: "right", paddingRight: 24, fontFamily: F.mono, fontSize: code.size, color: "#b3acb8" }}>{l.n}</div>
                    <pre style={{ margin: 0, fontVariantLigatures: "none", fontFeatureSettings: '"liga" 0, "calt" 0', fontFamily: F.mono, fontSize: code.size, color: C.ink, whiteSpace: "pre" }}>{highlight(l.c)}</pre>
                  </>
                ) : (
                  <div style={{ width: 92, textAlign: "right", paddingRight: 24, fontFamily: F.mono, fontSize: code.size, color: "#b3acb8" }}>⋮</div>
                )}
              </div>
            );
          })}
        </div>
      </div>
      <div style={{ position: "absolute", left: 140, top: 900, fontFamily: F.hand, fontSize: 32, color: C.muted, opacity: ease(t, 2, 3) }}>{code.note}</div>
    </>
  );
};

/* ---------- results ---------- */

const DET = [
  { g: "ACNE04 (292 foto uji)", v: [0.33, 0.339, 0.328] },
  { g: "osman (105 foto uji)", v: [0.37, 0.623, 0.642] },
];
const RUNS = [
  { n: "A · ACNE04, 640", c: C.sky },
  { n: "B · gabungan, 640", c: C.mintDeep },
  { n: "C · gabungan, 1024", c: C.butter },
];

const ResultsDetScene: React.FC<{ s: Scene }> = ({ s }) => {
  const t = useT();
  const H = 520;
  const base = 860;
  const sev = ease(t, cue(s, 3), cue(s, 3, 0.7));
  const bTag = ease(t, cue(s, 2), cue(s, 2, 0.6));
  return (
    <>
      <Title kicker="mAP50 pada data uji">Detektor YOLO11s</Title>
      <div style={{ position: "absolute", left: 120, top: 250, width: 1100, height: 680, ...sticker(C.white) }}>
        <div style={{ position: "absolute", left: 30, top: 20, display: "flex", gap: 22 }}>
          {RUNS.map((r) => (
            <div key={r.n} style={{ display: "flex", alignItems: "center", gap: 8, fontFamily: F.body, fontWeight: 700, fontSize: 24, color: C.ink }}>
              <div style={{ width: 22, height: 22, borderRadius: 6, background: r.c, border: `2px solid ${C.ink}` }} />{r.n}
            </div>
          ))}
        </div>
      </div>
      {DET.map((d, gi) =>
        d.v.map((v, ri) => {
          const g = ease(t, 0.6 + gi * 0.4 + ri * 0.15, 1.8 + gi * 0.4 + ri * 0.15);
          const h = (v / 0.7) * H * g;
          const x = 200 + gi * 520 + ri * 140;
          const isB = ri === 1;
          return (
            <React.Fragment key={`${gi}-${ri}`}>
              <div style={{ position: "absolute", left: x, top: base - h, width: 110, height: h, background: RUNS[ri].c, border: `2px solid ${C.ink}`, borderRadius: "14px 14px 0 0", boxShadow: isB ? `4px 0 0 ${C.ink}` : undefined }} />
              <div style={{ position: "absolute", left: x - 10, width: 130, top: base - h - 44, textAlign: "center", fontFamily: F.head, fontWeight: 700, fontSize: isB ? 34 : 28, color: C.ink, opacity: g }}>{fmt(v * g, 3)}</div>
              {isB && <div style={{ position: "absolute", left: x - 6, top: base - h - 96, ...sticker(C.mint), borderRadius: 999, boxShadow: `2px 2px 0 ${C.ink}`, padding: "2px 14px", fontFamily: F.hand, fontSize: 26, color: C.ink, opacity: bTag }}>dipakai</div>}
            </React.Fragment>
          );
        }),
      )}
      <div style={{ position: "absolute", left: 140, top: base, width: 1060, height: 2, background: C.ink }} />
      {DET.map((d, gi) => (
        <div key={d.g} style={{ position: "absolute", left: 180 + gi * 520, top: base + 14, width: 460, textAlign: "center", fontFamily: F.body, fontWeight: 800, fontSize: 26, color: C.ink }}>{d.g}</div>
      ))}
      <div style={{ position: "absolute", left: 1280, top: 250, width: 520, ...sticker(C.pink), padding: "30px 34px", opacity: sev, transform: `translateY(${(1 - sev) * 30}px)` }}>
        <div style={{ fontFamily: F.head, fontWeight: 600, fontSize: 36, color: C.ink }}>Keparahan Hayashi (run B)</div>
        <div style={{ fontFamily: F.head, fontWeight: 700, fontSize: 110, color: C.ink, lineHeight: 1.05, marginTop: 10 }}>{fmt(0.865 * ease(t, cue(s, 3, 0.2), cue(s, 3, 1.6)), 3)}</div>
        <div style={{ fontFamily: F.body, fontWeight: 700, fontSize: 28, color: C.ink }}>quadratic weighted kappa</div>
        <div style={{ fontFamily: F.body, fontWeight: 700, fontSize: 30, color: C.ink, marginTop: 16 }}>akurasi grade {fmt(0.791, 3)}</div>
        <div style={{ fontFamily: F.hand, fontSize: 27, color: C.muted, marginTop: 10 }}>292 foto uji ACNE04</div>
      </div>
      <div style={{ position: "absolute", left: 1280, top: 720, width: 520, fontFamily: F.hand, fontSize: 32, color: C.muted, opacity: ease(t, cue(s, 2, 3), cue(s, 2, 3.6)) }}>Data gabungan menaikkan mAP50 osman dari 0,370 ke 0,623.</div>
    </>
  );
};

const Tile: React.FC<{ at: number; bg: string; title: string; big: string; sub: string; x: number; y: number; w: number; h: number }> = ({ at, bg, title, big, sub, x, y, w, h }) => {
  const t = useT();
  const a = ease(t, at, at + 0.6);
  return (
    <div style={{ position: "absolute", left: x, top: y, width: w, height: h, ...sticker(bg), padding: "26px 34px", opacity: a, transform: `scale(${0.9 + 0.1 * a})` }}>
      <div style={{ fontFamily: F.head, fontWeight: 600, fontSize: 34, color: C.ink }}>{title}</div>
      <div style={{ fontFamily: F.head, fontWeight: 700, fontSize: 76, color: C.ink, lineHeight: 1.15, marginTop: 6 }}>{big}</div>
      <div style={{ fontFamily: F.body, fontWeight: 700, fontSize: 27, color: C.ink, marginTop: 4 }}>{sub}</div>
    </div>
  );
};

const ResultsTilesScene: React.FC<{ s: Scene }> = ({ s }) => (
  <>
    <Title kicker="dari laporan & folder results/">Ringkasan hasil</Title>
    <Tile x={120} y={250} w={1000} h={300} at={cue(s, 0)} bg={C.sky} title="Classifier EfficientNet-B0 (5 jenis)" big="macro-F1 0,601 · AUC 0,846" sub="akurasi 0,648 pada 928 potongan uji" />
    <Tile x={1170} y={250} w={630} h={300} at={cue(s, 1)} bg={C.mint} title="Sistem pakar" big="10/10" sub="skenario sesuai (6 analisis + 4 input tidak valid)" />
    <Tile x={120} y={600} w={800} h={290} at={cue(s, 2)} bg={C.butter} title="Unit test (pytest)" big="153 lolos" sub="tanpa kegagalan" />
    <Tile x={970} y={600} w={830} h={290} at={cue(s, 2, 0.6)} bg={C.pink} title="Uji end-to-end di peramban" big="45/45" sub="pemeriksaan lolos" />
  </>
);

/* ---------- closing ---------- */

const LimitsScene: React.FC<{ s: Scene }> = ({ s }) => (
  <>
    <Title kicker="jujur soal batasnya">Keterbatasan</Title>
    <Card3 x={120} at={cue(s, 0)} bg={C.white} art="jenis-nodule.webp" title="Nodul sulit dikenali" body="Recall nodul baru 0,309; data latihnya hanya 120 potongan." src="BAB IV 4.9" />
    <Card3 x={700} at={cue(s, 1)} bg={C.white} art="wajah-zona.webp" title="Bias data" body="ACNE04 hampir seluruhnya wajah Asia Timur di studio klinik; osman umumnya kulit terang." src="BAB IV 4.9" />
    <Card3 x={1280} at={cue(s, 2)} bg={C.peach} art="loading.webp" title="Bukan diagnosis medis" body="Prototipe akademik; bobot CF belum divalidasi dokter kulit." src="BAB I 1.5" />
  </>
);

const ThanksScene: React.FC<{ meta: Meta; s: Scene }> = ({ meta, s }) => {
  const f = useCurrentFrame();
  const t = f / FPS;
  const a = ease(t, 0.3, 1);
  const d = ease(t, cue(s, 1), cue(s, 1, 0.7));
  const ty = ease(t, cue(s, 2, -0.1), cue(s, 2, 0.6));
  const wave = Math.sin(f / 7) * 4;
  const link = (k: string, v: string, bg: string): React.ReactNode => (
    <div style={{ ...sticker(bg), borderRadius: 22, padding: "16px 28px", marginBottom: 20, display: "flex", gap: 18, alignItems: "baseline" }}>
      <div style={{ fontFamily: F.hand, fontSize: 32, color: C.muted, width: 120 }}>{k}</div>
      <div style={{ fontFamily: F.mono, fontWeight: 700, fontSize: 36, color: C.ink }}>{v}</div>
    </div>
  );
  return (
    <>
      <div style={{ position: "absolute", left: 140, top: 150, fontFamily: F.head, fontWeight: 700, fontSize: 120, color: C.ink, opacity: ty, transform: `scale(${0.9 + 0.1 * ty})`, transformOrigin: "left center" }}>Terima kasih!</div>
      <div style={{ position: "absolute", left: 140, top: 360, width: 1080, opacity: a, transform: `translateY(${(1 - a) * 24}px)` }}>
        {link("aplikasi", "dermora-rho.vercel.app", C.mint)}
        {link("kode", "github.com/koriebruh/dermora", C.sky)}
      </div>
      <div style={{ position: "absolute", left: 140, top: 620, width: 1080, ...sticker(C.butter), padding: "22px 30px", fontFamily: F.head, fontWeight: 600, fontSize: 38, color: C.ink, opacity: d, transform: `translateY(${(1 - d) * 20}px)` }}>
        Hasil Dermora panduan awal, bukan diagnosis medis.
      </div>
      <div style={{ position: "absolute", left: 140, top: 790, fontFamily: F.body, fontWeight: 700, fontSize: 28, color: C.muted, opacity: a }}>
        {meta.name} · {meta.nim} · {meta.mata_kuliah} · {meta.universitas}
      </div>
      <Img src={img("konsep/maskot-cewe.webp")} style={{ position: "absolute", right: 200, top: 110, height: 780, transformOrigin: "50% 95%", transform: `rotate(${wave}deg)` }} />
      <div style={{ position: "absolute", left: 1180, top: 830, fontFamily: F.hand, fontSize: 40, color: C.mintDeep, transform: `rotate(-6deg)`, opacity: a }}>dadah! – Dr. Lumi</div>
    </>
  );
};

/* ---------- dispatcher ---------- */

export const SceneView: React.FC<{ s: Scene; meta: Meta }> = ({ s, meta }) => {
  const body = (() => {
    switch (s.kind) {
      case "clip": return <ClipScene s={s} />;
      case "title": return <TitleScene meta={meta} s={s} />;
      case "problem": return <ProblemScene s={s} />;
      case "goals": return <GoalsScene s={s} />;
      case "arch": return <ArchScene s={s} />;
      case "flow": return <FlowScene s={s} />;
      case "counters": return <CountersScene s={s} />;
      case "formula": return <FormulaScene s={s} />;
      case "code": return <CodeScene s={s} />;
      case "resultsDet": return <ResultsDetScene s={s} />;
      case "resultsTiles": return <ResultsTilesScene s={s} />;
      case "limits": return <LimitsScene s={s} />;
      case "thanks": return <ThanksScene meta={meta} s={s} />;
      default: throw new Error(`unknown scene ${s.kind}`);
    }
  })();
  return (
    <AbsoluteFill>
      <Bg tint={s.kind === "clip" ? C.mint : C.sky} />
      {body}
      {s.kind !== "title" && <Chip text={s.label} />}
      <Captions lines={s.lines ?? []} />
    </AbsoluteFill>
  );
};
