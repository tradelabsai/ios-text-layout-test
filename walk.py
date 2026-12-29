"""Starts the shell on a simulated phone or pad, serves the plan and listens to its heartbeat. When it goes quiet: does it come back, how does its memory grow, what do its threads do.
Nothing in here waits for ever. Every program has a limit of its own and the whole walk has one (BUDGET, in seconds), so there is always a RESULT line."""
import http.server,json,os,re,subprocess,sys,threading,time,urllib.parse
UDID,NAME,DEV=sys.argv[1],sys.argv[2],sys.argv[3]=='1'; PLAN=json.loads(os.environ['PLAN']); ID='com.example.lab'
T0=time.time(); END=T0+int(os.environ.get('BUDGET') or 720); LOG=open('log.txt','a')
QUIET=PLAN.get('quiet') or 12; PATIENCE=PLAN.get('patience') or 60; FULL=PLAN.get('full') or 3000   # seconds of silence before it is looked at; seconds more before it counts as standing still; MB at which a phone has long closed an app
S={'beat':0,'w':'','done':False,'again':False,'heard':0,'pid':0,'up':''}; N=dict(still=0,closed=0,late=0,lost=0,changes=0,pages=0,starts=0,longest=0,asked=0); os.makedirs('shots',exist_ok=True); LOCK=threading.Lock()
def p(*a):
    t=f'{time.time()-T0:6.1f} '+' '.join(map(str,a))
    with LOCK: print(t,flush=True); LOG.write(t+'\n'); LOG.flush()
def run(limit,*a,**k):
    try: return subprocess.run(a,stdin=subprocess.DEVNULL,capture_output=True,text=True,errors='replace',timeout=limit,**k)
    except subprocess.TimeoutExpired: p('NOTE no answer within',limit,'s from',' '.join(a[:3])[:70]); return subprocess.CompletedProcess(a,-1,'','')
