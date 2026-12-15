"""Carrossel 'Resumo do dia' (1080x1350, ate 10 cartoes): capa, uma noticia por cartao e cartao final."""
from datetime import datetime

from PIL import Image, ImageDraw

from ..util import FUSO, camada, cor, fonte, largura, quebrar, texto_central

W, H = 1080, 1350
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]


def _fundo(c, ondas=True):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        a = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c["fundo"][i] * (1 - a) + c["fundo2"][i] * a) for i in range(3)))
    if ondas:
        for k, r in enumerate([260, 520, 780, 1040]):
            mix = 0.22 - k * 0.04
            cc = tuple(int(c["fundo"][i] + (c["destaque"][i] - c["fundo"][i]) * mix) for i in range(3))
            d.ellipse([140 - r, 170 - r, 140 + r, 170 + r], outline=cc, width=3)
    serra = [(0, H), (0, H - 170), (90, H - 170), (160, H - 260), (380, H - 260), (430, H - 200),
             (540, H - 200), (600, H - 300), (860, H - 300), (910, H - 220), (W, H - 220), (W, H)]
    d.polygon(serra, fill=c.get("serra", c["fundo"]))
    return img


def _pin(d, cx, cy, r, c, furo):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
    d.polygon([(cx - r * .82, cy + r * .45), (cx + r * .82, cy + r * .45), (cx, cy + r * 2.1)], fill=c)
    d.ellipse([cx - r * .42, cy - r * .42, cx + r * .42, cy + r * .42], fill=furo)


def _cabecalho(img, perfil, c, contador=None):
    d = ImageDraw.Draw(img)
    _pin(d, 110, 118, 28, c["destaque"], c["fundo"])
    d.text((160, 86), perfil["nome"].upper(), font=fonte("Black", 46), fill=c["texto"])
    d.text((162, 140), perfil.get("slogan", "").upper(), font=fonte("SemiBold", 22), fill=c["suave"])
    if contador:
        f = fonte("ExtraBold", 30)
        tw = largura(contador, f)
        d.rounded_rectangle([W - 80 - tw - 40, 96, W - 80, 150], radius=27, fill=c["rodape"])
        d.text((W - 80 - tw - 20, 104), contador, font=f, fill=c["suave"])


def _seta(d, c, y=H - 115):
    d.text((W - 300, y), "arraste", font=fonte("SemiBold", 32), fill=c["suave"])
    x0 = W - 150
    d.line([(x0, y + 22), (x0 + 60, y + 22)], fill=c["destaque"], width=7)
    d.polygon([(x0 + 60, y + 6), (x0 + 86, y + 22), (x0 + 60, y + 38)], fill=c["destaque"])


def _data_extenso(dt):
    return f"{DIAS[dt.weekday()]}, {dt.day} de {MESES[dt.month - 1]}"


