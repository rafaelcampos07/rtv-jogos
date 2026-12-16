"""Logos dos títulos (TMDB) para os apps, sem gastar a cota do TMDB por usuário.

Pega os filmes e séries mais populares do TMDB (discover, por popularidade) e guarda o logo
(PNG transparente, de preferência em português, senão inglês, senão sem idioma) de cada um.
Publica em site/logos/{m|t}/NN.json (NN = id % 100): {"<tmdb_id>": "/caminho.png"}.
O app baixa só o pedaço do id que precisa e monta https://image.tmdb.org/t/p/w500<caminho>.
Estado em site/logos/estado.json (o que já foi consultado); títulos sem logo são revistos depois de 30 dias.

Chave: variável TMDB_KEY (segredo do GitHub). Nunca em arquivo.
"""
import json, os, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

KEY = os.environ.get("TMDB_KEY", "")
SAIDA = os.environ.get("SAIDA", "site/logos")
PAGINAS = int(os.environ.get("PAGINAS", "250"))  # 20 por página → 5.000 filmes e 5.000 séries
REVER_DIAS = 30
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
                return None
            if e.code == 429:
                time.sleep(2 + tent * 2)
                continue
            time.sleep(1)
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


def logo(tipo, tid):
    d = get(f"/{tipo}/{tid}/images", include_image_language="pt,en,null")
    if d is None:
        return None  # erro: tenta de novo na próxima
    logos = [l for l in (d.get("logos") or []) if l.get("file_path", "").endswith(".png")]
    # Português do Brasil primeiro; "pt" sem país pode ser de Portugal ("A Guerra dos Tronos"), então vem depois do inglês
    filtros = (
        lambda l: l.get("iso_639_1") == "pt" and l.get("iso_3166_1") == "BR",
        lambda l: l.get("iso_639_1") == "en",
        lambda l: l.get("iso_639_1") is None,
        lambda l: l.get("iso_639_1") == "pt" and l.get("iso_3166_1") != "PT",
    )
    for f in filtros:
        cand = [l for l in logos if f(l)]
        if cand:
            cand.sort(key=lambda l: (l.get("vote_average", 0), l.get("width", 0)), reverse=True)
            return cand[0]["file_path"]
    return ""


def main():
    if not KEY:
        sys.exit("TMDB_KEY ausente")
    os.makedirs(SAIDA, exist_ok=True)
    arq = os.path.join(SAIDA, "estado2.json")  # 2: regra pt-BR > en
    estado = json.load(open(arq)) if os.path.exists(arq) else {"m": {}, "t": {}}
    agora = int(time.time())
    for tipo, k in (("movie", "m"), ("tv", "t")):
        ids = populares(tipo)
        st = estado.setdefault(k, {})
        falta = [i for i in ids if str(i) not in st or (st[str(i)][0] == "" and agora - st[str(i)][1] > REVER_DIAS * 86400)]
        print(f"{tipo}: {len(ids)} populares, {len(falta)} para consultar", flush=True)
        with ThreadPoolExecutor(8) as ex:
            for tid, path in zip(falta, ex.map(lambda i: logo(tipo, i), falta)):
                if path is not None:
                    st[str(tid)] = [path, agora]
        # Pedaços por id % 100 (o app baixa só o que precisa)
        pasta = os.path.join(SAIDA, k)
        os.makedirs(pasta, exist_ok=True)
        baldes = {}
        for tid, (path, _) in st.items():
            if path:
                baldes.setdefault(int(tid) % 100, {})[tid] = path
        for n in range(100):
            with open(os.path.join(pasta, f"{n:02d}.json"), "w") as f:
                json.dump(baldes.get(n, {}), f, separators=(",", ":"))
        print(f"{tipo}: {sum(len(b) for b in baldes.values())} logos", flush=True)
    json.dump(estado, open(arq, "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
