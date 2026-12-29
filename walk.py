"""Starts the shell on a simulated phone, tells it where to walk and listens to its heartbeat. When it goes quiet: does it come back, how does its memory grow, what do its threads do.
Nothing in here waits for ever: every program has a limit of its own, every walk has one, and all of it is over at JOB_END. There is always a TABLE and a RESULT line.
  walk.py UDID LANG KIND     KIND as: like members have it | gap: words are missing or late | gap27: the same with the observer an iPhone on iOS 27 has | old, old27: the way it was before the repair"""
import http.server,json,os,re,struct,subprocess,sys,threading,time,urllib.parse
UDID,L,KIND=sys.argv[1:4]; DEV=KIND.endswith('27'); BASE=KIND.replace('27',''); ID='com.example.lab'
LONG=[L,'en',L+'@feed','en@school!',L+'@beppi!','en@menu!',L+'@markets','en']   # there, back, again while the Feed still loads, there and back while others load
PLAN={'as':dict(langs=[L,'en',L+'@feed!','en!'],pics=True),'gap':dict(langs=LONG,thin=6,restart=True),'old':dict(langs=[L,'en'],thin=6,old=True)}[BASE]
PLAN={'stay':1700,'feed':4500,'soon':250,**PLAN}
T0=time.time(); JOB=float(os.environ.get('JOB_END') or T0+900); LOG=open('log.txt','a'); COUNT=os.path.abspath('count.txt')
QUIET,PATIENCE,FULL,MOST=12,50,2600,2   # seconds of silence before it is looked at; seconds more before it counts as standing still; MB at which a phone has long closed an app; after so many it is enough
S={'beat':0,'w':'','done':False,'again':False,'heard':0,'pid':0,'up':'','t':T0}; N=dict(still=0,closed=0,late=0,lost=0,changes=0,pages=0,starts=0,longest=0,waited=0,not_=0); TAB={}; SERVED={'langs':[]}; LOCK=threading.Lock(); os.makedirs('shots',exist_ok=True)
def p(*a):
    t=f'{time.time()-T0:6.1f} '+' '.join(map(str,a))
    with LOCK: print(t,flush=True); LOG.write(t+'\n'); LOG.flush()
def run(limit,*a,**k):
    try: return subprocess.run(a,stdin=subprocess.DEVNULL,capture_output=True,text=True,errors='replace',timeout=limit,**k)
    except subprocess.TimeoutExpired: p('NOTE no answer within',limit,'s from',' '.join(a[:4])[:70]); return subprocess.CompletedProcess(a,-1,'','')
def sim(limit,*a,**k): return run(limit,'xcrun','simctl',*a,**k)
def shot(n,limit=8):   # a picture, and in numbers whether something is drawn on it: how much of it is the one color it has most, how many colors there are
    f='shots/'+re.sub(r'[^\w-]','',n)+'.jpg'
    if sim(limit,'io',UDID,'screenshot','--type=jpeg',f).returncode or not os.path.exists(f): return p('PICTURE',n,'none, the Mac did not answer')
    b=f[:-4]+'.bmp'; run(10,'sips','-Z','240','-s','format','bmp',f,'--out',b)
    try:
        d=open(b,'rb').read(); os.remove(b); at,=struct.unpack('<I',d[10:14]); w,h=struct.unpack('<ii',d[18:26]); by=struct.unpack('<H',d[28:30])[0]//8; row=(w*by+3)//4*4; h=abs(h); C={}
        for y in range(h):
            for x in range(w): i=at+y*row+x*by; c=(d[i]>>4,d[i+1]>>4,d[i+2]>>4); C[c]=C.get(c,0)+1
        p('PICTURE',n,f'{max(C.values())*100//(w*h)}% one color, {len(C)} colors')
    except Exception as e: p('PICTURE',n,'taken, not counted',repr(e)[:80])
