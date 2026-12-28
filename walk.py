"""Starts the shell on a simulated phone, serves the plan, listens to its heartbeat, and looks at all threads when it goes quiet."""
import http.server,json,os,re,subprocess,sys,threading,time,urllib.parse
UDID,APP,DEV=sys.argv[1],sys.argv[2],sys.argv[3]=='1'; PLAN=json.loads(os.environ['PLAN']); ID='com.example.lab'
S={'beat':0,'w':'','done':False,'again':False,'say':[]}; os.makedirs('shots',exist_ok=True); T0=time.time()
def p(*a): print(f'{time.time()-T0:6.1f}',*a,flush=True)
def shot(n):       # a Duo has two screens: which one is lit is said by duo.py
    r=subprocess.run(['xcrun','simctl','io',UDID,'screenshot',*(['--display='+str(S['disp'])] if S.get('disp') else []),'shots/'+re.sub(r'[^\w-]','',n)+'.png'],capture_output=True,text=True)
    if r.returncode: p('no picture',n,(r.stderr or r.stdout).strip()[-200:])
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def ok(s,b=b'{}'): s.send_response(200); s.send_header('Content-Type','application/json'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        u=urllib.parse.urlparse(s.path); q=dict(urllib.parse.parse_qsl(u.query))
        if u.path=='/beat': S['beat']=time.time(); S['w']=q.get('w',''); return s.ok()
        if u.path=='/plan': return s.ok(json.dumps(PLAN).encode())
        if u.path=='/again': S['again']=True; return s.ok()
        if u.path=='/shot': shot(S.get('pose','')+q.get('n','x')); return s.ok()
        s.ok()
    def do_POST(s):
        t=s.rfile.read(int(s.headers.get('Content-Length',0))).decode('utf-8','replace'); S['say'].append(t); u=''
        if t.startswith('OK') and S.get('pid'):
            u=subprocess.run(['ps','-o','%cpu=,rss=','-p',str(S['pid'])],capture_output=True,text=True).stdout.split(); u='| processor %s%%, memory %d MB'%(u[0],int(u[1])//1024) if len(u)==2 else ''
        p('  ',t,u)
        if t.startswith('UP in'): S['again']=True
        if t=='DONE' or t.startswith('BROKE'): S['done']=True
        s.ok()
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1',9911),H).serve_forever,daemon=True).start()
def start():
    e=dict(os.environ); 
    if DEV: e['SIMCTL_CHILD_DYLD_INSERT_LIBRARIES']=os.path.abspath('observer.dylib')
    S.update(beat=0,done=False,again=False); o=subprocess.run(['xcrun','simctl','launch','--terminate-running-process',UDID,ID],capture_output=True,text=True,env=e); m=re.search(r': (\d+)',o.stdout)
    if not m: p('no start',o.stdout[-300:],o.stderr[-300:]); return 0
    S['pid']=int(m[1]); return S['pid']
def look(pid,n):
    f=f'stack{n}.txt'; subprocess.run(['sample',str(pid),'2','-mayDie','-file',f],capture_output=True); t=open(f,errors='replace').read() if os.path.exists(f) else ''
    for name,want in (('MAIN',r'com\.apple\.main-thread'),('JS',r'com\.facebook\.react\.runtime\.JavaScript')):   # what they are doing
        b=re.search(r'\n    \d+ Thread_[^\n]*'+want+r'[^\n]*\n(.*?)(?=\n    \d+ Thread_|\nTotal number)',t,re.S)
        if not b: p(name,'thread not found'); continue
        L=[re.sub(r'\s*\(in ([^)]*)\).*',r'  [\1]',re.sub(r'^[\s+!:|]*','',x)) for x in b[1].split('\n') if x.strip()]
        p(name,'thread,',len(L),'lines:'); [print('        ',x[:210]) for x in (L if len(L)<76 else L[:26]+['...']+L[-48:])]
if __name__=='__main__':
    langs=PLAN['langs']; stuck=0; n=0
    box=''
    def have():      # how much of the pages has come down, and the last words of the part that fetches them
        global_box=subprocess.run(['xcrun','simctl','get_app_container',UDID,ID,'data'],capture_output=True,text=True).stdout.strip(); d=global_box+'/Library/Application Support/.expo-internal'
        F=[os.path.join(d,x) for x in os.listdir(d)] if os.path.isdir(d) else []; return len(F),sum(os.path.getsize(x) for x in F if os.path.isfile(x))//1048576,global_box
    for k in range(6):
        S['again']=False; pid=start(); t=time.time(); before=-1; still=0
        while not S['again'] and time.time()-t<240:
            time.sleep(5); c=have(); still=still+1 if c[0]==before else 0; before=c[0]
            if time.time()-t>100 and still>5: break      # past its patience and nothing more comes: open it anew
        p('start',k+1,'ready' if S['again'] else 'no answer','| files, MB:',have()[:2],'after',round(time.time()-t),'s')
        if S['again']: break
        f=[x for r_,_,L in os.walk(have()[2]+'/Library/Application Support') for x in [os.path.join(r_,y) for y in L if 'updates' in y and y.endswith('.txt')]]
        for x in f[:1]:
            for l in open(x,errors='replace').read().split('\n')[-7:]: print('        ',re.sub(r'https?://[^\s"]+','(address)',l)[:260])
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
