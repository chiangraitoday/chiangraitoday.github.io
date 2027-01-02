"""Opens the finished page in headless Chrome before it is published (24 Dec 2026). Runs after site.py.
Looks at the English and the Thai front page the way a reader does: the headline, the number in the circle, the air chart, the week
and the fire map are there, and the alerts sheet opens and closes. If something essential is missing it exits 1, the publish stops and
the last good page stays up; GitHub then emails, and the outside timer raises its alarm when the page is 3 hours old.
A script error that leaves all of that working only stops a push (a change of code), never an hourly build.
On a push (and on a run by hand) it also looks at three more things, each of which only ever stops a push (29 Dec 2026, after a review
found the test would have caught none of that day's faults): the forecast Play button starts and stops and leaves the screen as it was;
a page with no airport report still has a weather line; a very smoky evening page draws no empty advice box.
On a push (and by hand) it also measures how the pages fit (29 Dec 2026, after 57 Thai lines were reworded and nothing checked their
width): both front pages at five screen widths and every guide at two. It reports a page that scrolls sideways, text that is cut off
and text that runs off the edge. It only reported until 30 Dec 2026; since then a page that does not fit stops the push (FIT_STOPS).
From 30 Dec 2026 each front page look also opens the alerts sheet and every card a tile opens (in full detail, folded parts open), and each
guide is measured again with its folded parts open; text that spills out of its own box and is cut off by a box around it is now seen
(before, anything inside a card was hidden and never measured). A planted fault for GitHub's machine: see PLANT below.
Every copy it opens has its fonts pointed at ../_site/fonts (filefonts.py, 30 Dec 2026): a page opened as a file cannot find /fonts/, so
until then the widths were measured in the machine's own letters, with Thai as empty boxes. It now says when the fonts did not load.
If Chrome itself is missing or does not answer, it says so and lets the build through: a broken test must not freeze the page."""
import html, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.environ.get('SITE_DIR') or os.path.join(HERE, '..', '_site')
CATCH = ('<script>window.__e=[];addEventListener("error",function(e){if(e.message&&e.message!=="Script error.")__e.push(e.message)});'
         'addEventListener("unhandledrejection",function(e){})</script>')
FONTS = 'var FONT=function(){try{var n=0,k=0;document.fonts.forEach(function(f){n++;if(f.status==="loaded")k++});return n?k:-1}catch(x){return -1}};'      # how many of the page's own font files loaded; -1: the page names none
LOOK = '''<script>@FONTSaddEventListener("load",function(){setTimeout(function(){var q=function(s){return document.querySelector(s)},r=[];
try{var t=function(s){var e=q(s);return e?e.textContent.trim():""};
if(t(".verdict").length<3)r.push("headline empty");if(!/^[0-9–]+$/.test(t(".disc .v")))r.push("circle has no number");
if(!q("#strip svg"))r.push("air chart missing");if(q("#scene")&&!q("#sTown path"))__e.push("front picture not drawn");if(q("#say")&&!q("#dial .hd"))__e.push("air clock not drawn");var w1=q("#say .w1");if(w1&&w1.offsetWidth>w1.parentElement.clientWidth+1)__e.push("front weather line wider than one row");if(!q("#fmap svg"))r.push("fire map missing");if(t("#weekSec").length<40)r.push("week missing");
if(window.SPACE&&!window.spOff){/* the new first screen (3 Jan 2027). If its script fails the page goes back to the one before by itself, so these only ever stop a push */
if(!window.spOK||window.spBack||!q("#spx"))__e.push("new first screen did not start");else{if(t(".sp-hl h2").length<3)__e.push("new first screen: no headline");if(document.querySelectorAll(".sp-sc i").length!==24)__e.push("new first screen: hours missing");
if(!/[0-9]/.test(t(".sp-h button")))__e.push("new first screen: no number");if(document.querySelectorAll("#spl .sp-t .ti").length<8)__e.push("new first screen: tiles missing")}}
/*EXTRA*/var b=q(".alb");if(b){b.click();if(!q("#alSheet .alx"))r.push("alerts sheet has no close button");else{q("#alSheet .alx").click();if(q("#alSheet"))r.push("alerts sheet does not close")}}
}catch(x){r.push("test stopped: "+x.message)}
var done=function(){var p=document.createElement("pre");p.id="pagetest";p.textContent=JSON.stringify({bad:r,err:__e.slice(0,3),font:FONT()});document.body.appendChild(p)};/*AFTER*/done()},1500)})</script>'''
MARK = 'const AQ={},WX={};'        # the page's own line just after its data: a variant changes the data in front of it
# no airport report: the front weather line must fall back to the forecast's temperature and sky
NOAP = ('D.ap=null;', 'var w=q("#say .w1");if(q("#hero .nowline .apm")&&(!w||w.textContent.trim().length<3))__e.push("no airport report: front weather line is blank");')
# a very smoky evening on the PM2.5 scale: the warning bar carries the advice, so the advice box must not be drawn empty
# (the clock is moved to 20:30 Chiang Rai time and the data's own times with it, because the fault only showed once the front screen had turned to tomorrow)
LATE = ('<script>try{localStorage.setItem("cr-scale","th")}catch(e){}(function(){var R=Date,n=R.now(),off=Math.floor((n+252e5)/864e5)*864e5-252e5+20.5*36e5-n;'
        'Date=class extends R{constructor(...a){a.length?super(...a):super(R.now()+off)}static now(){return R.now()+off}}})()</script>')
