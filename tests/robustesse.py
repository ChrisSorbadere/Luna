"""Essais de robustesse de Luna (pannes, voyage, alertes, mises à jour, mode rouge), données fictives uniquement.
python3 tests/robustesse.py [mots du titre] → doit finir par « TOUT EST BON »."""
from commun import *
import sys, io, time
from PIL import Image
TESTS = []
def essai(t): return lambda f: TESTS.append((t, f))
def geo(la, lo): return dict(geolocation={'latitude': la, 'longitude': lo}, permissions=['geolocation'])
GPS = {'lat': 41.65, 'lon': -.89, 'name': 'Saragosse', 'mode': 'gps'}
SW_LENT = {}
TLE = lambda j: json.dumps({'l1': '1 25544U 98067A   26%03d.50000000  .00012000  00000-0  22000-3 0  9990' % j, 'l2': '2 25544  51.6330 150.0000 0004000 100.0000 260.0000 15.49500000500001', 'ts': int(N0.timestamp() * 1000)})
prog = "()=>JSON.parse(localStorage.__pend||'[]').sort((a,b)=>a.at-b.at).map(x=>[x.title,x.body,x.at,x.extra.key])"

@essai('1 démarrage : aucune dépendance extérieure')
def _(b):
    c, p = ouvrir(b, now=None, natif=True, muet=('http',)); ok(p.locator('.hero').count() == 1 and 'ready' in p.evaluate('__lu'), 'tous les services muets : écran affiché et version déclarée prête en moins de 2 s')
    ok(not [u for u in p.appels if 'googleapis' in u or 'gstatic' in u], 'aucune police demandée à Google')
    ok(p.evaluate("document.fonts.check('600 16px \"Fira Sans\"')&&document.fonts.check('600 16px \"Cormorant Garamond\"')"), 'polices embarquées chargées'); ok(not p.err, f'aucune erreur {p.err[:1]}'); c.close()
@essai('3-4 position : voyage, nom sans réponse')
def _(b):
    c, p = ouvrir(b, loc=GPS, muet=('bigdatacloud',), now=None, **geo(14.6, -61.07)); ok(p.evaluate('state.loc.lat') == 14.6, 'position appliquée sans attendre le nom de la ville'); c.close()
    c, p = ouvrir(b, loc=GPS, net={'bigdatacloud': {'city': 'Le Lamentin'}}, init="window.__g=[41.65,-.89];Object.defineProperty(navigator,'geolocation',{value:{getCurrentPosition:a=>setTimeout(()=>a({coords:{latitude:__g[0],longitude:__g[1]}}),10)}});"); p.evaluate('__g=[14.6,-61.07]'); cacher(p, 9 * 3600000); avancer(p, 2000)
    ok(p.evaluate('state.loc.name') == 'Le Lamentin', 'appli gardée en mémoire : le lieu suit au retour'); c.close()
    c, p = ouvrir(b, loc={**GPS, 'mode': 'manual'}, net={'bigdatacloud': {'city': 'X'}}, **geo(14.6, -61.07)); cacher(p, 9 * 3600000); ok(p.evaluate('state.loc.name') == 'Saragosse', 'lieu choisi à la main : jamais remplacé'); c.close()
@essai('3 position refusée, coupée, trop longue')
def _(b):
    for code, att in ((1, 'refusée'), (2, 'localisation du téléphone'), (3, 'près d’une fenêtre')):
        c, p = ouvrir(b, init="Object.defineProperty(navigator,'geolocation',{value:{getCurrentPosition:(a,r)=>setTimeout(()=>r({code:%d}),10)}});" % code); p.evaluate("openSheet('loc')"); p.click('[data-act=gps]'); avancer(p, 500)
        ok(att in p.locator('.toast').inner_text() and p.evaluate('state.loc.name') == 'Saragosse', f'erreur {code} : « {p.locator(".toast").inner_text()} »'); c.close()
