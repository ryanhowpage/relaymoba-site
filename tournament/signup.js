// Shared code for the tournament signup pages (index.html and team.html).
// The API is the /cup/ part of the account service (tools/accounts/cup.go in the game repo).
// Local testing: serve the site on localhost and run the account service with --http 127.0.0.1:8080.
const API = ["localhost", "127.0.0.1"].includes(location.hostname) ? "http://127.0.0.1:8080/cup" : "https://accounts.relaymoba.com/cup";

const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const collapse = s => String(s).trim().split(/\s+/).filter(Boolean).join(" ");
const RESERVED = ["blue", "red", "green", "neutral", "admin"];

async function api(method, path, body, token) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = "Bearer " + token;
  let res;
  try {
    res = await fetch(API + path, {method, headers, body: body === undefined ? undefined : JSON.stringify(body)});
  } catch (_) {
    const e = new Error("Can't reach the signup server. Try again in a minute."); e.offline = true; throw e;
  }
  let data = {};
  try { data = await res.json(); } catch (_) {}
  if (!res.ok) { const e = new Error(data.error || `Error ${res.status}`); e.field = data.field; e.status = res.status; throw e; }
  return data;
}

function when(iso) {
  if (!iso) return "to be announced";
  return new Date(iso).toLocaleString(undefined, {weekday: "short", month: "short", day: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short"});
}

// ---- roster form ----
function rosterRows(tbody) {
  let h = "";
  for (let i = 0; i < 7; i++) {
    const lbl = i === 0 ? "1 · Captain" : i < 5 ? `${i + 1}` : `Sub ${i - 4}`;
    h += `<tr><td>${lbl}</td>
      <td><input type="text" id="ign${i}" aria-label="IGN, slot ${i + 1}" maxlength="20" autocomplete="off" placeholder="${i < 5 ? "Required" : "Optional"}"><span class="err" id="e-ign${i}"></span></td>
      <td><input type="text" id="dc${i}" aria-label="Discord username, slot ${i + 1}" maxlength="33" autocomplete="off" autocapitalize="none" spellcheck="false" placeholder="Discord username"><span class="err" id="e-dc${i}"></span></td></tr>`;
  }
  tbody.innerHTML = h;
}

function teamErr(v, taken) {
  const s = collapse(v); if (!s) return "Enter a team name.";
  if (s.length < 3) return "At least 3 characters."; if (s.length > 20) return `At most 20 characters (now ${s.length}).`;
  if (/[^A-Za-z0-9 \-_.'&]/.test(s)) return "Only letters, digits, spaces and - _ . ' & are allowed.";
  if (!/[A-Za-z0-9]/.test(s)) return "Needs at least one letter or digit.";
  if (RESERVED.includes(s.toLowerCase())) return "That name is reserved by the game.";
  if (taken.names.has(s.toLowerCase())) return "Another team already has that name.";
  return "";
}
function tagErr(v, taken) {
  const s = v.trim().toUpperCase(); if (!s) return "Enter a tri code.";
  if (!/^[A-Z0-9]{2,4}$/.test(s)) return "Use 3 letters or digits (2 to 4 allowed), like TSM, 100T or C9.";
  if (taken.tags.has(s)) return "Another team already has that tri code.";
  return "";
}
function ignErr(v, i, prev, taken) {
  const s = collapse(v); if (!s) return i < 5 ? "Required." : "";
  if (s.length < 3 || s.length > 16) return "3 to 16 characters.";
  if (/[^A-Za-z0-9 \-_.]/.test(s)) return "Letters, digits, spaces and - _ . only.";
  if (!/[A-Za-z0-9]/.test(s)) return "Needs a letter or digit.";
  if (prev.includes(s.toLowerCase())) return "Already on this roster.";
  if (taken.igns.has(s.toLowerCase())) return "This player is on another team.";
  return "";
}
function dcErr(v, ign, prev) {
  const s = v.trim().toLowerCase().replace(/^@/, ""); if (!s) return ign ? "Required so admins can reach this player." : "";
  if (!ign) return "Add this player's IGN too.";
  if (!/^[a-z0-9_.]{2,32}$/.test(s) || s.includes("..")) return "2 to 32 of a to z, 0 to 9, _ and .";
  if (prev.includes(s)) return "Already on this roster.";
  return "";
}

function colorErr(v) {
  let s = v.trim().toUpperCase(); if (!s) return "Pick a team color.";
  if (!s.startsWith("#")) s = "#" + s;
  return /^#[0-9A-F]{6}$/.test(s) ? "" : "Use a hex code like #4FC3F7.";
}
const normColor = v => { let s = v.trim().toUpperCase(); return s.startsWith("#") ? s : "#" + s; };

// Keeps the color picker and the hex box in step.
function wireColor() {
  $("colorpick").addEventListener("input", () => { $("color").value = $("colorpick").value.toUpperCase(); $("color").dispatchEvent(new Event("input", {bubbles: true})); });
  $("color").addEventListener("input", () => { if (!colorErr($("color").value)) $("colorpick").value = normColor($("color").value).toLowerCase(); });
}

// Logo checks before upload (the server checks again). Resolves "" when fine.
function logoErr(file) {
  return new Promise(resolve => {
    if (!file) return resolve("");
    if (!["image/png", "image/jpeg"].includes(file.type)) return resolve("Use a PNG or JPG.");
    if (file.size > 1024 * 1024) return resolve(`Logos can be 1 MB at most (this one is ${(file.size / 1048576).toFixed(1)} MB).`);
    const url = URL.createObjectURL(file), img = new Image();
    img.onload = () => {
      const w = img.naturalWidth, h = img.naturalHeight;
      resolve(w !== h ? `Logos must be square (this one is ${w}×${h}).` : w < 256 || w > 2048 ? `Logos must be 256×256 to 2048×2048 (this one is ${w}×${h}).` : "");
      $("logo-prev").src = url; $("logo-prev").hidden = false;
    };
    img.onerror = () => resolve("That file doesn't open as an image.");
    img.src = url;
  });
}

async function uploadLogo(id, token, file) {
  let res;
  try { res = await fetch(`${API}/v1/teams/${id}/logo`, {method: "PUT", headers: {"Content-Type": file.type, Authorization: "Bearer " + token}, body: file}); }
  catch (_) { throw new Error("Can't reach the signup server to upload the logo."); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { const e = new Error(data.error || `Error ${res.status}`); e.field = "logo"; throw e; }
  return data;
}

function setErr(id, msg) {
  const e = $("e-" + id), inp = $(id);
  if (e) e.textContent = msg;
  if (inp) inp.setAttribute("aria-invalid", msg ? "true" : "false");
  return !msg;
}

// Checks the form; `show` marks every field, otherwise only filled ones. Returns true when valid.
function validate(show, taken) {
  let ok = true;
  const mark = (id, msg) => { if (show || $(id).value) ok = setErr(id, msg) && ok; else { setErr(id, ""); ok = ok && !msg; } };
  mark("tname", teamErr($("tname").value, taken));
  mark("tag", tagErr($("tag").value, taken));
  mark("color", colorErr($("color").value));
  if ($("e-logo").textContent) ok = false;
  const igns = [], dcs = [];
  for (let i = 0; i < 7; i++) {
    const iv = $("ign" + i).value, dv = $("dc" + i).value;
    mark("ign" + i, ignErr(iv, i, igns, taken));
    const ign = collapse(iv);
    mark("dc" + i, dcErr(dv, ign, dcs));
    if (ign) igns.push(ign.toLowerCase());
    dcs.push(dv.trim().toLowerCase().replace(/^@/, ""));
  }
  return ok;
}

function collect(playerRows = []) {
  const players = [];
  for (let i = 0; i < 7; i++) {
    const ign = collapse($("ign" + i).value);
    if (!ign) continue;
    playerRows.push(i);
    players.push({ign, discord: $("dc" + i).value.trim().toLowerCase().replace(/^@/, "")});
  }
  return {name: collapse($("tname").value), tricode: $("tag").value.trim().toUpperCase(), color: normColor($("color").value), players};
}

function fill(team) {
  $("tname").value = team.name; $("tag").value = team.tricode;
  $("color").value = team.color; if (team.color) $("colorpick").value = team.color.toLowerCase();
  if (team.logo) { $("logo-prev").src = API + team.logo; $("logo-prev").hidden = false; }
  for (let i = 0; i < 7; i++) {
    const p = team.players[i] || {};
    $("ign" + i).value = p.ign || ""; $("dc" + i).value = p.discord || "";
  }
}

// Puts a server refusal next to its field (e.g. "players.2.ign" -> ign2).
function showServerError(err, playerRows = []) {
  if (!err.field) return false;
  const m = /^players\.(\d+)\.(ign|discord)$/.exec(err.field);
  const id = err.field === "name" ? "tname" : err.field === "tricode" ? "tag" : err.field === "color" ? "color" : err.field === "logo" ? "logo" : m ? (m[2] === "ign" ? "ign" : "dc") + playerRows[m[1]] : null;
  if (!id || !$(id)) return false;
  setErr(id, err.message); $(id).focus(); return true;
}

function wireLogo() {
  $("logo").addEventListener("change", async () => {
    const f = $("logo").files[0];
    if (!f) { $("logo-prev").hidden = true; setErr("logo", ""); return; }
    setErr("logo", await logoErr(f));
  });
}

function emptyTaken() { return {names: new Set(), tags: new Set(), igns: new Set()}; }

function phaseText(ev) {
  return {
    not_open: "Signups open soon.", upcoming: `Signups open ${when(ev.open_at)}.`, open: `Signups close ${when(ev.deadline)}.`,
    locked: `Rosters are locked. Check-in opens ${when(ev.checkin_opens)}.`, checkin: `Check-in is open until ${when(ev.first_match)}.`,
    started: "The event has started.", final: "The field is final."
  }[ev.phase] || "";
}