SMOKY = ('{D.gen=new Date(Date.now()-12e5).toISOString();D.fcAt=D.gen;const k=new Date(Date.now()+252e5-36e5).toISOString().slice(0,13)+":00";D.aq.obsUntil=k;if(D.st)D.st.time=k;'
         'const i=D.aq.time.indexOf(k);for(let j=Math.max(0,i-8);j<i+30&&j<D.aq.pm.length;j++)D.aq.pm[j]=160}',
         'var a=q("#say .ad");if(a&&getComputedStyle(a).display!=="none"&&a.getBoundingClientRect().height>4&&!a.textContent.trim())__e.push("smoky page: empty advice box is drawn");'
         'if(!/^[0-9]+$/.test(t("#say .n b")))__e.push("smoky page: no number on the front screen");')
# (headless Chrome in this mode draws only one animation frame, so for this look alone the page's frame clock is driven by a timer)
TICK = '<script>requestAnimationFrame=function(f){return setTimeout(function(){f(performance.now())},16)};cancelAnimationFrame=clearTimeout</script>'
# the Play button: starts (the air clock becomes the slider, words say forecast), stops on a second tap, and the lines come back exactly
PLAY = ('window.__film=1;', 'if(!q("#fcB"))__e.push("film view: no Play button");var fb=q("#fcB");if(fb){var k0=q("#say").textContent;fb.click();if(!q("#dial[role=slider]")||!q("#say").classList.contains("fc"))__e.push("Play did not start");'
        'else{PLAYING=1;setTimeout(function(){try{if(q("#say").textContent===k0)__e.push("Play started but the words did not change");q("#fcB").click();'
        'setTimeout(function(){try{if(q("#dial[role=slider]")||q("#say").classList.contains("fc"))__e.push("Play did not stop");else if(q("#say").textContent!==k0)__e.push("after Play the front screen is not as it was")}catch(x){__e.push("Play test: "+x.message)}done()},1800)'
        '}catch(x){__e.push("Play test: "+x.message);done()}},900)}}')


