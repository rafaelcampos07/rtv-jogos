"""Dados das páginas de filme/série (TMDB) para os apps, sem gastar a cota do TMDB por usuário.

Para os filmes e séries mais populares, UMA chamada por título (append_to_response) guarda:
  l = logo (PNG transparente; pt-BR > en > sem idioma)
  b = fundo sem texto (backdrop "sem idioma", o mais votado)
  c = classificação indicativa do Brasil (L, 10, 12, 14, 16, 18)
  g = frase de efeito (tagline) em português
  e = elenco: até 10 [nome, personagem, foto]
  r = semelhantes: até 15 [título em pt-BR, ano] (o app cruza com o catálogo da lista)
Publica site/dados/{m|t}/NNN.json (NNN = tmdb_id % 500) e, para o APK antigo, site/logos/{m|t}/NN.json.
Imagens: o app monta https://image.tmdb.org/t/p/<tamanho><caminho> (w1280 fundo, w185 elenco, w500 logo).
Cada título é refeito a cada 7 dias; os novos entram no mesmo dia. Chave: TMDB_KEY (segredo). Nunca em arquivo.
"""
import json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

KEY = os.environ.get("TMDB_KEY", "")
SITE = os.environ.get("SITE", "site")
PAGINAS = int(os.environ.get("PAGINAS", "250"))  # 20 por página → ~5.000 filmes e ~5.000 séries
REFAZER_DIAS = 7
BALDES = 500
API = "https://api.themoviedb.org/3"


def get(path, **params):
    params["api_key"] = KEY
    q = "&".join(f"{k}={v}" for k, v in params.items())
    for tent in range(4):
        try:
            with urllib.request.urlopen(f"{API}{path}?{q}", timeout=20) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {}
            time.sleep(2 + tent * 2 if e.code == 429 else 1)
        except Exception:
            time.sleep(1)
    return None


def populares(tipo):
    ids = []
    for p in range(1, PAGINAS + 1):
        d = get(f"/discover/{tipo}", sort_by="popularity.desc", page=p, include_adult="false")
        if not d or not d.get("results"):
            break
        ids += [x["id"] for x in d["results"]]
        if p >= d.get("total_pages", 0):
            break
    return list(dict.fromkeys(ids))


def melhor(lista, filtros):
    for f in filtros:
        cand = [x for x in lista if f(x)]
        if cand:
            cand.sort(key=lambda x: (x.get("vote_average", 0), x.get("width", 0)), reverse=True)
            return cand[0]["file_path"]
    return ""


def dados(tipo, tid):
    extra = "images,credits,recommendations," + ("release_dates" if tipo == "movie" else "content_ratings,aggregate_credits")
    d = get(f"/{tipo}/{tid}", language="pt-BR", append_to_response=extra, include_image_language="pt,en,null")
    if d is None:
        return None  # erro: tenta de novo na próxima
    if not d:
        return {}
    img = d.get("images") or {}
    logos = [x for x in img.get("logos") or [] if x.get("file_path", "").endswith(".png")]
    o = {
        # "pt" sem país pode ser de Portugal ("A Guerra dos Tronos"): vem depois do inglês
        "l": melhor(logos, (
            lambda x: x.get("iso_639_1") == "pt" and x.get("iso_3166_1") == "BR",
            lambda x: x.get("iso_639_1") == "en",
            lambda x: x.get("iso_639_1") is None,
            lambda x: x.get("iso_639_1") == "pt" and x.get("iso_3166_1") != "PT",
        )),
        "b": melhor(img.get("backdrops") or [], (lambda x: x.get("iso_639_1") is None and x.get("width", 0) >= 1280,
                                                 lambda x: x.get("iso_639_1") is None)),
        "g": (d.get("tagline") or "").strip(),
    }
    # Classificação indicativa do Brasil
    c = ""
    if tipo == "movie":
        for r in (d.get("release_dates") or {}).get("results", []):
            if r.get("iso_3166_1") == "BR":
                c = next((x["certification"] for x in r.get("release_dates", []) if x.get("certification")), "")
    else:
        c = next((r.get("rating", "") for r in (d.get("content_ratings") or {}).get("results", []) if r.get("iso_3166_1") == "BR"), "")
    o["c"] = c
    # Elenco (séries: aggregate_credits tem a série inteira)
    elenco = []
    if tipo == "tv" and (d.get("aggregate_credits") or {}).get("cast"):
        for p in d["aggregate_credits"]["cast"][:10]:
            papel = (p.get("roles") or [{}])[0].get("character", "")
            elenco.append([p.get("name", ""), papel, p.get("profile_path") or ""])
    else:
        for p in (d.get("credits") or {}).get("cast", [])[:10]:
            elenco.append([p.get("name", ""), p.get("character", ""), p.get("profile_path") or ""])
    o["e"] = elenco
    rec = []
    for r in (d.get("recommendations") or {}).get("results", [])[:15]:
        nome = r.get("title") or r.get("name") or ""
        ano = (r.get("release_date") or r.get("first_air_date") or "")[:4]
        if nome:
            rec.append([nome, ano])
    o["r"] = rec
    return {k: v for k, v in o.items() if v}


def main():
    if not KEY:
        sys.exit("TMDB_KEY ausente")
    pasta = os.path.join(SITE, "dados")
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, "estado.json")
    estado = json.load(open(arq)) if os.path.exists(arq) else {"m": {}, "t": {}}
    agora = int(time.time())
    for tipo, k in (("movie", "m"), ("tv", "t")):
        ids = populares(tipo)
        st = estado.setdefault(k, {})
        falta = [i for i in ids if str(i) not in st or agora - st[str(i)][0] > REFAZER_DIAS * 86400]
        print(f"{tipo}: {len(ids)} populares, {len(falta)} para consultar", flush=True)
        with ThreadPoolExecutor(8) as ex:
            for tid, o in zip(falta, ex.map(lambda i: dados(tipo, i), falta)):
                if o is not None:
                    st[str(tid)] = [agora, o]
        baldes, logos = {}, {}
        for tid, (_, o) in st.items():
            if o:
                baldes.setdefault(int(tid) % BALDES, {})[tid] = o
            if o.get("l"):
                logos.setdefault(int(tid) % 100, {})[tid] = o["l"]
        os.makedirs(os.path.join(pasta, k), exist_ok=True)
        for n in range(BALDES):
            with open(os.path.join(pasta, k, f"{n:03d}.json"), "w", encoding="utf-8") as f:
                json.dump(baldes.get(n, {}), f, separators=(",", ":"), ensure_ascii=False)
        # Compatibilidade: APK 1570f91 lê logos/{m|t}/NN.json
        os.makedirs(os.path.join(SITE, "logos", k), exist_ok=True)
        for n in range(100):
            with open(os.path.join(SITE, "logos", k, f"{n:02d}.json"), "w") as f:
                json.dump(logos.get(n, {}), f, separators=(",", ":"))
        print(f"{tipo}: {sum(len(b) for b in baldes.values())} títulos com dados", flush=True)
    json.dump(estado, open(arq, "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)


if __name__ == "__main__":
    main()
