"""
Banners dos jogos importantes: fundo temático do campeonato + escudos + logo do campeonato.
Gerados pelo robô e publicados no GitHub Pages ao lado do jogos.json (banners/<id>.png).
Desenho 100% por código (degradês e formas), sem arte de terceiros além dos escudos/logos da API.
"""
import io
import math
import os
import random
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1280, 640
AQUI = os.path.dirname(os.path.abspath(__file__))
FONTE = os.path.join(AQUI, "fontes", "Roboto-Black.ttf")
FONTE2 = os.path.join(AQUI, "fontes", "Roboto-Bold.ttf")

# tema: (cor de cima, cor de baixo, cor de destaque, desenho)
TEMAS = [
    (("champions league", "uefa champions"), ("#0a1a4a", "#020617", "#7dd3fc", "estrelas")),
    (("intercontinental", "club world cup", "mundial de clubes"), ("#1c1405", "#000000", "#f5c542", "raios")),
    (("libertadores",), ("#14110a", "#000000", "#e5b443", "raios")),
    (("sul-americana", "sudamericana"), ("#0b2545", "#020617", "#f59e0b", "raios")),
    (("premier league",), ("#3d195b", "#12051f", "#00ff85", "faixas")),
    (("copa da liga inglesa", "league cup", "carabao"), ("#0f3d2e", "#03140e", "#34d399", "faixas")),
    (("fa cup",), ("#0b2a5b", "#020617", "#e11d48", "faixas")),
    (("brasileir",), ("#0b5d2a", "#02180b", "#facc15", "losango")),
    (("copa do brasil",), ("#0b3d91", "#02122e", "#facc15", "losango")),
    (("la liga", "copa do rei"), ("#7f1d1d", "#1c0505", "#fbbf24", "faixas")),
    (("serie a", "copa da itália", "coppa italia"), ("#0c4a6e", "#021018", "#38bdf8", "faixas")),
    (("bundesliga",), ("#7f1d1d", "#140303", "#f87171", "faixas")),
    (("europa league",), ("#7c2d12", "#140602", "#fb923c", "estrelas")),
    (("copa do mundo", "world cup"), ("#5b0f0f", "#0a0202", "#facc15", "raios")),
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


def fundo(t, semente):
    cima, baixo, destaque, desenho = t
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
    img = Image.alpha_composite(img.convert("RGBA"), camada)
    # escurece embaixo para os nomes
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    for y in range(H // 2, H):
        ds.line([(0, y), (W, y)], fill=(0, 0, 0, int(170 * (y - H / 2) / (H / 2))))
    return Image.alpha_composite(img, sombra)


def colar_escudo(base, logo, cx, cy, tam):
    if logo is None:
        return
    logo = logo.copy()
    logo.thumbnail((tam, tam), Image.LANCZOS)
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
    dr.text((cx - w / 2 + 2, y + 3), txt, font=fonte, fill=(0, 0, 0, 160))
    dr.text((cx - w / 2, y), txt, font=fonte, fill=(255, 255, 255, 255))


def banner(jogo, saida):
    t = tema(jogo.get("league"))
    img = fundo(t, jogo["id"])
    colar_escudo(img, baixar_img(jogo["home"].get("logo")), int(W * .24), int(H * .42), 250)
    colar_escudo(img, baixar_img(jogo["away"].get("logo")), int(W * .76), int(H * .42), 250)
    liga = baixar_img(jogo.get("leagueLogo"))
    dr = ImageDraw.Draw(img)
    if liga is not None:
        r = 74
        dr.ellipse([W / 2 - r, H * .40 - r, W / 2 + r, H * .40 + r], fill=(255, 255, 255, 235))
        liga.thumbnail((104, 104), Image.LANCZOS)
        img.alpha_composite(liga, (W // 2 - liga.width // 2, int(H * .40) - liga.height // 2))
    dr = ImageDraw.Draw(img)
    f_nome = ImageFont.truetype(FONTE, 46)
    f_liga = ImageFont.truetype(FONTE2, 30)
    texto_central(dr, jogo["home"]["name"], int(W * .24), int(H * .74), f_nome, 470)
    texto_central(dr, jogo["away"]["name"], int(W * .76), int(H * .74), f_nome, 470)
    texto_central(dr, (jogo.get("league") or "").upper(), W // 2, int(H * .07), f_liga, 900)
    vs = ImageFont.truetype(FONTE, 64)
    texto_central(dr, "X", W // 2, int(H * .62), vs, 100)
    img.convert("RGB").save(saida, "PNG", optimize=True)
    return saida
