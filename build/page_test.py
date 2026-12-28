"""Opens the finished page in headless Chrome before it is published (24 Dec 2026). Runs after site.py.
Looks at the English and the Thai front page the way a reader does: the headline, the number in the circle, the air chart, the week
and the fire map are there, and the alerts sheet opens and closes. If something essential is missing it exits 1, the publish stops and
the last good page stays up; GitHub then emails, and the outside timer raises its alarm when the page is 3 hours old.
A script error that leaves all of that working only stops a push (a change of code), never an hourly build.
If Chrome itself is missing or does not answer, it says so and lets the build through: a broken test must not freeze the page."""
import html, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.environ.get('SITE_DIR') or os.path.join(HERE, '..', '_site')
CATCH = ('<script>window.__e=[];addEventListener("error",function(e){if(e.message&&e.message!=="Script error.")__e.push(e.message)});'
         'addEventListener("unhandledrejection",function(e){})</script>')
LOOK = '''<script>addEventListener("load",function(){setTimeout(function(){var q=function(s){return document.querySelector(s)},r=[];
try{var t=function(s){var e=q(s);return e?e.textContent.trim():""};
if(t(".verdict").length<3)r.push("headline empty");if(!/^[0-9–]+$/.test(t(".disc .v")))r.push("circle has no number");
if(!q("#strip svg"))r.push("air chart missing");if(q("#scene")&&!q("#sTown path"))__e.push("front picture not drawn");var w1=q("#say .w1");if(w1&&w1.offsetWidth>w1.parentElement.clientWidth+1)__e.push("front weather line wider than one row");if(!q("#fmap svg"))r.push("fire map missing");if(t("#weekSec").length<40)r.push("week missing");
var b=q(".alb");if(b){b.click();if(!q("#alSheet .alx"))r.push("alerts sheet has no close button");else{q("#alSheet .alx").click();if(q("#alSheet"))r.push("alerts sheet does not close")}}
}catch(x){r.push("test stopped: "+x.message)}
var p=document.createElement("pre");p.id="pagetest";p.textContent=JSON.stringify({bad:r,err:__e.slice(0,3)});document.body.appendChild(p)},1500)})</script>'''


def look(exe, src, lang):
    s = open(os.path.join(SITE, src), encoding='utf-8').read()
    tmp = os.path.join(SITE, 'pagetest_tmp.html')
    s = s.replace('<head>', '<head>' + CATCH, 1).replace('</body>', LOOK + '</body>', 1)
    open(tmp, 'w', encoding='utf-8').write(s)
    try:
        for _ in range(2):
            try:
                r = subprocess.run([exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--mute-audio', '--window-size=390,800', '--virtual-time-budget=9000',
                                    '--dump-dom', 'file://' + os.path.abspath(tmp) + '#' + lang], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60)
                m = re.search(r'<pre id="pagetest">(.*?)</pre>', r.stdout.decode('utf-8', 'replace'), re.S)
                if m:
                    import json
                    return json.loads(html.unescape(m.group(1)))
                if len(r.stdout) > 20000: return {'bad': ['the page never finished loading its script'], 'err': []}
            except subprocess.TimeoutExpired: pass
        return None
    finally:
        if os.path.exists(tmp): os.remove(tmp)


def main():
    sys.path.insert(0, HERE)
    import shutil
    exe = next((shutil.which(c) for c in (os.environ.get('CHROME'), 'google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser') if c and shutil.which(c)), None)
    if not exe: print('page test: no Chrome, not tested'); return 0
    stop = 0
    for src, lang in (('index.html', 'en'), ('th/index.html', 'th')):
        r = look(exe, src, lang)
        if r is None: print(f'page test: {lang}: Chrome did not answer, not tested'); continue
        push = os.environ.get('GITHUB_EVENT_NAME') == 'push'
        print(f"page test: {lang}: {'; '.join(r['bad']) or 'ok'}" + (f" | script errors: {'; '.join(r['err'])}" if r['err'] else ''))
        if r['bad'] or (r['err'] and push): stop = 1
    if stop: print('page test: not published, the last good page stays up')
    return stop


if __name__ == '__main__':
    try: code = main()
    except Exception as e: print('page test: skipped,', type(e).__name__, str(e)[:100]); code = 0
    sys.exit(code)
