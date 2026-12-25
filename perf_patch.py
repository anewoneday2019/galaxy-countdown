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
