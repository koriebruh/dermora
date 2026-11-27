import React from "react";
import { AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { C, F, FPS, sticker } from "./theme";
import type { Line } from "./timeline";

export const ease = (f: number, a: number, b: number, from = 0, to = 1) =>
  interpolate(f, [a, b], [from, to], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.33, 0, 0.2, 1),
  });

/** 0..1 smooth entrance starting at `delay` frames. */
export const useIn = (delay = 0, damping = 200) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - delay, fps, config: { damping } });
};

export const Bg: React.FC<{ tint?: string }> = ({ tint = C.mint }) => {
  const f = useCurrentFrame();
  const drift = Math.sin(f / 90) * 18;
  return (
    <AbsoluteFill style={{ background: C.cream, overflow: "hidden" }}>
      <div style={{ position: "absolute", width: 520, height: 520, borderRadius: "50%", background: tint, opacity: 0.35, left: -180 + drift, top: -200, filter: "blur(2px)" }} />
      <div style={{ position: "absolute", width: 380, height: 380, borderRadius: "50%", background: C.peach, opacity: 0.35, right: -120, bottom: -140 - drift }} />
      <div style={{ position: "absolute", width: 140, height: 140, borderRadius: "50%", background: C.butter, opacity: 0.45, right: 220 + drift, top: 40 }} />
    </AbsoluteFill>
  );
};

export const Chip: React.FC<{ text: string }> = ({ text }) => {
  const p = useIn(4);
  return (
    <div
      style={{
        position: "absolute", left: 60, top: 28, zIndex: 20,
        ...sticker(C.butter), borderRadius: 999, boxShadow: `3px 3px 0 ${C.ink}`,
        padding: "8px 24px", fontFamily: F.head, fontWeight: 600, fontSize: 28, color: C.ink,
        opacity: p, transform: `translateX(${(1 - p) * -30}px)`,
      }}
    >
      {text}
    </div>
  );
};

// Words worth a marker: numbers and the technical terms the narration leans on.
const KEY = /\d|^(CF|BPOM|BPJPH|halal|YOLO11s|EfficientNet-B0|MediaPipe|Hayashi|MYCIN|AAD|Lumi|QWK|mAP50|macro-F1|ROC-AUC|Certainty|forward|HP|kamera|otomatis|bersitasi|transparan)/i;

type Page = { from: number; to: number; words: { text: string; t: number }[]; joined: boolean };

/** Splits narration lines into caption pages (max ~9 words) with a time per displayed word.
 *  When the caption text differs from the spoken text (numbers as digits), words are spread over the speech. */
const toPages = (lines: Line[]): Page[] => {
  const pages: Page[] = [];
  lines.forEach((l) => {
    const dw = l.cap.split(" ");
    const sw = l.words;
    const time = (j: number) => (dw.length === sw.length ? sw[j][0] : sw[Math.floor((j * sw.length) / dw.length)][0]);
    const n = Math.ceil(dw.length / 9);
    const size = Math.ceil(dw.length / n);
    for (let p = 0; p < n; p++) {
      const ws = dw.slice(p * size, (p + 1) * size).map((text, k) => ({ text, t: time(p * size + k) }));
      pages.push({ from: ws[0].t - 0.12, to: l.end + 0.5, words: ws, joined: false });
    }
  });
  pages.forEach((p, i) => {
    const next = pages[i + 1];
    if (next && next.from - p.to < 0.6) {
      p.to = next.from;
      next.joined = true;
    }
  });
  return pages;
};