def gerar(noticias, perfil, pasta, quando=None):
    """noticias: lista de dicts com manchete, frase, categoria, fonte, data. Retorna caminhos dos JPGs."""
    c = {k: cor(v) for k, v in perfil["cores"].items()}
    quando = quando or datetime.now(FUSO)
    pasta.mkdir(parents=True, exist_ok=True)
    noticias = noticias[:8]
    total = len(noticias) + 2
    arquivos = []

    # ---- capa
    img = _fundo(c)
    _cabecalho(img, perfil, c)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([80, 250, 80 + largura("RESUMO DO DIA", fonte("Black", 40)) + 64, 322],
                        radius=36, fill=c["destaque"])
    d.text((112, 263), "RESUMO DO DIA", font=fonte("Black", 40), fill=c["fundo2"])
    txt = _data_extenso(quando).capitalize()
    tam = 84
    while largura(txt, fonte("Black", tam)) > W - 160 and tam > 50:
        tam -= 4
    d.text((80, 350 + (84 - tam) // 2), txt, font=fonte("Black", tam), fill=c["texto"])
    d.text((82, 460), f"{len(noticias)} notícia{'s' if len(noticias) > 1 else ''} de "
                      f"{perfil.get('cidade', '')} que você precisa saber", font=fonte("SemiBold", 34), fill=c["suave"])
    y = 560
    fn = fonte("Bold", 36)
    for i, n in enumerate(noticias[:5], 1):
        ln = quebrar(n["manchete"], fn, W - 260)[:2]
        d.ellipse([80, y + 2, 132, y + 54], fill=c["destaque"])
        texto_central(d, str(i), fonte("Black", 32), y + 8, c["fundo2"], 212)
        for j, l in enumerate(ln):
            d.text((160, y + j * 46), l + ("…" if j == 1 and len(quebrar(n["manchete"], fn, W - 260)) > 2 else ""),
                   font=fn, fill=c["texto"])
        y += 46 * len(ln) + 34
        if y > H - 300:
            break
    _seta(d, c)
    arquivos.append(pasta / "01.jpg")
    img.save(arquivos[-1], "JPEG", quality=93)

    # ---- uma noticia por cartao
    for i, n in enumerate(noticias, 1):
        img = _fundo(c, ondas=False)
        _cabecalho(img, perfil, c, f"{i + 1}/{total}")
        d = ImageDraw.Draw(img)
        cat = categoria(n.get("categoria"))
        fc = fonte("ExtraBold", 34)
        d.rounded_rectangle([80, 250, 80 + largura(cat, fc) + 60, 318], radius=34, fill=c["destaque"])
        d.text((110, 263), cat, font=fc, fill=c["fundo2"])
        lim = 300 if n.get("pontos") else 470
        for tam in range(88, 44, -4):
            fm = fonte("ExtraBold", tam)
            lm = quebrar(n["manchete"], fm, W - 160)
            if len(lm) * tam * 1.15 <= lim:
                break
        y = 360
        for l in lm:
            d.text((80, y), l, font=fm, fill=c["texto"])
            y += int(tam * 1.15)
        if n.get("frase"):
            y += 30
            ff = fonte("Medium", 40)
            lf = quebrar(n["frase"], ff, W - 200)[:2 if n.get("pontos") else 4]
            d.rectangle([80, y + 6, 88, y + 58 * len(lf) - 6], fill=c["destaque"])
            for l in lf:
                d.text((112, y), l, font=ff, fill=c["suave"])
                y += 58
        fpt = fonte("SemiBold", 36)
        y += 24
        for ptxt in (n.get("pontos") or [])[:4]:
            ls = quebrar(ptxt, fpt, W - 230)[:2]
            if y + 50 * len(ls) > H - 330:
                break
            d.ellipse([84, y + 10, 108, y + 34], fill=c["destaque"])
            for l in ls:
                d.text((130, y), l, font=fpt, fill=c["texto"])
                y += 50
            y += 14
        try:
            data = datetime.fromisoformat(n["data"]).astimezone(FUSO).strftime("%d/%m")
        except Exception:
            data = ""
        d.rounded_rectangle([80, H - 300, W - 80, H - 200], radius=26, fill=c["rodape"])
        d.text((112, H - 272), f"Fonte: {n.get('fonte', '')} · {data}"[:50], font=fonte("SemiBold", 32), fill=c["suave"])
        _seta(d, c, H - 150)
        arquivos.append(pasta / f"{i + 1:02d}.jpg")
        img.save(arquivos[-1], "JPEG", quality=93)

    # ---- final
    img = _fundo(c)
    _cabecalho(img, perfil, c, f"{total}/{total}")
    d = ImageDraw.Draw(img)
    texto_central(d, "Gostou do resumo?", fonte("Black", 76), 380, c["texto"], W)
    texto_central(d, "Siga para receber as notícias", fonte("SemiBold", 40), 490, c["suave"], W)
    texto_central(d, f"de {perfil.get('cidade', '')} todos os dias", fonte("SemiBold", 40), 544, c["suave"], W)
    fa = fonte("Black", 64)
    tw = largura(perfil["arroba"], fa)
    d.rounded_rectangle([(W - tw) / 2 - 50, 650, (W + tw) / 2 + 50, 770], radius=60, fill=c["destaque"])
    texto_central(d, perfil["arroba"], fa, 672, c["fundo2"], W)
    texto_central(d, "Viu algo acontecendo? Mande sua pauta no direct.", fonte("Medium", 34), 840, c["texto"], W)
    arquivos.append(pasta / f"{total:02d}.jpg")
    img.save(arquivos[-1], "JPEG", quality=93)
    return arquivos
