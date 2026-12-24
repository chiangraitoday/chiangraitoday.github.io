/**
 * Chiang Rai Today: outside timer.
 *
 * GitHub's own timer skips most of its slots. This script is the backup that does not.
 * Every 10 minutes Google runs tick(). It reads the live page's age. Once the page is 15 minutes old it asks GitHub
 * for a run marked "timer" on every tick; GitHub's gate (build/fresh_gate.py) then rebuilds only if Air4Thai has a newer
 * reading than the page, or the page is 45 minutes old. So a new reading reaches the page within about 10 to 20 minutes,
 * and the air alerts are checked every 10 minutes. If the page stays old anyway, it emails you.
 * (Changed 17 Dec 2026. Before, it asked only at 50 minutes old, and every such run rebuilt.)
 *
 * It also reads the page's health file (health.json), which lists each data source and the time of its newest data.
 * If a source is missing from the page, or its data is older than its limit, for an hour, it emails you once.
 *
 * It also watches for earthquakes. Every run it asks the US Geological Survey, and every second run the Thai Meteorological Department,
 * for quakes in the last three hours. When a new one turns up that people in the city could have felt, or a nearby aftershock,
 * it asks GitHub to rebuild the page at once instead of waiting for the hour. For one "likely felt" it also emails you.
 *
 * It needs one secret: a GitHub token that may only start workflows in the site's repo.
 * The token lives in Project Settings, Script Properties, under the name GITHUB_TOKEN. Never in this code.
 *
 * Run setup() once to start the 10-minute timer. Run status() any time to see what it would do.
 */
const SITE = 'https://chiangraitoday.org/';
const REPO = 'chiangraitoday/chiangraitoday.github.io';
const WORKFLOW = 'refresh.yml';
const STALE_MIN = 50;          // the page counts as stale (for the alarm) from this age
const ASK_MIN = 15;            // from this age, ask GitHub for a "timer" run on every tick; its gate decides whether to rebuild
const RETRY_MIN = 9;           // wait at least this long between requests (one per 10-minute tick)
const BLIND_RETRY_MIN = 60;    // and this long when the page's age cannot be read at all
const NET_FAIL_MIN = 60;       // email about failed requests (no connection, or GitHub 5xx) only after this long
const ALARM_MIN = 180;         // email the owner when the page is this old...
const TRYING_MIN = 60;         // ...and this script has already been asking for rebuilds for this long
const ALARM_EVERY_MIN = 360;   // at most one email in this many minutes
const SOURCE_GRACE_MIN = 60;   // a data source must be missing or too old for this long before an email
const QUAKE_LOOKBACK_MIN = 180; // only quakes this recent start a rebuild
const QUAKE_GAP_MIN = 5;        // leave this long after any rebuild request before asking again for a quake
const CITY = [19.91, 99.83];    // Chiang Rai city
const SOURCE_CHECK_MAX_AGE = 120;  // only judge the sources while the page itself is being rebuilt; an old page has its own alarm

