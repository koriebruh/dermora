// Consultation chat: sends the conversation (and, if allowed, the last analysis summary) to /api/consult.
// Replies are rendered as escaped text with a tiny markdown subset (bold, lists, paragraphs, allow-listed links):
// never raw HTML. Each reply comes with a server signature (sig/prev) that is sent back with it; the server rejects
// edited or invented assistant turns.
import { t, LANG } from './pastel.js';
const $ = (id) => document.getElementById(id);
const log = $('c-log'), input = $('c-input'), send = $('c-send');
const history = [];
const toolName = (n) => t(`js.konsul.tool.${n}`);

let analysis = null;
try { analysis = JSON.parse(localStorage.getItem('aj:last-analysis') || 'null'); } catch { analysis = null; }
if (analysis) {
  const sev = t(`js.konsul.sev.${analysis.severity_label}`);
  const top = (analysis.conclusions || []).slice(0, 3).map((c) => `${c.name} (${c.percent}%)`).join(', ');
  $('c-analysis').textContent = t('js.konsul.summary', { n: analysis.total, sev, top });
  $('c-use-wrap').classList.replace('hidden', 'flex');
}

const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// Links: only http(s) to shops / hosts the server saw in tool results (it also strips the rest server-side).
const hosts = new Set(['sociolla.com', 'beautyhaul.com', 'shopee.co.id', 'tokopedia.com', 'blibli.com']);
function safeUrl(url) {
  try {
    const u = new URL(url);
    const h = u.hostname.toLowerCase().replace(/^www\./, '');
    return /^https?:$/.test(u.protocol) && !u.username && [...hosts].some((a) => h === a || h.endsWith(`.${a}`)) ? u.href : null;
  } catch { return null; }
}
const fmt = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/(^|\s)\*(\S[^*]*?)\*(?=\s|$)/g, '$1<em>$2</em>');
function inline(s) {          // raw text -> safe HTML: links tokenized first, every other piece escaped
  let out = '', last = 0;
  for (const m of s.matchAll(/\[([^\]\n]{1,200})\]\(([^)\s]{1,500})\)|(https?:\/\/[^\s<>()[\]"'`]+)/g)) {
    const label = m[1] ?? m[3], href = safeUrl(m[2] ?? m[3]);
    out += fmt(s.slice(last, m.index)) + (href ? `<a href="${esc(href)}" target="_blank" rel="noopener noreferrer nofollow">${esc(label)}</a>` : esc(label));
    last = m.index + m[0].length;
  }
  return out + fmt(s.slice(last));
}
function md(text) {
  return text.split(/\n{2,}/).map((b) => {
    const lines = b.split('\n');
    if (lines.every((l) => /^\s*[-•*]\s+/.test(l))) return `<ul>${lines.map((l) => `<li>${inline(l.replace(/^\s*[-•*]\s+/, ''))}</li>`).join('')}</ul>`;
    if (lines.every((l) => /^\s*\d+[.)]\s+/.test(l))) return `<ol>${lines.map((l) => `<li>${inline(l.replace(/^\s*\d+[.)]\s+/, ''))}</li>`).join('')}</ol>`;
    return `<p>${lines.map(inline).join('<br>')}</p>`;
  }).join('');
}

// One chat row; assistant rows carry Dr. Lumi's avatar (CSS hides it on consecutive assistant rows). Returns the bubble.
function bubble(kind, html) {
  const row = document.createElement('div');
  row.className = `row row--${kind}`;
  if (kind === 'ai') row.innerHTML = '<img class="ava" src="/static/img/konsep/logo.webp" alt="" width="36" height="36">';
  const d = document.createElement('div');
  d.className = `msg msg--${kind}`;
  d.innerHTML = html;          // html is always produced by md()/esc() above
  row.append(d); log.append(row); log.scrollTop = log.scrollHeight;
  return d;
}

async function ask(text) {
  text = text.trim();
  if (!text || send.disabled) return;
  bubble('me', esc(text));
  history.push({ role: 'user', content: text.slice(0, 1500) });
  input.value = ''; input.style.height = '';
  send.disabled = true;
  const typing = bubble('ai', `<span class="typing" aria-hidden="true"><span></span><span></span><span></span></span><span class="typing-label">${esc(t('js.konsul.typing'))}</span>`);
  try {
    const body = { messages: history.slice(-15), lang: LANG };   // odd window: always starts with a user turn
    if (analysis && $('c-use').checked) body.analysis = analysis;
    const r = await fetch('/api/consult', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    const data = await r.json().catch(() => ({}));
    if (r.status === 400) history.length = 0;   // signature no longer valid (e.g. server restarted): start over
    if (!r.ok) throw new Error(typeof data.detail === 'string' ? data.detail : t('js.konsul.fail'));
    (data.hosts || []).forEach((h) => hosts.add(h));
    typing.innerHTML = md(data.reply);
    history.push({ role: 'assistant', content: data.reply, sig: data.sig, prev: data.prev });   // verbatim: it is signed
    const used = [...new Set((data.tools || []).map(toolName))];
    $('c-tools').textContent = used.length ? t('js.konsul.used', { tools: used.join(', ') }) : '';
  } catch (e) {
    typing.className = 'msg msg--ai msg--err';
    typing.textContent = e instanceof TypeError ? t('js.konsul.noserver') : e.message;
    history.pop();
  } finally {
    send.disabled = false; input.focus(); log.scrollTop = log.scrollHeight;
  }
}

$('c-form').addEventListener('submit', (e) => { e.preventDefault(); ask(input.value); });
input.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); ask(input.value); } });
input.addEventListener('input', () => { input.style.height = 'auto'; input.style.height = `${Math.min(input.scrollHeight, 160)}px`; });
document.querySelectorAll('.qchip').forEach((b) => b.addEventListener('click', () => ask(b.textContent)));
$('c-clear').addEventListener('click', () => {
  history.length = 0;
  [...log.children].slice(1).forEach((n) => n.remove());   // keep the intro card
  $('c-tools').textContent = '';
});

const status = (key, state) => { $('c-status').textContent = t(key); $('c-status').dataset.state = state; };
fetch('/api/consult/status').then((r) => r.json()).then((s) => {
  status(s.available ? 'js.konsul.online' : 'js.konsul.off', s.available ? 'on' : 'off');
  if (!s.available) { send.disabled = true; input.disabled = true; }
}).catch(() => status('js.konsul.noconn', 'off'));

if (new URLSearchParams(location.search).get('pakai') === 'hasil' && analysis) ask(t('js.konsul.auto'));