def sim(limit,*a,**k): return run(limit,'xcrun','simctl',*a,**k)
def shot(n): sim(25,'io',UDID,'screenshot','--type=jpeg','shots/'+re.sub(r'[^\w-]','',n)+'.jpg')
def load(pid):   # processor %, memory MB; None: it is gone; False: the Mac did not answer
    r=run(8,'ps','-o','%cpu=,rss=','-p',str(pid)); u=r.stdout.split()
    return (float(u[0].replace(',','.')),int(u[1])//1024) if len(u)==2 else False if r.returncode==-1 else None
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def ok(s,b=b'{}'): s.send_response(200); s.send_header('Content-Type','application/json'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        u=urllib.parse.urlparse(s.path); q=dict(urllib.parse.parse_qsl(u.query))
        if u.path=='/beat': S['beat']=time.time(); S['w']=q.get('w',''); return s.ok()
        if u.path=='/plan': return s.ok(json.dumps(PLAN).encode())
        if u.path=='/again': S['again']=True; return s.ok()
        if u.path=='/shot': shot(q.get('n','x')); return s.ok()
        s.ok()
    def do_POST(s):
        t=s.rfile.read(int(s.headers.get('Content-Length',0))).decode('utf-8','replace'); u=''; S['heard']=S['beat']=time.time()
        m=re.search(r'longest stop (\d+)',t)
        if m: N['longest']=max(N['longest'],int(m[1]))
        if t.startswith('OK'):
            N['pages']+=1; m=re.search(r'texts asked for (\d+)',t); N['asked']+=int(m[1]) if m else 0; v=load(S['pid']); u='| processor %d%%, memory %d MB'%v if v else ''
        if t.startswith('LANG') and 'NOT CHANGED' not in t: N['changes']+=1
        p('  ',t,u)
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
    if DEV: e['SIMCTL_CHILD_DYLD_INSERT_LIBRARIES']=os.path.abspath('observer.dylib')
    for k in range(3):
        kill(); S.update(beat=0,done=False,again=False,heard=time.time(),w='start',up=''); o=sim(60,'launch','--terminate-running-process',UDID,ID,env=e); m=re.search(r': (\d+)',o.stdout)
        if m: S['pid']=int(m[1]); return S['pid']
        p('NOTE no start',(o.stdout+o.stderr).strip()[-200:]); time.sleep(5)
    return 0
def threads(pid,n):   # what the two threads that count are doing
    f=f'stack{n}.txt'; run(30,'sample',str(pid),'1','-mayDie','-file',f); t=open(f,errors='replace').read() if os.path.exists(f) else ''
    for name,want in (('MAIN',r'com\.apple\.main-thread'),('JS',r'com\.facebook\.react\.runtime\.JavaScript')):
        b=re.search(r'\n    \d+ Thread_[^\n]*'+want+r'[^\n]*\n(.*?)(?=\n    \d+ Thread_|\nTotal number)',t,re.S)
        if not b: p(name,'thread: no answer'); continue
        L=[re.sub(r'\s*\(in ([^)]*)\).*',r'  [\1]',re.sub(r'^[\s+!:|]*','',x)) for x in b[1].split('\n') if x.strip()]
        p(name,'thread,',len(L),'lines:'); [print('        ',x[:210]) for x in (L if len(L)<70 else L[:26]+['...']+L[-42:])]
def silent(pid,n):   # no sign of life: back again, gone, full, or standing still
    w,t0=S['w'],S['beat']; p('QUIET at',w,'for',round(time.time()-t0,1),'s'); M=[]; seen=False
    while True:
        if S['beat']>t0: return 'back',w,time.time()-t0,M
        v=load(pid)
        if v is None: return 'gone',w,time.time()-t0,M
        if v: M.append(v[1])
        if v and v[1]>FULL: return 'full',w,time.time()-t0,M
        if time.time()-t0>QUIET+PATIENCE: return 'still',w,time.time()-t0,M
        if not seen and len(M)>=5:
            seen=True
            if M[-1]-M[0]<400: threads(pid,n)   # memory that runs full says enough, and looking at it then takes minutes
        time.sleep(1)
def walk(plan,n):   # one start. Gives back the number of the language it did not get past, or None when it went through
    PLAN.clear(); PLAN.update(plan); N['starts']+=1; pid=start()
    if not pid: N['lost']+=1; return None
    t=time.time()
    while not S['done']:
        time.sleep(.5)
        if time.time()>END: p('NOTE the time of this walk is over at',S['w']); return None
        if S['beat'] and time.time()-S['beat']>QUIET:
            how,w,s,M=silent(pid,n); m='memory '+' '.join(map(str,M[:3]+['...']+M[-3:] if len(M)>7 else M))+' MB'
            if how=='back': N['late']+=1; p('BACK at',w,'after',round(s,1),'s |',m); continue
            if how in('still','full'): N['still']+=1; p('STUCK at',w,'no sign of life for',round(s,1),'s |',m,'| runs full without end: here a phone closes the app' if how=='full' else '')
            else: N['closed']+=1; p('CLOSED at',w,'|',m)
            shot(f'stuck{n}'); kill(); return int((re.match(r'\d+',w) or [0])[0])
        if not S['beat'] and time.time()-t>75: p('NOTE no first sign of life'); N['lost']+=1; return None
        if S['beat'] and time.time()-S['heard']>90: p('NO WAY ON at',S['w'],'alive, but no step for 90 s'); N['lost']+=1; shot(f'lost{n}'); return int((re.match(r'\d+',S['w']) or [0])[0])
        if time.time()-S['beat']>3 and S['beat'] and load(pid) is None: p('CLOSED at',S['w']); N['closed']+=1; return int((re.match(r'\d+',S['w']) or [0])[0])
    return None
def have():      # how much of the pages has come down
    box=sim(20,'get_app_container',UDID,ID,'data').stdout.strip(); d=box+'/Library/Application Support/.expo-internal'; F=[os.path.join(d,x) for x in os.listdir(d)] if box and os.path.isdir(d) else []
    return len(F),sum(os.path.getsize(x) for x in F if os.path.isfile(x))//1048576
def coming():    # the pages come down first; the app is opened again until they are there
    t0=time.time(); k=0
    while time.time()-t0<480 and time.time()<END:
        k+=1; start(); t=time.time(); was=-1; same=0
        while not S['again'] and time.time()-t<240:
            time.sleep(5); c=have(); same=same+1 if c[0]==was else 0; was=c[0]
            if time.time()-t>100 and same>5: break
        p('start',k,'ready' if S['again'] else 'no answer','| files, MB:',have(),'after',round(time.time()-t),'s')
        if S['again']: return True
    shot('nothing'); return False
if __name__=='__main__':
    mine=dict(PLAN); langs=mine['langs']; n=0; first=coming()
    if first: END=max(END,time.time()+int(os.environ.get('BUDGET') or 720)*.75)   # a slow line takes nothing from the walk
    most=int(mine.get('most',2))
    for r in range(int(mine.get('rounds',1)) if first else 0):
        at=0
        while at<len(langs) and N['still']+N['closed']<most and time.time()<END:
            n+=1; x=walk({**mine,'from':at},n)
            if x is None: break
            at=max(at+1,x)
    for l in mine.get('restart',[]) if first and N['still']+N['closed']<most else []:   # the app is closed and opened again in that language, and Menu is the first page
        n+=1; walk({**mine,'langs':[l],'pages':[['menu','/menu',33000]]},n); n+=1; walk({**mine,'only':True,'langs':[l]},n); p('OPENED AGAIN in',S['up'] or '?')
    kill(); p(f"RESULT {NAME}{' with the iOS 27 stand-in' if DEV else ''}: stood still {N['still']}, closed {N['closed']}, came back late {N['late']}, lost {N['lost']} | {N['changes']} language changes, {N['pages']} pages, {N['asked']} waiting texts, {N['starts']} starts, longest stop {N['longest']} ms"+('' if first else ' | THE PAGES NEVER CAME'))
