"""Setzt die Kanten-Basiszeit auf die Systemfahrzeit der Linien statt auf die Bestzeit eines Einzelzuges."""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
# paths.py liegt in src/lib — erreichbar sowohl aus src/ als auch aus src/lib und src/legacy
sys.path[:0] = [os.path.join(_HERE, 'lib'), os.path.join(os.path.dirname(_HERE), 'lib')]
from paths import ROOT, DATA, OUT, DB, GTFS  # noqa: E402,F401
import sqlite3, collections, statistics
con=sqlite3.connect(DB); cur=con.cursor()

# Die Basiszeit gilt zwischen benachbarten ITF-Knoten, also den Endpunkten von itf_kante
# (Schritt 09). Früher kam die Knotenmenge aus legacy/fahrplan.py und damit aus
# itf_knotenzeit — einem Ergebnis der Optimierung, die erst nach diesem Schritt läuft.
nm=dict(cur.execute("SELECT station_id,name FROM station"))
NODES={nm[x] for r in cur.execute("SELECT a_id,b_id FROM itf_kante") for x in r}
HALTE=dict(cur.execute("SELECT name,halte_tag FROM bahnhof_bedienung"))
KANTE={}
for a,b,t in cur.execute("SELECT a,b,t_min FROM kante"): KANTE[(a,b)]=t; KANTE[(b,a)]=t
s2st=dict(cur.execute("SELECT stop_id,station_id FROM stop_station"))
_seq=collections.defaultdict(list)
for tid,sq,sid,arr,dep in cur.execute("SELECT trip_id,stop_seq,stop_id,arr,dep FROM stop_time ORDER BY trip_id,stop_seq"):
    _seq[tid].append((nm[s2st[sid]],arr,dep))
_TL={r[0]:r[1:] for r in cur.execute("SELECT trip_id,gattung,linie,betreiber FROM trip_summary")}
LEGS=collections.defaultdict(lambda: collections.defaultdict(list))
for tid,p in _seq.items():
    g,lin,op=_TL[tid]; key=f"{g} {lin}" if lin else f"{g} ({op})"
    for i in range(len(p)-1):
        a,b=p[i],p[i+1]; dep=a[2] if a[2] is not None else a[1]; arr=b[1] if b[1] is not None else b[2]
        if dep is None or arr is None: continue
        t=(arr-dep)//60
        if 0<t<=400: LEGS[key][(a[0],b[0])].append(t)
def leg_time(key,a,b):
    v=LEGS[key].get((a,b)) or LEGS[key].get((b,a))
    if v: return max(1,int(statistics.median(v)))
    if (a,b) in KANTE: return max(1,KANTE[(a,b)])
    return None
def dwell(s): return 6 if s in NODES else (2 if HALTE.get(s,0)>60 else 1)
LIN=list(cur.execute("SELECT linie_key,laufweg,fahrten_tag FROM linie WHERE produkt IN ('ICE','IC') AND linie_key NOT LIKE 'ICE-Sprinter %'"))
req=collections.defaultdict(list)
for key,lauf,ft in LIN:
    if ft<1.0: continue
    path=lauf.split(' > ')
    idx=[i for i,s in enumerate(path) if s in NODES]
    for j in range(len(idx)-1):
        a,b=idx[j],idx[j+1]
        legt=[leg_time(key,path[k],path[k+1]) for k in range(a,b)]
        if any(t is None for t in legt): continue
        raw=sum(legt)+sum(dwell(path[k]) for k in range(a+1,b))
        kk=(path[a],path[b]) if path[a]<path[b] else (path[b],path[a])
        req[kk] += [raw]*max(1,int(round(ft)))     # nach Bedienhäufigkeit gewichtet
def p75(v):
    v=sorted(v); return v[min(len(v)-1,int(len(v)*0.75))]
upd=[]; stat=[]
for a_id,b_id,tmin in list(cur.execute("SELECT a_id,b_id,t_min FROM itf_kante")):
    a,b=nm[a_id],nm[b_id]; kk=(a,b) if a<b else (b,a)
    v=req.get(kk)
    base=tmin if not v else max(tmin, min(p75(v), int(round(tmin*1.25))))
    stat.append(base-tmin); upd.append((base,a_id,b_id))
cur.executemany("UPDATE itf_kante SET t_min=? WHERE a_id=? AND b_id=?", upd)
con.commit()
stat.sort()
print(f"Basiszeiten angehoben: Median +{statistics.median(stat)} min, Mittel +{statistics.mean(stat):.1f}, max +{stat[-1]}")
print(f"unverändert: {100*sum(1 for s in stat if s==0)/len(stat):.0f} %")
con.close()
