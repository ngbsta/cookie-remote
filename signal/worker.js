/* ---- the introduction service ----
   Brings a phone and a PC together that are not in the same network. It passes on letters that it cannot open and keeps nothing: once the two have
   found each other they talk directly, and nothing of that goes through here. Whoever takes this over can keep them apart, but not come between
   them, see docs/remote.md.

   A PC takes a hub by showing the key whose hash is the hub's name. It says which slots it knows, one for each phone and each open invitation. For a slot it did
   not name the answer is the same as for a PC that is switched off, so nobody can find out from here whether there is one.

   Not every phone gets a WebSocket through: iCloud Private Relay holds them back on an iPhone, and so do some networks. Such a phone sends its first letter as a plain request. What it would
   have heard over the line comes back in the answer, line by line, and whatever it has to add goes to the number that the first line gives it. */
import { DurableObject } from 'cloudflare:workers';

const LONGEST = 16000, LETTERS = 12, PHONES = 24, SLOTS = 200, PATIENCE = 45000, ID = /^[\w-]{22}$/, CALL = /^[\w-]{36}$/;
const say = o => JSON.stringify(o), older = (a, b) => { const [x, y] = [a, b].map(v => v.split('.').map(Number)); for (let i = 0; i < 3; i++) if (x[i] !== y[i]) return !(x[i] > y[i]); return false; };
async function nameOf(key) { const h = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(key))); return btoa(String.fromCharCode(...h.slice(0, 16))).replace(/\+/g, '-').replace(/\//g, '_').slice(0, 22); }
/* Says one thing and hangs up. A browser cannot see the status of a connection that was refused, only that there was none. */
function only(o) { const [mine, theirs] = Object.values(new WebSocketPair()); theirs.accept(); theirs.send(say(o)); theirs.close(1000); return new Response(null, { status: 101, webSocket: mine }); }

export default {
  async fetch(q, env) {
    const [, v, hub, slot, call, more] = new URL(q.url).pathname.split('/'), line = q.headers.get('Upgrade') === 'websocket';
    if (!line && (q.method !== 'POST' || !slot)) return new Response('Cookimote\n', { status: v ? 404 : 200 });
    if (v !== '1' || !ID.test(hub) || more !== undefined || (slot !== undefined && !ID.test(slot)) || (call !== undefined && (line || !CALL.test(call)))) return new Response(null, { status: 404 });
    // No other page may send its visitors here.
    const from = q.headers.get('Origin'); if (from && !env.DOORS.split(' ').includes(from)) return new Response(null, { status: 403 });
    // One home, not one device: a provider hands out whole ranges of the long addresses.
    const ip = (q.headers.get('CF-Connecting-IP') || '').split(':'), who = ip.length > 1 ? ip.slice(0, 4).join(':') : ip[0];
    const may = !call && !(await env.CALLS.limit({ key: who })).success ? null : env.HUBS.get(env.HUBS.idFromName(hub));
    if (line) return may ? may.fetch(q) : slot ? only({ t: 'busy' }) : new Response(null, { status: 429 });
    const said = may ? await may.fetch(q) : new Response(say({ t: 'busy' }) + '\n');
    return new Response(said.body, { status: said.status, headers: { 'Content-Type': 'application/x-ndjson', 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store', ...(from && { 'Access-Control-Allow-Origin': from, Vary: 'Origin' }) } });
  },
};

/* One for each PC. It sleeps while nobody writes, so what it has to know hangs on the connections themselves. */
export class Hub extends DurableObject {
  // Asked by a PC now and then whether anybody is still there. Answered without waking anything.
  constructor(ctx, env) { super(ctx, env); this.calls = new Map(); ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair('ping', 'pong')); }
  open(tag) { return this.ctx.getWebSockets(tag).filter(s => s.readyState === 1); }
  async fetch(q) {
    const [, , hub, slot, call] = new URL(q.url).pathname.split('/'); if (q.method === 'POST') return this.plain(slot, call, await q.text());
    const [mine, theirs] = Object.values(new WebSocketPair());
    if (!slot) {
      if (await nameOf(q.headers.get('X-Cookimote-Key') || '') !== hub) return new Response(null, { status: 404 });
      for (const s of this.open('pc')) s.close(4001, 'replaced');
      this.ctx.acceptWebSocket(theirs, ['pc']); theirs.serializeAttachment({ slots: [] });
    } else {
      const [pc] = this.open('pc'), all = this.open('phone'); if (!pc || !pc.deserializeAttachment().slots.includes(slot)) return only({ t: 'away' });
      if (all.length >= PHONES) all[0].close(4002, 'too many');
      const n = crypto.randomUUID(); this.ctx.acceptWebSocket(theirs, ['phone', n]); theirs.serializeAttachment({ n, slot, left: LETTERS });
    }
    return new Response(null, { status: 101, webSocket: mine });
  }
  /* The same without a line. A call is only known as long as its answer is being read, and that keeps this one awake. */
  plain(slot, call, m) {
    const [pc] = this.open('pc'), old = this.calls.get(call); if (m.length > LONGEST) return new Response(null, { status: 413 });
    if (call) { if (!pc || !old || old.slot !== slot || --old.left < 0) return new Response(null, { status: 404 }); pc.send(say({ t: 'letter', from: call, slot, m })); return new Response(null, { status: 204 }); }
    if (!pc || !pc.deserializeAttachment().slots.includes(slot)) return new Response(say({ t: 'away' }) + '\n');
    if (this.calls.size >= PHONES) this.calls.values().next().value.end();
    const n = crypto.randomUUID(), { readable, writable } = new TransformStream(), w = writable.getWriter(), bytes = new TextEncoder();
    const me = { slot, left: LETTERS - 1, say: o => { w.write(bytes.encode(say(o) + '\n')).catch(me.end); }, end: () => { this.calls.delete(n); clearTimeout(me.until); w.close().catch(() => {}); } };
    me.until = setTimeout(me.end, PATIENCE); this.calls.set(n, me); me.say({ t: 'call', n }); pc.send(say({ t: 'letter', from: n, slot, m }));
    return new Response(readable);
  }
  webSocketMessage(s, m) {
    let v; try { v = JSON.parse(m); } catch (e) {}
    if (typeof m !== 'string' || m.length > LONGEST || !v) return s.close(1008, 'nonsense');
    const me = s.deserializeAttachment();
    if (me.slots) {
      if (v.t === 'hello') {
        // The one thing that can be done to a PC from here: telling it that its version is no longer safe. It switches remote access off then.
        if (typeof v.ver !== 'string' || older(v.ver, this.env.OLDEST_SAFE)) { s.send(say({ t: 'unsafe' })); return s.close(1000); }
        s.serializeAttachment({ slots: (Array.isArray(v.slots) ? v.slots : []).filter(x => ID.test(x)).slice(0, SLOTS) }); s.send(say({ t: 'hello' }));
      } else if (v.t === 'letter' && typeof v.to === 'string') { const o = { t: 'letter', m: String(v.m) }; for (const p of this.open(v.to)) p.send(say(o)); this.calls.get(v.to)?.say(o); }
    } else if (v.t === 'letter') {
      if (--me.left < 0) return s.close(1008, 'too many');
      s.serializeAttachment(me); const [pc] = this.open('pc');
      if (pc) pc.send(say({ t: 'letter', from: me.n, slot: me.slot, m: String(v.m) })); else { s.send(say({ t: 'away' })); s.close(1000); }
    }
  }
  webSocketClose(s, code) { try { s.close(code === 1005 || code === 1006 ? 1000 : code); } catch (e) {} }
}