def load(pid):   # processor %, memory MB; None: it is gone; False: the Mac did not answer
    r=run(8,'ps','-o','%cpu=,rss=','-p',str(pid)); u=r.stdout.split()
    return (float(u[0].replace(',','.')),int(u[1])//1024) if len(u)==2 else False if r.returncode==-1 else None
def cell(page): return TAB.setdefault(page,dict(ok=0,stop=0,waited=0,bad=''))
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def handle_one_request(s):
        try: super().handle_one_request()
        except OSError: s.close_connection=True   # the app was closed while it was asking
    def ok(s,b=b'{}'): s.send_response(200); s.send_header('Content-Type','application/json'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        u=urllib.parse.urlparse(s.path); q=dict(urllib.parse.parse_qsl(u.query))
        if u.path=='/beat': S['beat']=time.time(); S['w']=q.get('w',''); return s.ok()
        if u.path=='/plan': return s.ok(json.dumps(SERVED).encode())
        if u.path=='/again': S['again']=True; return s.ok()
        if u.path=='/shot': shot(q.get('n','x')); return s.ok()
        s.ok()
    def do_POST(s):
        t=s.rfile.read(int(s.headers.get('Content-Length',0))).decode('utf-8','replace'); u=''; S['heard']=S['beat']=time.time()
        m=re.search(r'longest stop (\d+)',t); stop=int(m[1]) if m else 0; m=re.search(r'(\d+) texts waited',t); wait=int(m[1]) if m else 0
        if t.startswith('OK'):
            _,l,g=t.split()[:3]; c=cell(('en ' if l=='en' else '')+g); c['ok']+=1; c['stop']=max(c['stop'],stop); c['waited']+=wait; N['pages']+=1; v=load(S['pid']); u='| processor %d%%, memory %d MB'%v if v else ''
        if t.startswith('LANG'): N['changes']+=1; N['not_']+='NOT CHANGED' in t
        N['longest']=max(N['longest'],stop); N['waited']+=wait; p('  ',t,u)
        if t.startswith('UP in'): S['again']=True; S['up']=t[6:].strip()
        if t=='DONE' or t.startswith('BROKE'): S['done']=True
        s.ok()
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1',9911),H).serve_forever,daemon=True).start()
def kill():
    if S['pid']:
        try: os.kill(S['pid'],9)
        except OSError: pass
        S['pid']=0; time.sleep(1)
def start():
    e=dict(os.environ)
    if DEV: e['SIMCTL_CHILD_DYLD_INSERT_LIBRARIES']=os.path.abspath('observer.dylib'); e['SIMCTL_CHILD_LAB_COUNT']=COUNT
    for k in range(3):
        kill(); S.update(beat=0,done=False,again=False,heard=time.time(),w='start',up='',t=time.time()); o=sim(60,'launch','--terminate-running-process',UDID,ID,env=e); m=re.search(r': (\d+)',o.stdout)
        if m: S['pid']=int(m[1]); return S['pid']
        p('NOTE no start',(o.stdout+o.stderr).strip()[-200:]); time.sleep(4)
    return 0
def threads(pid,n):   # what the two threads that count are doing, and what that means
    f=f'stack{n}.txt'; run(30,'sample',str(pid),'1','-mayDie','-file',f); t=open(f,errors='replace').read() if os.path.exists(f) else ''; B={}
    for name,want in (('MAIN',r'com\.apple\.main-thread'),('JS',r'com\.facebook\.react\.runtime\.JavaScript')):
        b=re.search(r'\n    \d+ Thread_[^\n]*'+want+r'[^\n]*\n(.*?)(?=\n    \d+ Thread_|\nTotal number)',t,re.S)
        if not b: p(name,'thread: no answer'); B[name]=''; continue
        X=[re.sub(r'\s*\(in ([^)]*)\).*',r'  [\1]',re.sub(r'^[\s+!:|]*','',x)) for x in b[1].split('\n') if x.strip()]; B[name]=' '.join(X)
        p(name,'thread,',len(X),'lines:'); [print('        ',x[:180]) for x in (X if len(X)<46 else X[:14]+['...']+X[-30:])]
    held=re.search(r'psynch_mutexwait|semaphore_wait|ulock_wait|psynch_cvwait|dispatch_sync|psynch_rw',B['MAIN']); text=re.search(r'TextStorage|TextLayoutManager|NSNotificationCenter|waitUntil',B['JS'])
    if held and text: return "WHY the text lock of iOS 27: the main thread waits for a lock while the app's own thread waits for the main thread inside a text measurement"
    if 'hermes' in B['JS'].lower(): return "WHY the app's own code is at work without end, the main thread is "+('waiting' if held else 'free')
    return 'WHY not clear, see the lines above' if B['JS'] or B['MAIN'] else 'WHY no answer from the threads'
def crash():   # what the Mac wrote down when the app closed itself
    d=os.path.expanduser('~/Library/Logs/DiagnosticReports'); time.sleep(4); F=[os.path.join(d,x) for x in os.listdir(d)] if os.path.isdir(d) else []; F=[x for x in F if x.endswith('.ips') and os.path.getmtime(x)>S['t']]
    for f in sorted(F,key=os.path.getmtime)[-1:]:
        try:
            j=json.loads(open(f,errors='replace').read().split('\n',1)[1]); th=j['threads'][j.get('faultingThread',0)]; im=j['usedImages']
            return 'WHY '+str(j.get('exception'))[:160]+' '+str(j.get('termination',{}).get('indicator'))+' | '+' < '.join(f"{x.get('symbol','?')} [{im[x['imageIndex']].get('name','')}]" for x in th['frames'][:12])[:500]
        except Exception as e: return 'WHY a report that cannot be read: '+repr(e)[:80]
    return 'WHY no crash report: it was closed from outside'
def silent(pid,n):   # no sign of life: back again, gone, full, or standing still
    w,t0=S['w'],S['beat']; p('QUIET at',w,'for',round(time.time()-t0,1),'s'); M=[]; why=''
    while True:
        if S['beat']>t0: return 'back',w,time.time()-t0,M,why
        v=load(pid)
        if v is None: return 'gone',w,time.time()-t0,M,why
        if v: M.append(v[1])
        if v and v[1]>FULL: return 'full',w,time.time()-t0,M,why
        if time.time()-t0>QUIET+PATIENCE: return 'still',w,time.time()-t0,M,why
        if not why and len(M)>=5: why='memory runs full' if M[-1]-M[0]>=300 else threads(pid,n)
        time.sleep(1)
def bad(w,what): c=cell(re.sub(r'^\d+ \w+:','',w) or w); c['bad']=(c['bad']+' '+what).strip()
def walk(plan,n,end):   # one start. Gives back the number of the language it did not get past, or None when it went through
    SERVED.clear(); SERVED.update(plan); N['starts']+=1; pid=start(); at=lambda: int((re.match(r'\d+',S['w']) or [0])[0])
    if not pid: N['lost']+=1; return None
    t=time.time()
    while not S['done']:
        time.sleep(.4)
        if time.time()>end: p('NOTE the time of this walk is over at',S['w']); return None
        if S['beat'] and time.time()-S['beat']>QUIET:
            how,w,s,M,why=silent(pid,n); m='memory '+' '.join(map(str,M[:3]+['...']+M[-3:] if len(M)>7 else M))+' MB'
            if how=='back': N['late']+=1; p('BACK at',w,'after',round(s,1),'s |',m,'| while pictures were taken' if plan.get('shots') else ''); continue
            if how in('still','full'): N['still']+=1; bad(w,'STUCK'); p('STUCK at',w,'no sign of life for',round(s,1),'s |',m,'| the memory runs full without end: here a phone closes the app' if how=='full' or why.startswith('memory') else '')
            else: N['closed']+=1; bad(w,'CLOSED'); p('CLOSED at',w,'|',m); why=crash()
            p(why or 'WHY not looked at'); shot(f'stuck{n}',20); x=at(); kill(); return x
        if not S['beat'] and time.time()-t>75: p('NOTE no first sign of life'); N['lost']+=1; return None
        if S['beat'] and time.time()-S['heard']>45: p('NO WAY ON at',S['w'],'alive, but no step for 45 s'); N['lost']+=1; return at()
        if S['beat'] and time.time()-S['beat']>3 and load(pid) is None: N['closed']+=1; bad(S['w'],'CLOSED'); p('CLOSED at',S['w']); p(crash()); return at()
    return None
def have():      # how much of the pages has come down
    box=sim(20,'get_app_container',UDID,ID,'data').stdout.strip(); d=box+'/Library/Application Support/.expo-internal'; F=[os.path.join(d,x) for x in os.listdir(d)] if box and os.path.isdir(d) else []
    return len(F),sum(os.path.getsize(x) for x in F if os.path.isfile(x))//1048576
def coming():    # the pages come down first; the app is opened again until they are there
    t0=time.time()
    for k in range(4):
        start(); t=time.time()
        while not S['again'] and time.time()-t<130 and time.time()<JOB-90: time.sleep(1)
        p('start',k+1,'ready' if S['again'] else 'no answer','after',round(time.time()-t),'s','' if S['again'] else f'| files, MB: {have()}')
        if S['again']: time.sleep(2); return True
        if time.time()>JOB-90 or time.time()-t0>400: break
    shot('nothing',20); return False
if __name__=='__main__':
    langs=PLAN['langs']; n=0; first=coming(); end=min(JOB-25,time.time()+{'as':170,'gap':330,'old':150}[BASE]); at=0
    sick=lambda: N['still']+N['closed']>=MOST
    base={k:v for k,v in PLAN.items() if k not in('pics','restart')}
    while first and at<len(langs) and not sick() and time.time()<end:
        n+=1; x=walk({**base,'from':at},n,end)
        if x is None: break
        at=max(at+1,x)
    if first and PLAN.get('restart') and not sick() and time.time()<min(end+45,JOB-60):   # the app is closed and opened again in that language, and Menu is the first page
        n+=1; walk({**base,'langs':[L],'pages':['menu']},n,min(JOB-40,end+70)); n+=1; walk({**base,'only':True,'langs':[L]},n,min(JOB-25,end+110)); p('OPENED AGAIN in',S['up'] or '?')
    if first and PLAN.get('pics') and not sick() and time.time()<JOB-150: n+=1; walk({**base,'langs':[L],'shots':True,'stay':2600},n,min(JOB-60,time.time()+130))
    kill(); K=f"{KIND} {L}"
    if DEV:
        c=open(COUNT).read().split() if os.path.exists(COUNT) else []; p(f'STAND-IN {K}:',f'in the last start {c[0]} changes of a text, {c[1]} of them away from the main thread, {c[2]} answered by it' if len(c)==3 else 'NOT AT WORK')
    p(f'TABLE {K}: '+' | '.join(f"{k} {'OK '+str(c['ok'])+'x' if not c['bad'] else c['bad']}{', worst stop %.1f s'%(c['stop']/1000)}{', %d waited'%c['waited'] if c['waited'] else ''}" for k,c in TAB.items()))
    p(f"RESULT {K}: stood still {N['still']}, closed {N['closed']}, came back late {N['late']}, lost {N['lost']}, not changed {N['not_']} | {N['changes']} language changes, {N['pages']} pages, {N['waited']} texts waited, {N['starts']} starts, longest stop {N['longest']} ms"+('' if first else ' | THE PAGES NEVER CAME'))
