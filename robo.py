"""
Robô dos Jogos de Hoje do RTV.

Roda no GitHub Actions (a cada 30 min) e gera site/jogos.json, servido pelo GitHub Pages.
Os apps (Android e Roku) só baixam esse arquivo: a cota da API-Football (100 pedidos/dia na conta
grátis) é gasta só aqui, não por usuário.

Fontes:
- Futebol: API-Football (cobertura mundial, escudos dos times e logo do campeonato).
  Hoje a cada execução; amanhã só a cada 3 h (reaproveita o arquivo anterior nas outras vezes).
- Outros esportes: ESPN (NBA, NFL, NHL, MLB), grátis e sem chave, com escudos, cores e emissoras.
- Cores dos times de futebol: ESPN (soccer/all), quando o nome do time bate.

A chave da API-Football vem do segredo API_FOOTBALL_KEY (nunca vai para o arquivo publicado).
"""
import json
import os
import re
import sys
import time
import unicodedata
import urllib.request
from datetime import datetime, timedelta, timezone

BRT = timezone(timedelta(hours=-3))
SAIDA = os.environ.get("SAIDA", "site/jogos.json")
CHAVE = os.environ.get("API_FOOTBALL_KEY", "")
UA = "RTV-jogos/1.0 (+https://github.com/rafaelcampos07/rtv-jogos)"


def baixar(url, headers=None, tentativas=3):
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print(f"  falha {url[:90]} ({e}); tentativa {i + 1}", file=sys.stderr)
            time.sleep(3 * (i + 1))
    return None


def sem_acento(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s).strip()


# ---------------------------------------------------------------- importância
# Nota de 0 a ~100. A API não informa "jogo importante": vem do campeonato, dos times e da fase.

LIGAS = {
    # id API-Football: (peso, nome em português)
    1: (100, "Copa do Mundo"), 13: (90, "Libertadores"), 2: (90, "UEFA Champions League"),
    71: (85, "Brasileirão"), 73: (80, "Copa do Brasil"), 15: (85, "Mundial de Clubes"),
    9: (85, "Copa América"), 4: (85, "Eurocopa"), 39: (75, "Premier League"), 140: (70, "La Liga"),
    135: (65, "Serie A Itália"), 78: (65, "Bundesliga"), 61: (60, "Ligue 1"), 11: (65, "Sul-Americana"),
    3: (65, "UEFA Europa League"), 848: (50, "UEFA Conference League"), 72: (55, "Brasileirão Série B"),
    475: (55, "Paulistão"), 624: (50, "Carioca"), 629: (45, "Mineiro"), 477: (45, "Gauchão"),
    45: (55, "FA Cup"), 48: (50, "Copa da Liga Inglesa"), 143: (50, "Copa do Rei"),
    137: (45, "Copa da Itália"), 81: (45, "Copa da Alemanha"), 253: (45, "MLS"),
    94: (45, "Liga Portugal"), 88: (40, "Eredivisie"), 128: (45, "Liga Argentina"),
    10: (60, "Amistosos de seleções"), 34: (70, "Eliminatórias"), 29: (70, "Eliminatórias"),
    32: (60, "Eliminatórias"), 5: (60, "Liga das Nações"), 75: (40, "Brasileirão Série C"),
}

CLUBES = [
    # Brasil
    "flamengo", "corinthians", "palmeiras", "sao paulo", "santos", "vasco", "fluminense", "botafogo",
    "gremio", "internacional", "atletico mineiro", "atletico mg", "cruzeiro", "bahia", "fortaleza",
    "athletico paranaense", "sport recife", "vitoria",
    # Europa e outros
    "real madrid", "barcelona", "atletico madrid", "manchester city", "manchester united", "liverpool",
    "arsenal", "chelsea", "tottenham", "bayern", "borussia dortmund", "paris saint germain", "psg",
    "juventus", "inter", "ac milan", "milan", "napoli", "benfica", "porto", "boca juniors", "river plate",
    # Seleções
    "brazil", "brasil", "argentina", "france", "germany", "spain", "england", "portugal",
]
CLUBES_FORTES = {"flamengo", "corinthians", "palmeiras", "sao paulo", "real madrid", "barcelona",
                 "manchester city", "liverpool", "bayern", "brazil", "brasil", "argentina"}


