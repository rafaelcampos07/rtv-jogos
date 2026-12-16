"""
Emissoras brasileiras dos jogos (o que as APIs não têm): futebolnatv.com.br (agenda com canais) e meuguia.tv
(grade oficial dos canais de esporte). Antes cada aparelho lia esses sites; agora o robô lê uma vez e junta
no jogos.json. Mesma lógica do SportsSchedule.kt do app Android (parseBr, parseMeuGuia, sameGame).
"""
import hashlib
import html as htmlmod
import re
import unicodedata
import urllib.request
from datetime import date, datetime, timedelta, timezone

BRT = timezone(timedelta(hours=-3))
UA = "Mozilla/5.0 (Linux; Android 12) RTV"


def baixar(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "pt-BR"})
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read().decode("utf-8", "ignore")
    except Exception:  # noqa: BLE001
        return ""


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


GENERICO = {"fc", "cf", "ac", "as", "sc", "afc", "cd", "club", "de", "da", "do", "the", "city", "united", "real",
            "atletico", "sporting", "inter", "athletic", "town", "county", "rovers", "wanderers", "hotspur", "albion",
            "and", "saint", "san", "santa", "sao", "esporte", "clube", "futebol", "regatas", "national", "deportivo",
            "olympique", "stade", "vfb", "rb"}


APELIDOS = {"psg": "paris saint germain", "bayern de munique": "bayern munich", "inter de milao": "inter internazionale",
            "atletico de madrid": "atletico madrid", "atletico mg": "atletico mineiro", "athletico pr": "athletico paranaense",
            "man city": "manchester city", "man united": "manchester united", "milan": "ac milan", "tottenham": "tottenham hotspur",
            "wolves": "wolverhampton", "sporting": "sporting cp", "estados unidos": "usa", "inglaterra": "england",
            "espanha": "spain", "alemanha": "germany", "franca": "france", "italia": "italy", "holanda": "netherlands"}


def chaves(time):
    n = norm(time)
    n = APELIDOS.get(n, n)
    ks = [w for w in n.split() if len(w) >= 4 and w not in GENERICO]
    return ks or [norm(time)]


SECUNDARIO = re.compile(r"\b(w|women|u\d{2}|ii|b|res|reserve|reserves|youth|fem|f)\b")


def mesmo_jogo(h1, a1, t1, h2, a2, t2, alt=()):
    if abs(t1 - t2) > 3 * 3600_000:
        return False
    outro = " ".join(APELIDOS.get(norm(x), norm(x)) for x in (h2, a2))
    meu = " ".join(APELIDOS.get(norm(x), norm(x)) for x in (h1, a1, *alt))

    def perto(k, texto):
        return k in texto or (len(k) >= 5 and any(len(w) >= 5 and w[:4] == k[:4] for w in texto.split()))

    def lado(n):
        return any(perto(k, outro) for k in chaves(n))

    def volta(n):
        return any(perto(k, meu) for k in chaves(n))

    return ((lado(h1) or volta(h2)) and (lado(a1) or volta(a2))) or (lado(h1) and lado(a1)) or (volta(h2) and volta(a2))


# ------------------------------------------------------------------ futebolnatv

RE_TS = re.compile(r'data-ts="(\d+)"')
RE_STATUS = re.compile(r'data-status="([a-z]+)"')
RE_LIGA = re.compile(r"<p><b>([^<]+)</b>")
RE_NOME = re.compile(r'class="m-name">([^<]+)<')
RE_ESCUDO = re.compile(r'<img src="(https://[^"]+/upload/teams/[^"]+)"')
RE_CANAL = re.compile(r"</svg><b>([^<]+)</b>")


def futebolnatv():
    out = []
    for pagina in ("jogos-hoje", "jogos-amanha"):
        h = baixar(f"https://www.futebolnatv.com.br/{pagina}")
        marca = '<article class="match"'
        i = h.find(marca)
        while i >= 0:
            prox = h.find(marca, i + len(marca))
            a = h[i: prox if prox >= 0 else min(len(h), i + 8000)]
            nomes = [htmlmod.unescape(x).strip() for x in RE_NOME.findall(a)]
            ts = RE_TS.search(a)
            if len(nomes) >= 2 and ts:
                st = (RE_STATUS.search(a) or [None, ""])[1]
                escudos = RE_ESCUDO.findall(a)
                liga = RE_LIGA.search(a)
                out.append({
                    "home": nomes[0], "away": nomes[1], "league": htmlmod.unescape(liga[1]).strip() if liga else "Futebol",
                    "sport": "Futebol", "start": int(ts[1]) * 1000,
                    "state": "post" if st in ("finished", "final", "ended", "ft") else "in" if st == "live" else "pre",
                    "homeLogo": escudos[0] if escudos else None, "awayLogo": escudos[1] if len(escudos) > 1 else None,
                    "broadcasters": list(dict.fromkeys(htmlmod.unescape(c).strip() for c in RE_CANAL.findall(a))),
                })
            i = prox
    return out