function tick() {
  const props = PropertiesService.getScriptProperties();
  const now = Date.now();
  const age = pageAgeMinutes_(now);                       // null when the page or its build time cannot be read
  const sinceLast = (now - Number(props.getProperty('LAST_DISPATCH') || 0)) / 60000;
  let note = 'Page age: ' + (age === null ? 'unknown' : Math.round(age) + ' min') + '.';
  let problem = '';

  // Earthquakes: a new quake that could have been felt, or a nearby aftershock, gets the page rebuilt now.
  const quakes = quakeNews_(props, now);
  if (quakes.length) {
    props.setProperty('QUAKE_PENDING', '1');
    const top = quakes.slice().sort(function (a, b) { return b.lvl - a.lvl || b.m - a.m; })[0];
    const lag = Math.round((now - top.t) / 60000);
    note += ' New quake: magnitude ' + top.m + ', ' + Math.round(top.km) + ' km from the city, ' + lag + ' min ago (' + top.src + ').';
    if (top.lvl === 2) {
      mail_(props, now, 'LAST_QUAKE_MAIL', 'Chiang Rai Today: earthquake likely felt in the city',
        'Magnitude ' + top.m + ', ' + Math.round(top.km) + ' km from the city, at ' + new Date(top.t).toISOString() + ' (UTC).\n'
        + 'First seen by this timer ' + lag + ' minutes after it happened, in the list from ' + top.src + '.\nThe page is being rebuilt now.\n\nSite: ' + SITE + '#eqSec');
    }
  }
  const due = age === null ? sinceLast >= BLIND_RETRY_MIN : (age >= ASK_MIN && sinceLast >= RETRY_MIN);
  if (due) {
    const token = props.getProperty('GITHUB_TOKEN');
    const code = token ? dispatch_(token, age === null || props.getProperty('QUAKE_PENDING') ? '' : 'timer') : 0;   // a plain run always builds: page age unknown, or a quake to show
    props.setProperty('LAST_DISPATCH', String(now));
    note += ' Asked GitHub to rebuild. Reply: ' + (code || 'no token set') + '.';
    if (code === 204) props.deleteProperty('NET_FAIL_SINCE');
    else if (code === -1 || code >= 500) {
      // Not a refusal: Google could not reach GitHub (-1), or GitHub had a server error (5xx). The next tick retries.
      // Email only if it keeps happening for an hour (17 Dec 2026: one -1 at 19:49 sent a misleading "token" email).
      if (!props.getProperty('NET_FAIL_SINCE')) props.setProperty('NET_FAIL_SINCE', String(now));
      const failing = (now - Number(props.getProperty('NET_FAIL_SINCE'))) / 60000;
      if (failing >= NET_FAIL_MIN) problem = 'Could not reach GitHub to ask for a rebuild for ' + Math.round(failing) + ' minutes (last reply: '
        + (code === -1 ? 'no connection' : 'HTTP ' + code) + '). Usually a Google or GitHub outage; check githubstatus.com.';
    } else {
      problem = code === 0 ? 'No GitHub token is set in Script Properties (GITHUB_TOKEN).'
        : (code === 401 ? 'GitHub refused the rebuild request (HTTP 401): the token has expired or was revoked. Make a new token and paste it into Script Properties (GITHUB_TOKEN).'
        : 'GitHub refused the rebuild request (HTTP ' + code + '). The token may have lost its permission, or the workflow file changed.');
    }
  }
  if (props.getProperty('QUAKE_PENDING')) {
    if (due) props.deleteProperty('QUAKE_PENDING');                  // the rebuild just requested covers it
    else if (sinceLast >= QUAKE_GAP_MIN) {
      const token = props.getProperty('GITHUB_TOKEN');
      const code = token ? dispatch_(token) : 0;
      props.setProperty('LAST_DISPATCH', String(now));
      props.deleteProperty('QUAKE_PENDING');
      note += ' Asked GitHub to rebuild for the quake. Reply: ' + (code || 'no token set') + '.';
    }
  }
  // Remember since when the page has been stale, so the alarm only goes off after rebuilds were tried and did not help.
  if (age !== null && age < STALE_MIN) props.deleteProperty('STALE_SINCE');
  else if (age !== null && !props.getProperty('STALE_SINCE')) props.setProperty('STALE_SINCE', String(now));
  const trying = (now - Number(props.getProperty('STALE_SINCE') || now)) / 60000;
  if (!problem && age !== null && age >= ALARM_MIN && trying >= TRYING_MIN) {
    problem = 'The page is ' + Math.round(age) + ' minutes old. Rebuilds are being requested but are not getting through. Check the Actions tab of the repo.';
  }
  console.log(note + (problem ? ' PROBLEM: ' + problem : ''));
  if (problem) alarm_(props, now, problem);
  if (age !== null && age < SOURCE_CHECK_MAX_AGE) {
    const quiet = quietSources_(props, now);
    if (quiet) {
      console.log('SOURCES: ' + quiet.replace(/\n/g, '; '));
      mail_(props, now, 'LAST_SOURCE_ALARM', 'Chiang Rai Today: a data source has gone quiet',
        'The page is refreshing, but these cards are missing or showing old data:\n\n' + quiet + '\n\nSite: ' + SITE + '\nDetails: ' + SITE + 'health.json');
    }
  }
  return note;
}