# Base, feminino e reserva não pesam como o time principal
SECUNDARIO = re.compile(r"\b(w|women|fem|feminino|u\d{2}|sub \d{2}|ii|b|res|reserve|reserves|youth|academy)\b")


def peso_time(nome):
    n = sem_acento(nome)
    if SECUNDARIO.search(n):
        return 0
    for c in CLUBES:
        if n == c or n.startswith(c + " ") or (len(c) > 5 and c in n):
            return 15 if c in CLUBES_FORTES else 10
    return 0


def peso_fase(rodada):
    r = sem_acento(rodada)
    if "final" in r and "semi" not in r and "quarter" not in r and "1 8" not in r:
        return 20
    if "semi" in r:
        return 12
    if "quarter" in r:
        return 8
    return 0


# Campeonatos sem id na tabela acima, pelo nome
LIGAS_NOME = [("intercontinental", 85), ("club world cup", 85), ("recopa", 70), ("supercopa", 60),
              ("women", -15), ("feminin", -15), ("u20", -15), ("u17", -20), ("u21", -15), ("u23", -15),
              ("reserve", -20), ("youth", -20)]


def peso_liga_nome(nome, peso):
    n = sem_acento(nome)
    for k, p in LIGAS_NOME:
        if k in n.replace(" ", "") or k in n:
            peso = p if p > 0 and p > peso else peso + p if p < 0 else peso
    return max(peso, 5)


def importancia(peso_liga, casa, fora, rodada=""):
    if SECUNDARIO.search(sem_acento(casa)) and SECUNDARIO.search(sem_acento(fora)):
        peso_liga -= 15  # base/feminino/reserva dos dois lados
    tc, tf = peso_time(casa), peso_time(fora)
    classico = 10 if tc and tf else 0
    return min(100, int(peso_liga * 0.6 + tc + tf + classico + peso_fase(rodada)))


# ---------------------------------------------------------------- API-Football

ESTADO = {"NS": "pre", "TBD": "pre", "1H": "in", "HT": "in", "2H": "in", "ET": "in", "BT": "in",
          "P": "in", "LIVE": "in", "INT": "in", "SUSP": "in", "FT": "post", "AET": "post", "PEN": "post"}
RELOGIO = {"HT": "Intervalo", "BT": "Intervalo", "P": "Pênaltis", "INT": "Interrompido", "SUSP": "Suspenso"}


FEMININO = re.compile(r"\b(women|womens|feminin[oa]|femenin[oa]|femenil|frauen|damen|w)\b")


def esporte_futebol(liga, casa, fora):
    """"Futebol Feminino" quando o campeonato ou os dois times são femininos."""
    if FEMININO.search(sem_acento(liga)) or (FEMININO.search(sem_acento(casa)) and FEMININO.search(sem_acento(fora))):
        return "Futebol Feminino"
    return "Futebol"


def futebol(dia):
    d = baixar(f"https://v3.football.api-sports.io/fixtures?date={dia}&timezone=America/Sao_Paulo",
               {"x-apisports-key": CHAVE})
    if not d or d.get("errors"):
        print(f"  API-Football {dia}: {d and d.get('errors')}", file=sys.stderr)
        return None
    out = []
    for f in d.get("response", []):
        st = f["fixture"]["status"]["short"]
        estado = ESTADO.get(st)
        if not estado:  # adiado, cancelado, W.O.
            continue
        liga = f["league"]
        peso, nome_pt = LIGAS.get(liga["id"], (20, None))
        peso = peso_liga_nome(liga["name"], peso)
        casa, fora = f["teams"]["home"], f["teams"]["away"]
        el = f["fixture"]["status"].get("elapsed")
        relogio = RELOGIO.get(st) or (f"{el}'" if estado == "in" and el else "")
        out.append({
            "id": f"af{f['fixture']['id']}", "sport": esporte_futebol(liga["name"], casa["name"], fora["name"]),
            "league": nome_pt or liga["name"], "leagueLogo": liga.get("logo"), "country": liga.get("country"),
            "round": liga.get("round") or "",
            "start": f["fixture"]["timestamp"] * 1000, "state": estado, "clock": relogio,
            "home": {"name": casa["name"], "logo": casa.get("logo"), "color": None, "score": f["goals"]["home"]},
            "away": {"name": fora["name"], "logo": fora.get("logo"), "color": None, "score": f["goals"]["away"]},
            "broadcasters": [], "leagueWeight": peso,
        })
    return out


