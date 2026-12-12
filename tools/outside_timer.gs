/**
 * Chiang Rai Today: outside timer.
 *
 * GitHub's own timer skips most of its slots. This script is the backup that does not.
 * Every 10 minutes Google runs tick(). It reads the live page's age. If the page is 50 minutes old
 * or more, it asks GitHub to rebuild it. If the page stays old anyway, it emails you.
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
  return note;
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
  const sinceAlarm = (now - Number(props.getProperty('LAST_ALARM') || 0)) / 60000;
  if (sinceAlarm < ALARM_EVERY_MIN) return false;
  props.setProperty('LAST_ALARM', String(now));
  MailApp.sendEmail(Session.getEffectiveUser().getEmail(), 'Chiang Rai Today: the page is not refreshing',
    problem + '\n\nSite: ' + SITE + '\nRuns: https://github.com/' + REPO + '/actions\n\nSent by the outside timer in Google Apps Script. At most one email every ' + (ALARM_EVERY_MIN / 60) + ' hours.');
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
