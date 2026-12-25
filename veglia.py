#!/usr/bin/env python3
"""Fa partire la pubblicazione all'ora giusta, senza dipendere dal cron di GitHub (che può tardare ore).
Ogni giro attende il prossimo post in coda: se manca poco dorme fino all'orario, altrimenti dorme
fino a 5 ore prima e rilancia un nuovo giro (un giro non può durare più di 6 ore).
  python3 veglia.py        -> attende; scrive azione=pubblica|rilancia|niente in GITHUB_OUTPUT
  python3 veglia.py resta  -> scrive altri=si se restano post da pubblicare"""
import datetime as dt, json, os, subprocess, sys, time

ENTRO = dt.timedelta(minutes=320)    # se il post è entro 5 h 20 min, il giro lo aspetta
ANTICIPO = dt.timedelta(minutes=300)  # altrimenti rilancia quando mancano 5 ore
MAX_SONNO = dt.timedelta(minutes=330)

def prossimo():
    date = []
    for d in os.listdir("coda"):
        pj = os.path.join("coda", d, "post.json")
        if os.path.exists(pj) and not os.path.exists(f"fatti/{d}.json"):
            date.append(dt.datetime.fromisoformat(json.load(open(pj))["quando"]))
    return min(date) if date else None

def scrivi(**kv):
    with open(os.environ.get("GITHUB_OUTPUT", "/dev/null"), "a") as f:
        for k, v in kv.items(): f.write(f"{k}={v}\n")
    print(*(f"{k}={v}" for k, v in kv.items()))

def dormi(t):
    print(f"Attendo {max(0, int(t.total_seconds() // 60))} minuti.", flush=True)
    time.sleep(max(0, t.total_seconds()))
    subprocess.run(["git", "pull", "-q", "--ff-only", "origin", "main"], check=False)  # coda e fatti aggiornati

if sys.argv[1:] == ["resta"]:
    scrivi(altri="si" if prossimo() else "no"); sys.exit()
p = prossimo()
if p is None: scrivi(azione="niente"); sys.exit()
attesa = p - dt.datetime.now(dt.timezone.utc)
if attesa <= ENTRO:
    dormi(attesa); scrivi(azione="pubblica")
else:
    dormi(min(attesa - ANTICIPO, MAX_SONNO)); scrivi(azione="rilancia")
