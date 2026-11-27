import { loadFont as fredoka } from "@remotion/google-fonts/Fredoka";
import { loadFont as nunito } from "@remotion/google-fonts/Nunito";
import { loadFont as gochi } from "@remotion/google-fonts/GochiHand";
import { loadFont as mono } from "@remotion/google-fonts/JetBrainsMono";

export const C = {
  cream: "#fff8f1",
  ink: "#2d2a32",
  mint: "#a8e6cf",
  mintDeep: "#3dbf95",
  peach: "#ffc4ad",
  sky: "#a8d8ff",
  butter: "#ffe38a",
  pink: "#ffb3cb",
  white: "#ffffff",
  muted: "#6b6573",
};

export const F = {
  head: fredoka("normal", { weights: ["500", "600", "700"], subsets: ["latin"] }).fontFamily,
  body: nunito("normal", { weights: ["400", "600", "700", "800"], subsets: ["latin"] }).fontFamily,
  hand: gochi("normal", { weights: ["400"], subsets: ["latin"] }).fontFamily,
  mono: mono("normal", { weights: ["400", "700"], subsets: ["latin"] }).fontFamily,
};

export const FPS = 30;

/** Indonesian number format: decimal comma, dot thousands. */
export const fmt = (v: number, digits = 0) =>
  v.toLocaleString("id-ID", { minimumFractionDigits: digits, maximumFractionDigits: digits });

export const sticker = (bg: string = C.white): React.CSSProperties => ({
  background: bg,
  border: `2px solid ${C.ink}`,
  borderRadius: 28,
  boxShadow: `5px 5px 0 ${C.ink}`,
});