# how the pages fit: run inside the page at one screen width; returns the width Chrome really gave and what does not fit
FIT_STOPS = True                                     # True: a page that does not fit stops a push. False: it is only reported.
# Switched on 30 Dec 2026 (the owner's yes) after a planted fault was seen in 50 of 50 looks on GitHub's machine and three pushes came back clean.
# Like every check that only stops a push: the last good page stays up and GitHub emails; the next hourly build does not run this check.
STATES = 0                                           # how many states were measured in all: a page as it opens, each card, the alerts sheet, folded parts open
# A planted fault, to prove on GitHub's own machine that the check can see one: while build/pagefit_plant.flag exists, every copy that is
# measured gets one line far too wide for a phone. The published page is never touched. Each look should then report it; remove the flag afterwards.
PLANT = os.path.exists(os.path.join(HERE, 'pagefit_plant.flag'))      # in build/, not data/: a push that only touches data/ starts no build
PLANTED = '<p id="pagefitPlant" style="white-space:nowrap;margin:0">' + 'ทดสอบบรรทัดที่ยาวเกินหน้าจอ ' * 12 + '</p>'
FIT_FRONT, FIT_GUIDE = (320, 360, 390, 768, 1280), (360, 1280)
FIT = r"""<script>@FONTSaddEventListener("load",function(){setTimeout(function(){var d=document,W=innerWidth,out=[],seen={},states=0,q=function(s){return d.querySelector(s)};
var own=function(e){for(var c=e.firstChild;c;c=c.nextSibling)if(c.nodeType===3&&c.nodeValue.trim())return 1;return 0};
var nm=function(e){return e.tagName.toLowerCase()+(e.id?"#"+e.id:"")+(typeof e.className==="string"&&e.className.trim()?"."+e.className.trim().split(/\s+/)[0]:"")+" '"+e.textContent.trim().slice(0,24)+"'"};
var add=function(where,why){var k=why;if(seen[k])return;seen[k]=1;out.push((where?where+": ":"")+why)};
// the nearest box that hides what sticks out of it; a strip made to slide sideways (it scrolls across, not down, and is not the card itself) is left alone
var clip=function(e){for(var a=e;a&&a!==d.documentElement;a=a.parentElement){var c=getComputedStyle(a);if(c.overflowX!=="visible")return [a,c]}return null};
var measure=function(where){states++;try{
var sw=d.documentElement.scrollWidth;if(sw>W+1)add(where,"page scrolls sideways by "+(sw-W)+"px");
var L=d.body.querySelectorAll("*");for(var i=0;i<L.length;i++){var e=L[i];if(e.namespaceURI!=="http://www.w3.org/1999/xhtml"||!own(e))continue;
if(e.checkVisibility&&!e.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}))continue;
var cs=getComputedStyle(e);if(cs.display==="none"||cs.visibility!=="visible"||+cs.opacity===0)continue;var r=e.getBoundingClientRect();if(r.width<2||r.height<2)continue;
if(cs.textOverflow==="ellipsis"&&cs.overflowX!=="visible")continue;
var g=d.createRange();g.selectNodeContents(e);var t=g.getBoundingClientRect();if(t.width<1)continue;
var c=clip(e),why="";
if(c){var a=c[0],sx=c[1].overflowX==="auto"||c[1].overflowX==="scroll";if(sx&&a!==d.body&&a.getAttribute("role")!=="dialog"&&a.scrollHeight<=a.clientHeight+1)continue;
var ar=a.getBoundingClientRect();if(t.right>ar.right+1.5&&t.left<ar.right-1)why="text is cut off on the right by "+Math.round(t.right-ar.right)+"px";else if(t.left<ar.left-1.5&&t.right>ar.left+1)why="text is cut off on the left by "+Math.round(ar.left-t.left)+"px"}
else if(t.right>W+1&&t.left<W)why="runs off the right edge";else if(t.left<-1&&t.right>0)why="runs off the left edge";
if(why)add(where,why+": "+nm(e))}
// words inside a chart (30 Dec 2026): a label that sticks out of its drawing is cut off there, unless the drawing lets things show outside it
var T=d.body.querySelectorAll("svg text");for(var j=0;j<T.length;j++){var x=T[j],sv=x.ownerSVGElement;if(!sv||!x.textContent.trim())continue;while(sv.ownerSVGElement)sv=sv.ownerSVGElement;
if(x.checkVisibility&&!x.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}))continue;if(getComputedStyle(sv).overflow==="visible")continue;
var tr=x.getBoundingClientRect(),sr=sv.getBoundingClientRect();if(tr.width<1||sr.width<2)continue;var by=Math.max(tr.right-sr.right,sr.left-tr.left),up=Math.max(tr.bottom-sr.bottom,sr.top-tr.top);
// up and down, the box of a line of text is taller than its letters: only a line that is nearly half outside counts there
if(up>tr.height*.4)by=Math.max(by,up);
if(by>1.5)add(where,"chart words cut off by "+Math.round(by)+"px: '"+x.textContent.trim().slice(0,24)+"'")}
}catch(x){add(where,"fit test stopped: "+x.message)}};
var unfold=function(root){var D=(root||d).querySelectorAll("details");for(var i=0;i<D.length;i++)D[i].open=true};
var done=function(){if(out.length>6)out=out.slice(0,6).concat(["and "+(out.length-6)+" more"]);parent.postMessage("pagefit"+JSON.stringify({w:W,bad:out,states:states,font:FONT()}),"*")};
var steps=[],run=function(){var f=steps.shift();if(!f)return done();var wait=0;try{wait=f()||0}catch(x){add("","fit test stopped: "+x.message)}setTimeout(run,wait)};
if(FONT()<1)out.push("the page's own fonts did not load: the widths below are not the real ones");
steps.push(function(){measure("")});
if(d.documentElement.classList.contains("tiles")){
// the front page: the alerts sheet, then every card a tile opens, in full detail and with its folded parts open
steps.push(function(){var b=q(".alb");if(b){b.click();return 200}});
steps.push(function(){if(q("#alSheet")){measure("alerts sheet");var x=q("#alSheet .alx");if(x)x.click();return 100}});
var keys=[],G=d.querySelectorAll("#home [data-go],#ein [data-go]");for(var i=0;i<G.length;i++)if(keys.indexOf(G[i].dataset.go)<0)keys.push(G[i].dataset.go);
keys.forEach(function(k){
steps.push(function(){var b=q('#home [data-go="'+k+'"],#ein [data-go="'+k+'"]');if(b)b.click();return 200});
steps.push(function(){if(!d.body.classList.contains("v-card"))return 0;if(d.body.classList.contains("tight")){var m=q("#nextCard");if(m)m.click()}var c=d.getElementById(k);if(c)unfold(c);return 250});
steps.push(function(){if(d.body.classList.contains("v-card"))measure("card "+k)})});
steps.push(function(){var x=q("#cl");if(x&&d.body.classList.contains("v-card"))x.click();return 50})}
else{steps.push(function(){if(!d.querySelector("details:not([open])"))return 0;unfold();return 250});steps.push(function(){if(states<2&&d.querySelector("details"))measure("folded parts open")})}
run()},1500)})</script>"""
# headless Chrome will not open a window as narrow as a phone (first push, 29 Dec 2026: nothing under 500 px was measured), so the page
# is shown inside a frame of the width wanted, as a phone would lay it out, and sends its answer out to the page that holds the frame
FRAME = ('<!doctype html><meta charset="utf-8"><body style="margin:0"><iframe src="pagefit_tmp.html#@L" style="width:@Wpx;height:800px;border:0"></iframe>'
         '<script>addEventListener("message",function(e){if(typeof e.data==="string"&&e.data.indexOf("pagefit")===0&&!document.getElementById("pagefit")){'
         'var p=document.createElement("pre");p.id="pagefit";p.textContent=e.data.slice(7);document.body.appendChild(p)}})</script>')


