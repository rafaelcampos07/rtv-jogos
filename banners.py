"""
Banners dos jogos (futebol, NBA/NBB, NFL, NHL e vôlei): fundo temático do campeonato + escudos + logo do campeonato.
Gerados pelo robô e publicados no GitHub Pages ao lado do jogos.json (banners/<id>.png).
Desenho 100% por código (degradês e formas), sem arte de terceiros além dos escudos/logos da API.
"""
import io
import math
import os
import random
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1280, 720  # 16:9 = formato do card do app (nada é cortado)
AQUI = os.path.dirname(os.path.abspath(__file__))
FONTE = os.path.join(AQUI, "fontes", "Roboto-Black.ttf")
FONTE2 = os.path.join(AQUI, "fontes", "Roboto-Bold.ttf")

# tema: (cor de cima, cor de baixo, cor de destaque, desenho)
# tema: (cor 1, cor 2, cor de destaque, desenho). Cores das identidades de cada competição;
# desenho próprio (sem arte oficial). Champions e La Liga usam imagens prontas de fundos/.
TEMAS = [
    (("champions league", "uefa champions"), ("#7a2cf0", "#0b1a7a", "#5ff3ff", "champions")),
    (("intercontinental", "club world cup", "mundial de clubes"), ("#2a1d05", "#000000", "#e8b84a", "raios")),
    # Libertadores: brandbook CONMEBOL = degradê dourado sobre preto
    (("libertadores",), ("#17120a", "#000000", "#d4a53c", "raios")),
    (("sul-americana", "sudamericana"), ("#0a2a6b", "#020b24", "#f7a600", "arcos")),
    (("premier league",), ("#8b3dff", "#08e8ff", "#3b0f6e", "premier")),
    (("copa da liga inglesa", "league cup", "carabao"), ("#0f5132", "#03140e", "#7ee2a8", "faixas")),
    (("fa cup",), ("#0b2a5b", "#020617", "#e11d48", "faixas")),
    (("brasileir",), ("#0a7a35", "#021a0b", "#ffd400", "losango")),
    (("copa do brasil",), ("#0b3d91", "#02122e", "#f2c230", "losango")),
    (("copa do rei", "copa del rey"), ("#9b1111", "#1c0303", "#f2c230", "faixas")),
    (("serie a", "copa da itália", "coppa italia"), ("#0d1b4c", "#00a3e0", "#e4003a", "premier")),
    (("bundesliga", "copa da alemanha", "dfb"), ("#d20515", "#2a0003", "#ffffff", "faixas")),
    (("ligue 1",), ("#091c3e", "#000814", "#dae025", "arcos")),
    (("europa league",), ("#1a1a1a", "#000000", "#ff6900", "arcos")),
    (("conference league",), ("#0b1d12", "#000000", "#00e05a", "arcos")),
    (("copa do mundo", "world cup"), ("#5b0f0f", "#0a0202", "#facc15", "raios")),
    (("mls",), ("#001f5b", "#000a1f", "#9ec5ff", "faixas")),
    (("liga portugal",), ("#002e5d", "#000c1a", "#ffb81c", "arcos")),
    (("saudi", "saudita", "pro league"), ("#00573f", "#001a12", "#7cdbb0", "arcos")),
    (("argentin", "liga profesional"), ("#3a7fc2", "#0b1e33", "#ffffff", "faixas")),
    (("eredivisie",), ("#e85d04", "#1f0b00", "#ffffff", "faixas")),
    (("paulist",), ("#111111", "#000000", "#e30613", "faixas")),
    (("carioca",), ("#0b3d91", "#02122e", "#ffffff", "faixas")),
    (("nba",), ("#1d428a", "#050b1c", "#ef4444", "quadra")),
    (("nfl",), ("#013369", "#020a17", "#d50a0a", "faixas")),
]
PADRAO = ("#14532d", "#03140a", "#86efac", "campo")


def tema(liga):
    n = (liga or "").lower()
    for chaves, t in TEMAS:
        if any(k in n for k in chaves):
            return t
    return PADRAO


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def baixar_img(url):
    if not url:
        return None
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "RTV-jogos/1.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return Image.open(io.BytesIO(r.read())).convert("RGBA")
    except Exception:  # noqa: BLE001
        return None


