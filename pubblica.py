#!/usr/bin/env python3
"""Pubblica su Instagram i post in coda/ quando arriva la loro ora.
Ogni post: coda/<id>/post.json = {"id","formato","quando" (ISO con fuso),"caption","file":[...]}.
Le immagini sono servite da GitHub Pages: https://<utente>.github.io/<repo>/coda/<id>/<file>.
Nulla viene pubblicato in modo "prova"."""
import datetime as dt, json, os, subprocess, sys, time, urllib.parse, urllib.request, urllib.error

API = "https://graph.instagram.com/v23.0"
MODO = os.environ.get("MODO", "pubblica")
OWNER, REPO = os.environ["GITHUB_REPOSITORY"].split("/")
BASE = f"https://{OWNER.lower()}.github.io/{REPO}"
RITARDO_MAX = dt.timedelta(hours=12)

def token():
    t = os.environ.get("IG_TOKEN", "").strip()
    k = os.environ.get("IG_KEY", "")
    if os.path.exists("token.enc") and k:
        r = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-a", "-A", "-in", "token.enc", "-pass", "env:IG_KEY"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip(): t = r.stdout.strip()
    if not t: sys.exit("Manca IG_TOKEN nei Secrets del repository.")
    return t

def chiama(metodo, percorso, tok, **par):
    par["access_token"] = tok
    dati = urllib.parse.urlencode(par).encode()
    url = API + percorso
    if metodo == "GET": req = urllib.request.Request(url + "?" + dati.decode())
    else: req = urllib.request.Request(url, data=dati, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace").replace(tok, "***")
        raise RuntimeError(f"{percorso}: {e.code} {msg}")

def online(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r: return r.status == 200
    except Exception: return False

def attendi(cid, tok, minuti=8):
    for _ in range(minuti * 6):
        s = chiama("GET", f"/{cid}", tok, fields="status_code").get("status_code")
        if s == "FINISHED": return
        if s in ("ERROR", "EXPIRED"): raise RuntimeError(f"contenitore {cid}: {s}")
        time.sleep(10)
    raise RuntimeError(f"contenitore {cid}: tempo scaduto")

def pubblica(p, tok, uid):
    url = lambda f: f"{BASE}/coda/{p['id']}/{urllib.parse.quote(f)}"
    for f in p["file"]:
        if not online(url(f)): raise RuntimeError(f"file non ancora online: {url(f)}")
    fmt, files, cap = p["formato"], p["file"], p.get("caption", "")
    if fmt == "reel":
        cid = chiama("POST", f"/{uid}/media", tok, media_type="REELS", video_url=url(files[0]), caption=cap, share_to_feed="true")["id"]
    elif fmt == "story":
        cid = chiama("POST", f"/{uid}/media", tok, media_type="STORIES", image_url=url(files[0]))["id"]
    elif len(files) == 1:
        cid = chiama("POST", f"/{uid}/media", tok, image_url=url(files[0]), caption=cap)["id"]
    else:
        figli = []
        for f in files[:10]:
            c = chiama("POST", f"/{uid}/media", tok, image_url=url(f), is_carousel_item="true")["id"]
            attendi(c, tok); figli.append(c)
        cid = chiama("POST", f"/{uid}/media", tok, media_type="CAROUSEL", children=",".join(figli), caption=cap)["id"]
    attendi(cid, tok)
    return chiama("POST", f"/{uid}/media_publish", tok, creation_id=cid)["id"]

def in_scadenza():
    ora = dt.datetime.now(dt.timezone.utc)
    for d in os.listdir("coda"):
        pj = os.path.join("coda", d, "post.json")
        if os.path.exists(pj) and not os.path.exists(f"fatti/{d}.json") and dt.datetime.fromisoformat(json.load(open(pj))["quando"]) <= ora:
            return True
    return False

def main():
    if MODO == "pubblica" and not in_scadenza():
        print("Nessun post da pubblicare adesso."); return
    tok = token()
    me = chiama("GET", "/me", tok, fields="user_id,username")
    uid = me["user_id"]
    print(f"Collegato a @{me.get('username')}")
    if MODO == "prova":
        lim = chiama("GET", f"/{uid}/content_publishing_limit", tok, fields="quota_usage,config")
        print("Limite pubblicazioni:", json.dumps(lim))
        prova = f"{BASE}/prova.jpg"
        if online(prova):
            cid = chiama("POST", f"/{uid}/media", tok, image_url=prova, caption="prova")["id"]
            attendi(cid, tok)
            print("Prova riuscita: Instagram ha letto l'immagine. Non è stato pubblicato nulla.")
        else: print("prova.jpg non è online: controlla GitHub Pages.")
        return
    if MODO == "rinnova":
        req = urllib.request.Request("https://graph.instagram.com/refresh_access_token?" + urllib.parse.urlencode({"grant_type": "ig_refresh_token", "access_token": tok}))
        with urllib.request.urlopen(req, timeout=60) as x: r = json.load(x)
        nuovo = r["access_token"]
        print(f"Collegamento rinnovato per {int(r.get('expires_in', 0)) // 86400} giorni.")
        if nuovo != tok:
            k = os.environ.get("IG_KEY", "")
            if not k: sys.exit("Il token è cambiato ma manca IG_KEY per salvarlo: aggiorna IG_TOKEN nei Secrets.")
            enc = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-a", "-A", "-pass", "env:IG_KEY"], input=nuovo, capture_output=True, text=True, check=True).stdout
            open("token.enc", "w").write(enc)
        return
    ora = dt.datetime.now(dt.timezone.utc)
    errori = 0
    for d in sorted(os.listdir("coda")):
        pj = os.path.join("coda", d, "post.json")
        if not os.path.exists(pj) or os.path.exists(f"fatti/{d}.json"): continue
        p = json.load(open(pj))
        quando = dt.datetime.fromisoformat(p["quando"])
        if quando > ora: continue
        if ora - quando > RITARDO_MAX:
            json.dump({"id": d, "esito": "saltato", "motivo": "troppo in ritardo", "alle": ora.isoformat()}, open(f"fatti/{d}.json", "w"))
            print(f"{d}: saltato, oltre 12 ore di ritardo"); errori += 1; continue
        try:
            mid = pubblica(p, tok, uid)
            esito = {"id": d, "esito": "pubblicato", "media": mid, "alle": dt.datetime.now(dt.timezone.utc).isoformat()}
            json.dump(esito, open(f"fatti/{d}.json", "w"))  # segnato subito: mai una seconda uscita
            try: esito["link"] = chiama("GET", f"/{mid}", tok, fields="permalink").get("permalink", "")
            except Exception: esito["link"] = ""
            json.dump(esito, open(f"fatti/{d}.json", "w")); perm = esito["link"]
            print(f"{d}: pubblicato {perm}")
        except Exception as e:
            print(f"{d}: non pubblicato, riprovo al prossimo giro. {e}"); errori += 1
    if errori: sys.exit(1)

main()
