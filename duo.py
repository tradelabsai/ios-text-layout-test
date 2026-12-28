"""Our app on a simulated iPhone Duo: closed, open sideways, open upright, half open. One picture of every page in every pose. python3 duo.py UDID APP first-language [more languages]"""
import json,os,subprocess,sys,time
UDID,APP,LANGS=sys.argv[1],sys.argv[2],sys.argv[3:] or ['en']; sys.argv=['walk.py',UDID,APP,'0']
import walk
from walk import S,p,start,shot
def sim(*a): return subprocess.run(['xcrun','simctl',*map(str,a)],capture_output=True,text=True)
def fold(*a): r=sim('spawn',UDID,os.path.abspath('fold'),*a); p('fold',*a,'->',(r.stdout+r.stderr).strip()[-200:])
print(sim('io',UDID,'enumerate').stdout[:3000])
#        name      turn              angle  screen
POSES=[('closed','portrait',0,1),('openside','portrait',180,3),('openup','landscape-left',180,3),('half','portrait',110,3)]
PAGES=json.loads(os.environ.get('PAGES') or 'null')
def go(limit):
    S.update(done=False,again=False,say=[]); start(); t=time.time()
    while time.time()-t<limit and not S['done']:
        time.sleep(1)
        if S['beat'] and time.time()-S['beat']>25: p('QUIET at',S['w']); shot('quiet'); return False
    return S['done']
S.update(disp=1,pose='first-'); fold('turn','portrait'); fold('angle',0,180); time.sleep(5)
walk.PLAN.clear(); walk.PLAN.update(langs=['en'],only=True,stay=1200,first=7000)
for k in range(5):      # the pages come down first
    S['again']=False; start(); t=time.time()
    while not S['again'] and time.time()-t<200: time.sleep(3)
    p('start',k+1,'ready' if S['again'] else 'no answer', walk.have()[:2] if hasattr(walk,'have') else ''); shot('start%d'%k)
    if S['again']: break
now='en'
for lang in LANGS:
    for name,turn,angle,disp in POSES:
        fold('turn',turn); fold('angle',angle,90); time.sleep(8); S.update(disp=disp,pose=f'{lang}-{name}-')
        walk.PLAN.clear(); walk.PLAN.update(langs=[lang],stay=6500,shots=True,first=8000,**({'only':True} if lang==now else {}),**({'pages':PAGES} if PAGES else {}))
        ok=go(240); now=lang if ok else now; p('POSE',lang,name,'done' if ok else 'not whole'); print(sim('spawn',UDID,'launchctl','print','system').returncode,flush=True)
    # folding while the app is open: the page has to stay where it is
    S.update(disp=3,pose=f'{lang}-keep-'); fold('turn','portrait'); fold('angle',180,0); time.sleep(8); shot('open'); fold('angle',0,180); time.sleep(8); S['disp']=1; shot('closed')
print('pictures',len(os.listdir('shots')))
