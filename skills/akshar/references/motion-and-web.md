# Captions, animation and web pages

## Split by akshara, not character

हिन्दी is 6 characters but 2 whole letters: हि and न्दी. `"हिन्दी".split("")` in separate elements shows loose vowel signs on dotted circles.

```js
import { aksharas, reveal, truncate } from "./akshar.mjs";
aksharas("क्षत्रिय");          // ["क्ष", "त्रि", "य"]
reveal("हिन्दी", 1);            // "हि"      typewriter frame
truncate(title, 24);           // safe cut with an ellipsis
```

```python
from akshar import split
split("क्षत्रिय")               # same result
```

`Intl.Segmenter` alone is not enough. In Node 22 (Unicode 17) it keeps Hindi and Bengali joins whole but still cuts these:

| Text | `Intl.Segmenter` | Whole letters |
|---|---|---|
| ಕ್ಷಮಿಸಿ (Kannada) | ಕ್ · ಷ · ಮಿ · ಸಿ | ಕ್ಷ · ಮಿ · ಸಿ |
| ਪ੍ਰੇਮ (Punjabi) | ਪ੍ · ਰੇ · ਮ | ਪ੍ਰੇ · ਮ |
| ஸ்ரீ (Tamil) | ஸ் · ரீ | ஸ்ரீ |

Older runtimes cut Hindi joins too.

## Animation

- Prefer word-by-word. It reads better and always shapes correctly.
- For per-letter motion, wrap each akshara in one `inline-block` span. The headline can show a hairline gap at the seams, so check a still at full size.
- For a typewriter effect, redraw `reveal(text, n)` each frame. Slicing by index shows wrong letters on the way: हिन, then हिन्.
- For karaoke captions, colour whole words. A colour change inside a joined letter is not possible in most tools.
- Time captions by words or aksharas per second. Character counts are misleading.

## CSS

```css
:lang(hi), :lang(mr) { font-family: "Noto Sans Devanagari", sans-serif; }
:lang(hi), :lang(mr), :lang(bn), :lang(ta), :lang(te) { letter-spacing: 0; line-height: 1.6; }
p { overflow-wrap: break-word; }   /* not word-break: break-all */
```

Set `lang` on the element. `-webkit-text-stroke` draws outlines through the joins between letters; for an outline, put a stroked copy behind a solid one, or use `text-shadow`.

Wait for `document.fonts.ready` before a screenshot or a video frame, or the fallback font may be captured.
