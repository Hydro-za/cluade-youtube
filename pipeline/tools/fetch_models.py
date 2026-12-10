"""Download Poly Haven CC0 models (blend + textures) into assets/models/<id>/.
Usage: python -I pipeline/tools/fetch_models.py assets/models fir_tree_01 fir_sapling_medium mountainside dead_tree_trunk boulder_01 rock_07"""
import json, os, sys, urllib.request
opener = urllib.request.build_opener(); opener.addheaders = [("User-Agent", "animated-shorts-pipeline/1.0")]; urllib.request.install_opener(opener)
root = sys.argv[1]
for a in sys.argv[2:]:
    d = json.load(urllib.request.urlopen(f"https://api.polyhaven.com/files/{a}"))["blend"]["1k"]["blend"]
    out = os.path.join(root, a); os.makedirs(out, exist_ok=True)
    items = [(d["url"], os.path.basename(d["url"]))] + [(v["url"], k) for k, v in d.get("include", {}).items()]
    for url, rel in items:
        p = os.path.normpath(os.path.join(out, rel))
        assert p.startswith(os.path.normpath(out)), rel            # never write outside the model folder
        if os.path.exists(p): continue
        os.makedirs(os.path.dirname(p), exist_ok=True)
        urllib.request.urlretrieve(url, p + ".part"); os.replace(p + ".part", p)
    print("got", a, len(items), "files", flush=True)