/**
 * Reads health.json and remembers since when each source has been missing or too old.
 * Returns one line per source that has been so for SOURCE_GRACE_MIN or longer, or '' when all is well or the file cannot be read.
 */
function quietSources_(props, now) {
  let h;
  try {
    const r = UrlFetchApp.fetch(SITE + 'health.json?t=' + now, { muteHttpExceptions: true, followRedirects: true });
    if (r.getResponseCode() !== 200) return '';
    h = JSON.parse(r.getContentText());
  } catch (e) {
    return '';
  }
  const src = (h && h.src) || {};
  let since = {};
  try { since = JSON.parse(props.getProperty('SOURCES_QUIET') || '{}'); } catch (e) { since = {}; }
  const lines = [];
  Object.keys(src).forEach(function (name) {
    const s = src[name];
    const age = s.at ? (now - Date.parse(s.at)) / 60000 : NaN;
    const missing = isNaN(age);
    if (!missing && age <= Number(s.limit)) { delete since[name]; return; }
    if (!since[name]) since[name] = now;
    if ((now - since[name]) / 60000 >= SOURCE_GRACE_MIN) {
      lines.push(name + (missing ? ': no data on the page' : ': newest data is ' + hours_(age) + ' hours old (limit ' + hours_(Number(s.limit)) + ')'));
    }
  });
  Object.keys(since).forEach(function (name) { if (!src[name]) delete since[name]; });
  props.setProperty('SOURCES_QUIET', JSON.stringify(since));
  return lines.join('\n');
}

function hours_(minutes) { return Math.round(minutes / 6) / 10; }

/** Distance in km between two points. */
function km_(la1, lo1, la2, lo2) {
  const p = Math.PI / 180;
  const x = Math.pow(Math.sin((la2 - la1) * p / 2), 2) + Math.cos(la1 * p) * Math.cos(la2 * p) * Math.pow(Math.sin((lo2 - lo1) * p / 2), 2);
  return 2 * 6371 * Math.asin(Math.sqrt(x));
}

/** The page's own rule: 2 = likely felt in the city, 1 = some people may have felt it lightly, 0 = neither. Keep in step with tpl.html. */
function feltLevel_(m, km) {
  if (km <= Math.pow(10, 0.4 * m - 0.05)) return 2;
  if (m >= 2.5 && km <= Math.min(350, Math.pow(10, 0.4 * m + 0.3))) return 1;
  return 0;
}

/**
 * Returns the quakes worth a rebuild that this timer has not seen before: could have been felt in the city, or magnitude 3 and up within 150 km.
 * Remembers what it has seen for a day in QUAKES_SEEN. The very first run only remembers, so it does not rebuild for old news.
 */
function quakeNews_(props, now) {
  const firstRun = props.getProperty('QUAKES_SEEN') === null;
  let seen;
  try { seen = JSON.parse(props.getProperty('QUAKES_SEEN') || '[]'); } catch (e) { seen = []; }
  seen = seen.filter(function (s) { return now - s[0] < 24 * 3600000; });
  const n = (Number(props.getProperty('QUAKE_TICKS') || 0) + 1) % 1000;
  props.setProperty('QUAKE_TICKS', String(n));
  let found = usgsQuakes_(now);
  if (n % 2 === 0) found = found.concat(tmdQuakes_(now));            // the Thai list is large, so it is read every second run
  const fresh = [];
  found.forEach(function (q) {
    if (!(q.m > 0) || isNaN(q.t) || now - q.t > QUAKE_LOOKBACK_MIN * 60000 || q.t > now + 5 * 60000) return;
    q.km = km_(CITY[0], CITY[1], q.la, q.lo);
    q.lvl = feltLevel_(q.m, q.km);
    if (!q.lvl && !(q.m >= 3 && q.km <= 150)) return;
    if (seen.some(function (s) { return Math.abs(s[0] - q.t) < 180000 && km_(s[1], s[2], q.la, q.lo) < 150; })) return;   // the same quake from the other list
    seen.push([q.t, q.la, q.lo]);
    fresh.push(q);
  });
  props.setProperty('QUAKES_SEEN', JSON.stringify(seen));
  return firstRun ? [] : fresh;
}

