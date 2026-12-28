"""Starts the shell on a simulated phone, serves the plan, listens to its heartbeat, and looks at all threads when it goes quiet."""
import http.server,json,os,re,subprocess,sys,threading,time,urllib.parse
UDID,APP,DEV=sys.argv[1],sys.argv[2],sys.argv[3]=='1'; PLAN=json.loads(os.environ['PLAN']); ID='com.example.lab'
S={'beat':0,'w':'','done':False,'again':False,'say':[]}; os.makedirs('shots',exist_ok=True); T0=time.time()
def p(*a): print(f'{time.time()-T0:6.1f}',*a,flush=True)
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def ok(s,b=b'{}'): s.send_response(200); s.send_header('Content-Type','application/json'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        u=urllib.parse.urlparse(s.path); q=dict(urllib.parse.parse_qsl(u.query))
        if u.path=='/beat': S['beat']=time.time(); S['w']=q.get('w',''); return s.ok()
        if u.path=='/plan': return s.ok(json.dumps(PLAN).encode())
        if u.path=='/again': S['again']=True; return s.ok()
        if u.path=='/shot': subprocess.run(['xcrun','simctl','io',UDID,'screenshot','shots/'+re.sub(r'[^\w-]','',q.get('n','x'))+'.png'],capture_output=True); return s.ok()
        s.ok()
    def do_POST(s):
        t=s.rfile.read(int(s.headers.get('Content-Length',0))).decode('utf-8','replace'); S['say'].append(t); p('  ',t); 
        if t=='DONE' or t.startswith('BROKE'): S['done']=True
        s.ok()
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1',9911),H).serve_forever,daemon=True).start()
def start():
    e=dict(os.environ); 
    if DEV: e['SIMCTL_CHILD_DYLD_INSERT_LIBRARIES']=os.path.abspath('observer.dylib')
    S.update(beat=0,done=False,again=False); o=subprocess.run(['xcrun','simctl','launch','--terminate-running-process',UDID,ID],capture_output=True,text=True,env=e); m=re.search(r': (\d+)',o.stdout)
    if not m: p('no start',o.stdout[-300:],o.stderr[-300:]); return 0
    return int(m[1])
def look(pid,n):
    f=f'stack{n}.txt'; subprocess.run(['sample',str(pid),'2','-mayDie','-file',f],capture_output=True); t=open(f,errors='replace').read() if os.path.exists(f) else ''
    for name,want in (('MAIN',r'com\.apple\.main-thread'),('JS',r'com\.facebook\.react\.runtime\.JavaScript')):
        b=re.search(r'\n    \d+ Thread_[^\n]*'+want+r'[^\n]*\n(.*?)(?=\n    \d+ Thread_|\nTotal number)',t,re.S)
        if not b: p(name,'thread not found'); continue
        L=[re.sub(r'\s*\(in ([^)]*)\).*',r'  [\1]',re.sub(r'^[\s+!:|]*\d+\s+','',x)) for x in b[1].split('\n')]
        keep=[x for x in L if re.search(r'react|RCT|RNS|RNC|Rea|Expo|expo|NSText|NSLayout|NSATS|NSOperation|mutex|psynch|semaphore|mach_msg|Hermes|hermes|CFRunLoop(Run|Observer)|Yoga|yoga|TLine|CT[A-Z]|UIFoundation|dispatch_sync|notification|Notification',x)]
        p(name,'thread:'); [print('        ',x[:170]) for x in (keep if len(keep)<34 else keep[:8]+['...']+keep[-24:])]
if __name__=='__main__':
    langs=PLAN['langs']; stuck=0; n=0
    pid=start(); t=time.time()
    while not S['again'] and time.time()-t<150: time.sleep(1)
    p('first start:','ready' if S['again'] else 'the app pages did not come (no answer)'); 
    if not S['again']: subprocess.run(['xcrun','simctl','io',UDID,'screenshot','shots/nothing.png'],capture_output=True); sys.exit(3)
    for r in range(int(PLAN.get('rounds',1))):
        left=list(langs)
        while left:
            PLAN['langs']=left; n+=1; pid=start(); t=time.time(); S['say']=[]
            while not S['done']:
                time.sleep(.5); alive=subprocess.run(['ps','-p',str(pid)],capture_output=True).returncode==0
                if not alive: p('CLOSED at',S['w']); break
                if S['beat'] and time.time()-S['beat']>(PLAN.get('quiet') or 10): p('STUCK at',S['w'],'no sign of life for',round(time.time()-S['beat'],1),'s'); look(pid,n); subprocess.run(['xcrun','simctl','io',UDID,'screenshot',f'shots/stuck{n}.png'],capture_output=True); stuck+=1; break
                if not S['beat'] and time.time()-t>60: p('no first sign of life'); break
                if time.time()-t>60+len(left)*40: p('takes too long at',S['w']); break
            if S['done']: break
            c=S['w'].split(':')[0]; left=left[left.index(c)+1:] if c in left else left[1:]
            if stuck>=int(PLAN.get('most',6)): break
        if stuck>=int(PLAN.get('most',6)): break
    subprocess.run(['xcrun','simctl','terminate',UDID,ID],capture_output=True); p('RESULT stuck',stuck,'of',n,'starts')
