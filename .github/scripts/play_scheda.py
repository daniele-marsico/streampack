"""Scheda Play Store <-> file nel repository (stessa struttura di fastlane).

  python play_scheda.py esporta     <package> <cartella>   copia la scheda attuale da Play nei file
  python play_scheda.py sincronizza <package> <cartella>   porta su Play le differenze dei file

Struttura della cartella (una sottocartella per lingua, es. it-IT, en-US):
  <lingua>/title.txt, short_description.txt, full_description.txt, video.txt
  <lingua>/images/icon.png, featureGraphic.png, tvBanner.png
  <lingua>/images/phoneScreenshots/01.png ... (idem sevenInch, tenInch, tv, wear)

Le immagini si confrontano con l'impronta sha256 che Play conserva: si ricaricano solo i gruppi cambiati.
Accesso: credenziali di default (google-github-actions/auth, account play-publisher, senza chiavi).
"""
import hashlib
import json
import mimetypes
import os
import sys
import urllib.request

import google.auth
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

TESTI = {"title": "title.txt", "shortDescription": "short_description.txt",
         "fullDescription": "full_description.txt", "video": "video.txt"}
SINGOLE = ["icon", "featureGraphic", "tvBanner"]
GRUPPI = ["phoneScreenshots", "sevenInchScreenshots", "tenInchScreenshots", "tvScreenshots", "wearScreenshots"]
LIMITI = {"title": 30, "shortDescription": 80, "fullDescription": 4000}
MANIFEST = ".play-immagini.json"  # impronta Play di ogni file esportato


def api():
    creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/androidpublisher"])
    return build("androidpublisher", "v3", credentials=creds, cache_discovery=False).edits()


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def leggi(path):
    return open(path, encoding="utf-8").read().strip() if os.path.exists(path) else None


def immagini_locali(cart, tipo):
    img = os.path.join(cart, "images")
    if tipo in SINGOLE:
        trovati = [os.path.join(img, f) for f in sorted(os.listdir(img))
                   if os.path.splitext(f)[0] == tipo] if os.path.isdir(img) else []
        return trovati[:1]
    d = os.path.join(img, tipo)
    return [os.path.join(d, f) for f in sorted(os.listdir(d))
            if f.lower().endswith((".png", ".jpg", ".jpeg"))] if os.path.isdir(d) else []


def esporta(ed, pkg, base):
    eid = ed.insert(packageName=pkg, body={}).execute()["id"]
    try:
        lingue = ed.listings().list(packageName=pkg, editId=eid).execute().get("listings", [])
        manifest = {}
        for l in lingue:
            lang = l["language"]
            cart = os.path.join(base, lang)
            os.makedirs(cart, exist_ok=True)
            for campo, nome in TESTI.items():
                if l.get(campo):
                    open(os.path.join(cart, nome), "w", encoding="utf-8").write(l[campo].rstrip() + "\n")
            for tipo in SINGOLE + GRUPPI:
                imgs = ed.images().list(packageName=pkg, editId=eid, language=lang,
                                        imageType=tipo).execute().get("images", [])
                for i, im in enumerate(imgs, 1):
                    dati = urllib.request.urlopen(im["url"] + "=s0").read()
                    if hashlib.sha256(dati).hexdigest() != im.get("sha256"):
                        dati = urllib.request.urlopen(im["url"]).read()
                    est = ".jpg" if dati[:3] == b"\xff\xd8\xff" else ".png"
                    if tipo in SINGOLE:
                        dest = os.path.join(cart, "images", tipo + est)
                    else:
                        dest = os.path.join(cart, "images", tipo, f"{i:02d}{est}")
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    open(dest, "wb").write(dati)
                    manifest[os.path.relpath(dest, base)] = {"file": sha(dest), "play": im.get("sha256")}
                if imgs:
                    print(f"{lang} {tipo}: {len(imgs)}")
            print(f"{lang}: testi esportati ({l.get('title')})")
        json.dump(manifest, open(os.path.join(base, MANIFEST), "w"), indent=1, sort_keys=True)
        diversi = sum(1 for v in manifest.values() if v["file"] != v["play"])
        print(f"Esportate {len(lingue)} lingue, {len(manifest)} immagini ({diversi} con impronta diversa da Play).")
    finally:
        ed.delete(packageName=pkg, editId=eid).execute()


def sincronizza(ed, pkg, base):
    manifest = json.load(open(os.path.join(base, MANIFEST))) if os.path.exists(os.path.join(base, MANIFEST)) else {}

    def impronta_play_attesa(path):
        # file esportato e non modificato: vale l'impronta che aveva su Play
        m = manifest.get(os.path.relpath(path, base))
        return m["play"] if m and m["file"] == sha(path) else sha(path)

    lingue_file = sorted(d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d)))
    eid = ed.insert(packageName=pkg, body={}).execute()["id"]
    cambiate = 0
    try:
        su_play = {l["language"]: l for l in
                   ed.listings().list(packageName=pkg, editId=eid).execute().get("listings", [])}
        for lang in lingue_file:
            cart = os.path.join(base, lang)
            testi = {c: leggi(os.path.join(cart, n)) for c, n in TESTI.items()}
            testi = {c: v for c, v in testi.items() if v is not None}
            for c, v in testi.items():
                if c in LIMITI and len(v) > LIMITI[c]:
                    sys.exit(f"{lang}/{TESTI[c]}: {len(v)} caratteri, massimo {LIMITI[c]}")
            attuale = su_play.get(lang, {})
            if any((attuale.get(c) or "").strip() != v for c, v in testi.items()):
                ed.listings().update(packageName=pkg, editId=eid, language=lang,
                                     body={**{c: attuale.get(c, "") for c in TESTI if attuale.get(c)}, **testi,
                                           "language": lang}).execute()
                print(f"{lang}: testi aggiornati")
                cambiate += 1
            for tipo in SINGOLE + GRUPPI:
                locali = immagini_locali(cart, tipo)
                if not locali:
                    continue  # nessun file: su Play resta com'è
                remote = [im.get("sha256") for im in ed.images().list(
                    packageName=pkg, editId=eid, language=lang, imageType=tipo).execute().get("images", [])]
                if [impronta_play_attesa(p) for p in locali] == remote:
                    continue
                ed.images().deleteall(packageName=pkg, editId=eid, language=lang, imageType=tipo).execute()
                for p in locali:
                    ed.images().upload(packageName=pkg, editId=eid, language=lang, imageType=tipo,
                                       media_body=MediaFileUpload(p, mimetype=mimetypes.guess_type(p)[0] or "image/png")
                                       ).execute()
                print(f"{lang} {tipo}: {len(locali)} immagini caricate")
                cambiate += 1
        if not cambiate:
            print("Nessuna differenza tra i file e la scheda su Play.")
            ed.delete(packageName=pkg, editId=eid).execute()
            return
        try:
            ed.commit(packageName=pkg, editId=eid).execute()
            print("Scheda aggiornata e inviata a Google.")
        except HttpError as e:
            if "changesNotSentForReview" not in str(e):
                raise
            ed.commit(packageName=pkg, editId=eid, changesNotSentForReview=True).execute()
            print("Scheda salvata: va inviata in revisione da Play Console > Panoramica della pubblicazione.")
    except BaseException:
        try:
            ed.delete(packageName=pkg, editId=eid).execute()
        except Exception:
            pass
        raise


if __name__ == "__main__":
    modo, pkg, base = sys.argv[1], sys.argv[2], sys.argv[3]
    {"esporta": esporta, "sincronizza": sincronizza}[modo](api(), pkg, base)
