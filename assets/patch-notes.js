// Renders patch-notes-days.json or patch-notes-latest.json (built by tools/update_patch_notes.py) as one card per day:
// New releases first, then each Voyager, each item, then Systems. Used by the home page
// and /patch-notes/. Usage: PatchNotes.render(el, days, {term, base});
// PatchNotes.load(el, {base, file, roster}), where roster is a promise of voyagers.json if the page already has one.
window.PatchNotes = (() => {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const fmt = d => { const t = new Date(d + 'T12:00:00'); return isNaN(t) ? d : t.toLocaleDateString('en-US', {weekday:'short', month:'short', day:'numeric', year:'numeric'}); };
  const reEsc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  let ids = {};
  const loadRoster = (base, roster) => (roster || fetch(base + 'voyagers.json').then(r => r.json())).then(v => { for (const x of v) ids[x.name] = x.id; }).catch(() => {});

  function hl(s, term) {
    if (!term) return esc(s);
    return String(s ?? '').split(new RegExp('(' + reEsc(term) + ')', 'gi'))
      .map((part, i) => i % 2 ? '<mark>' + esc(part) + '</mark>' : esc(part)).join('');
  }
  const line = (n, term) => {
    const m = /^(Balance|Fix|Fixed|Bug fix|New [a-z ]*?):\s*/i.exec(n);
    return '<li>' + (m ? `<span class="lbl">${esc(m[1])}:</span> ${hl(n.slice(m[0].length), term)}` : hl(n, term)) + '</li>';
  };
  const list = (notes, term) => notes.length ? '<ul>' + notes.map(n => line(n, term)).join('') + '</ul>' : '';

  // Keep only notes that match the search; a header that matches keeps all its notes.
  function filterDay(g, t) {
    if (!t) return g;
    const has = n => n.toLowerCase().includes(t);
    const grp = arr => arr.map(x => x.name.toLowerCase().includes(t) ? x : {...x, notes: x.notes.filter(has)}).filter(x => x.notes.length);
    return {...g, new: {voyagers: grp(g.new.voyagers), items: grp(g.new.items), other: g.new.other.filter(has)},
      voyagers: grp(g.voyagers), items: grp(g.items), systems: g.systems.filter(has)};
  }
  const size = g => g.new.voyagers.concat(g.new.items, g.voyagers, g.items).reduce((a, x) => a + x.notes.length, 0) + g.new.other.length + g.systems.length;

  function head(name, base, kind) {
    const id = kind === 'v' && ids[name];
    const img = id ? `<img src="${base}assets/v/${esc(id)}-portrait.webp" alt="" loading="lazy" width="28" height="28">` : '';
    return `<h4>${img}<b>${esc(name)}</b></h4>`;
  }
  const groups = (arr, term, base, kind) => arr.map(x => `<div class="grp">${head(x.name, base, kind)}${list(x.notes, term)}</div>`).join('');

  function day(g, i, o) {
    const term = o.term || '', base = o.base || '';
    const n = g.new, parts = [];
    if (n.voyagers.length || n.items.length || n.other.length)
      parts.push(`<section class="sec new"><h3><b>New</b></h3>${groups(n.voyagers, term, base, 'v')}${groups(n.items, term, base, 'i')}${n.other.length ? `<div class="grp">${list(n.other, term)}</div>` : ''}</section>`);
    if (g.voyagers.length) parts.push(`<section class="sec"><h3><b>Voyagers</b></h3>${groups(g.voyagers, term, base, 'v')}</section>`);
    if (g.items.length) parts.push(`<section class="sec"><h3><b>Items</b></h3>${groups(g.items, term, base, 'i')}</section>`);
    if (g.systems.length) parts.push(`<section class="sec"><h3><b>Systems</b></h3>${list(g.systems, term)}</section>`);
    const count = term ? size(g) : g.count;
    const latest = i < 1 && !term;
    const titles = g.titles.slice(0, 3).join(' · ') + (g.titles.length > 3 ? ` · and ${g.titles.length - 3} more` : '');
    return `<details class="note${latest ? ' new' : ''}"${i < 1 || term ? ' open' : ''}><summary><time datetime="${esc(g.date)}">${esc(fmt(g.date))}</time><span class="cnt">${count} ${count === 1 ? 'Change' : 'Changes'}</span>${latest ? '<span class="tag">Latest</span>' : ''}${g.titles.length ? `<span class="sub">${esc(titles)}</span>` : ''}</summary><div class="body">${parts.join('')}</div></details>`;
  }

  function render(el, days, o = {}) {
    const t = (o.term || '').trim().toLowerCase();
    const shown = days.map(g => filterDay(g, t)).filter(g => !t || size(g));
    if (!shown.length) { el.innerHTML = `<p class="empty">No notes match “${esc(o.term)}”.</p>`; return; }
    el.innerHTML = shown.map((g, i) => day(g, i, {...o, term: (o.term || '').trim()})).join('');
  }

  function load(el, o = {}) {
    const base = o.base || '';
    return Promise.all([fetch(base + (o.file || 'patch-notes-days.json'), {cache: 'no-cache'}).then(r => { if (!r.ok) throw 0; return r.json(); }), loadRoster(base, o.roster)])
      .then(([d]) => { render(el, d, o); return d; })
      .catch(() => { el.textContent = 'Patch notes could not load.'; return null; });
  }
  return {render, load};
})();
