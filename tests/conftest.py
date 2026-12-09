"""Gemeinsame Hilfen für die Regressionstests.

Die Tests prüfen die Datenbank, die im Repository liegt (`data/bahn.db`) — oder, wenn
`SYSTEMTAKT_DB` gesetzt ist, eine andere, etwa nach einem eigenen `make all`. Sie ändern
nichts an der Datenbank und laufen in wenigen Sekunden.
"""
import collections
import os
import pathlib
import sqlite3
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
DB = pathlib.Path(os.environ.get("SYSTEMTAKT_DB", ROOT / "data" / "bahn.db"))

# src/lib importierbar machen, ohne paths.py (das legt Verzeichnisse an) zu laden
sys.path.insert(0, str(ROOT / "src" / "lib"))


@pytest.fixture(scope="session")
def con():
    if not DB.exists():
        pytest.skip(f"keine Datenbank unter {DB}")
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    yield c
    c.close()


@pytest.fixture(scope="session")
def knoten(con):
    """Vollknoten: Name -> (Knotenminute, off_a1, off_d1, off_a2, off_d2)."""
    return {n: (m, a1, d1, a2, d2) for n, m, a1, d1, a2, d2 in con.execute(
        "SELECT name, knotenminute, off_a1, off_d1, off_a2, off_d2 FROM itf_knotenzeit")}


@pytest.fixture(scope="session")
def kanten(con):
    """Netzkanten aus itf_ergebnis als Liste von dicts."""
    cur = con.execute("SELECT * FROM itf_ergebnis")
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur]


@pytest.fixture(scope="session")
def zuege(con):
    """Tagesfahrplan: zug_id -> (Zugzeile als dict, Liste der Halte als dicts)."""
    cur = con.execute("SELECT * FROM fahrplan_zug")
    zc = [d[0] for d in cur.description]
    Z = {r[0]: dict(zip(zc, r)) for r in cur}
    H = collections.defaultdict(list)
    cur = con.execute("SELECT * FROM fahrplan_halt ORDER BY zug_id, folge")
    hc = [d[0] for d in cur.description]
    for r in cur:
        h = dict(zip(hc, r))
        H[h["zug_id"]].append(h)
    return {z: (Z[z], H[z]) for z in Z}
