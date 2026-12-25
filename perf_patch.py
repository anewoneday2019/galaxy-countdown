import pathlib, re
# Perf patch on built dist (run from site/). No flow/copy/effect changes.
# last-christmas-opt.mp3 not shipped (404): point to shipped soundtrack.
# Audio preload=auto range-downloads mp3s at first paint, queueing tiny
# png/mp3 for ~3.7s. metadata keeps default music, play() streams.
KEYS=['last-christmas','christmas-photo','video-soundtrack','preload','canplay','oss-cn-beijing','new Audio','hand_landmarker','mediapipe','.wasm']
files=[p for p in pathlib.Path('dist').rglob('*') if p.is_file()]
for p in sorted(files,key=lambda x:-x.stat().st_size)[:30]:
    print('SIZE',p.stat().st_size,p)
for p in files:
    if p.suffix not in ('.js','.html','.css'): continue
    s=p.read_text(errors='ignore')
    for k in KEYS:
        for m in list(re.finditer(re.escape(k),s))[:3]:
            print('CTX',p.name,k,repr(s[max(0,m.start()-140):m.start()+180]))
    o=s
    s=s.replace('last-christmas-opt.mp3','video-soundtrack.mp3')
    s=re.sub(r"(preload\s*[:=]\s*[\"'])auto([\"'])",r'\1metadata\2',s)
    if p.name=='index.html' and 'preconnect' not in s:
        s=s.replace('</head>','<link rel="preconnect" href="https://beijing-test.oss-cn-beijing.aliyuncs.com" crossorigin></head>',1)
    if s!=o:
        p.write_text(s); print('PATCHED',p)
print('perf_patch done')
