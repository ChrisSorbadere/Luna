"""Outils communs aux essais de Luna : serveur local, téléphone simulé, données fictives. Aucun vrai service n'est appelé."""
import threading, http.server, functools, json, os, datetime as dt
from playwright.sync_api import sync_playwright
RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=RACINE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_address[1]}/'; URL = BASE + 'index.html'
REF = json.load(open(os.path.join(RACINE, 'tests', 'reference.json'), encoding='utf8')); LIEUX = REF['lieux']
UTC = dt.timezone.utc; N0 = dt.datetime(2026, 12, 22, 17, 0, tzinfo=UTC)
def navigateur(pw):
    for p in (os.environ.get('CHROME'), '/usr/bin/google-chrome'):
        if p and os.path.exists(p): return pw.chromium.launch(executable_path=p)
    return pw.chromium.launch()
# Téléphone Android simulé : notifications, mise à jour, bouton Retour
MOCK = '''window.__lu=[];window.__ev={};window.Capacitor={isNativePlatform:()=>true,isPluginAvailable:()=>true,Plugins:{},registerPlugin:n=>{
 const K='__pend',g=()=>JSON.parse(localStorage[K]||'[]'),s=v=>localStorage[K]=JSON.stringify(v);
 return {LocalNotifications:{checkPermissions:async()=>({display:'granted'}),requestPermissions:async()=>({display:'granted'}),createChannel:async()=>{},checkExactNotificationSetting:async()=>({exact_alarm:'granted'}),
  getPending:async()=>({notifications:g().filter(x=>x.at>Date.now()).map(x=>({id:x.id,extra:x.extra}))}),cancel:async o=>{const i=o.notifications.map(x=>x.id);s(g().filter(x=>!i.includes(x.id)||x.at<=Date.now()))},
  schedule:async o=>{s(g().concat(o.notifications.map(x=>({id:x.id,title:x.title,body:x.body,extra:x.extra,at:+new Date(x.schedule.at)}))))}},
  LiveUpdate:{ready:async()=>{__lu.push('ready');return window.__pret||{rollback:false,previousBundleId:null,currentBundleId:null}},getVersionCode:async()=>({versionCode:'4'}),downloadBundle:async o=>{__lu.push('dl '+o.bundleId);if(window.__panne)throw new Error('Request failed')},setNextBundle:async o=>{__lu.push('next '+o.bundleId)},reload:async()=>{__lu.push('reload')}},
  App:{getInfo:async()=>({build:'4'}),addListener:(e,f)=>{(__ev[e]=__ev[e]||[]).push(f)},exitApp:async()=>{window.__sorti=1}},Share:{share:async()=>{}}}[n]}};
Object.defineProperty(document,'hidden',{get:()=>!!window.__h,configurable:true});'''
def meteo(jour, nuages=20, tz='Europe/Madrid', n=4):
    d = dt.datetime.fromisoformat(jour); T = [(d + dt.timedelta(hours=i)).strftime('%Y-%m-%dT%H:00') for i in range(24 * n)]; k = len(T)
    c = nuages if isinstance(nuages, list) else [nuages] * k; z = [0] * k
    return {'timezone': tz, 'hourly': dict(time=T, temperature_2m=[5] * k, relative_humidity_2m=[60] * k, dew_point_2m=z, precipitation_probability=z, weather_code=z, cloud_cover=c, cloud_cover_low=z, cloud_cover_mid=z, cloud_cover_high=c, visibility=[24000] * k, wind_speed_10m=[8] * k)}
def J(r, o, s=200):
    try: r.fulfill(status=s, content_type='application/json', headers={'access-control-allow-origin': '*'}, body=json.dumps(o))
    except Exception: pass
def lancement(net, st='Go', prec='Minute', nom='Falcon 9 | Blue Ghost Mission 2', i='x1'):
    return {'id': i, 'name': nom, 'net': net, 'net_precision': {'name': prec}, 'status': {'abbrev': st, 'name': st}, 'launch_service_provider': {'name': 'SpaceX', 'country_code': 'USA'}, 'mission': {'name': 'Mission lunaire', 'type': 'Lunar', 'orbit': {'name': 'Lunar Orbit', 'abbrev': 'LO'}}, 'pad': {'location': {'name': 'KSC', 'country_code': 'USA'}}}
def ouvrir(b, lieu='Saragosse', tz=None, now=N0, regl=None, loc=None, natif=False, store=None, net=None, muet=(), init='', sw='block', aller=True, **kw):
    """net : {morceau d'adresse: réponse ou fonction(route)} ; le reste est coupé. muet : services qui ne répondent jamais."""
    la, lo, z = LIEUX[lieu]; kw.setdefault('viewport', {'width': 360, 'height': 780})
    c = b.new_context(timezone_id=tz or z, locale='fr-FR', service_workers=sw, has_touch=True, **kw); p = c.new_page(); p.set_default_timeout(8000)
    p.err = []; p.on('pageerror', lambda e: p.err.append(str(e))); p.appels = []
    st = {'luna_settings': json.dumps({'text': 'grand', 'home': False, 'anim': False, **(regl or {})}), 'luna_loc': json.dumps(loc or {'lat': la, 'lon': lo, 'name': lieu, 'mode': 'manual', 'tz': z}), 'luna_notifDismiss': 'true', **(store or {})}
    p.add_init_script("if(!sessionStorage.__i){sessionStorage.__i=1;const s=%s;for(const k in s)localStorage.setItem(k,s[k]);}" % json.dumps(st) + (MOCK if natif else "Object.defineProperty(document,'hidden',{get:()=>!!window.__h,configurable:true});") + init)
    if now: p.clock.install(time=now)
    def f(r):
        u = r.request.url; p.appels.append(u)
        if any(m in u for m in muet): return
        for k, v in (net or {}).items():
            if k in u: return v(r) if callable(v) else J(r, v)
        r.abort()
    p.route(lambda u: not u.startswith((BASE, 'data:', 'blob:')), f)
    if aller: p.goto(URL); avancer(p, 3000) if now else p.wait_for_timeout(1500)
    return c, p
def avancer(p, ms): p.clock.run_for(ms); p.wait_for_timeout(250)
def cacher(p, ms):
    p.evaluate("window.__h=true;document.dispatchEvent(new Event('visibilitychange'))"); p.clock.fast_forward(ms); p.evaluate("window.__h=false;document.dispatchEvent(new Event('visibilitychange'))"); avancer(p, 3000)
echecs = []
def ok(c, m):
    print(('  ok     ' if c else '  ÉCHEC  ') + m)
    if not c: echecs.append(m)
def bilan():
    print('TOUT EST BON' if not echecs else f'{len(echecs)} ÉCHEC(S)'); raise SystemExit(1 if echecs else 0)
