import pathlib, re, subprocess
# Perf patch on built dist (run from site/). No flow/copy/effect changes.
# Slow causes (measured): 794KB christmas-photo.png pre-decoded at load;
# index.html audio refs incl. missing last-christmas-opt.mp3 (404);
# audio preload=auto range-downloads compete with first paint (~3.7s queue).
for p in pathlib.Path('dist').rglob('*'):
    if not p.is_file() or p.suffix not in ('.js','.html','.css'): continue
    s=p.read_text(errors='ignore'); o=s
    if p.name=='index.html':
        for line in s.splitlines():
            if any(k in line for k in ('mp3','preload','<audio','preconnect')):
                print('HTMLLINE',line.strip()[:300])
        # Drop audio preload links: music streams on play, never blocks first screen.
        s,n=re.subn(r'<link[^>]+rel=["\']preload["\'][^>]*\.mp3[^>]*>','',s)
        s,n2=re.subn(r'<link[^>]+\.mp3[^>]*rel=["\']preload["\'][^>]*>','',s)
        print('removed audio preload links',n+n2)
    s=s.replace('./audio/last-christmas-opt.mp3','./music/video-soundtrack.mp3'); s=s.replace('last-christmas-opt.mp3','video-soundtrack.mp3')
    
    s=re.sub(r"(preload\s*[:=]\s*[\"'])auto([\"'])",r'\1metadata\2',s)
    if p.name=='index.html' and 'preconnect' not in s:
        s=s.replace('</head>','<link rel="preconnect" href="https://beijing-test.oss-cn-beijing.aliyuncs.com" crossorigin></head>',1)
    if s!=o:
        p.write_text(s); print('PATCHED',p)
# Re-encode pre-decoded photo as JPEG bytes (same .png name, browsers sniff;
# display photo still OSS bare link). 794KB PNG -> ~150KB, decode much faster.
photo=pathlib.Path('dist/media/christmas-photo.png')
if photo.exists():
    before=photo.stat().st_size
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',str(photo),'-q:v','3','/tmp/photo.jpg'],check=True)
    photo.write_bytes(pathlib.Path('/tmp/photo.jpg').read_bytes())
    print('PHOTO',before,'->',photo.stat().st_size)
print('perf_patch done')
# --- round2: asset inventory + ?perf=1 probe (inert otherwise) ---
for p in sorted(pathlib.Path('dist').rglob('*')):
    if p.is_file(): print('DIST', p, p.stat().st_size)
idx = pathlib.Path('dist/index.html')
h = idx.read_text()
for line in h.splitlines():
    if any(k in line for k in ('<script', '<link', '<audio', 'font')):
        print('HEADLINE', line.strip()[:400])
probe = r'''<script>if(location.search.includes('perf')){(function(){var L=[];function log(k,v){L.push(k+'='+Math.round(v))}try{new PerformanceObserver(function(e){e.getEntries().forEach(function(x){log('longtask@'+Math.round(x.startTime),x.duration)})}).observe({entryTypes:['longtask']})}catch(e){}try{new PerformanceObserver(function(e){e.getEntries().forEach(function(x){log(x.name,x.startTime)})}).observe({type:'paint',buffered:true})}catch(e){}var f=0;function raf(t){f++;if(f==1)log('raf1',t);if(f==30)log('raf30',t);if(f<90)requestAnimationFrame(raf)}requestAnimationFrame(raf);var seen={};setInterval(function(){var c=document.querySelector('canvas');if(c&&!seen.c){seen.c=1;log('canvasDOM',performance.now())}var tx=document.body?document.body.innerText:'';if(!seen.cd&&/\d{1,2}:\d{2}/.test(tx)){seen.cd=1;log('countdownText',performance.now())}if(!seen.merry&&tx.indexOf('圣诞快乐')>=0){seen.merry=1;log('merryText',performance.now())}},100);document.addEventListener('DOMContentLoaded',function(){log('DCL',performance.now())});window.addEventListener('load',function(){log('loadEvt',performance.now())});setTimeout(function(){var n=performance.getEntriesByType('navigation')[0];if(n){log('docRespEnd',n.responseEnd);log('domInteractive',n.domInteractive);log('docTransfer',n.transferSize)}performance.getEntriesByType('resource').forEach(function(r){var nm=r.name.split('/').pop().split('?')[0].slice(0,36);log('res:'+nm+'@'+Math.round(r.startTime)+'+dur',r.duration);log('res:'+nm+'_bytes',r.transferSize)});var d=document.createElement('div');d.id='__perf';d.style.cssText='position:fixed;z-index:99999;left:0;top:0;background:#000;color:#0f0;font:13px monospace;max-width:95vw;white-space:pre-wrap;padding:8px';d.textContent='PERF '+L.join(' | ');document.body.appendChild(d)},9000)})()}</script>'''
if '__perf' not in h:
    h = h.replace('<head>', '<head>' + probe, 1) if '<head>' in h else probe + h
    idx.write_text(h)
    print('probe injected')
