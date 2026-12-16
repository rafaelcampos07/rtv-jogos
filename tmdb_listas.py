"""Categorias próprias do RTV a partir do TMDB (em alta, populares, mais bem avaliados, lançamentos).

O robô busca as listas uma vez por dia e publica site/listas.json; o app cruza com o catálogo da lista do usuário
(pelo nome em português, pelo nome original e pelo ano) e mostra só o que existe nela. Chave: TMDB_KEY (segredo).

Formato: {"atualizado": "...", "listas": [{"id", "titulo", "tipo": "movie"|"tv", "itens": [[tmdb_id, nome_pt, nome_original, ano]]}]}
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

KEY = os.environ.get("TMDB_KEY", "")
SITE = os.environ.get("SITE", "site")
API = "https://api.themoviedb.org/3"
PAGINAS = 10  # 200 títulos por lista: mais chance de achar no catálogo de cada usuário


def get(path, **params):
    params.update(api_key=KEY, language="pt-BR")
    q = "&".join(f"{k}={v}" for k, v in params.items())
    for tent in range(4):
        try:
            with urllib.request.urlopen(f"{API}{path}?{q}", timeout=20) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            time.sleep(2 + tent * 2 if e.code == 429 else 1)
        except Exception:
            time.sleep(1)
    return None


def lista(path, tipo, **params):
    itens, vistos = [], set()
    for p in range(1, PAGINAS + 1):
        d = get(path, page=p, **params)
        if not d or not d.get("results"):
            break
        for r in d["results"]:
            if r["id"] in vistos:
                continue
            vistos.add(r["id"])
            nome = r.get("title") or r.get("name") or ""
            orig = r.get("original_title") or r.get("original_name") or ""
            ano = (r.get("release_date") or r.get("first_air_date") or "")[:4]
            itens.append([r["id"], nome, orig if orig != nome else "", ano])
        if p >= d.get("total_pages", 0):
            break
    return itens


def main():
    if not KEY:
        sys.exit("TMDB_KEY ausente")
    hoje = dt.date.today()
    ha90 = (hoje - dt.timedelta(days=90)).isoformat()
    ha120 = (hoje - dt.timedelta(days=120)).isoformat()
    definicoes = [
        ("filmes_alta", "Filmes em alta esta semana", "movie", "/trending/movie/week", {}),
        ("series_alta", "Séries em alta esta semana", "tv", "/trending/tv/week", {}),
        ("filmes_lancamentos", "Lançamentos (filmes)", "movie", "/discover/movie",
         {"sort_by": "popularity.desc", "primary_release_date.gte": ha90, "primary_release_date.lte": hoje.isoformat(),
          "with_release_type": "4|5|6", "region": "BR"}),
        ("series_novas", "Séries novas", "tv", "/discover/tv",
         {"sort_by": "popularity.desc", "first_air_date.gte": ha120, "first_air_date.lte": hoje.isoformat()}),
        ("filmes_populares", "Filmes mais populares", "movie", "/movie/popular", {"region": "BR"}),
        ("series_populares", "Séries mais populares", "tv", "/tv/popular", {}),
        ("filmes_aclamados", "Filmes mais bem avaliados", "movie", "/movie/top_rated", {}),
        ("series_aclamadas", "Séries mais bem avaliadas", "tv", "/tv/top_rated", {}),
    ]
    listas = []
    for lid, titulo, tipo, path, params in definicoes:
        itens = lista(path, tipo, **params)
        print(f"{titulo}: {len(itens)}", flush=True)
        if itens:
            listas.append({"id": lid, "titulo": titulo, "tipo": tipo, "itens": itens})
    os.makedirs(SITE, exist_ok=True)
    with open(os.path.join(SITE, "listas.json"), "w", encoding="utf-8") as f:
        json.dump({"atualizado": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "listas": listas}, f,
                  ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