@essai('5 heure du lieu')
def _(b):
    n = ['20:00', '21:00']; H = meteo('2026-12-22', tz='America/Martinique'); T = H['hourly']['time']; cl = [100 if t[11:] in n else 0 for t in T]; H = meteo('2026-12-22', cl, 'America/Martinique')
    c, p = ouvrir(b, 'Fort-de-France', tz='Europe/Madrid', net={'forecast': H}); r = p.evaluate("nightHours(nightBase()).filter(h=>h.cloud>50).map(h=>[fmtTime(h.t),+h.t])")
    ok([x[0] for x in r][:2] == n and r[0][1] == dt.datetime(2026, 12, 23, 0, tzinfo=UTC).timestamp() * 1000, f'météo de Fort-de-France à la bonne heure {r[:2]}'); ok('heure du lieu' in p.locator('.datebtn').inner_text(), 'mention « heure du lieu »'); c.close()
    c, p = ouvrir(b, 'Bordeaux', tz='Europe/Madrid'); ok('heure du lieu' not in p.locator('.datebtn').inner_text(), 'Bordeaux vu de Madrid : même heure, pas de mention'); c.close()
    for tz in (None, 'Europe/Madrid'):
        c, p = ouvrir(b, 'Sydney', tz=tz, now=dt.datetime(2026, 12, 22, 9, tzinfo=UTC)); x = p.evaluate("(()=>{const b=nightBase(),n=nightInfo(b);return [dayKey(b),fmtTime(n.sunset),fmtTime(n.sunrise),(n.sunrise-n.sunset)/36e5,document.querySelector('.datebtn').innerText.split('\\n')[0]]})()")
        ok(x[:3] == ['2026-12-22', '20:05', '05:41'] and 9 < x[3] < 10, f"Sydney {'vu de Madrid' if tz else 'sur place'} : {x}"); c.close()
    c, p = ouvrir(b, 'Sydney', loc={'lat': -33.87, 'lon': 151.21, 'name': 'Sydney', 'mode': 'manual'}, tz='Europe/Madrid', net={'forecast': meteo('2026-12-22', tz='Australia/Sydney')}); ok(p.evaluate('state.loc.tz') == 'Australia/Sydney', 'ancien lieu enregistré sans fuseau : complété par la météo'); c.close()
@essai('6 alertes en voyage')
def _(b):
    L = {'thespacedevs': {'results': [lancement('2026-12-28T12:00:00Z'), lancement('2026-12-31T00:00:00Z', 'TBD', 'Month', 'CZ-5 | Chang’e 7', 'x2')]}}
    c, p = ouvrir(b, natif=True, net=L); avancer(p, 3000); a = p.evaluate(prog); h = [p.evaluate('t=>new Date(t).getHours()', x[2]) for x in a]
    ok(len(a) > 4 and all(8 <= x < 22 for x in h), f'{len(a)} alertes, aucune entre 22 h et 8 h'); ok(any('Ghost' in x[0] for x in a) and not any('Chang' in x[0] for x in a), '12 : lancement à l’heure sûre annoncé, date incertaine ignorée')
    ok(not any('Ursides' in x[0] for x in a) and any('Quadrantides' in x[0] for x in a), '29 : Ursides sous la pleine Lune ignorées, Quadrantides gardées')
    d = p.evaluate('()=>({...localStorage})'); c.close()
    c, p = ouvrir(b, 'Fort-de-France', natif=True, store=d, net=L, now=dt.datetime(2026, 12, 23, 16, tzinfo=UTC), loc={'lat': 14.6, 'lon': -61.07, 'name': 'FDF', 'mode': 'gps'}); avancer(p, 3000); a = p.evaluate(prog)
    s = [x for x in a if 'Super lune' in x[0] and x[2] < 1798200000000]; ok(len(s) == 1, f'super lune annoncée une seule fois après le vol ({len(s)})'); h = [p.evaluate('t=>new Date(t).getHours()', x[2]) for x in a if x[2] > N0.timestamp() * 1000 + 86400000]; ok(all(8 <= x < 22 for x in h), 'alertes recalées à l’heure de la Martinique'); c.close()
    c, p = ouvrir(b, natif=True, store=d, net={'thespacedevs': {'results': [lancement('2027-01-15T12:00:00Z')]}}, now=dt.datetime(2026, 12, 27, 16, tzinfo=UTC)); avancer(p, 3000); a = [x for x in p.evaluate(prog) if 'Ghost' in x[0] and x[2] > dt.datetime(2026, 12, 27, 16, tzinfo=UTC).timestamp() * 1000]
    ok([p.evaluate('t=>dayKey(new Date(t))', x[2]) for x in a] == ['2027-01-12', '2027-01-15'], 'lancement reporté : ancienne date retirée, nouvelle programmée'); c.close()
