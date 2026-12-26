// Split Indian-language text into whole letters (aksharas) for captions,
// typewriter effects, per-letter animation and truncation. No dependencies.
const SCRIPTS = [
  [0x900, 0x97f, 0x94d, [[0x915, 0x939], [0x958, 0x95f], [0x978, 0x97f]]], // Devanagari
  [0x980, 0x9ff, 0x9cd, [[0x995, 0x9b9], [0x9dc, 0x9df], [0x9f0, 0x9f1]]], // Bengali
  [0xa00, 0xa7f, 0xa4d, [[0xa15, 0xa39], [0xa59, 0xa5e]]], // Gurmukhi
  [0xa80, 0xaff, 0xacd, [[0xa95, 0xab9], [0xaf9, 0xaf9]]], // Gujarati
  [0xb00, 0xb7f, 0xb4d, [[0xb15, 0xb39], [0xb5c, 0xb5f], [0xb71, 0xb71]]], // Odia
  [0xb80, 0xbff, 0xbcd, [[0xb95, 0xbb9]]], // Tamil
  [0xc00, 0xc7f, 0xc4d, [[0xc15, 0xc39], [0xc58, 0xc5a]]], // Telugu
  [0xc80, 0xcff, 0xccd, [[0xc95, 0xcb9], [0xcdd, 0xcde]]], // Kannada
  [0xd00, 0xd7f, 0xd4d, [[0xd15, 0xd3a]]], // Malayalam
];
const TAMIL = SCRIPTS[5];
const scriptOf = (c) => SCRIPTS.find((s) => c >= s[0] && c <= s[1] && c !== 0x964 && c !== 0x965);
const graphemes = (text) => [...new Intl.Segmenter("en", { granularity: "grapheme" }).segment(text)].map((s) => s.segment);

function joins(prev, next) {
  const core = prev.replace(/\u200d+$/, "");
  const last = core.codePointAt(core.length - 1);
  const first = next.codePointAt(0);
  const s = scriptOf(first);
  if (!s || last !== s[2] || !s[3].some(([a, b]) => first >= a && first <= b)) return false;
  if (s !== TAMIL) return true;
  // Tamil shows its virama; only ksha and shri are joined letters
  return (core === "க்" && next[0] === "ஷ") || ((core === "ஸ்" || core === "ஶ்") && next.startsWith("ரீ"));
}

/** Units that must never be separated on screen. */
export function aksharas(text) {
  const out = [];
  for (const g of graphemes(text)) {
    const mark = /^[\p{M}\u200c\u200d]/u.test(g);
    if (out.length && (mark || joins(out[out.length - 1], g))) out[out.length - 1] += g;
    else out.push(g);
  }
  return out;
}

/** First n whole letters, for typewriter and karaoke effects. */
export const reveal = (text, n) => aksharas(text).slice(0, Math.max(0, n)).join("");

/** Shorten to at most n letters, with an ellipsis when something was cut. */
export function truncate(text, n, end = "…") {
  const a = aksharas(text);
  return a.length <= n ? text : a.slice(0, Math.max(0, n - 1)).join("").trimEnd() + end;
}