# ------------------------------------------------------------------ meuguia.tv

MEUGUIA = [("ESP", "ESPN"), ("ES2", "ESPN 2"), ("ES3", "ESPN 3"), ("ES4", "ESPN 4"), ("ES5", "ESPN 5"),
           ("SPO", "SporTV"), ("SP2", "SporTV 2"), ("SP3", "SporTV 3"), ("BSP", "BandSports"),
           ("135", "Combate"), ("121", "Premiere Clubes")]
RE_MG_DIA = re.compile(r'subheader devicepadding">[^<]*?(\d{2})/(\d{2})')
RE_MG_ITEM = re.compile(r"lileft time'>(\d{2}):(\d{2})</div>\s*<div class=\"licontent\">\s*<h2>([^<]+)</h2>\s*<h3>([^<]*)</h3>")
RE_MG_VIVO = re.compile(r"\s*-\s*ao vivo\s*$", re.I)


def meuguia(agora):
    hoje = agora.date()
    out = []
    for cod, canal in MEUGUIA:
        h = baixar(f"https://meuguia.tv/programacao/canal/{cod}")
        dias = []
        for m in RE_MG_DIA.finditer(h):
            try:
                d = date(hoje.year, int(m[2]), int(m[1]))
            except ValueError:
                continue
            if d < hoje - timedelta(days=180):
                d = d.replace(year=d.year + 1)
            dias.append((m.start(), d))
        for m in RE_MG_ITEM.finditer(h):
            d = next((dd for pos, dd in reversed(dias) if pos < m.start()), None)
            if d is None or d < hoje or d > hoje + timedelta(days=1):
                continue
            cat = htmlmod.unescape(m[4]).strip()
            if not cat.startswith("Esporte"):
                continue
            titulo = htmlmod.unescape(m[3]).strip()
            if titulo.lower().startswith(("vt ", "vt -")) or "reprise" in titulo.lower():
                continue
            vivo = bool(RE_MG_VIVO.search(titulo))
            titulo = RE_MG_VIVO.sub("", titulo).strip()
            c = titulo.find(": ")
            liga = titulo[:c].strip() if 0 < c <= 40 else cat.partition("/")[2]
            jogo = titulo[c + 2:] if 0 < c <= 40 else titulo
            partes = jogo.split(" x ")
            if len(partes) != 2 or any(not p.strip() or len(p) > 40 for p in partes):
                continue
            inicio = int(datetime(d.year, d.month, d.day, int(m[1]), int(m[2]), tzinfo=BRT).timestamp() * 1000)
            esporte = "Futebol Americano" if "americano" in cat.lower() else "Futebol" if "futebol" in cat.lower() \
                else (cat.partition("/")[2] or "Esporte")
            out.append({"home": partes[0].strip(), "away": partes[1].strip(), "league": liga, "sport": esporte,
                        "start": inicio, "state": "in" if vivo and inicio <= agora.timestamp() * 1000 else "pre",
                        "homeLogo": None, "awayLogo": None, "broadcasters": [canal]})
    return out


# ------------------------------------------------------------------ junção

def juntar(jogos, agenda, importancia):
    """Coloca as emissoras brasileiras nos jogos das APIs; jogo que só a agenda brasileira tem entra como novo."""
    for b in agenda:
        cands = [j for j in jogos if mesmo_jogo(j["home"]["name"], j["away"]["name"], j["start"],
                                                 b["home"], b["away"], b["start"], j.get("altNames", []))]
        base_b = bool(SECUNDARIO.search(norm(b["home"]) + " " + norm(b["away"]))) or "(F)" in b["home"]
        # Melhor candidato: mesma categoria (principal x base/feminino) e horário mais próximo
        cands.sort(key=lambda j: (bool(SECUNDARIO.search(norm(j["home"]["name"]) + " " + norm(j["away"]["name"]))) != base_b,
                                  abs(j["start"] - b["start"])))
        alvo = cands[0] if cands else None
        if alvo is not None:
            alvo["broadcasters"] = list(dict.fromkeys(alvo.get("broadcasters", []) + b["broadcasters"]))
            alvo["altNames"] = list(dict.fromkeys(alvo.get("altNames", []) + [b["home"], b["away"]]))
            if b["state"] == "in" and alvo["state"] == "pre":
                alvo["state"] = "in"
            continue
        uid = hashlib.md5(f"{b['home']}|{b['away']}|{b['start']}".encode()).hexdigest()[:10]
        jogos.append({
            "id": f"br{uid}", "sport": b["sport"], "league": b["league"], "leagueLogo": None, "country": "Brazil",
            "round": "", "start": b["start"], "state": b["state"], "clock": "",
            "home": {"name": b["home"], "logo": b["homeLogo"], "color": None, "score": None},
            "away": {"name": b["away"], "logo": b["awayLogo"], "color": None, "score": None},
            "broadcasters": b["broadcasters"], "altNames": [], "leagueWeight": 30,
        })
    return jogos