@essai('7 copies hors ligne des autres applis')
def _(b):
    c, p = ouvrir(b, sw='allow', now=None, aller=False); p.goto(BASE + 'version.json'); p.evaluate("Promise.all(['odyssee-v1','kiosque-3','luna-v25'].map(n=>caches.open(n).then(c=>c.put('/x',new Response('a')))))")
    p.goto(URL); p.wait_for_timeout(2500); k = p.evaluate('caches.keys()'); ok('odyssee-v1' in k and 'kiosque-3' in k and 'luna-v25' not in k and len(k) == 3, f'caches après installation : {k}')
    c.set_offline(True); p.reload(); p.wait_for_timeout(1200); ok(p.locator('.hero').count() == 1, 'ouverture hors ligne'); c.close()
@essai('8 bouton Retour')
def _(b):
    c, p = ouvrir(b, natif=True, regl={'home': True}); R = lambda: (p.evaluate('__ev.backButton[0]()'), avancer(p, 400))
    p.evaluate("ACT.homego(1)"); avancer(p, 600); p.evaluate("skyPick('b:Saturn')"); p.evaluate("ACT.fsclean()"); p.evaluate("openSheet('search')"); R(); ok(p.locator('.sheet').count() == 0, 'ferme la fenêtre'); R(); ok(not p.evaluate('sky.nu'), 'fait revenir les boutons'); R(); ok(p.evaluate('sky.sel') is None, 'ferme la fiche'); R(); ok(p.evaluate('state.tab') == 0 and not p.evaluate('window.__sorti||0'), 'revient à « Ce soir »'); R(); ok(p.evaluate('__sorti') == 1, 'puis quitte'); c.close()
@essai('9 appli restée ouverte')
def _(b):
    for j, cache in ((1, 1), (3, 1), (3, 0)):
        c, p = ouvrir(b)
        if cache: cacher(p, j * 86400000)
        else: p.clock.fast_forward(j * 86400000); avancer(p, 61000)
        ok('aujourd’hui' == p.locator('.datebtn small').inner_text() and p.evaluate('isToday(state.date)'), f"{j} j {'en arrière-plan' if cache else 'écran allumé'} : {p.locator('.datebtn').inner_text()!r}"); c.close()
    c, p = ouvrir(b); p.click('[data-act=day][data-arg="1"]'); d = p.evaluate('dayKey(state.date)'); cacher(p, 2 * 3600000); ok(p.evaluate('dayKey(state.date)') == d, 'un autre jour choisi exprès est gardé'); c.close()
@essai('10 âge des données')
def _(b):
    v = int((N0 - dt.timedelta(days=2)).timestamp() * 1000); w = json.dumps({'key': '41.65,-0.89', 'ts': v, 'data': meteo('2026-12-20')})
    c, p = ouvrir(b, store={'luna_wx': w, 'luna_tle': TLE(336)}); t = p.locator('#view').inner_text(); ok('météo reçue il y a 2 jours' in t, 'météo de 2 jours : âge affiché en haut'); ok('Orbite trop ancienne (20 jours)' in t and 'Passage de l’ISS' not in t, 'orbite de 20 jours : aucun passage affiché'); c.close()
    c, p = ouvrir(b, store={'luna_tle': TLE(351)}); ok('Orbite calculée il y a 5 jours' in p.locator('#view').inner_text(), 'orbite de 5 jours : avertissement'); c.close()
    c, p = ouvrir(b, regl={'home': True}); c.set_offline(True); avancer(p, 500); ok('Hors ligne' in p.locator('#hmst').inner_text(), 'accueil : « Hors ligne »'); c.close()
    c, p = ouvrir(b, regl={'home': True}); avancer(p, 3000); ok(p.evaluate('navigator.onLine') and 'Hors ligne' in p.locator('#hmst').inner_text(), 'APK : « Hors ligne » même si le téléphone ne le dit pas'); c.close()
