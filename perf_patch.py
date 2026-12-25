import pathlib, re
# Perf patch on built dist. No flow/copy/effect changes.
# last-christmas-opt.mp3 not shipped (404): point to shipped soundtrack.
# Audio preload=auto range-downloads mp3s at first paint, queueing tiny
# png/mp3 for ~3.7s. metadata keeps default music, play() streams.
KEYS=['last-christmas','christmas-photo','video-soundtrack','preload','canplay','oss-cn-shanghai','new Audio']
for p in pathlib.Path('dist').rglob('*'):
    if p.suffix not in ('.js','.html','.css'): continue
    s=p.read_text(errors='ignore')
    for k in KEYS:
        for m in list(re.finditer(re.escape(k),s))[:4]:
            print('CTX',p.name,k,repr(s[max(0,m.start()-160):m.start()+200]))
    o=s
    s=s.replace('last-christmas-opt.mp3','video-soundtrack.mp3')
    s=re.sub(r"(preload\s*[:=]\s*[\"'])auto([\"'])",r'\1metadata\2',s)
    if p.name=='index.html' and 'oss-cn-shanghai' not in s:
        s=s.replace('</head>','<link rel="preconnect" href="https://anewoneday.oss-cn-shanghai.aliyuncs.com" crossorigin></head>',1)
    if s!=o:
        p.write_text(s); print('PATCHED',p)
print('perf_patch done')