def degrade_horizontal(c1, c2, diagonal=False):
    """Degradê da esquerda (c1) para a direita (c2); diagonal inclina um pouco."""
    linha = Image.new("RGB", (W * 2, 1))
    for x in range(W * 2):
        f = min(1, x / (W * 1.4))
        linha.putpixel((x, 0), tuple(int(c1[i] * (1 - f) + c2[i] * f) for i in range(3)))
    img = linha.resize((W * 2, H))
    if diagonal:
        img = img.rotate(-12, resample=Image.BICUBIC, expand=False)
    return img.crop((0, 0, W, H)).convert("RGBA") if not diagonal else img.crop((W // 4, 0, W // 4 + W, H)).convert("RGBA")


def estrela(cx, cy, r, ang=0.0, miolo=.42):
    return [(cx + r * (1 if k % 2 == 0 else miolo) * math.cos(ang + k * math.pi / 5 - math.pi / 2),
             cy + r * (1 if k % 2 == 0 else miolo) * math.sin(ang + k * math.pi / 5 - math.pi / 2)) for k in range(10)]


def fundo_champions(c1, c2, ac, semente):
    img = degrade_horizontal(c1, c2)
    linhas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dl = ImageDraw.Draw(linhas)
    cx, cy, R = W * .88, H * .56, H * .60
    dl.ellipse([cx - R, cy - R, cx + R, cy + R], outline=ac + (255,), width=5)
    # "bola de estrelas": estrelas em contorno dentro do círculo
    for k, (dx, dy, r, a) in enumerate([(0, 0, .55, .3), (-.62, -.42, .38, .9), (.55, -.6, .32, .1),
                                        (-.55, .55, .34, .5), (.6, .45, .3, 1.2)]):
        pts = estrela(cx + dx * R, cy + dy * R, r * R, a)
        dl.line(pts + [pts[0]], fill=ac + (255,), width=4, joint="curve")
    # recorta no círculo
    mascara = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mascara).ellipse([cx - R - 4, cy - R - 4, cx + R + 4, cy + R + 4], fill=255)
    linhas.putalpha(Image.composite(linhas.getchannel("A"), Image.new("L", (W, H), 0), mascara))
    brilho = linhas.filter(ImageFilter.GaussianBlur(9))
    img.alpha_composite(brilho); img.alpha_composite(brilho); img.alpha_composite(linhas)
    # pontos de luz (cruz com brilho)
    rnd = random.Random(semente)
    luz = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dz = ImageDraw.Draw(luz)
    for _ in range(6):
        ang = rnd.uniform(0, 2 * math.pi)
        x, y = cx + R * math.cos(ang) * rnd.uniform(.3, 1), cy + R * math.sin(ang) * rnd.uniform(.3, 1)
        L = rnd.randrange(28, 70)
        dz.line([(x - L, y), (x + L, y)], fill=(255, 255, 255, 220), width=2)
        dz.line([(x, y - L), (x, y + L)], fill=(255, 255, 255, 220), width=2)
        dz.ellipse([x - 5, y - 5, x + 5, y + 5], fill=(255, 255, 255, 255))
    img.alpha_composite(luz.filter(ImageFilter.GaussianBlur(3)))
    img.alpha_composite(luz)
    return img


def fundo_premier(c1, c2, escuro):
    img = degrade_horizontal(c1, c2)
    faixas = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    df = ImageDraw.Draw(faixas)
    # faixas escuras em degraus, levemente curvas (como na arte da Premier League)
    for y0, x0 in ((-60, 520), (500, 300), (1060, 940)):
        pts = [(0, y0), (x0, y0 - 30), (x0 - 90, y0 + 210), (W * 2, y0 + 150), (W * 2, y0 + 360),
               (x0 + 980, y0 + 330), (x0 + 1080, y0 + 520), (0, y0 + 600)]
        df.polygon(pts, fill=escuro + (170,))
    faixas = faixas.resize((W, H), Image.LANCZOS)
    img.alpha_composite(faixas)
    return img


APELIDOS = {"chanpions": "champions", "champions": "champions", "premier": "premierleague", "brasileirao": "brasileir",
            "libertadores": "libertadores", "intercontinental": "intercontinental"}

# Arte pronta do Rafael em fundos/<nome> -> nomes de campeonato (sem acento/espaço) que usam essa arte.
# Essas artes já trazem o logo e o tema da competição: o robô não cola o logo do campeonato por cima.
ARTES = {
    "championsleague": ["champions"],
    "premierleague": ["premierleague"],
    "copadaligainglesa": ["copadaligainglesa", "leaguecup", "carabao", "eflcup"],
    "brasileirao": ["brasileir", "seriea_br"],
    "copadelrey": ["copadelrey", "copadorei"],
    "copadobrasil": ["copadobrasil"],
    "laliga": ["laliga"],
    "nba": ["nba"],
    "nbb": ["nbb", "novobasquetebrasil"],
    "nfl": ["nfl"],
    "nhl": ["nhl"],
    "volei": ["volei", "volleyball", "superliga"],
}
# Artes de liga nacional só valem para o país certo ("Premier League" também é o nome da liga de Essuatíni, Quênia...)
ARTE_PAIS = {"premierleague": "england", "copadaligainglesa": "england", "brasileirao": "brazil",
             "copadobrasil": "brazil", "laliga": "spain", "copadelrey": "spain"}


def _chave(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return "".join(c for c in t if c.isalnum())


def _abrir_ajustado(caminho):
    img = Image.open(caminho).convert("RGB")
    esc = max(W / img.width, H / img.height)
    img = img.resize((math.ceil(img.width * esc), math.ceil(img.height * esc)), Image.LANCZOS)
    x, y = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((x, y, x + W, y + H)).convert("RGBA")


def arte_da_liga(liga, esporte="", pais=""):
    """Caminho da arte pronta da competição (ou None). Vôlei usa a arte do vôlei em qualquer campeonato."""
    pasta = os.path.join(AQUI, "fundos")
    if not os.path.isdir(pasta):
        return None
    nome = _chave(liga)
    esp = _chave(esporte)
    for arq in sorted(os.listdir(pasta)):
        base, ext = os.path.splitext(arq)
        if ext.lower() not in (".jpg", ".jpeg", ".png", ".webp"):
            continue
        k = _chave(base)
        chaves = ARTES.get(k, ARTES.get(APELIDOS.get(k, ""), [k]))
        if k == "padrao":
            continue
        if pais and ARTE_PAIS.get(k) and _chave(pais) != ARTE_PAIS[k]:
            continue
        if any(c and c in nome for c in chaves) or (k == "volei" and esp.startswith("volei")):
            return os.path.join(pasta, arq)
    return None


def fundo_pronto(liga, desenho, esporte="", pais=""):
    """Arte pronta da competição, ajustada para 1280x720 sem distorcer; sem arte própria, o padrão."""
    arte = arte_da_liga(liga, esporte, pais)
    if arte:
        return _abrir_ajustado(arte)
    return fundo_padrao()


def fundo_padrao():
    """fundos/padrao.*: os jogos sem fundo próprio (Mundial, outras ligas)."""
    for ext in ("png", "jpg", "jpeg", "webp"):
        caminho = os.path.join(AQUI, "fundos", f"padrao.{ext}")
        if os.path.exists(caminho):
            return _abrir_ajustado(caminho)
    return None


def fundo(t, semente, liga="", esporte="", pais=""):
    cima, baixo, destaque, desenho = t
    pronto = fundo_pronto(liga, desenho, esporte, pais)
    if pronto is not None:
        return pronto
    if desenho == "champions":
        return escurecer_base(fundo_champions(rgb(cima), rgb(baixo), rgb(destaque), semente))
    if desenho == "premier":
        return escurecer_base(fundo_premier(rgb(cima), rgb(baixo), rgb(destaque)))
    c1, c2, ac = rgb(cima), rgb(baixo), rgb(destaque)
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        f = y / (H - 1)
        for x in range(W):
            # degradê vertical + brilho no centro
            d = math.hypot((x - W / 2) / W, (y - H * .42) / H)
            g = max(0.0, 1 - d * 1.6) * .35
            px[x, y] = tuple(int(c1[i] * (1 - f) + c2[i] * f + (ac[i] - c1[i]) * g * .5) for i in range(3))
    camada = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(camada)
    rnd = random.Random(semente)
    if desenho == "estrelas":
        for _ in range(70):
            x, y, r = rnd.randrange(W), rnd.randrange(H), rnd.choice((2, 3, 4, 6))
            a = rnd.randrange(60, 200)
            pts = [(x + r * math.cos(k * math.pi / 5 - math.pi / 2) * (1 if k % 2 == 0 else .45),
                    y + r * math.sin(k * math.pi / 5 - math.pi / 2) * (1 if k % 2 == 0 else .45)) for k in range(10)]
            dr.polygon(pts, fill=(255, 255, 255, a))
        # anel de estrelas grandes (bola estrelada) atrás do logo
        for k in range(8):
            ang = k * math.pi / 4
            x, y = W / 2 + 250 * math.cos(ang), H * .42 + 250 * math.sin(ang) * .55
            r = 16
            pts = [(x + r * math.cos(j * math.pi / 5 - math.pi / 2) * (1 if j % 2 == 0 else .42),
                    y + r * math.sin(j * math.pi / 5 - math.pi / 2) * (1 if j % 2 == 0 else .42)) for j in range(10)]
            dr.polygon(pts, fill=ac + (90,))
    elif desenho == "raios":
        cx, cy = W / 2, H * .42
        for k in range(36):
            a1, a2 = k * math.pi / 18, k * math.pi / 18 + math.pi / 60
            dr.polygon([(cx, cy), (cx + 1600 * math.cos(a1), cy + 1600 * math.sin(a1)),
                        (cx + 1600 * math.cos(a2), cy + 1600 * math.sin(a2))], fill=ac + (28,))
    elif desenho == "arcos":
        cx, cy = W * .5, H * 1.15
        for k in range(9):
            r = 380 + k * 95
            dr.arc([cx - r, cy - r, cx + r, cy + r], 190, 350, fill=ac + (110 - k * 10,), width=6 if k % 3 == 0 else 3)
    elif desenho == "faixas":
        for k in range(-4, 14):
            x = k * 140
            dr.polygon([(x, H), (x + 70, H), (x + 70 + 360, 0), (x + 360, 0)], fill=ac + (22 if k % 2 else 10,))
    elif desenho == "losango":
        cx, cy = W / 2, H * .45
        dr.polygon([(cx, cy - 300), (cx + 560, cy), (cx, cy + 300), (cx - 560, cy)], fill=ac + (40,))
        dr.ellipse([cx - 170, cy - 170, cx + 170, cy + 170], fill=(30, 64, 175, 70))
    elif desenho == "quadra":
        dr.ellipse([W / 2 - 160, H / 2 - 160, W / 2 + 160, H / 2 + 160], outline=ac + (70,), width=4)
        dr.line([(W / 2, 0), (W / 2, H)], fill=ac + (60,), width=4)
    else:  # campo
        for k in range(0, 12, 2):
            dr.rectangle([k * W / 12, 0, (k + 1) * W / 12, H], fill=(255, 255, 255, 10))
        dr.ellipse([W / 2 - 130, H / 2 - 130, W / 2 + 130, H / 2 + 130], outline=(255, 255, 255, 50), width=4)
        dr.line([(W / 2, 0), (W / 2, H)], fill=(255, 255, 255, 50), width=4)
    return escurecer_base(Image.alpha_composite(img.convert("RGBA"), camada))


def escurecer_base(img):
    """Escurece embaixo para os nomes dos times ficarem legíveis."""
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    for y in range(H // 2, H):
        ds.line([(0, y), (W, y)], fill=(0, 0, 0, int(170 * (y - H / 2) / (H / 2))))
    return Image.alpha_composite(img.convert("RGBA"), sombra)


def colar_escudo(base, logo, cx, cy, tam):
    if logo is None:
        return
    # Escudos da API vêm com ~150 px: amplia até o tamanho do banner (thumbnail só reduz)
    esc = tam / max(logo.width, logo.height)
    logo = logo.resize((max(1, round(logo.width * esc)), max(1, round(logo.height * esc))), Image.LANCZOS)
    # brilho atrás do escudo
    glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([cx - tam * .62, cy - tam * .62, cx + tam * .62, cy + tam * .62], fill=(255, 255, 255, 60))
    base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(28)))
    sombra = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sombra.paste((0, 0, 0, 140), (cx - logo.width // 2 + 6, cy - logo.height // 2 + 10), logo)
    base.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(10)))
    base.alpha_composite(logo, (cx - logo.width // 2, cy - logo.height // 2))


def texto_central(dr, txt, cx, y, fonte, maxw):
    while dr.textlength(txt, font=fonte) > maxw and len(txt) > 4:
        txt = txt[:-2] + "…" if not txt.endswith("…") else txt[:-2] + "…"
    w = dr.textlength(txt, font=fonte)
    for dx, dy in ((2, 3), (0, 3), (3, 0), (-2, 2)):
        dr.text((cx - w / 2 + dx, y + dy), txt, font=fonte, fill=(0, 0, 0, 170))
    dr.text((cx - w / 2, y), txt, font=fonte, fill=(255, 255, 255, 255))


# ---------------- Estilo C (minimalista): cor chapada da competição ----------------
# Pedido do Rafael: menos "cara de IA" (sem raios, brilhos, degradês). Cor da identidade de cada competição,
# um único círculo em contorno ao fundo, escudos em círculos brancos, nomes em maiúsculas, logo discreto no canto.
CORES = {
    "championsleague": "#0b1a4f", "premierleague": "#37003c", "copadaligainglesa": "#00553c",
    "brasileirao": "#0a5c2e", "copadelrey": "#7a0a1a", "copadobrasil": "#0b3471", "laliga": "#b3121d",
    "nba": "#1d3b7a", "nbb": "#b4520f", "nfl": "#013369", "nhl": "#1a1d23", "volei": "#0b4f9c",
    "padrao": "#1f5e3b",
}


def chave_arte(liga, esporte="", pais=""):
    arte = arte_da_liga(liga, esporte, pais)
    if arte:
        k = _chave(os.path.splitext(os.path.basename(arte))[0])
        return {"champions": "championsleague"}.get(k, k)
    return "padrao"


def cor_de(k):
    return rgb(CORES.get(k, CORES["padrao"]))


def fundo_c(k):
    """Fundo minimalista da competição (sem times): cor chapada + um círculo em contorno."""
    c = cor_de(k)
    img = Image.new("RGBA", (W, H), c + (255,))
    dr = ImageDraw.Draw(img)
    linha = tuple(min(255, int(x * 1.35) + 18) for x in c)
    dr.ellipse([W // 2 - 310, H // 2 - 350, W // 2 + 310, H // 2 + 270], outline=linha + (255,), width=3)
    return img


def circulo_time(img, cx, cy, logo, nome):
    dr = ImageDraw.Draw(img)
    r = 150
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255))
    if logo is not None:
        esc = 196 / max(logo.width, logo.height)
        logo = logo.resize((max(1, round(logo.width * esc)), max(1, round(logo.height * esc))), Image.LANCZOS)
        img.alpha_composite(logo, (cx - logo.width // 2, cy - logo.height // 2))
    else:
        ini = "".join(ch for ch in (nome or "") if ch.isalpha())[:3].upper() or "?"
        f = ImageFont.truetype(FONTE, 84)
        w = dr.textlength(ini, font=f)
        dr.text((cx - w / 2, cy - 52), ini, font=f, fill=(24, 24, 28, 255))


# ---------------- Modelo do Rafael (fundos/modelo.png) recolorido com as cores dos times ----------------
# Lado esquerdo (azul no modelo) = mandante; lado direito (verde) = visitante. Linhas, X e faixa clara ficam iguais.
_MODELO = None


def _modelo():
    """Modelo em 1280x720 e, por pixel: lado (0 = esquerda/mandante, 1 = direita/visitante) e quanto é "colorido".
    Tudo suavizado: o corte seco pela cor deixava manchas nas bordas e nos pontos escuros do centro."""
    global _MODELO
    if _MODELO is None:
        import numpy as np
        img = _abrir_ajustado(os.path.join(AQUI, "fundos", "modelo.png")).convert("RGB")
        a = np.asarray(img).astype(np.float32) / 255.0
        mx, mn = a.max(axis=2), a.min(axis=2)
        v = mx
        s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
        # lado: verde (g) contra azul (b), muito suavizado (o modelo tem ruído de compressão)
        dif = (a[..., 1] - a[..., 2])
        dif_img = Image.fromarray(np.clip((dif + 1) * 127.5, 0, 255).astype("uint8"), "L").filter(ImageFilter.GaussianBlur(10))
        d = np.asarray(dif_img).astype(np.float32) / 127.5 - 1
        lado = 1 / (1 + np.exp(-d * 40))
        # quanto o pixel é "cor" (linhas, X e faixa clara não são): saturação suavizada
        cor = np.clip((s - 0.10) / 0.30, 0, 1)
        cor_img = Image.fromarray((cor * 255).astype("uint8"), "L").filter(ImageFilter.GaussianBlur(2))
        cor = np.asarray(cor_img).astype(np.float32) / 255.0
        # brilho suavizado: tira o ruído de compressão sem apagar as linhas
        v_img = Image.fromarray((v * 255).astype("uint8"), "L").filter(ImageFilter.GaussianBlur(1.2))
        vs = np.asarray(v_img).astype(np.float32) / 255.0
        _MODELO = (a, vs, s, lado, cor)
    return _MODELO


# Cor principal dos clubes mais vistos (o escudo engana: coroa dourada do Real Madrid, detalhes, fundos).
# Chave = nome sem acento/espaço contido no nome do time.
CORES_CLUBES = {
    "flamengo": "#c4161c", "corinthians": "#111111", "palmeiras": "#006437", "saopaulo": "#d7191c",
    "santos": "#f2f2f2", "vasco": "#111111", "fluminense": "#870a28", "botafogo": "#111111",
    "gremio": "#0d80bf", "internacional": "#e4002b", "cruzeiro": "#0033a0", "atleticomineiro": "#111111",
    "atleticomg": "#111111", "bahia": "#005ca9", "fortaleza": "#0e4c97", "ceara": "#111111", "sport": "#d71920",
    "vitoria": "#e30613", "bragantino": "#f2f2f2", "athleticopr": "#c8102e", "athleticoparanaense": "#c8102e",
    "coritiba": "#00544d", "goias": "#006b3f", "juventude": "#00843d", "mirassol": "#f5d000",
    "realmadrid": "#f2f2f2", "barcelona": "#a50044", "atleticomadrid": "#cb3524", "atleticodemadrid": "#cb3524",
    "sevilla": "#f2f2f2", "valencia": "#f2f2f2", "villarreal": "#ffe667", "realbetis": "#00954c",
    "realsociedad": "#0067b1", "athleticclub": "#ee2523", "manchesterunited": "#da291c", "manchestercity": "#6cabdd",
    "liverpool": "#c8102e", "arsenal": "#ef0107", "chelsea": "#034694", "tottenham": "#f2f2f2",
    "newcastle": "#111111", "astonvilla": "#670e36", "everton": "#003399", "westham": "#7a263a",
    "juventus": "#111111", "intermilan": "#0068a8", "internazionale": "#0068a8", "acmilan": "#fb090b",
    "milan": "#fb090b", "napoli": "#12a0d7", "roma": "#8e1f2f", "lazio": "#87d8f7",
    "bayernmunchen": "#dc052d", "bayernmunich": "#dc052d", "borussiadortmund": "#fde100", "bayerleverkusen": "#e32221",
    "parissaintgermain": "#004170", "psg": "#004170", "marseille": "#2faee0", "lyon": "#f2f2f2",
    "benfica": "#e83030", "porto": "#003e7e", "sportingcp": "#008057", "ajax": "#d2122e",
    "boca": "#103f79", "riverplate": "#f2f2f2", "alhilal": "#0059a8", "alnassr": "#ffd100", "alittihad": "#f2e600",
    "intermiami": "#f7b5cd",
}


def cor_do_clube(nome):
    k = _chave(nome)
    for c in sorted(CORES_CLUBES, key=len, reverse=True):  # nome mais específico primeiro
        if c.lower() in k:
            return rgb(CORES_CLUBES[c])
    return None


def cor_do_escudo(logo):
    """Cor principal do escudo: a cor saturada mais frequente (fundo transparente, branco e preto não contam)."""
    if logo is None:
        return None
    import colorsys
    from collections import Counter
    im = logo.convert("RGBA").resize((64, 64))
    caixas = Counter(); soma = {}
    for r, g, b, al in im.getdata():
        if al < 200:
            continue
        h, sat, val = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        if sat < 0.35 or val < 0.22:
            continue
        k = int(h * 18)
        caixas[k] += 1
        soma.setdefault(k, [0, 0, 0]); soma[k][0] += r; soma[k][1] += g; soma[k][2] += b
    if not caixas:
        # escudo preto/branco/cinza: cinza escuro neutro
        return (70, 70, 74)
    k = caixas.most_common(1)[0][0]
    n = caixas[k]
    return tuple(int(c / n) for c in soma[k])


def _pintar(alvo_rgb, v, s):
    """Pinta com a cor do time mantendo o claro/escuro do modelo (cores ficam escuras como no modelo)."""
    import numpy as np, colorsys
    th, ts, tv = colorsys.rgb_to_hsv(*(c / 255 for c in alvo_rgb))
    nv = np.clip(v * (0.75 + 0.9 * tv), 0, 1)
    ns = np.clip(ts * np.minimum(1, s / 0.75), 0, 1)
    c = nv * ns
    x = c * (1 - abs((th * 6) % 2 - 1))
    m = nv - c
    i = int(th * 6) % 6
    combos = [(c, x, 0 * c), (x, c, 0 * c), (0 * c, c, x), (0 * c, x, c), (x, 0 * c, c), (c, 0 * c, x)]
    r, g, b = combos[i]
    return np.stack([r + m, g + m, b + m], axis=-1)


def _logo_branco(logo, altura):
    """Logo da competição em branco a partir do próprio PNG: a forma é o contorno transparente do arquivo
    (partes brancas de dentro viram recorte, para manter o desenho). Logo sem transparência (quadro cheio): None."""
    import numpy as np
    arr = np.asarray(logo.convert("RGBA")).astype(np.int16)
    al = arr[..., 3]
    if (al < 30).mean() < 0.05:
        return None  # sem fundo transparente: ficaria um bloco branco
    claro = (arr[..., 0] > 235) & (arr[..., 1] > 235) & (arr[..., 2] > 235)
    forma = np.where(claro, 0, al).astype("uint8")
    # recorta o espaço vazio em volta
    ys, xs = np.nonzero(forma > 30)
    if len(ys) == 0:
        return None
    forma = forma[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if (forma > 30).mean() > 0.85:
        return None  # retângulo quase cheio (logo em quadro): ficaria uma placa branca
    branco = Image.new("RGBA", (forma.shape[1], forma.shape[0]), (255, 255, 255, 0))
    branco.putalpha(Image.fromarray(forma, "L"))
    esc = altura / branco.height
    if branco.width * esc > altura * 2:
        esc = altura * 2 / branco.width
    return branco.resize((max(1, round(branco.width * esc)), max(1, round(branco.height * esc))), Image.LANCZOS)


def banner(jogo, saida):
    """Modelo nas cores dos times, escudos com brilho, nomes e logo da competição em branco."""
    import numpy as np
    a, v, s, lado, cor = _modelo()
    esporte = jogo.get("sport") or ""
    l_casa = baixar_img(jogo["home"].get("logo"))
    l_fora = baixar_img(jogo["away"].get("logo"))
    # Cor do time: tabela dos clubes conhecidos > cor oficial da ESPN > cor tirada do escudo
    def cor_time(t, logo, padrao):
        c = cor_do_clube(t.get("name"))
        if c is None and t.get("color"):
            c = rgb(t["color"])
        return c or cor_do_escudo(logo) or rgb(padrao)
    c_casa = cor_time(jogo["home"], l_casa, "#1d3b7a")
    c_fora = cor_time(jogo["away"], l_fora, "#0a6b3a")
    sat = np.full(v.shape, 0.75, np.float32)
    p_casa = _pintar(c_casa, v, sat)
    p_fora = _pintar(c_fora, v, sat)
    lado3, cor3 = lado[..., None], cor[..., None]
    pintado = p_casa * (1 - lado3) + p_fora * lado3
    out = a * (1 - cor3) + pintado * cor3
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype("uint8"), "RGB").convert("RGBA")
    # Escudos com brilho e nomes (fonte grossa com sombra), o visual que o Rafael aprovou
    cy = int(H * .50)
    colar_escudo(img, l_casa, int(W * .22), cy, 210)
    colar_escudo(img, l_fora, int(W * .78), cy, 210)
    dr = ImageDraw.Draw(img)
    f_nome = ImageFont.truetype(FONTE, 44)
    texto_central(dr, jogo["home"]["name"], int(W * .22), int(H * .66), f_nome, 420)
    texto_central(dr, jogo["away"]["name"], int(W * .78), int(H * .66), f_nome, 420)
    # Logo da competição em branco: o recortado das artes do Rafael (logos_comp/) quando existe; senão o da API
    k = chave_arte(jogo.get("league"), esporte, jogo.get("country") or "")
    proprio = os.path.join(AQUI, "logos_comp", k + ".png")
    lb = None
    if k != "padrao" and os.path.exists(proprio):
        lb = Image.open(proprio).convert("RGBA")
        esc = 124 / lb.height
        if lb.width * esc > 200:
            esc = 200 / lb.width
        lb = lb.resize((max(1, round(lb.width * esc)), max(1, round(lb.height * esc))), Image.LANCZOS)
    else:
        liga = baixar_img(jogo.get("leagueLogo"))
        if liga is not None:
            lb = _logo_branco(liga, 116)
    if lb is not None:
        img.alpha_composite(lb, (W - 52 - lb.width, 40))
    img.convert("RGB").save(saida, "JPEG", quality=90, optimize=True, progressive=True)
    return saida


def _banner_antigo(jogo, saida):
    """Estilo das artes do Rafael: o fundo já traz o "X" brilhante no centro; escudos um de cada lado,
    nomes embaixo e o logo do campeonato no canto superior direito (a arte da Premier já tem o leão).
    Área segura do card: horário em cima à esquerda, canais embaixo."""
    t = tema(jogo.get("league"))
    esporte = jogo.get("sport") or ""
    pais = jogo.get("country") or ""
    img = fundo(t, jogo["id"], jogo.get("league"), esporte, pais)
    cy = int(H * .50)
    colar_escudo(img, baixar_img(jogo["home"].get("logo")), int(W * .22), cy, 210)
    colar_escudo(img, baixar_img(jogo["away"].get("logo")), int(W * .78), cy, 210)
    dr = ImageDraw.Draw(img)
    # Artes da competição já trazem o logo e o tema: logo do campeonato só na arte genérica (padrão)
    if arte_da_liga(jogo.get("league"), esporte, pais) is None:
        liga = baixar_img(jogo.get("leagueLogo"))
        if liga is not None:
            r = 56
            cx_l, cy_l = W - 40 - r, 40 + r
            dr.ellipse([cx_l - r, cy_l - r, cx_l + r, cy_l + r], fill=(255, 255, 255, 235))
            esc = 80 / max(liga.width, liga.height)
            liga = liga.resize((max(1, round(liga.width * esc)), max(1, round(liga.height * esc))), Image.LANCZOS)
            img.alpha_composite(liga, (cx_l - liga.width // 2, cy_l - liga.height // 2))
            dr = ImageDraw.Draw(img)
    f_nome = ImageFont.truetype(FONTE, 44)
    texto_central(dr, jogo["home"]["name"], int(W * .22), int(H * .66), f_nome, 420)
    texto_central(dr, jogo["away"]["name"], int(W * .78), int(H * .66), f_nome, 420)
    img.convert("RGB").save(saida, "JPEG", quality=86, optimize=True, progressive=True)
    return saida