@essai('11 services muets, lents, en panne')
def _(b):
    P = []; c, p = ouvrir(b, net={'forecast': lambda r: P.append(r)}); p.evaluate("setLocation(14.6037,-61.067,'Fort-de-France','manual','America/Martinique')"); avancer(p, 500); ok(len(P) == 2 and '14.6' in P[1].request.url, 'changement de lieu : nouvelle demande aussitôt')
    J(P[1], meteo('2026-12-22', 10, 'America/Martinique')); avancer(p, 300); J(P[0], meteo('2026-12-22', 90)); avancer(p, 300); ok(p.evaluate('wx.data.hourly.cloud_cover[0]') == 10, 'réponse en retard de l’ancien lieu ignorée'); c.close()
    c, p = ouvrir(b, muet=('http',)); avancer(p, 20000); ok('en cours' not in p.locator('.hero').inner_text(), f"service muet : {p.locator('.hero').inner_text().splitlines()[1:3]}"); c.close()
    n = [0]
    def lim(r): n[0] += 1; J(r, {}, 429)
    c, p = ouvrir(b, net={'thespacedevs': lim}); [p.evaluate('goTab(%d)' % i) or avancer(p, 200) for i in (4, 0, 4, 0, 4)]; ok(n[0] == 1, f'limite de requêtes des lancements : {n[0]} seule demande en 5 visites'); c.close()
@essai('12 dates de lancement')
def _(b):
    c, p = ouvrir(b, net={'thespacedevs': {'results': [lancement('2026-12-28T12:00:00Z'), lancement('2026-12-30T00:00:00Z', 'TBC', 'Day', 'A | B', 'b'), lancement('2027-03-31T00:00:00Z', 'TBD', 'Quarter 1', 'C | D', 'c')]}}); p.evaluate("state.acc.launch=true;goTab(4)"); avancer(p, 500); t = p.locator('.lwhen').all_inner_texts()
    ok(p.evaluate("[['TBC',''],['Go','']].map(([s,x])=>launchPrec({status:s,prec:x,net:'2026-12-26T09:44:25Z'})).join()") == 'jour,heure', 'précision absente : prudence si « TBC »')
    ok('13:00' in t[0] and 'heure à confirmer' in t[1] and t[2] == 'vers mars 2027 · date à confirmer', str(t)); c.close()
@essai('13-14 sauvegarde abîmée, mémoire pleine')
def _(b):
    for nom, x in (('tronquée', '{"app":"luna","donnees":{"set'), ('latitude 123', '{"app":"luna","donnees":{"loc":{"lat":123,"lon":0},"settings":{"text":"xl"}}}'), ('lieu vide', '{"app":"luna","donnees":{"loc":{"lat":"","lon":""}}}'), ('réglages illisibles', '{"app":"luna","donnees":{"settings":"abc"}}')):
        c, p = ouvrir(b); p.evaluate("openSheet('backup')"); p.fill('#bktxt', x); p.click('[data-act=bkrestore]'); avancer(p, 300); m = p.locator('.toast').inner_text(); p.reload(); avancer(p, 1000)
        ok('restaurés' not in m and p.locator('.hero').count() == 1 and p.evaluate('state.loc.name+state.settings.text') == 'Saragossegrand', f'{nom} : « {m} », rien de changé'); c.close()
    c, p = ouvrir(b, loc={'lat': 123, 'lon': 0, 'name': 'X', 'mode': 'manual'}); ok(p.locator('.hero').count() == 1, 'lieu impossible déjà enregistré : Luna démarre quand même'); c.close()
    c, p = ouvrir(b, 'Fort-de-France', regl={'red': True, 'redI': 120}); x = p.evaluate('bkContenu()'); c.close(); c, p = ouvrir(b); p.evaluate("openSheet('backup')"); p.fill('#bktxt', x); p.click('[data-act=bkrestore]'); avancer(p, 500); ok(p.evaluate('[state.loc.name,state.loc.tz,state.settings.red,state.settings.redI]') == ['Fort-de-France', 'America/Martinique', True, 120], 'aller-retour complet : lieu, fuseau, réglages'); c.close()
    c, p = ouvrir(b); p.evaluate("void(Storage.prototype.setItem=()=>{throw new DOMException('q','QuotaExceededError')})"); p.click('.rougebtn'); avancer(p, 200); ok('pleine' in p.locator('.toast').inner_text(), 'mémoire pleine : prévenu'); c.close()
