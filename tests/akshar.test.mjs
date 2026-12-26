import assert from "node:assert/strict";
import fs from "node:fs";
import { aksharas, reveal, truncate } from "../skills/akshar/scripts/akshar.mjs";

const dir = new URL("../skills/akshar/scripts/languages/", import.meta.url);
for (const f of fs.readdirSync(dir))
  for (const w of JSON.parse(fs.readFileSync(new URL(f, dir), "utf8")).words)
    assert.deepEqual(aksharas(w.text), w.aksharas, `${f} ${w.text}`);
assert.deepEqual(aksharas("a👨‍👩‍👧🇮🇳"), ["a", "👨‍👩‍👧", "🇮🇳"]);
assert.equal(reveal("हिन्दी", 1), "हि");
assert.equal(truncate("विद्यार्थी", 2), "वि…");
assert.equal(truncate("हिन्दी", 2), "हिन्दी");
console.log("akshar.mjs: all passed");
