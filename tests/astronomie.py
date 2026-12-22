"""Exactitude : Luna comparée à l'éphéméride JPL DE421, aux tables de la NASA et à l'Observatoire naval américain.
python3 tests/astronomie.py → doit finir par « TOUT EST BON »."""
from commun import *
from calendar import timegm; import time, math
def pres(v, L, tol): return (v is None and not L) or (v is not None and any(abs(v - x) <= tol * 1000 for x in L))
with sync_playwright() as pw:
    b = navigateur(pw)
    for tel in (None, 'Europe/Madrid'):          # sur place, puis consulté depuis un téléphone resté à Madrid
        for l, (la, lo, z) in LIEUX.items():
            c, p = ouvrir(b, l, tz=tel); D = list(REF['jours'][l])
            r = p.evaluate('''D=>D.map(s=>{const [y,m,d]=s.split('-').map(Number),day=mk(y,m-1,d,12),S=sunInfo(day),M=moonDay(day),g=x=>x?x.getTime():null;
              return {s:[g(S.rise),g(S.set)],m:[g(M.rise),g(M.set)],c:[[g(S.civDawn),g(S.civDusk)],[g(S.nauDawn),g(S.nauDusk)],[g(S.astDawn),g(S.astDusk)]],dur:S.dur}})''', D)
            tol = 150 if l == 'Tromsø' else 30; ko = []
            for d, x in zip(D, r):
                j = REF['jours'][l][d]
                for n, v, L in [('Soleil lever', x['s'][0], j['soleil'][0]), ('Soleil coucher', x['s'][1], j['soleil'][1]), ('Lune lever', x['m'][0], j['lune'][0]), ('Lune coucher', x['m'][1], j['lune'][1])] + [(f'crépuscule {k}', x['c'][k][i], j['crep'][k][i]) for k in range(3) for i in (0, 1)]:
                    if not pres(v, L, tol) and not (n.startswith('crép') and v is None and l == 'Tromsø'): ko.append(f'{d} {n}')
                if x['dur'] is not None and x['dur'] < 0: ko.append(f'{d} durée du jour négative')
            ok(not ko, f"{l}{' vu de Madrid' if tel else ''} : levers, couchers, crépuscules à {tol} s près {ko[:4]}")
            if not tel:
                pires = max(abs(a - q[0]) + 0 for d in D for (a, q) in [(p.evaluate('([n,t])=>bodyHz(n,new Date(t)).alt', [n, REF['planetes'][l][d]['t']]), REF['planetes'][l][d]['p'][n]) for n in ('Moon', 'Venus', 'Mars', 'Jupiter', 'Saturn')] if q[0] > 0)
                ok(pires < 0.1, f'{l} : hauteur de la Lune et des planètes à {pires:.3f}° près'); dec_ = p.evaluate('declinaison(state.loc.lat,state.loc.lon,new Date(Date.UTC(2026,11,23)))')
                ok(abs(dec_ - REF['declinaison'][l]) < 0.1, f"{l} : déclinaison magnétique {dec_:.1f}° (référence {REF['declinaison'][l]})")
            if l in REF['usno']:
                h = p.evaluate("(()=>{const j=mk(2026,11,22,12),s=sunInfo(j),m=moonDay(j);return [s.rise,s.set,m.rise,m.set].map(fmtTime)})()"); mn = lambda t: int(t[:2]) * 60 + int(t[3:])
                ok(all(abs(mn(a) - mn(q)) <= 1 for a, q in zip(h, REF['usno'][l])), f"{l}{' vu de Madrid' if tel else ''} : heures affichées {h} = Observatoire naval à 1 min près")
            c.close()
    c, p = ouvrir(b)
    n = p.evaluate("L=>L.map(j=>{const [y,m,d]=j.split('-').map(Number),b=mk(y,m-1,d,12),x=moonNight(b);return [x.rise&&+x.rise,x.set&&+x.set]})", [x['jour'] for x in REF['nuits']])
    ko = [x['jour'] for x, (r_, s_) in zip(REF['nuits'], n) if (x['lever'] and not x['coucher'] and not pres(r_, x['lever'], 60)) or (x['coucher'] and not x['lever'] and not pres(s_, x['coucher'], 60))]
    ok(not ko, f'Lune de la nuit : bon lever et bon coucher sur {len(n)} nuits de 2027 {ko[:5]}')
    q = p.evaluate("quartersFrom(new Date(Date.UTC(2026,0,1)),260).map(q=>[q.q,+q.date])"); ko = [x for x in REF['phases'] if not any(a == x[0] and abs(t - x[1]) < 60000 for a, t in q)]
    ok(not ko, f"{len(REF['phases'])} phases 2026-2030 à la minute près {ko[:3]}")
    ev = p.evaluate("[2026,2027,2028,2029,2030].flatMap(y=>eventsOfYear(y).filter(e=>e.cat=='eclipse').map(e=>[e.title,+e.date,e.vis,e.detail]))")
    for nom, T, tol in (('Lune', REF['nasa_lune'], 60), ('Soleil', REF['nasa_soleil'], 7200)):   # Soleil : maximum local si visible d'ici
        ko = [x for x in T if not any(nom in e[0] and x[1] in e[0] and abs(e[1] / 1000 - (timegm(time.strptime(x[0], '%Y-%m-%dT%H:%M:%S')) - 70)) < tol for e in ev)]
        ok(not ko and sum(nom in e[0] for e in ev) == len(T), f'{len(T)} éclipses de {nom} 2026-2030 conformes à la NASA {ko}')
    t = [e for e in ev if 'totale de Soleil' in e[0]][0]; ok('TOTALE' in t[3], 'éclipse du 12 août 2026 totale à Saragosse'); c.close()
    c, p = ouvrir(b, 'Fort-de-France'); e = p.evaluate("eventsOfYear(2026).filter(e=>/totale de Lune/.test(e.title)).map(e=>[e.vis,e.detail])[0]")
    ok(e[0] and 'en partie' in e[1], f'éclipse de Lune du 3 mars 2026 visible en partie à Fort-de-France : {e[1][:90]}'); c.close()
    # La Lune penche comme on la voit : son bord éclairé regarde vers le Soleil
    for l in ('Saragosse', 'Fort-de-France', 'Sydney'):
        c, p = ouvrir(b, l)
        r = p.evaluate('''()=>{const o=[];for(let i=0;i<40;i++){const t=new Date(Date.UTC(2027,0,10+i,8+i%12)),m=bodyHz('Moon',t),s=bodyHz('Sun',t),f=A.MoonPhase(t);if(m.alt<5||f<25||f>335||(f>130&&f<230))continue;
          const a=m.alt*DEG,b=s.alt*DEG,d=(s.az-m.az)*DEG,vers=Math.atan2(Math.cos(b)*Math.sin(d),Math.cos(a)*Math.sin(b)-Math.sin(a)*Math.cos(b)*Math.cos(d))*RAD;
          const bord=(f<180?90:-90)+moonTilt(t);o.push(Math.abs(((bord-vers+540)%360)-180))}return o}''')
        ok(len(r) > 5 and max(r) < 8, f'{l} : bord éclairé tourné vers le Soleil ({len(r)} cas, écart max {max(r):.0f}°)'); c.close()
bilan()