@essai('15 et 30 mises à jour')
def _(b):
    V = {'version.json': {'version': '99.0', 'natif': 3}}; lu = lambda p: p.evaluate('__lu')
    c, p = ouvrir(b, natif=True, net=V); avancer(p, 6000); avancer(p, 3000); ok(lu(p) == ['ready', 'dl 99.0', 'next 99.0', 'reload'], f'rien touché : appliquée seule {lu(p)}'); c.close()
    c, p = ouvrir(b, natif=True, net=V); p.mouse.click(180, 400); avancer(p, 6000); ok('reload' not in lu(p) and p.locator('#bandeau-maj').count() == 1, 'écran touché : bandeau, sans redémarrage'); c.close()
    c, p = ouvrir(b, natif=True, net=V, init="window.__pret={rollback:true,previousBundleId:'99.0',currentBundleId:null};"); avancer(p, 6000); ok(lu(p) == ['ready'] and not p.locator('#bandeau-maj').count(), 'version qui vient d’échouer : plus proposée seule')
    p.evaluate("openSheet('settings')"); p.click('[data-act=majcheck]'); avancer(p, 500); ok('99.0' in p.locator('.sheet').inner_text(), 'mais le bouton la propose encore'); c.close()
    c, p = ouvrir(b, natif=True, net=V, init='window.__panne=1;'); avancer(p, 6000); ok('next 99.0' not in lu(p) and p.locator('.hero').count() == 1, 'téléchargement coupé : rien n’est appliqué'); c.close()
    n = [0]
    def rien(r): n[0] += 1; J(r, {'version': '1.0', 'natif': 3})
    c, p = ouvrir(b, natif=True, net={'version.json': rien}); avancer(p, 5000); cacher(p, 600000); a = n[0]; cacher(p, 3600000); ok(a == 1 and n[0] == 2, f'recherche au retour, une fois par heure au plus ({a} puis {n[0]})'); c.close()
@essai('18 et 25 mode rouge')
def _(b):
    c, p = ouvrir(b, natif=True, regl={'red': True, 'home': True, 'zodiac': True}, net={'forecast': meteo('2026-12-22')})
    def pur(nom):
        avancer(p, 500); r, g, bl = [x.getextrema()[1] for x in Image.open(io.BytesIO(p.screenshot())).convert('RGB').split()]; ok(g == 0 and bl == 0 and r > 90, f'{nom} : rouge pur (R {r}, V {g}, B {bl})'); return r
    pur('accueil'); p.evaluate('ACT.homego(0)'); avancer(p, 500); r0 = pur('Ce soir')
    for i, n in ((1, 'carte'), (2, 'Lune'), (3, 'agenda'), (4, 'espace')): p.evaluate(f'goTab({i})'); pur(n)
    p.evaluate("goTab(1)"); L = lambda s: p.evaluate("s=>{const c=getComputedStyle(document.querySelector(s)).backgroundColor.match(/\\d+/g);return +c[0]}", s); ok(L('.bt .on') > 200 > L('.bt button:not(.on)'), 'bouton allumé plus clair que les autres')
    p.evaluate("openSheet('settings')"); pur('réglages'); p.evaluate("const e=document.getElementById('redi');e.value=100;e.oninput();e.onchange();closeSheet();goTab(0)"); r1 = pur('intensité basse'); ok(r1 < r0 - 60, f'intensité réglable ({r0} → {r1})')
    p.click('.rougebtn'); avancer(p, 200); ok(not p.evaluate('state.settings.red'), 'bouton Rouge : un seul geste'); c.close()
    c, p = ouvrir(b, regl={'red': True}, now=None, aller=False); p.route('**/luna-lib.js', lambda r: (time.sleep(1.2), r.continue_())); p.goto(URL, wait_until='commit'); p.wait_for_timeout(700); x = Image.open(io.BytesIO(p.screenshot())).convert('RGB').split(); ok(max(x[1].getextrema()[1], x[2].getextrema()[1]) == 0, 'première image du démarrage : ni vert ni bleu'); c.close()