/** Narration captions: sticker pill bottom-centre, words pop in as they are spoken, key terms get a marker. */
export const Captions: React.FC<{ lines: Line[] }> = ({ lines }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const pages = React.useMemo(() => toPages(lines), [lines]);
  const t = f / FPS;
  const i = pages.findIndex((p) => t >= p.from && t < p.to);
  if (i < 0) return null;
  const page = pages[i];
  const local = f - page.from * FPS;
  const box = page.joined ? 1 : spring({ frame: local, fps, config: { damping: 18, stiffness: 180 } });
  const nextJoined = pages[i + 1]?.joined;
  const out = nextJoined ? 1 : ease(f, page.to * FPS - 6, page.to * FPS, 1, 0);
  let marks = 0;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 34, display: "flex", justifyContent: "center", zIndex: 30, pointerEvents: "none" }}>
      <div
        style={{
          background: "rgba(255,248,241,0.93)", backdropFilter: "blur(10px)",
          border: `2px solid ${C.ink}`, borderRadius: 26, boxShadow: `4px 4px 0 ${C.ink}`,
          padding: "12px 30px 14px", maxWidth: 1340, textAlign: "center",
          fontFamily: F.head, fontWeight: 600, fontSize: 46, lineHeight: 1.22, color: C.ink,
          opacity: Math.min(box, out), transform: `translateY(${(1 - box) * 26 + (1 - out) * 18}px) scale(${0.94 + 0.06 * box})`,
        }}
      >
        {page.words.map((w, k) => {
          const wf = f - w.t * FPS + 2;
          const p = spring({ frame: wf, fps, config: { damping: 14, stiffness: 220 } });
          const [, core, punct] = w.text.match(/^(.*?)([.,:;!?]*)$/) as RegExpMatchArray;
          const isKey = KEY.test(core) && marks < 3;
          if (isKey) marks++;
          const mk = isKey ? ease(wf, 4, 12) : 0;
          const tint = marks % 2 ? C.mint : C.butter;
          return (
            <span key={k} style={{ display: "inline-block", marginRight: k < page.words.length - 1 ? "0.26em" : 0, opacity: Math.min(1, p * 1.4), transform: `translateY(${(1 - p) * 14}px) scale(${0.7 + 0.3 * p})` }}>
              <span
                style={{
                  padding: isKey ? "0 6px" : undefined, margin: isKey ? "0 -2px" : undefined, borderRadius: 10,
                  backgroundImage: isKey ? `linear-gradient(${tint}, ${tint})` : undefined,
                  backgroundRepeat: "no-repeat", backgroundPosition: "0 78%", backgroundSize: `${mk * 100}% 62%`,
                }}
              >
                {core}
              </span>
              {punct}
            </span>
          );
        })}
      </div>
    </div>
  );
};

/** Thin chapter progress bar along the top edge. */
export const Progress: React.FC<{ parts: { name: string; from: number; to: number }[]; total: number }> = ({ parts, total }) => {
  const f = useCurrentFrame();
  return (
    <div style={{ position: "absolute", left: 60, right: 60, top: 9, height: 7, display: "flex", gap: 6, zIndex: 40 }}>
      {parts.map((p) => {
        const fill = Math.min(1, Math.max(0, (f - p.from) / (p.to - p.from)));
        return (
          <div key={p.name} style={{ flex: (p.to - p.from) / total, background: "rgba(45,42,50,0.12)", borderRadius: 4, overflow: "hidden" }}>
            <div style={{ width: `${fill * 100}%`, height: "100%", background: C.mintDeep, borderRadius: 4 }} />
          </div>
        );
      })}
    </div>
  );
};

export const Title: React.FC<{ kicker?: string; children: React.ReactNode; top?: number }> = ({ kicker, children, top = 96 }) => {
  const p = useIn(2);
  return (
    <div style={{ position: "absolute", left: 120, top, opacity: p, transform: `translateY(${(1 - p) * 20}px)` }}>
      {kicker && <div style={{ fontFamily: F.hand, fontSize: 38, color: C.mintDeep, marginBottom: -4 }}>{kicker}</div>}
      <div style={{ fontFamily: F.head, fontWeight: 700, fontSize: 64, color: C.ink }}>{children}</div>
    </div>
  );
};