/** Recent quakes from the US Geological Survey: magnitude 3 and up within 800 km. Small and quick. Returns [] on any trouble. */
function usgsQuakes_(now) {
  try {
    const u = 'https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&latitude=' + CITY[0] + '&longitude=' + CITY[1]
      + '&maxradiuskm=800&minmagnitude=3&starttime=' + new Date(now - QUAKE_LOOKBACK_MIN * 60000).toISOString().slice(0, 19);
    const r = UrlFetchApp.fetch(u, { muteHttpExceptions: true });
    if (r.getResponseCode() !== 200) return [];
    return JSON.parse(r.getContentText()).features.map(function (f) {
      return { t: f.properties.time, m: f.properties.mag, la: f.geometry.coordinates[1], lo: f.geometry.coordinates[0], src: 'the US Geological Survey' };
    });
  } catch (e) {
    return [];
  }
}

/** Recent quakes from the Thai Meteorological Department's daily seismic feed, which also lists small local ones. Returns [] on any trouble. */
function tmdQuakes_(now) {
  try {
    const r = UrlFetchApp.fetch('https://data.tmd.go.th/api/DailySeismicEvent/v1/?uid=api&ukey=api12345&format=json', { muteHttpExceptions: true });
    if (r.getResponseCode() !== 200) return [];
    const out = [];
    (JSON.parse(r.getContentText()).DailyEarthquakes || []).forEach(function (e) {
      const t = Date.parse(String(e.DateTimeUTC).slice(0, 19).replace(' ', 'T') + 'Z');
      if (isNaN(t) || now - t > QUAKE_LOOKBACK_MIN * 60000) return;
      out.push({ t: t, m: Number(e.Magnitude), la: Number(e.Latitude), lo: Number(e.Longitude), src: 'the Thai Meteorological Department' });
    });
    return out;
  } catch (e) {
    return [];
  }
}

/** Minutes since the live page was built, or null. */
function pageAgeMinutes_(now) {
  try {
    const r = UrlFetchApp.fetch(SITE + '?t=' + now, { muteHttpExceptions: true, followRedirects: true });
    if (r.getResponseCode() !== 200) return null;
    const m = r.getContentText().match(/"gen":"([^"]+)"/);
    const t = m ? Date.parse(m[1]) : NaN;
    if (isNaN(t)) return null;
    const age = (now - t) / 60000;
    return age < -5 ? null : Math.max(0, age);
  } catch (e) {
    return null;
  }
}

