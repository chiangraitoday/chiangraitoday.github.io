/**
 * Chiang Rai Today: outside timer.
 *
 * GitHub's own timer skips most of its slots. This script is the backup that does not.
 * Every 10 minutes Google runs tick(). It reads the live page's age. If the page is 50 minutes old
 * or more, it asks GitHub to rebuild it. If the page stays old anyway, it emails you.
 *
 * It also reads the page's health file (health.json), which lists each data source and the time of its newest data.
 * If a source is missing from the page, or its data is older than its limit, for an hour, it emails you once.
 *
 * It needs one secret: a GitHub token that may only start workflows in the site's repo.
 * The token lives in Project Settings, Script Properties, under the name GITHUB_TOKEN. Never in this code.
 *
 * Run setup() once to start the 10-minute timer. Run status() any time to see what it would do.
 */
const SITE = 'https://chiangraitoday.org/';
const REPO = 'chiangraitoday/chiangraitoday.github.io';
const WORKFLOW = 'refresh.yml';
const STALE_MIN = 50;          // ask for a rebuild when the page is this old
const RETRY_MIN = 15;          // wait this long between rebuild requests
const BLIND_RETRY_MIN = 60;    // and this long when the page's age cannot be read at all
const ALARM_MIN = 180;         // email the owner when the page is this old...
const TRYING_MIN = 60;         // ...and this script has already been asking for rebuilds for this long
const ALARM_EVERY_MIN = 360;   // at most one email in this many minutes
const SOURCE_GRACE_MIN = 60;   // a data source must be missing or too old for this long before an email
const SOURCE_CHECK_MAX_AGE = 120;  // only judge the sources while the page itself is being rebuilt; an old page has its own alarm

function tick() {
  const props = PropertiesService.getScriptProperties();
  const now = Date.now();
  const age = pageAgeMinutes_(now);                       // null when the page or its build time cannot be read
  const sinceLast = (now - Number(props.getProperty('LAST_DISPATCH') || 0)) / 60000;
  let note = 'Page age: ' + (age === null ? 'unknown' : Math.round(age) + ' min') + '.';
  let problem = '';

  const due = age === null ? sinceLast >= BLIND_RETRY_MIN : (age >= STALE_MIN && sinceLast >= RETRY_MIN);
  if (due) {
    const token = props.getProperty('GITHUB_TOKEN');
    const code = token ? dispatch_(token) : 0;
    props.setProperty('LAST_DISPATCH', String(now));
    note += ' Asked GitHub to rebuild. Reply: ' + (code || 'no token set') + '.';
    if (code !== 204) {
      problem = code === 0 ? 'No GitHub token is set in Script Properties (GITHUB_TOKEN).'
        : 'GitHub refused the rebuild request (HTTP ' + code + '). The token may have expired or lost its permission.';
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
function dispatch_(token) {
  try {
    const r = UrlFetchApp.fetch('https://api.github.com/repos/' + REPO + '/actions/workflows/' + WORKFLOW + '/dispatches', {
      method: 'post',
      contentType: 'application/json',
      headers: { Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28' },
      payload: JSON.stringify({ ref: 'main' }),
      muteHttpExceptions: true
    });
    return r.getResponseCode();
  } catch (e) {
    return -1;
  }
}

/** Emails the owner of this script, at most once every ALARM_EVERY_MIN minutes. */
function alarm_(props, now, problem) {
  return mail_(props, now, 'LAST_ALARM', 'Chiang Rai Today: the page is not refreshing', problem + '\n\nSite: ' + SITE + '\nRuns: https://github.com/' + REPO + '/actions');
}

/** Sends one email, unless one with the same key went out in the last ALARM_EVERY_MIN minutes. */
function mail_(props, now, key, subject, body) {
  const sinceLast = (now - Number(props.getProperty(key) || 0)) / 60000;
  if (sinceLast < ALARM_EVERY_MIN) return false;
  props.setProperty(key, String(now));
  MailApp.sendEmail(Session.getEffectiveUser().getEmail(), subject,
    body + '\n\nSent by the outside timer in Google Apps Script. At most one email of this kind every ' + (ALARM_EVERY_MIN / 60) + ' hours.');
  return true;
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
    + '. Last rebuild request: ' + (last ? new Date(last).toISOString() : 'never') + '. Timers: ' + ScriptApp.getProjectTriggers().length + '.';
  console.log(s);
  return s;
}

/** Stops the timer. */
function stop() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  console.log('Timer stopped.');
}
