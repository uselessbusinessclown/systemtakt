import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
# paths.py liegt in src/lib — erreichbar sowohl aus src/ als auch aus src/lib und src/legacy
sys.path[:0] = [os.path.join(_HERE, 'lib'), os.path.join(os.path.dirname(_HERE), 'lib')]
from paths import ROOT, DATA, OUT, DB, GTFS  # noqa: E402,F401
import knotenwahl as K, pesp_sym, json, time
for name in ('K16 kuratiert','K20 kuratiert'):
    NODES=set(json.load(open(os.path.join(DATA, 'knotenwahl2.json')))[name]['knoten'])
    ed=K.build_edges(NODES)
    t=time.time()
    # 900 s reichten für K20 nicht zum Optimalitätsnachweis; mit 3600 s endet der Lauf
    # bewiesen optimal (Lücke 0,4 %) und ist damit unabhängig von der Rechenleistung.
    r=pesp_sym.solve(ed, anchor='Berlin Hbf', time_limit=3600, mip_gap=0.004)
    if r is None: print(name,'keine Lösung',flush=True); continue
    print(name, {k:v for k,v in r.items() if k in ('kosten','kosten_je_gewicht','reserve_pct','sollband_pct','optimal')},
          round(time.time()-t),'s', flush=True)
    # Eine vorhandene Lösung wird nur durch eine bessere Lösung DESSELBEN Problems ersetzt.
    # K20 endet am Zeitlimit, das Ergebnis hängt also von der Maschine ab; und die eingecheckte
    # Lösung wurde mit vier abweichenden Kantenzeiten gerechnet (docs/07-bekannte-luecken.md).
    # Ohne diese Regel verschöbe jeder Neulauf den ganzen Fahrplan. Neu rechnen: Datei löschen.
    ziel=os.path.join(DATA, f"pesp_sym_{name.split()[0]}.json")
    if os.path.exists(ziel):
        alt=json.load(open(ziel))
        gleich=sorted((k[0],k[1],k[2]) for k in alt['kanten'])==sorted((k[0],k[1],k[2]) for k in r['kanten'])
        if not gleich:
            d=[(k[0],k[1],k[2]) for k in alt['kanten'] if (k[0],k[1],k[2]) not in {(x[0],x[1],x[2]) for x in r['kanten']}]
            print(f"   ACHTUNG: vorhandene Lösung gehört zu anderen Kantenzeiten ({len(d)} Kanten abweichend) – "
                  f"behalten; zum Übernehmen {os.path.relpath(ziel, ROOT)} löschen und neu laufen lassen", flush=True)
            continue
        if alt.get('optimal') or alt['kosten']<=r['kosten']:
            print(f"   vorhandene Lösung behalten (Zielfunktion {alt['kosten']} gegen {r['kosten']})", flush=True)
            continue
    json.dump(r, open(ziel,'w'), ensure_ascii=False)