# ---------------------------------------------------------------- ESPN

ESPN_OUTROS = [
    ("basketball", "nba", "Basquete", "NBA", 60), ("football", "nfl", "Futebol Americano", "NFL", 60),
    ("hockey", "nhl", "Hóquei", "NHL", 35), ("baseball", "mlb", "Beisebol", "MLB", 35),
    ("basketball", "wnba", "Basquete", "WNBA", 30),
]


def espn(esporte, liga, dia):
    return baixar(f"https://site.api.espn.com/apis/site/v2/sports/{esporte}/{liga}/scoreboard?dates={dia}") or {}


def espn_jogos(esporte, liga, nome_esporte, nome_liga, peso, dia):
    out = []
    for e in espn(esporte, liga, dia).get("events", []):
        c = e["competitions"][0]
        times = {x["homeAway"]: x for x in c["competitors"]}
        if "home" not in times or "away" not in times:
            continue
        st = e.get("status", {}).get("type", {})
        estado = st.get("state", "pre")
        if st.get("name") in ("STATUS_POSTPONED", "STATUS_CANCELED"):
            continue

        def time_(x):
            t = x["team"]
            cor = t.get("color")
            return {"name": t.get("displayName"), "logo": t.get("logo"),
                    "color": f"#{cor}" if cor and cor not in ("000000", "ffffff") else None,
                    "score": int(x["score"]) if estado != "pre" and str(x.get("score", "")).isdigit() else None}

        emissoras = sorted({n for b in c.get("broadcasts", []) for n in b.get("names", [])})
        out.append({
            "id": f"espn{e['id']}", "sport": nome_esporte, "league": nome_liga, "leagueLogo": None,
            "country": None, "round": "",
            "start": int(datetime.fromisoformat(e["date"].replace("Z", "+00:00")).timestamp() * 1000),
            "state": estado, "clock": st.get("shortDetail", "") if estado == "in" else "",
            "home": time_(times["home"]), "away": time_(times["away"]),
            # Emissoras da ESPN são as dos EUA ("TNT" lá é esporte; aqui é canal de filmes): não servem
            # para achar o canal na lista brasileira. Ficam só como informação.
            "broadcasters": [], "usBroadcasters": emissoras, "leagueWeight": peso,
        })
    return out


def cores_futebol(dia):
    """Cores dos times da ESPN (a API-Football não tem): nome normalizado -> #cor."""
    cores = {}
    for e in espn("soccer", "all", dia).get("events", []):
        for x in e["competitions"][0]["competitors"]:
            t = x["team"]
            cor = t.get("color")
            if cor and cor not in ("000000", "ffffff"):
                for n in (t.get("displayName"), t.get("shortDisplayName"), t.get("name")):
                    if n:
                        cores[sem_acento(n)] = f"#{cor}"
    return cores


# ---------------------------------------------------------------- MMA (api-sports)
# Plano grátis: só de ontem até amanhã, cota própria de 100/dia. Serve para a noite do evento
# (card do dia, quem venceu, ao vivo); os eventos futuros continuam vindo do site do UFC nos apps.