@essai('19 et 28 hémisphère sud')
def _(b):
    c, p = ouvrir(b, 'Fort-de-France'); ok(p.evaluate("consMain().includes('Cru')&&consMain().includes('Cen')"), 'Croix du Sud et Centaure en Martinique'); c.close(); c, p = ouvrir(b); ok(not p.evaluate("consMain().includes('Cru')"), 'pas à Saragosse'); c.close()
    c, p = ouvrir(b, 'Sydney'); ok(p.evaluate("eventsOfYear(2027).filter(e=>e.cat=='season').map(e=>e.title)[1]") == 'Solstice d’hiver', 'saisons inversées au sud'); c.close()
@essai('20 petit écran, texte agrandi')
def _(b):
    OV = '''()=>{const W=innerWidth,o=[];document.querySelectorAll('body *').forEach(e=>{const r=e.getBoundingClientRect();if(r.width&&(r.right>W+1||r.left<-1)&&!e.closest('.chips,.wxwrap,svg,.hm-scopebox,#bgsky'))o.push(e.className||e.tagName)});
      document.querySelectorAll('.nb,.bt span,.loc span').forEach(e=>{if(e.scrollWidth>e.clientWidth+1)o.push('coupé '+e.innerText)});
      document.querySelectorAll('button:not(.cd),input').forEach(e=>{const r=e.getBoundingClientRect();if(r.width&&getComputedStyle(e).visibility!='hidden'&&(r.height<44||r.width<40))o.push('petit '+(e.dataset.act||e.type))});return [...new Set(o)]}'''
    for t, z in (('grand', 1.3), ('xl', 1), ('xl', 1.3)):
        c, p = ouvrir(b, 'Fort-de-France', regl={'text': t}); f = {'grand': 18, 'xl': 20.5}[t] * z; p.add_style_tag(content=f'html.t-{t}{{font-size:{f}px!important}}.nb{{font-size:{12.6*z}px!important}}.bt button{{font-size:{11.5*z}px!important}}'); ko = {}
        for i in range(5):
            p.evaluate(f'goTab({i})'); avancer(p, 400); r = p.evaluate(OV)
            if r: ko[i] = r
        ok(not ko, f'360 px, texte {t} × {z} : rien ne dépasse {ko}'); c.close()
@essai('accueil : titre sur une ligne')
def _(b):
    for w in (360, 393):
        for t, z in (('normal', 1), ('grand', 1), ('xl', 1), ('xl', 1.3)):
            c, p = ouvrir(b, regl={'home': True, 'text': t}, viewport={'width': w, 'height': 780}); f = {'normal': 16, 'grand': 18, 'xl': 20.5}[t]
            if z > 1: p.add_style_tag(content=f'html.t-xl{{font-size:{f*z}px!important}}.hm-logo{{font-size:{w*.09*z:.0f}px}}'); p.evaluate('fitLogo()')
            avancer(p, 800); r = p.evaluate("(()=>{const l=document.querySelector('.hm-logo'),r=document.createRange();r.selectNodeContents(l);const a=r.getClientRects(),g=document.querySelector('.hm-oeil').getBoundingClientRect();return [a.length,Math.round(g.left-a[0].right)]})()")
            ok(r[0] == 1 and r[1] >= 0, f'{w} px, texte {t} × {z} : une ligne, {r[1]} px avant l’œil'); c.close()