# --- round2b: bundle composition + cold-fetch probe ---
import collections, gzip
for jp in sorted(pathlib.Path('dist/assets').glob('*.js')):
    js = jp.read_text(errors='ignore')
    print('JSFILE', jp.name, len(js), 'gzip', len(gzip.compress(js.encode(), 9)))
    for kw in ('HandLandmarker','FilesetResolver','mediapipe','vision_wasm','WebGLRenderer','createRoot','精细','particle','Particle','倒计时','setTimeout','requestAnimationFrame','createImageBitmap','compileAsync','powerPreference','antialias','setPixelRatio','devicePixelRatio'):
        print('KW', kw, js.count(kw), js.find(kw))
    for kw in ('精细','倒计时'):
        for m in list(re.finditer(kw, js))[:4]:
            print('CTX', kw, js[max(0,m.start()-160):m.start()+160].replace(chr(10),' '))
    print('TIMEOUTS', collections.Counter(re.findall(r'setTimeout\([^,;]{0,60},(\d{3,6})\)', js)).most_common(20))
    print('BIGINTS', collections.Counter(re.findall(r'\b(\d{4,7})\b', js)).most_common(25))
probe2 = r'''<script>if(location.search.includes('perf')){(function(){var L=[];function log(k,v){L.push(k+'='+Math.round(v))}var d;function show(){if(!d){d=document.createElement('div');d.id='__perf2';d.style.cssText='position:fixed;z-index:99999;left:0;bottom:0;background:#002;color:#ff0;font:13px monospace;max-width:95vw;white-space:pre-wrap;padding:8px';document.body.appendChild(d)}d.textContent='PERF2 t='+Math.round(performance.now())+' '+L.join(' | ')}setInterval(show,3000);function cold(name,url){var t=performance.now();return fetch(url+(url.includes('?')?'&':'?')+'cb='+Date.now()+Math.random(),{cache:'no-store'}).then(function(r){return r.arrayBuffer()}).then(function(b){log('cold_'+name+'_ms',performance.now()-t);log('cold_'+name+'_bytes',b.byteLength)}).catch(function(e){L.push('cold_'+name+'_err')})}setTimeout(function(){var rs=performance.getEntriesByType('resource');var js=rs.find(function(r){return r.name.endsWith('.js')});var css=rs.find(function(r){return r.name.endsWith('.css')});var seq=Promise.resolve();if(js)seq=seq.then(function(){return cold('js',js.name)});if(css)seq=seq.then(function(){return cold('css',css.name)});seq.then(function(){return cold('doc',location.origin+location.pathname)}).then(function(){return cold('mp3',location.origin+location.pathname+'music/video-soundtrack.mp3')}).then(show)},3000)})()}</script>'''
h = idx.read_text()
if '__perf2' not in h:
    h = h.replace('<head>', '<head>' + probe2, 1)
    idx.write_text(h)
    print('probe2 injected')
# --- round3 opt: measured cold RTT ~400ms/req, JS cold 1027ms, CSS cold 415ms ---
# 1) inline CSS (kills render-blocking request), 2) JS fetchpriority+modulepreload,
# 3) audio preload=none (music still autoplays via app, no bandwidth fight),
# 4) instant star placeholder until React mounts, 5) SW cache-first static assets.
h = idx.read_text()
m = re.search(r'<link[^>]+rel="stylesheet"[^>]*href="([^"]+\.css)"[^>]*>', h) or re.search(r'<link[^>]+href="([^"]+\.css)"[^>]*rel="stylesheet"[^>]*>', h)
if m:
    cssp = pathlib.Path('dist') / m.group(1).lstrip('./')
    if cssp.exists():
        css = cssp.read_text(errors='ignore')
        h = h[:m.start()] + '<style>' + css + '</style>' + h[m.end():]
        print('CSS inlined', len(css))
ms = re.search(r'<script[^>]+src="([^"]+\.js)"[^>]*>', h)
if ms and 'modulepreload' not in h:
    tag = ms.group(0)
    newtag = tag.replace('<script', '<script fetchpriority="high"', 1) if 'fetchpriority' not in tag else tag
    h = h.replace(tag, '<link rel="modulepreload" fetchpriority="high" href="' + ms.group(1) + '">' + newtag, 1)
    print('JS preload+fetchpriority', ms.group(1))