def lutas(dia):
    d = baixar(f"https://v1.mma.api-sports.io/fights?date={dia}&timezone=America/Sao_Paulo",
               {"x-apisports-key": CHAVE})
    if not d or d.get("errors"):
        print(f"  MMA {dia}: {d and d.get('errors')}", file=sys.stderr)
        return None
    out = []
    for f in d.get("response", []):
        try:
            lados = f.get("fighters") or {}
            a, b = lados.get("first") or {}, lados.get("second") or {}
            st = (f.get("status") or {})
            curto = st.get("short") or ""
            estado = "post" if curto in ("FT", "FIN", "Finished") or "finish" in (st.get("long") or "").lower() else                 "pre" if curto in ("NS", "") else "in"
            ts = f.get("timestamp")
            out.append({
                "id": f"mma{f.get('id')}", "event": f.get("slug") or "", "category": f.get("category") or "",
                "main": bool(f.get("is_main")), "start": int(ts) * 1000 if ts else None, "state": estado,
                "status": st.get("long") or "",
                "a": {"name": a.get("name"), "photo": a.get("logo"), "winner": a.get("winner")},
                "b": {"name": b.get("name"), "photo": b.get("logo"), "winner": b.get("winner")},
            })
        except Exception as e:  # noqa: BLE001 — formato inesperado não derruba o robô
            print(f"  MMA luta ignorada: {e}", file=sys.stderr)
    return out


# ---------------------------------------------------------------- principal

BANNERS_URL = "https://rafaelcampos07.github.io/rtv-jogos/banners/"


def gerar_banners(dias):
    """Banner (fundo do campeonato + escudos) dos jogos de futebol mais importantes; reaproveita os já feitos."""
    try:
        import banners
    except Exception as e:  # noqa: BLE001 — sem Pillow: segue sem banners
        print(f"  sem banners: {e}", file=sys.stderr)
        return
    pasta = os.path.join(os.path.dirname(SAIDA) or ".", "banners")
    os.makedirs(pasta, exist_ok=True)
    # Artes soltas (artes/<chave>.jpg): o app monta o card na hora para jogo que só ele acha no guia (ex.: NBB)
    try:
        artes = os.path.join(os.path.dirname(SAIDA) or ".", "artes")
        os.makedirs(artes, exist_ok=True)
        fundos = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fundos")
        for arq in os.listdir(fundos):
            base, ext = os.path.splitext(arq)
            if ext.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
                continue
            destino = os.path.join(artes, banners._chave(base) + ".jpg")
            if not os.path.exists(destino) or os.path.getmtime(destino) < os.path.getmtime(os.path.join(fundos, arq)):
                im = banners._abrir_ajustado(os.path.join(fundos, arq)).convert("RGB")
                im.resize((960, 540)).save(destino, "JPEG", quality=85, optimize=True, progressive=True)
    except Exception as e:  # noqa: BLE001
        print(f"  artes: {e}", file=sys.stderr)
    escolhidos = sorted((j for d in dias.values() for j in d["jogos"]
                         if j["state"] != "post" and (
                             # todo jogo ganha banner (sem escudo: só os nomes); fora do futebol, só com arte própria
                             j["sport"].startswith("Futebol") and j["sport"] != "Futebol Americano"
                             or banners.arte_da_liga(j.get("league"), j["sport"], j.get("country") or "") is not None)),
                        key=lambda j: -j["importance"])[:250]  # todos os que ainda vão acontecer
    feitos = set()
    for j in escolhidos:
        nome = f"{j['id']}-v6.jpg"  # v6: artes novas com logo da competição; JPG (~10x menor que PNG)
        caminho = os.path.join(pasta, nome)
        if not os.path.exists(caminho):
            try:
                banners.banner(j, caminho)
            except Exception as e:  # noqa: BLE001
                print(f"  banner {j['id']}: {e}", file=sys.stderr)
                continue
        j["banner"] = BANNERS_URL + nome
        feitos.add(nome)
    for n in os.listdir(pasta):  # apaga banners de jogos que saíram
        if n not in feitos:
            os.remove(os.path.join(pasta, n))


