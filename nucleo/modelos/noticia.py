"""Modelo de Reel de noticia (1080x1920): cabecalho com radar, manchete palavra por palavra, rodape."""
from datetime import datetime

from PIL import Image, ImageDraw

from ..util import (categoria, FUSO, Codificador, camada, colar, cor, ease, fonte, largura, quebrar)

W, H, FPS = 1080, 1920, 30


def _pin(d, cx, cy, r, c, furo):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
    d.polygon([(cx - r * .82, cy + r * .45), (cx + r * .82, cy + r * .45), (cx, cy + r * 2.1)], fill=c)
    d.ellipse([cx - r * .42, cy - r * .42, cx + r * .42, cy + r * .42], fill=furo)


def render(item, rot, perfil, dur, destino, capa):
    c = {k: cor(v) for k, v in perfil["cores"].items()}
    # fundo (degrade + serras), desenhado em 2x para bordas suaves
    base = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(base)
    for y in range(H):
        a = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c["fundo"][i] * (1 - a) + c["fundo2"][i] * a) for i in range(3)))
    serra, ds = camada(W * 2, 1200)
    pts = [(0, 1200), (0, 600), (220, 600), (360, 280), (800, 280), (920, 480), (1120, 480), (1240, 120),
           (1760, 120), (1880, 400), (W * 2, 400), (W * 2, 1200)]
    ds.polygon(pts, fill=c.get("serra", c["fundo"]) + (255,))
    base.alpha_composite(serra.resize((W, 600), Image.LANCZOS), (0, H - 600))

    cab, d = camada(W, 180)
    _pin(d, 140, 60, 34, c["destaque"], c["fundo"])
    d.text((205, 18), perfil["nome"].upper(), font=fonte("Black", 58), fill=c["texto"])
    d.text((208, 88), perfil.get("slogan", "").upper(), font=fonte("SemiBold", 27), fill=c["suave"])

    cat = categoria(rot.get("categoria"))
    fc = fonte("ExtraBold", 38)
    lw = int(largura(cat, fc))
    pill, d = camada(lw + 72, 78)
    d.rounded_rectangle([0, 0, lw + 71, 77], radius=39, fill=c["destaque"])
    d.text((36, 15), cat, font=fc, fill=c["fundo2"])

    for tam in range(106, 50, -4):
        fm = fonte("ExtraBold", tam)
        linhas = quebrar(rot["manchete"], fm, W - 160)
        if len(linhas) * tam * 1.16 <= 600:
            break
    palavras, y = [], 600
    esp = largura(" ", fm)
    for ln in linhas:
        x = 80
        for p in ln.split():
            pw = largura(p, fm)
            im, d = camada(pw + 12, tam * 1.32)
            d.text((0, 0), p, font=fm, fill=c["texto"])
            palavras.append((im, x + im.width / 2, y + im.height / 2))
            x += pw + esp
        y += int(tam * 1.16)

    fr_ = fonte("Medium", 42)
    rl = quebrar(rot.get("frase", ""), fr_, W - 200)[:3]
    resumo, d = camada(W - 160, max(1, 62 * len(rl) + 10))
    if rl:
        d.rectangle([0, 6, 8, 62 * len(rl) - 6], fill=c["destaque"])
        for i, ln in enumerate(rl):
            d.text((32, i * 62), ln, font=fr_, fill=c["suave"])
    y_resumo = y + 40 + resumo.height / 2

    # "O que voce precisa saber": pontos que entram na segunda metade do video
    pontos_img = []
    pontos = [p for p in (rot.get("pontos") or []) if isinstance(p, str) and p.strip()][:4]
    if pontos:
        tit, d = camada(W, 90)
        ft = fonte("Black", 40)
        tw = largura("O QUE VOCÊ PRECISA SABER", ft)
        d.rounded_rectangle([80, 0, 80 + tw + 64, 78], radius=39, fill=c["destaque"])
        d.text((112, 15), "O QUE VOCÊ PRECISA SABER", font=ft, fill=c["fundo2"])
        fp = fonte("Bold", 50)
        for ptxt in pontos:
            ls = quebrar(ptxt, fp, W - 260)[:3]
            im, d = camada(W, 66 * len(ls) + 30)
            d.ellipse([80, 10, 132, 62], fill=c["destaque"])
            d.line([(93, 37), (103, 48), (120, 25)], fill=c["fundo2"], width=7)
            for j, l in enumerate(ls):
                d.text((160, 2 + j * 66), l, font=fp, fill=c["texto"])
            pontos_img.append(im)

    data = datetime.fromisoformat(item["data"]).astimezone(FUSO).strftime("%d/%m/%Y")
    rod, d = camada(W - 160, 190)
    d.rounded_rectangle([0, 0, W - 161, 189], radius=30, fill=c["rodape"])
    d.text((38, 30), f"Fonte: {item['fonte']} · {data}"[:46], font=fonte("SemiBold", 30), fill=c["suave"])
    d.text((38, 92), "SIGA " + perfil["arroba"], font=fonte("Black", 50), fill=c["destaque"])

    t_rod = max(5.4, dur - 3.2)
    t_troca = max(5.8, dur * 0.42) if pontos_img else None
    enc = Codificador(destino, W, H, FPS)
    melhor = int(min(dur - 0.5, t_rod + 1.2) * 1000)
    for f in range(int(dur * FPS)):
        s = f / FPS
        fr = base.copy()
        d = ImageDraw.Draw(fr)
        for k in range(3):  # ondas de radar
            fase = ((s * 0.55) + k / 3) % 1
            r = 40 + fase * 950
            mix = (1 - fase) * 0.35
            cc = tuple(int(c["fundo"][i] + (c["destaque"][i] - c["fundo"][i]) * mix) for i in range(3))
            d.ellipse([140 - r, 300 - r, 140 + r, 300 + r], outline=cc, width=4)
        a = ease(s / 0.7)
        colar(fr, cab, W / 2, 330 - 40 * (1 - a), a)
        ap = ease((s - 0.9) / 0.35)
        colar(fr, pill, 80 + pill.width / 2, 520, ap, 0.6 + 0.4 * ap)
        some = 1 - ease((s - t_troca) / 0.4) if t_troca else 1
        for i, (im, x, yy) in enumerate(palavras):
            aw = ease((s - 1.3 - i * 0.13) / 0.3)
            colar(fr, im, x, yy + 30 * (1 - aw), aw * some)
        ar = ease((s - 1.6 - len(palavras) * 0.13 - 0.2) / 0.6)
        colar(fr, resumo, W / 2, y_resumo + 20 * (1 - ar), ar * some)
        if t_troca and s >= t_troca:
            colar(fr, tit, W / 2, 640, ease((s - t_troca - 0.3) / 0.4))
            passo = max(0.8, (t_rod - t_troca - 0.8) / len(pontos_img))
            yy = 720
            for k, im in enumerate(pontos_img):
                ap = ease((s - t_troca - 0.7 - k * passo) / 0.4)
                colar(fr, im, W / 2 - 60 * (1 - ap), yy + im.height / 2, ap)
                yy += im.height + 26
        af = ease((s - t_rod) / 0.6)
        colar(fr, rod, W / 2, 1535 + 80 * (1 - af), af)
        enc.quadro(fr)
        if f == int(melhor / 1000 * FPS):
            fr.convert("RGB").resize((540, 960), Image.LANCZOS).save(capa, "JPEG", quality=85)
    enc.fechar()
    return melhor
