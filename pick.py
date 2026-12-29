"""Which simulated phone: the newest iOS that begins with IOS (26, 27.2), and a phone or pad this Mac has for it already, else a new one. Prints: udid, iOS, name."""
import json,os,subprocess,sys,time
IOS,KIND=os.environ.get('IOS') or '26',os.environ.get('DEVICE') or 'iPhone'
def ask(*a):
    for k in range(4):
        try: r=subprocess.run(['xcrun','simctl',*a],capture_output=True,text=True,timeout=170)
        except subprocess.TimeoutExpired: print('simctl slept',a,file=sys.stderr); continue
        if r.returncode==0: return r.stdout
        print(r.stderr[-300:],file=sys.stderr); time.sleep(6)
    return ''
R=[r for r in json.loads(ask('list','runtimes','-j') or '{}').get('runtimes',[]) if r.get('isAvailable') and (r.get('platform')=='iOS' or r['name'].startswith('iOS'))]
print('iOS on this Mac:',', '.join(f"{r['version']} ({r.get('buildversion')})" for r in R),file=sys.stderr)
R=sorted([r for r in R if (r['version']+'.').startswith(IOS+'.')],key=lambda r:[int(x) for x in r['version'].split('.')])
if not R: sys.exit('no iOS '+IOS+' here')
r=R[-1]; D=json.loads(ask('list','devices','available','-j') or '{}').get('devices',{}).get(r['identifier'],[])
want=['iPhone 17 Pro','iPhone 18 Pro','iPhone 17','iPhone 16 Pro','iPhone'] if KIND=='iPhone' else ['iPad Pro 11','iPad Pro 13','iPad Air 11','iPad']
for w in want:
    for d in D:
        if d['name']==w or (w in('iPhone','iPad') or KIND=='iPad') and d['name'].startswith(w): print(d['udid'],r['version'],d['name'].replace(' ','_')); sys.exit()
T=[t for t in json.loads(ask('list','devicetypes','-j') or '{}').get('devicetypes',[]) if t['name'].startswith(KIND)]
T.sort(key=lambda t:next((i for i,w in enumerate(want) if t['name'].startswith(w)),9))
for t in T:
    u=ask('create','lab',t['identifier'],r['identifier']).strip()
    if u: print(u,r['version'],t['name'].replace(' ','_')); sys.exit()
sys.exit('no phone')
