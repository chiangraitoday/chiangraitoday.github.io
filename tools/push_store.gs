/**
 * Chiang Rai Today: the list of phones that turned on notifications (step 74, 24 Dec 2026).
 * Runs in the owner's Google account as a web app. Keeps, for each phone, the delivery code its browser made, the two keys that go with it,
 * and the language. No name, number, email, location or time. Turning notifications off deletes the line.
 *
 * Set up: script.google.com, New project, paste this whole file, Save. Deploy > New deployment > Web app.
 * Execute as: Me. Who has access: Anyone. Copy the web app address into site.json, "push", "store".
 * After any change here: Deploy > Manage deployments > edit > New version. The address stays the same.
 *
 * Anyone can add or remove a code they hold. Reading the list needs the pass; only its fingerprint is written here, so this file is not secret.
 */
const PASS_FINGERPRINT = 'e3508f7cdac0147eea739783615d1727361fe4f30be3c03623285e672f17ff86';
const MAX = 900;   // Google keeps about 500 KB here; one phone takes about 500 characters

function doPost(e) {
  let r = { ok: false };
  try {
    const q = JSON.parse(e.postData.contents), p = PropertiesService.getScriptProperties();
    if (q.op === 'add' && good_(q.sub)) {
      const lock = LockService.getScriptLock(); lock.waitLock(8000);
      try {
        const id = id_(q.sub.endpoint), has = p.getProperty(id);
        if (has || p.getKeys().length < MAX) {
          p.setProperty(id, JSON.stringify({ endpoint: q.sub.endpoint, keys: { p256dh: q.sub.keys.p256dh, auth: q.sub.keys.auth }, lang: q.lang === 'th' ? 'th' : 'en' }));
          r = { ok: true };
        } else r = { ok: false, full: true };
      } finally { lock.releaseLock(); }
    } else if (q.op === 'del' && typeof q.endpoint === 'string') { p.deleteProperty(id_(q.endpoint)); r = { ok: true }; }
    else if ((q.op === 'list' || q.op === 'drop') && hex_(String(q.token || '')) === PASS_FINGERPRINT) {
      if (q.op === 'list') { const a = p.getProperties(); r = { ok: true, subs: Object.keys(a).filter(k => k.indexOf('s_') === 0).map(k => JSON.parse(a[k])) }; }
      else { (q.endpoints || []).slice(0, MAX).forEach(x => p.deleteProperty(id_(x))); r = { ok: true }; }
    }
  } catch (x) { r = { ok: false }; }
  return ContentService.createTextOutput(JSON.stringify(r)).setMimeType(ContentService.MimeType.JSON);
}
function good_(s) {
  return !!s && typeof s.endpoint === 'string' && s.endpoint.length < 1200 && !!s.keys && /^[\w-]{80,100}=*$/.test(s.keys.p256dh) && /^[\w-]{20,30}=*$/.test(s.keys.auth) &&
    /^https:\/\/(fcm\.googleapis\.com|web\.push\.apple\.com|[\w-]+\.push\.apple\.com|[\w.-]+\.push\.services\.mozilla\.com|[\w.-]+\.notify\.windows\.com)\//.test(s.endpoint);
}
function hex_(t) { return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, t, Utilities.Charset.UTF_8).map(b => ('0' + (b & 255).toString(16)).slice(-2)).join(''); }
function id_(t) { return 's_' + hex_(t).slice(0, 40); }