h, na = re.subn(r'(<audio[^>]+preload=")metadata(")', r'\1none\2', h)
print('audio preload none', na)
if 'galaxy-loading' not in h:
    ph = '<style id="galaxy-loading">html,body{background:#05020d;margin:0}#root:empty{min-height:100vh;display:flex;align-items:center;justify-content:center}#root:empty::after{content:"\\2726  \\661f\\6cb3\\6c47\\805a\\4e2d";color:#d8c9ff;font:15px system-ui,sans-serif;letter-spacing:.35em;animation:gp 1.2s ease-in-out infinite alternate}@keyframes gp{from{opacity:.35}to{opacity:1}}</style>'
    h = h.replace('</head>', ph + '</head>', 1)
sw = r'''const C='galaxy-v1';self.addEventListener('install',e=>{self.skipWaiting()});self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});self.addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin||e.request.headers.has('range'))return;const p=u.pathname;if(/\/(assets|media|music|mediapipe)\//.test(p)||/\.(wasm|task|mp3|png|jpg)$/.test(p)){e.respondWith(caches.open(C).then(async c=>{const hit=await c.match(e.request);if(hit)return hit;const r=await fetch(e.request);if(r.ok)c.put(e.request,r.clone());return r}))}});'''
pathlib.Path('dist/sw.js').write_text(sw)
if 'serviceWorker' not in h:
    reg = '<script>if("serviceWorker" in navigator){addEventListener("load",function(){navigator.serviceWorker.register("./sw.js").catch(function(){})})}</script>'
    h = h.replace('</body>', reg + '</body>', 1) if '</body>' in h else h + reg
idx.write_text(h)
print('round3 done, index bytes', len(h))
# --- round4: defer MediaPipe wasm (3.3MB at ~4.9s) until idle/user gesture ---
for jp in sorted(pathlib.Path('dist/assets').glob('*.js')):
    js = jp.read_text(errors='ignore')
    for kw in ('forVisionTasks', 'vision_wasm', 'hand_landmarker'):
        for m in list(re.finditer(kw, js))[:3]:
            print('MPCTX', kw, js[max(0, m.start()-200):m.start()+200].replace(chr(10), ' '))
    pat = re.compile(r'([A-Za-z_$][\w$]*)\.forVisionTasks\(([^()]*)\)')
    def defer(m):
        call = m.group(0)
        return ('(new Promise(function(r){var done=false;function go(){if(done)return;done=true;r(' + call + ')}'
                'var t=setTimeout(go,14000);'
                'addEventListener("pointerdown",function(){clearTimeout(t);go()},{once:true});'
                'addEventListener("keydown",function(){clearTimeout(t);go()},{once:true})}))')
    js2, n = pat.subn(defer, js, count=1)
    print('mediapipe deferred replacements', n)
    if n:
        jp.write_text(js2)
# --- round5: strip diagnostic probes from shipped HTML ---
h = idx.read_text()
h, np1 = re.subn(r'<script>if\(location\.search\.includes\(\'perf\'\)\).*?</script>', '', h, flags=re.S)
idx.write_text(h)
print('probes stripped', np1, 'index bytes', len(h))
# --- blessing copy: remove the duplicated second 一些 ---
for jp in sorted(pathlib.Path('dist/assets').glob('*.js')):
    js = jp.read_text(errors='ignore')
    js2 = js.replace('在你身上看到了一些超乎同龄人的一些特质', '在你身上看到了一些超乎同龄人的特质')
    if js2 != js:
        jp.write_text(js2)
        print('blessing copy fixed', jp.name)
swp = pathlib.Path('dist/sw.js')
swp.write_text(swp.read_text().replace('galaxy-v1', 'galaxy-v2'))
print('sw cache galaxy-v2')
# --- migrate already-saved blessing copy (same phrase only) ---
for jp in sorted(pathlib.Path('dist/assets').glob('*.js')):
    js = jp.read_text(errors='ignore')
    old = 'n.lines.filter(r=>typeof r=="string")'
    new = 'n.lines.filter(r=>typeof r=="string").map(r=>r.replace("在你身上看到了一些超乎同龄人的一些特质","在你身上看到了一些超乎同龄人的特质"))'
    if old in js:
        jp.write_text(js.replace(old, new))
        print('blessing saved-copy migration', jp.name)
swp.write_text(swp.read_text().replace('galaxy-v2', 'galaxy-v3'))
print('sw cache galaxy-v3')
