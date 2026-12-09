"""Gemeinsamer Zugriff der Tests auf die Datenbank (nur lesend).

SYSTEMTAKT_DB erlaubt, eine frisch gebaute Datenbank zu prüfen, ohne die eingecheckte zu ersetzen.
"""
import os
import pathlib
import sqlite3
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
DB = pathlib.Path(os.environ.get("SYSTEMTAKT_DB") or ROOT / "data" / "bahn.db")
ZEIGE = 10


def verbinden():
    if not DB.exists():
        raise unittest.SkipTest(f"{DB} fehlt")
    return sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def verstoesse(liste):
    kopf = f"{len(liste)} Verstöße, die ersten {min(len(liste), ZEIGE)}:\n  "
    return kopf + "\n  ".join(str(x) for x in liste[:ZEIGE])


def zeilen(con, sql):
    cur = con.execute(sql)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur]
