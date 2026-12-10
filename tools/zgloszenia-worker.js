// Cloudflare Worker: przyjmuje zgłoszenia z gry i zakłada Issue w repozytorium GitHub.
// Zmienne (Settings → Variables): GH_REPO = "Thenatoorat1/Ostatni-Peron", GH_TOKEN = sekret (token z uprawnieniem Issues: Read and write tylko dla tego repo),
// ALLOW_ORIGIN = "https://thenatoorat1.github.io"
export default {
  async fetch(req, env) {
    const origin = req.headers.get('Origin') || '';
    const cors = { 'Access-Control-Allow-Origin': env.ALLOW_ORIGIN, 'Access-Control-Allow-Methods': 'POST, OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type', 'Vary': 'Origin' };
    if (req.method === 'OPTIONS') return new Response(null, { headers: cors });
    if (req.method !== 'POST' || origin !== env.ALLOW_ORIGIN) return new Response('no', { status: 403, headers: cors });
    let p; try { p = await req.json(); } catch { return new Response('bad', { status: 400, headers: cors }); }
    const text = String(p.text || '').trim().slice(0, 1500);
    if (text.length < 5) return new Response('short', { status: 400, headers: cors });
    const bug = p.type === 'bug';
    const clean = v => String(v ?? '').replace(/[`<>@]/g, '').slice(0, 120);
    const body = `${text.replace(/@/g, '@​')}\n\n---\nWersja: ${clean(p.ver)}\nEkran: ${clean(p.screen)}\nPozycja: ${clean(JSON.stringify(p.pos))}\nObrót: ${clean(p.rot)}\nPrzeglądarka: ${clean(p.ua)}`;
    const title = (bug ? 'Błąd: ' : 'Sugestia: ') + text.split('\n')[0].slice(0, 70);
    const r = await fetch(`https://api.github.com/repos/${env.GH_REPO}/issues`, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${env.GH_TOKEN}`, 'Accept': 'application/vnd.github+json', 'User-Agent': 'ostatni-peron-zgloszenia', 'Content-Type': 'application/json' },
      body: JSON.stringify({ title, body, labels: [bug ? 'zgłoszony błąd' : 'sugestia z gry'] })
    });
    return new Response(r.ok ? 'ok' : 'gh', { status: r.ok ? 200 : 502, headers: cors });
  }
};
