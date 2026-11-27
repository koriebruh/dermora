import React from "react";
import { CalculateMetadataFunction, Composition, staticFile } from "remotion";
import { Main } from "./Main";
import type { Meta } from "./scenes";
import narration from "./narration.json";
import { FPS, FULL, NLine, Scene, VLine, plan, totalFrames } from "./timeline";

// Committed defaults are placeholders; scripts/video/render.mjs passes the real values from the
// gitignored docs/laporan/src/00_meta.local.yaml as --props.
const meta: Meta = {
  name: "[NAMA LENGKAP]", nim: "[NIM]", kelas: "[KELAS]", prodi: "[PROGRAM STUDI]", dosen: "[DOSEN PENGAMPU]",
  mata_kuliah: "Kecerdasan Buatan", universitas: "Universitas Pamulang",
};

type Props = { scenes: Scene[]; meta: Meta };

// Scene lengths follow the voice-over (public/voice/scenes.json from scripts/video/make_voice.py).
const fit: CalculateMetadataFunction<Props> = async ({ props }) => {
  const voice = (await (await fetch(staticFile("voice/scenes.json"))).json()) as Record<string, VLine[]>;
  const scenes = plan(FULL, narration.scenes as Record<string, NLine[]>, voice);
  const n = totalFrames(scenes);
  if (n < 435 * FPS || n > 465 * FPS) throw new Error(`duration ${(n / FPS).toFixed(1)}s outside 435-465s`);
  return { durationInFrames: n, props: { ...props, scenes } };
};

export const Root: React.FC = () => (
  <Composition id="Dermora" component={Main} calculateMetadata={fit} durationInFrames={13500} fps={FPS} width={1920} height={1080} defaultProps={{ scenes: FULL, meta }} />
);