@essai('22-23 année, villes homonymes')
def _(b):
    def g(r):
        q = r.request.url
        if 'Quota' in q: return J(r, {'error': True}, 429)
        if 'name=Sa&' in q: return P.append(r)
        J(r, {'results': [{'name': 'Saint-Pierre', 'admin1': 'Martinique', 'admin2': a, 'country': 'France', 'latitude': 14 + i, 'longitude': -61, 'timezone': 'America/Martinique', 'population': n} for i, (a, n) in enumerate((('Arrondissement de Saint-Pierre', 4000), ('Le Marin', 0)))]})
    P = []; c, p = ouvrir(b, net={'geocoding': g}); p.evaluate("state.date=mk(2035,4,18,12);state.suivre=false;render()"); ok('2035' in p.locator('.datebtn').inner_text(), 'année affichée pour un jour lointain'); p.evaluate("openSheet('loc')")
    p.fill('#geoq', 'Quota'); avancer(p, 900); ok('Trop de recherches' in p.locator('#georesults').inner_text(), 'limite de requêtes : dite telle quelle')
    p.fill('#geoq', 'Sa'); avancer(p, 600); p.fill('#geoq', 'Saint-Pierre'); avancer(p, 900); [J(r, {'results': [{'name': 'Salamanque', 'latitude': 41, 'longitude': -5}]}) for r in P]; avancer(p, 300)
    d = p.locator('#georesults .dd').all_inner_texts(); ok(len(d) == 2 and d[0] != d[1], f'homonymes distincts, réponse en retard ignorée : {d}'); p.click('#georesults .item'); avancer(p, 300); ok(p.evaluate('state.loc.tz') == 'America/Martinique', 'fuseau du lieu retenu'); c.close()
@essai('26 à voir, dans l’ordre')
def _(b):
    c, p = ouvrir(b, now=dt.datetime(2027, 1, 12, 19, tzinfo=UTC)); t = p.locator('.voir').first.locator('time').all_inner_texts(); k = [int(x[:2]) + (24 if int(x[:2]) < 12 else 0) for x in t]; ok(len(t) >= 4 and k == sorted(k), f'heures croissantes {t}')
    p.locator('.voir button', has_text='Vénus').click(); avancer(p, 400); ok(p.evaluate('state.tab') == 1 and 'de hauteur' in p.locator('#skyinfo').inner_text() and p.evaluate('sky.offsetMin') > 0, 'toucher Vénus avance la carte à son heure'); p.click('#sktl'); ok(p.evaluate('sky.offsetMin') == 0, 'l’heure en haut ramène à maintenant'); ok(not p.err, str(p.err[:1])); c.close()
@essai('carte : zoom, toucher, recentrer')
def _(b):
    c, p = ouvrir(b, now=dt.datetime(2027, 1, 12, 19, tzinfo=UTC)); p.evaluate('goTab(1)'); avancer(p, 400); r = p.evaluate("(()=>{const h=sky.hits.find(h=>h.o.key=='b:Saturn');return [h.x,h.y]})()"); p.touchscreen.tap(*r); avancer(p, 600); ok('Saturne' in p.locator('#skyinfo').inner_text(), 'toucher Saturne ouvre sa fiche')
    p.mouse.move(180, 300); p.mouse.wheel(0, -900); avancer(p, 300); ok(p.evaluate('sky.zoom') > 2 and p.locator('#skrec').is_visible(), 'zoom, bouton Recentrer visible'); p.click('#skrec'); avancer(p, 300); ok(p.evaluate('sky.zoom') == 1 and not p.locator('#skrec').is_visible(), 'recentré'); p.click('[data-act=zodiac]'); p.click('[data-act=consall]'); avancer(p, 200); ok(p.evaluate('state.settings.zodiac&&state.settings.consAll') and not p.locator('.toast').count(), 'Zodiaque et Constellations séparés, sans message'); ok(not p.err, str(p.err[:1])); c.close()
with sync_playwright() as pw:
    b = navigateur(pw); m = sys.argv[1:]
    for t, f in TESTS:
        if m and not any(x in t for x in m): continue
        print('#', t)
        try: f(b)
        except Exception as e: ok(False, f'{t} : {str(e)[:260]}')
bilan()