def main():
    agora = datetime.now(BRT)
    hoje, amanha = agora.date(), agora.date() + timedelta(days=1)
    anterior = {}
    try:
        with open(SAIDA, encoding="utf-8") as fp:
            anterior = json.load(fp)
    except Exception:  # noqa: BLE001
        pass

    dias = {}
    for dia in (hoje, amanha):
        chave = dia.isoformat()
        velho = (anterior.get("dias") or {}).get(chave)
        # Amanhã muda pouco: só consulta a cada 3 h (economiza a cota de 100/dia)
        if dia == amanha and velho and agora.hour % 3 != 0:
            dias[chave] = velho
            continue
        jogos = []
        # Economia da cota: de madrugada (1h–7h) o futebol de hoje só é consultado de hora em hora
        madrugada = dia == hoje and 1 <= agora.hour < 7 and agora.minute >= 30 and velho
        bola = None if madrugada or not CHAVE else futebol(chave)
        if madrugada:
            bola = [j for j in velho["jogos"] if j["sport"] in ("Futebol", "Futebol Feminino")]
        if bola is None and velho:  # API fora/cota estourada: mantém o futebol anterior
            bola = [j for j in velho["jogos"] if j["sport"] in ("Futebol", "Futebol Feminino")]
        cores = cores_futebol(dia.strftime("%Y%m%d"))
        for j in bola or []:
            for lado in ("home", "away"):
                j[lado]["color"] = j[lado]["color"] or cores.get(sem_acento(j[lado]["name"]))
        jogos += bola or []
        for args in ESPN_OUTROS:
            jogos += espn_jogos(*args, dia.strftime("%Y%m%d"))
        # MMA quase sempre é sexta a domingo: nos outros dias, só a cada 6 h
        fim_de_semana = dia.weekday() >= 4
        mma = lutas(chave) if CHAVE and (fim_de_semana or agora.hour % 6 == 0 and agora.minute < 30 or not velho) else None
        if mma is None and velho:
            mma = velho.get("lutas", [])
        dias[chave] = {"atualizado": int(time.time() * 1000), "jogos": jogos, "lutas": mma or []}

    # Emissoras brasileiras (futebolnatv + meuguia.tv): antes cada aparelho lia esses sites; agora só o robô
    try:
        import agenda_br
        agenda = agenda_br.futebolnatv() + agenda_br.meuguia(agora)
        for b in agenda:
            dia_b = datetime.fromtimestamp(b["start"] / 1000, BRT).date().isoformat()
            if dia_b in dias:
                agenda_br.juntar(dias[dia_b]["jogos"], [b], importancia)
        print(f"  agenda brasileira: {len(agenda)} jogos/programas")
    except Exception as e:  # noqa: BLE001 — site fora do ar não derruba o robô
        print(f"  agenda brasileira falhou: {e}", file=sys.stderr)
    for d in dias.values():  # "(F)" da agenda brasileira = feminino
        for j in d["jogos"]:
            if j["sport"] == "Futebol" and ("(F)" in j["home"]["name"] or "(F)" in j["away"]["name"]):
                j["sport"] = "Futebol Feminino"

    # A nota é recalculada sempre (também no dia reaproveitado), para valer a regra atual
    for d in dias.values():
        for j in d["jogos"]:
            if j["id"].startswith("espn") and j.get("broadcasters"):  # arquivo antigo: emissoras dos EUA
                j["usBroadcasters"], j["broadcasters"] = j["broadcasters"], []
            j["importance"] = importancia(j.get("leagueWeight", 20), j["home"]["name"], j["away"]["name"], j.get("round", ""))
        d["jogos"].sort(key=lambda j: (-j["importance"], j["start"]))

    gerar_banners(dias)
    saida = {"versao": 1, "gerado": int(time.time() * 1000), "fuso": "America/Sao_Paulo",
             "dias": {k: dias[k] for k in sorted(dias)}}
    os.makedirs(os.path.dirname(SAIDA) or ".", exist_ok=True)
    with open(SAIDA, "w", encoding="utf-8") as fp:
        json.dump(saida, fp, ensure_ascii=False, separators=(",", ":"))
    total = sum(len(d["jogos"]) for d in dias.values())
    print(f"ok: {total} jogos ({', '.join(f'{k}: {len(v['jogos'])}' for k, v in dias.items())})")


if __name__ == "__main__":
    main()
