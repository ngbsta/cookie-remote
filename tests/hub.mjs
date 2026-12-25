/* The introduction service on this machine, in Cloudflare's own runtime (npm ci in signal/).
     node hub.mjs <port> <origin of the page> [oldest safe version] [calls a minute]
   As a module it gives the same to test_signal.mjs. MINIFLARE says where that was installed, if not in signal/. */
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const { Miniflare, convertV4MiniflareOptions } = createRequire(process.env.MINIFLARE ? process.env.MINIFLARE + '/x.js' : new URL('../signal/x.js', import.meta.url))('miniflare');
export async function hub(port, door, safe = '3.0.0', calls = 400) {
  const m = new Miniflare(convertV4MiniflareOptions({ modules: true, script: readFileSync(new URL('../signal/worker.js', import.meta.url), 'utf8'), compatibilityDate: '2026-07-01', host: '0.0.0.0', port: +port,
    durableObjects: { HUBS: { className: 'Hub', useSQLite: true } }, ratelimits: { CALLS: { namespace_id: '1', simple: { limit: +calls, period: 60 } } }, bindings: { OLDEST_SAFE: safe, DOORS: door } }));
  await m.ready; return m;
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) { await hub(...process.argv.slice(2)); console.log('ready'); }
