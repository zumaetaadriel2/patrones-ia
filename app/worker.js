// Entrega la app y guarda el avance de cada persona. Va detrás de Cloudflare Access, que identifica a quien entra.
// La página se importa como texto, no como «assets»: con assets, Cloudflare no pasa `ctx.access` al Worker.
import pagina from "./app/index.html";

const MAXIMO = 1024 * 1024; // el avance completo ocupa unos 200 KB
const json = (dato, status = 200) => Response.json(dato, { status, headers: { "Cache-Control": "no-store" } });

let etiqueta;
async function entregar(request) {
  if (!etiqueta) {
    const huella = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(pagina));
    etiqueta = `"${[...new Uint8Array(huella)].slice(0, 12).map((x) => x.toString(16).padStart(2, "0")).join("")}"`;
  }
  const headers = { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "private, no-cache", ETag: etiqueta, "X-Robots-Tag": "noindex" };
  // Al comprimir, Cloudflare puede marcar la etiqueta como débil (W/).
  if (request.headers.get("If-None-Match")?.replace(/^W\//, "") === etiqueta) return new Response(null, { status: 304, headers });
  return new Response(request.method === "HEAD" ? null : pagina, { headers });
}

async function avance(request, env, ctx) {
  const correo = (await ctx.access?.getIdentity())?.email?.toLowerCase();
  if (!correo) return json({ error: "Falta iniciar sesión." }, 403);
  const llave = `avance:${correo}`;
  if (request.method === "GET") return json({ correo, avance: await env.AVANCE.get(llave, "json") });
  if (request.method !== "PUT") return json({ error: "Método no permitido." }, 405);
  // Otra página no puede escribir con la sesión de esta persona.
  if (request.headers.get("Origin") !== new URL(request.url).origin) return json({ error: "Origen no permitido." }, 403);
  const texto = await request.text();
  if (texto.length > MAXIMO) return json({ error: "Demasiado grande." }, 413);
  let dato;
  try { dato = JSON.parse(texto); } catch { /* se rechaza abajo */ }
  if (typeof dato?.app !== "string" || !dato.cajas || typeof dato.cajas !== "object") return json({ error: "Formato no válido." }, 400);
  await env.AVANCE.put(llave, texto);
  return json({ correo });
}

export default {
  async fetch(request, env, ctx) {
    const { pathname } = new URL(request.url);
    if (pathname === "/api/avance") return avance(request, env, ctx);
    if (pathname !== "/" && pathname !== "/index.html") return new Response("No encontrado", { status: 404 });
    if (!["GET", "HEAD"].includes(request.method)) return new Response("Método no permitido", { status: 405 });
    return entregar(request);
  },
};