def fit(exe, src, lang, width, scale=None):
    """One page at one width. None: Chrome did not answer, or did not give the width asked for (then nothing was measured)."""
    path = os.path.join(SITE, src)
    if not os.path.exists(path): return None
    s = open(path, encoding='utf-8').read()
    if '</body>' not in s: return None
    tmp = os.path.join(os.path.dirname(path), 'pagefit_tmp.html')      # beside the page, so its own links to pictures and styles still work
    frame = os.path.join(os.path.dirname(path), 'pagefit_frame.html')
    import filefonts
    s = filefonts.here(s, os.path.dirname(path), SITE)
    scale = '<script>try{localStorage.setItem("cr-scale","%s")}catch(e){}</script>' % (scale or ('th' if lang == 'th' else 'us'))      # each language in the scale its readers get (Thai in PM2.5, English in US AQI) unless the look asks for the other one
    if PLANT and '<body' in s: s = re.sub(r'(<body[^>]*>)', lambda m: m.group(1) + PLANTED, s, count=1)
    s = s.replace('<head>', '<head>' + scale, 1)
    open(tmp, 'w', encoding='utf-8').write(s.replace('</body>', FIT.replace('@FONTS', FONTS, 1) + '</body>', 1))
    open(frame, 'w', encoding='utf-8').write(FRAME.replace('@L', lang).replace('@W', str(width)))
    try:
        r = subprocess.run([exe, '--headless=new', '--no-sandbox', '--disable-gpu', '--mute-audio', '--hide-scrollbars', '--window-size=1400,900', '--virtual-time-budget=20000',
                            '--dump-dom', 'file://' + os.path.abspath(frame)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=90)
        m = re.search(r'<pre id="pagefit">(.*?)</pre>', r.stdout.decode('utf-8', 'replace'), re.S)
        if not m: return None
        import json
        x = json.loads(html.unescape(m.group(1)))
        global STATES; STATES += x.get('states', 0)
        return x['bad'] if abs(x['w'] - width) <= 2 else None
    except (subprocess.TimeoutExpired, OSError, ValueError, KeyError): return None
    finally:
        for f in (tmp, frame):
            if os.path.exists(f): os.remove(f)


def fit_all(exe):
    """Every page at its widths. Returns 1 if something does not fit and FIT_STOPS is on."""
    pages = [('index.html', 'en', FIT_FRONT, None), ('th/index.html', 'th', FIT_FRONT, None),
             ('index.html', 'en', FIT_GUIDE, 'th'), ('th/index.html', 'th', FIT_GUIDE, 'us')]      # and each front page in the other scale, which has words of its own
    try:
        from guides import SLUGS
    except Exception: SLUGS = []
    for g in list(SLUGS) + ['year']:
        pages += [(f'{g}/index.html', 'en', FIT_GUIDE, None), (f'th/{g}/index.html', 'th', FIT_GUIDE, None)]
    looked = skipped = 0; bad = []
    for src, lang, widths, scale in pages:
        for w in widths:
            x = fit(exe, src, lang, w, scale)
            if x is None: skipped += 1; continue
            looked += 1
            if x: bad.append(f"{src} at {w}px{' in the ' + ('PM2.5' if scale == 'th' else 'US AQI') + ' scale' if scale else ''}: {'; '.join(x)}")
    if PLANT:      # the planted line must be seen; nothing else is judged on this run
        hit = sum('pagefitPlant' in b for b in bad)
        print(f"page fit: planted fault seen in {hit} of {looked} looks ({skipped} not measured)" + ('' if hit == looked else ': NOT seen everywhere, the check has a hole'))
        return 0
    for b in bad[:12]: print('page fit:', b)
    print(f"page fit: {looked} looks, {STATES} states (cards, alerts sheet and folded parts opened), {len(bad)} looks with something that does not fit, {skipped} not measured"
          + ('' if FIT_STOPS or not bad else ' (reported only, the push goes on)'))
    return 1 if bad and FIT_STOPS else 0


def look(exe, src, lang, variant=None):
    s = open(os.path.join(SITE, src), encoding='utf-8').read()
    tmp = os.path.join(SITE, 'pagetest_tmp.html')
    lk, head = LOOK.replace('@FONTS', FONTS, 1), CATCH
    if variant:
        if variant is SMOKY: head += LATE
        if variant is PLAY: head += TICK
        pre, extra = variant
        if pre:
            if s.count(MARK) != 1: return None           # the page changed shape: this extra look is skipped, never failed
            s = s.replace(MARK, pre + '\n' + MARK, 1)
        lk = lk.replace('/*EXTRA*/', extra, 1)
        if 'PLAYING=1' in extra: lk = lk.replace('var q=function', 'var PLAYING=0,q=function', 1).replace('/*AFTER*/done()', 'if(!PLAYING)done()', 1)
    import filefonts
    s = filefonts.here(s, SITE, SITE)                    # the copy is opened from the top of the site, whichever page it came from
    s = s.replace('<head>', '<head>' + head, 1).replace('</body>', lk + '</body>', 1)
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
        print(f"page test: {lang}: {'; '.join(r['bad']) or 'ok'}" + (f" | script errors: {'; '.join(r['err'])}" if r['err'] else '')
              + (" | the page's own fonts did not load (reported only)" if r.get('font') == 0 else ''))
        if r['bad'] or (r['err'] and push): stop = 1
        if push or not os.environ.get('GITHUB_ACTIONS'):      # the three extra looks: on a push, or by hand; never on the hourly build
            for name, v in (('play', PLAY), ('no airport report', NOAP), ('smoky evening', SMOKY)):
                x = look(exe, src, lang, v)
                if x is None: print(f'page test: {lang}: {name}: not tested'); continue
                bad = x['bad'] + x['err']
                print(f"page test: {lang}: {name}: {'; '.join(bad) or 'ok'}")
                if bad: stop = 1
    if os.environ.get('GITHUB_EVENT_NAME') == 'push' or not os.environ.get('GITHUB_ACTIONS'):      # widths: on a push, or by hand; never on the hourly build
        try: stop = fit_all(exe) or stop
        except Exception as e: print('page fit: skipped,', type(e).__name__, str(e)[:100])
    if stop: print('page test: not published, the last good page stays up')
    return stop


if __name__ == '__main__':
    try: code = main()
    except Exception as e: print('page test: skipped,', type(e).__name__, str(e)[:100]); code = 0
    sys.exit(code)
