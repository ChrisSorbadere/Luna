"""Recalcule tests/reference.json avec l'éphéméride JPL DE421 (NASA), indépendante de Luna.
pip install skyfield skyfield-data pygeomag   puis   python3 tests/generer_reference.py"""
import json, os, datetime as dt, warnings; warnings.filterwarnings('ignore')
import skyfield_data; from skyfield.api import Loader, wgs84; from skyfield import almanac; from pygeomag import GeoMag
ld = Loader(skyfield_data.get_skyfield_data_path()); eph = ld('de421.bsp'); ts = ld.timescale(builtin=True); E = eph['earth']
LIEUX = {'Saragosse': (41.6488, -0.8891, 'Europe/Madrid'), 'Bordeaux': (44.8378, -0.5792, 'Europe/Paris'), 'Fort-de-France': (14.6037, -61.0670, 'America/Martinique'), 'Sydney': (-33.8688, 151.2093, 'Australia/Sydney'), 'Tromsø': (69.6492, 18.9553, 'Europe/Oslo')}
DATES = ['2026-12-22', '2027-03-20', '2027-06-21', '2027-09-15', '2028-01-26', '2035-10-28', '1969-05-22']
from zoneinfo import ZoneInfo
ms = lambda t: round(t.utc_datetime().timestamp() * 1000); out = {'lieux': LIEUX, 'jours': {}, 'nuits': [], 'planetes': {}}
def suivants(ob, b, t0, h, lever, deg=None):
    f = almanac.find_risings if lever else almanac.find_settings
    x, y = f(ob, eph[b], ts.from_datetime(t0), ts.from_datetime(t0 + dt.timedelta(hours=h)), **({} if deg is None else {'horizon_degrees': deg}))
    return [ms(a) for a, ok in zip(x, y) if ok]
for l, (la, lo, z) in LIEUX.items():
    ob = E + wgs84.latlon(la, lo); tz = ZoneInfo(z); out['jours'][l] = {}; out['planetes'][l] = {}
    for d in DATES:
        m = dt.datetime.fromisoformat(d).replace(tzinfo=tz); j = {}
        for k, b in (('soleil', 'sun'), ('lune', 'moon')): j[k] = [suivants(ob, b, m, 24, True), suivants(ob, b, m, 24, False)]
        j['crep'] = [[suivants(ob, 'sun', m, 24, True, a), suivants(ob, 'sun', m, 36, False, a)] for a in (-6, -12, -18)]
        out['jours'][l][d] = j; t = ts.from_datetime(m + dt.timedelta(hours=21)); p = {}
        for n, b in (('Moon', 'moon'), ('Venus', 'venus'), ('Mars', 'mars'), ('Jupiter', 'jupiter barycenter'), ('Saturn', 'saturn barycenter')):
            a, az, _ = ob.at(t).observe(eph[b]).apparent().altaz('standard'); p[n] = [round(a.degrees, 3), round(az.degrees, 3)]
        out['planetes'][l][d] = {'t': ms(t), 'p': p}
ob = E + wgs84.latlon(41.6488, -0.8891)   # Lune de la nuit, Saragosse : tous les 9 jours de 2027
for i in range(0, 365, 9):
    m = dt.datetime(2027, 1, 1, 12, tzinfo=ZoneInfo('Europe/Madrid')) + dt.timedelta(days=i)
    s = suivants(ob, 'sun', m, 24, False)[0]; e = suivants(ob, 'sun', m, 24, True)[0]; q = dt.datetime.fromtimestamp(s / 1000, dt.timezone.utc)
    out['nuits'].append({'jour': m.strftime('%Y-%m-%d'), 'lever': [x for x in suivants(ob, 'moon', q, 24, True) if x < e], 'coucher': [x for x in suivants(ob, 'moon', q, 24, False) if x < e]})
t, y = almanac.find_discrete(ts.utc(2026, 1, 1), ts.utc(2031, 1, 1), almanac.moon_phases(eph)); out['phases'] = [[int(b), ms(a)] for a, b in zip(t, y)]
g = GeoMag(coefficients_file='wmm/WMM_2025.COF'); out['declinaison'] = {l: round(g.calculate(glat=v[0], glon=v[1], alt=0, time=2026.98).d, 2) for l, v in LIEUX.items()}
# Tables de la NASA (eclipse.gsfc.nasa.gov, SEdecade2021 et LEdecade2021), heures TD ; UT = TD − 70 s
out['nasa_soleil'] = [['2026-02-17T12:13:05', 'annulaire'], ['2026-08-12T17:47:05', 'totale'], ['2027-02-06T16:00:47', 'annulaire'], ['2027-08-02T10:07:49', 'totale'], ['2028-01-26T15:08:58', 'annulaire'], ['2028-07-22T02:56:39', 'totale'], ['2029-01-14T17:13:47', 'partielle'], ['2029-06-12T04:06:13', 'partielle'], ['2029-07-11T15:37:18', 'partielle'], ['2029-12-05T15:03:57', 'partielle'], ['2030-06-01T06:29:13', 'annulaire'], ['2030-11-25T06:51:37', 'totale']]
out['nasa_lune'] = [['2026-03-03T11:34:52', 'totale'], ['2026-08-28T04:14:04', 'partielle'], ['2027-02-20T23:14:06', 'pénombrale'], ['2027-07-18T16:04:09', 'pénombrale'], ['2027-08-17T07:14:59', 'pénombrale'], ['2028-01-12T04:14:13', 'partielle'], ['2028-07-06T18:20:57', 'partielle'], ['2028-12-31T16:53:15', 'totale'], ['2029-06-26T03:23:22', 'totale'], ['2029-12-20T22:43:12', 'totale'], ['2030-06-15T18:34:34', 'partielle'], ['2030-12-09T22:28:51', 'pénombrale']]
# Observatoire naval américain (aa.usno.navy.mil), 22/12/2026, heure locale : lever et coucher du Soleil, lever et coucher de la Lune
out['usno'] = {'Saragosse': ['08:27', '17:37', '15:44', '06:48'], 'Fort-de-France': ['06:25', '17:41', '16:15', '04:44'], 'Sydney': ['05:41', '20:06', '18:20', '03:13']}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'reference.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