/** Asks GitHub to run the workflow. Returns the HTTP status: 204 means accepted. */
/** Starts a run of the workflow. source 'timer' lets the gate decide whether to rebuild; '' (quakes, unknown age) always builds. */
function dispatch_(token, source) {
  try {
    const r = UrlFetchApp.fetch('https://api.github.com/repos/' + REPO + '/actions/workflows/' + WORKFLOW + '/dispatches', {
      method: 'post',
      contentType: 'application/json',
      headers: { Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28' },
      payload: JSON.stringify(source ? { ref: 'main', inputs: { source: source } } : { ref: 'main' }),
      muteHttpExceptions: true
    });
    return r.getResponseCode();
  } catch (e) {
    return -1;
  }
}

/** Tells the owner (Telegram, else email), at most once every ALARM_EVERY_MIN minutes. */
function alarm_(props, now, problem) {
  return mail_(props, now, 'LAST_ALARM', 'Chiang Rai Today: the page is not refreshing', problem + '\n\nSite: ' + SITE + '\nRuns: https://github.com/' + REPO + '/actions');
}

/** Sends one note, unless one with the same key went out in the last ALARM_EVERY_MIN minutes.
 * Since 19 Dec 2026 it goes to the owner's private Telegram chat (Script Properties TELEGRAM_TOKEN and TG_ME, pasted by the owner, never in this code),
 * in the same shape as the site's other private notes. If those are not set or Telegram fails, it falls back to email, so nothing is lost. */
function mail_(props, now, key, subject, body) {
  const sinceLast = (now - Number(props.getProperty(key) || 0)) / 60000;
  if (sinceLast < ALARM_EVERY_MIN) return false;
  props.setProperty(key, String(now));
  const foot = 'Sent by the outside timer in Google Apps Script. At most one note of this kind every ' + (ALARM_EVERY_MIN / 60) + ' hours.';
  if (telegram_(props, '\u26a0\ufe0f ' + subject.replace(/^Chiang Rai Today: /, 'Chiang Rai Today \u00b7 Outside timer: ') + '\n' + body + '\n\n' + foot)) return true;
  MailApp.sendEmail(Session.getEffectiveUser().getEmail(), subject, body + '\n\n' + foot);
  return true;
}

/** One private Telegram message. True only when Telegram says it was delivered. */
function telegram_(props, text) {
  const tok = String(props.getProperty('TELEGRAM_TOKEN') || '').trim().replace(/^bot/, ''), me = String(props.getProperty('TG_ME') || '').trim();
  if (!tok || !me) return false;
  try {
    const r = UrlFetchApp.fetch('https://api.telegram.org/bot' + tok + '/sendMessage', {method: 'post', contentType: 'application/json',
      payload: JSON.stringify({chat_id: me, text: text, disable_web_page_preview: true}), muteHttpExceptions: true});
    return r.getResponseCode() === 200 && JSON.parse(r.getContentText()).ok === true;
  } catch (e) {
    return false;
  }
}

/** Run by hand once after adding TELEGRAM_TOKEN and TG_ME: sends a test note. Changes nothing else. */
function testTelegram() {
  const ok = telegram_(PropertiesService.getScriptProperties(), '\u2705 Chiang Rai Today \u00b7 Outside timer: test note. Problem notes from this timer now come here.');
  console.log(ok ? 'Telegram test sent.' : 'Telegram test NOT sent: check TELEGRAM_TOKEN and TG_ME in Script Properties.');
  return ok;
}

/** Run once. Removes any old timers of this script and starts one every 10 minutes. */
function setup() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('tick').timeBased().everyMinutes(10).create();
  console.log('Timer started: every 10 minutes. ' + status());
}

/** Shows the page's age and whether a token is set. Changes nothing, asks GitHub for nothing. */
function status() {
  const props = PropertiesService.getScriptProperties();
  const age = pageAgeMinutes_(Date.now());
  const last = Number(props.getProperty('LAST_DISPATCH') || 0);
  const s = 'Page age: ' + (age === null ? 'unknown' : Math.round(age) + ' min') + '. Token set: ' + (props.getProperty('GITHUB_TOKEN') ? 'yes' : 'NO')
    + '. Telegram set: ' + (props.getProperty('TELEGRAM_TOKEN') && props.getProperty('TG_ME') ? 'yes' : 'no (notes go by email)')
    + '. Last rebuild request: ' + (last ? new Date(last).toISOString() : 'never') + '. Timers: ' + ScriptApp.getProjectTriggers().length + '.';
  console.log(s);
  return s;
}

/** Stops the timer. */
function stop() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  console.log('Timer stopped.');
}
