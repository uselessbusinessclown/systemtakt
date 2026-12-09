"""Zentralität der 64 ITF-Knoten -> data/zentralitaet.json (liest 18_zentrierung.py).

grad/gewicht: Zahl und Verkehrsgewicht der anliegenden ITF-Kanten; halte: Halte je Tag;
bc: Zwischenzentralität (normiert) im Kantennetz mit der heutigen Bestzeit als Länge;
acc: mittlere Fahrzeit zu allen übrigen Knoten, gewichtet mit deren Verkehrsgewicht.
"""
import os, sys
_HERE = os.path.dirname(os.path.abspath(__file__))
# paths.py liegt in src/lib — erreichbar sowohl aus src/ als auch aus src/lib und src/legacy
sys.path[:0] = [os.path.join(_HERE, 'lib'), os.path.join(os.path.dirname(_HERE), 'lib')]
from paths import ROOT, DATA, OUT, DB, GTFS  # noqa: E402,F401
import sqlite3, json, collections
import networkx as nx
con=sqlite3.connect(DB); cur=con.cursor()
if 't_best' not in [r[1] for r in cur.execute("PRAGMA table_info(itf_kante)")]:
    raise SystemExit("itf_kante hat keine Spalte t_best – erst src/09_itf_edges.py laufen lassen (make analyse)")
E=list(cur.execute("SELECT a,b,t_best,gewicht FROM itf_kante"))
HALTE=dict(cur.execute("SELECT name,halte_tag FROM bahnhof_bedienung"))
con.close()
G=nx.Graph(); gw=collections.Counter(); grad=collections.Counter()
for a,b,t,w in E:
    G.add_edge(a,b,t=t); gw[a]+=w; gw[b]+=w; grad[a]+=1; grad[b]+=1
N=list(G.nodes)
bc=nx.betweenness_centrality(G,weight='t',normalized=True)
sp=dict(nx.all_pairs_dijkstra_path_length(G,weight='t'))
out={}
for n in N:
    andere=[m for m in N if m!=n]
    acc=sum(sp[n][m]*gw[m] for m in andere)/sum(gw[m] for m in andere)
    out[n]={'grad':grad[n],'gewicht':round(round(gw[n],1)),  # wie itf_knotenzeit.gewicht, dann ganzzahlig
            'halte':round(HALTE.get(n,0),1),
            'bc':round(bc[n],4),'acc':round(acc,1)}
json.dump(out,open(os.path.join(DATA,'zentralitaet.json'),'w'),ensure_ascii=False)
for n,v in sorted(out.items(),key=lambda kv:-kv[1]['bc'])[:10]:
    print(f"  {n[:28]:28s} Grad {v['grad']:2d}  Zwischenzentralität {v['bc']:.3f}  Ø Fahrzeit {v['acc']:6.1f} min")
