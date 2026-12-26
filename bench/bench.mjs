// Run by bench.py. Writes one js_<tool> file per JavaScript renderer.
import fs from "fs";
import path from "path";
const [font, out] = process.argv.slice(2);
const T = "हिन्दी क्षत्रिय विद्यार्थी", W = 900, H = 110, F = fs.readFileSync(font);
const save = (n, b) => fs.writeFileSync(path.join(out, "js_" + n), b);
const run = async (n, f) => { try { await f(); } catch (e) { console.error(n, "skipped:", String(e).slice(0, 100)); } };

await run("jsPDF", async () => {
  const { jsPDF } = await import("jspdf");
  const d = new jsPDF({ unit: "pt", format: [W, H], orientation: "l" });
  d.addFileToVFS("d.ttf", F.toString("base64")); d.addFont("d.ttf", "D", "normal");
  d.setFont("D"); d.setFontSize(56); d.text(T, 20, 70);
  save("jsPDF.pdf", Buffer.from(d.output("arraybuffer")));
});
await run("PDFKit", async () => {
  const PDFDocument = (await import("pdfkit")).default;
  const d = new PDFDocument({ size: [W, H], margin: 0 }), parts = [];
  d.on("data", (c) => parts.push(c));
  const end = new Promise((r) => d.on("end", r));
  d.font(font).fontSize(56).text(T, 20, 10); d.end(); await end;
  save("PDFKit.pdf", Buffer.concat(parts));
});
await run("pdf-lib", async () => {
  await import("regenerator-runtime/runtime.js");
  const { PDFDocument } = await import("pdf-lib");
  const d = await PDFDocument.create();
  d.registerFontkit((await import("@pdf-lib/fontkit")).default);
  d.addPage([W, H]).drawText(T, { x: 20, y: 40, size: 56, font: await d.embedFont(F) });
  save("pdf-lib.pdf", await d.save());
});
await run("Satori", async () => {
  const satori = (await import("satori")).default, { Resvg } = await import("@resvg/resvg-js");
  const s = await satori({ type: "div", props: { style: { display: "flex", fontSize: 56, fontFamily: "D", background: "white", width: W, height: H }, children: T } },
    { width: W, height: H, fonts: [{ name: "D", data: F, weight: 400, style: "normal" }] });
  save("Satori.png", new Resvg(s).render().asPng());
});
await run("resvg-js", async () => {
  const { Resvg } = await import("@resvg/resvg-js");
  const s = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}"><rect width="100%" height="100%" fill="white"/><text x="20" y="70" font-size="56">${T}</text></svg>`;
  save("resvg-js_with_SVG_text.png", new Resvg(s, { font: { fontFiles: [font], loadSystemFonts: false } }).render().asPng());
});
await run("napi canvas", async () => {
  const C = await import("@napi-rs/canvas");
  C.GlobalFonts.registerFromPath(font, "D");
  const c = C.createCanvas(W, H), x = c.getContext("2d");
  x.fillStyle = "white"; x.fillRect(0, 0, W, H); x.fillStyle = "black"; x.font = "56px D"; x.fillText(T, 20, 70);
  save("napi-rs_canvas.png", c.toBuffer("image/png"));
});
