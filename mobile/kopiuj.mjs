// Kopiuje aplikację (index.html + manifest + ikony) z korzenia repo do mobile/www — webDir Capacitora.
import { cpSync, mkdirSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
const tu = dirname(fileURLToPath(import.meta.url)), root = join(tu, ".."), www = join(tu, "www");
rmSync(www, { recursive: true, force: true }); mkdirSync(www);
for (const f of ["index.html", "manifest.webmanifest", "sw.js", "icon-180.png", "icon-512.png"]) cpSync(join(root, f), join(www, f));
console.log("mobile/www gotowe");
