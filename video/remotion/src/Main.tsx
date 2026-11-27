import React from "react";
import { AbsoluteFill, Easing, Sequence, interpolate, staticFile } from "remotion";
import { Audio } from "@remotion/media";
import { TransitionSeries, linearTiming } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { slide } from "@remotion/transitions/slide";
import { wipe } from "@remotion/transitions/wipe";
import { C } from "./theme";
import { Meta, SceneView } from "./scenes";
import { Progress } from "./ui";
import { Scene, sceneFrames, sceneStarts, sfxFor, totalFrames, transInto } from "./timeline";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const present = (t: NonNullable<ReturnType<typeof transInto>>): any =>
  t.kind === "slide" ? slide({ direction: t.dir }) : t.kind === "wipe" ? wipe({ direction: t.dir }) : fade();

export const Main: React.FC<{ scenes: Scene[]; meta: Meta }> = ({ scenes, meta }) => {
  const total = totalFrames(scenes);
  const starts = sceneStarts(scenes);
  const parts: { name: string; from: number; to: number }[] = [];
  scenes.forEach((s, i) => {
    const last = parts[parts.length - 1];
    if (last?.name === s.part) last.to = starts[i] + sceneFrames(s);
    else parts.push({ name: s.part, from: starts[i], to: starts[i] + sceneFrames(s) });
  });
  const sfx: { at: number; name: string; vol: number }[] = [];
  scenes.forEach((s, i) => {
    const tr = transInto(scenes, i);
    const prevEnd = i > 0 && scenes[i - 1].lines?.length ? starts[i - 1] + Math.round((scenes[i - 1].lines as { end: number }[]).slice(-1)[0].end * 30) + 2 : 0;
    if (tr?.whoosh) sfx.push({ at: Math.max(starts[i] - 4, prevEnd), name: "whoosh", vol: 0.3 });
    sfxFor(s).forEach(([t, name, vol]) => sfx.push({ at: starts[i] + Math.round(t * 30), name, vol }));
  });
  // voice lines in global frames; the music ducks under them
  const voice: { from: number; file: string; a: number; b: number }[] = [];
  scenes.forEach((s, i) =>
    (s.lines ?? []).forEach((l) =>
      voice.push({ from: starts[i] + Math.round(l.at * 30), file: l.file, a: starts[i] + l.words[0][0] * 30, b: starts[i] + l.end * 30 }),
    ),
  );
  const speaking = (f: number) =>
    voice.reduce((m, v) => Math.max(m, interpolate(f, [v.a - 9, v.a, v.b, v.b + 15], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })), 0);
  return (
    <AbsoluteFill style={{ background: C.cream }}>
      <TransitionSeries>
        {scenes.flatMap((s, i) => {
          const tr = transInto(scenes, i);
          const out: React.ReactNode[] = [];
          if (tr)
            out.push(
              <TransitionSeries.Transition key={`t${i}`} presentation={present(tr)} timing={linearTiming({ durationInFrames: tr.frames, easing: Easing.bezier(0.45, 0, 0.2, 1) })} />,
            );
          out.push(
            <TransitionSeries.Sequence key={`s${i}`} durationInFrames={sceneFrames(s)} premountFor={30}>
              <SceneView s={s} meta={meta} />
            </TransitionSeries.Sequence>,
          );
          return out;
        })}
      </TransitionSeries>
      <Progress parts={parts} total={total} />
      <Audio
        src={staticFile("audio/music.wav")}
        loop
        loopVolumeCurveBehavior="extend"
        volume={(f) =>
          (0.3 - 0.15 * speaking(f)) * interpolate(f, [0, 45, total - 75, total], [0, 1, 1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
        }
      />
      {voice.map((v, k) => (
        <Sequence key={`v${k}`} from={v.from} durationInFrames={Math.ceil(v.b - v.from) + 40} layout="none">
          <Audio src={staticFile(v.file)} />
        </Sequence>
      ))}
      {sfx.filter((x) => x.at >= 0 && x.at < total - 10).map((x, k) => (
        <Sequence key={k} from={x.at} durationInFrames={60} layout="none">
          <Audio src={staticFile(`audio/${x.name}.wav`)} volume={x.vol} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
