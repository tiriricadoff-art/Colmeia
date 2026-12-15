"""Modelo de Reel 'Achadinho do dia' (1080x1920) com a foto real do produto e dados reais da oferta."""
import io
import math

from PIL import Image, ImageDraw, ImageFilter, ImageOps

from ..textos import reais
from ..util import (Codificador, back, camada, colar, cor, ease, fonte, http, largura, quebrar,
                    texto_central)

W, H, FPS = 1080, 1920, 30


def _estrela(d, cx, cy, r, c):
    pts = []
    for i in range(8):
        ang = i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=c)


def _milhar(n):
    if n >= 1000:
        v = f"{n / 1000:.1f}".rstrip("0").rstrip(".").replace(".", ",")
        return f"{v} mil"
    return str(n)


def baixar_imagem(url):
    dados = http(url, binario=True, timeout=40)
    return Image.open(io.BytesIO(dados)).convert("RGB")


def foto_exemplo(c):
    """Foto ficticia usada so no modo teste (quando nao ha imagem real do produto)."""
    S = 2
    im = Image.new("RGB", (800 * S, 800 * S), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([280 * S, 250 * S, 520 * S, 740 * S], radius=70 * S, fill=c["claro"], outline=c["destaque"], width=6 * S)
    d.rounded_rectangle([340 * S, 190 * S, 460 * S, 260 * S], radius=14 * S, fill=c["destaque"])
    d.rectangle([385 * S, 100 * S, 415 * S, 195 * S], fill=c["destaque"])
    d.rounded_rectangle([385 * S, 90 * S, 530 * S, 130 * S], radius=18 * S, fill=c["destaque"])
    d.rounded_rectangle([305 * S, 420 * S, 495 * S, 620 * S], radius=22 * S, fill=(255, 255, 255))
    f = fonte("ExtraBold", 34 * S)
    d.text((400 * S - largura("EXEMPLO", f) / 2, 495 * S), "EXEMPLO", font=f, fill=c["escuro"])
    return im.resize((800, 800), Image.LANCZOS)


def render(item, rot, perfil, dur, destino, capa, foto=None):
    c = {k: cor(v) for k, v in perfil["cores"].items()}
    if foto is None:
        foto = baixar_imagem(item["imagem"]) if item.get("imagem") else foto_exemplo(c)

    fundo = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(fundo)
    for y in range(H):
        a = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c["fundo"][i] * (1 - a) + c["fundo2"][i] * a) for i in range(3)))
    brilho = Image.new("RGBA", (W, H), (255, 255, 255, 0))  # fundo branco transparente: sem halo cinza no blur
    db = ImageDraw.Draw(brilho)
    db.ellipse([90, 420, 990, 1320], fill=(255, 255, 255, 90))
    fundo.alpha_composite(brilho.filter(ImageFilter.GaussianBlur(30)))

    # selo
    selo, d = camada(W, 150)
    f = fonte("Black", 64)
    t = perfil.get("selo", "ACHADINHO DO DIA")
    tw = largura(t, f)
    d.rounded_rectangle([(W - tw) / 2 - 50, 20, (W + tw) / 2 + 50, 130], radius=55, fill=c["destaque"])
    texto_central(d, t, f, 37, c["sobre_destaque"], W)
    _estrela(d, (W - tw) / 2 - 92, 75, 30, c["destaque"])
    _estrela(d, (W + tw) / 2 + 92, 75, 30, c["destaque"])

    # cartao com a foto real (quadrado, cantos arredondados, sombra suave)
    L = 720
    ft = ImageOps.pad(foto, (L, L), color=(255, 255, 255), method=Image.LANCZOS)
    mask = Image.new("L", (L * 2, L * 2), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, L * 2 - 1, L * 2 - 1], radius=96, fill=255)
    mask = mask.resize((L, L), Image.LANCZOS)
    cartao = Image.new("RGBA", (L + 120, L + 140), (0, 0, 0, 0))
    sombra = Image.new("RGBA", cartao.size, c["sombra"] + (0,))
    ImageDraw.Draw(sombra).rounded_rectangle([60, 80, 60 + L, 80 + L], radius=48, fill=c["sombra"] + (110,))
    cartao.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(26)))
    borda = Image.new("RGBA", (L + 24, L + 24), (0, 0, 0, 0))
    ImageDraw.Draw(borda).rounded_rectangle([0, 0, L + 23, L + 23], radius=58, fill=(255, 255, 255, 255))
    cartao.alpha_composite(borda, (48, 48))
    ft_rgba = ft.convert("RGBA")
    ft_rgba.putalpha(mask)
    cartao.alpha_composite(ft_rgba, (60, 60))

    # nome
    fn = fonte("ExtraBold", 54)
    ln = quebrar(rot["nome"], fn, W - 160)[:2]
    nome, d = camada(W, 70 * len(ln) + 10)
    for i, l in enumerate(ln):
        texto_central(d, l, fn, i * 70, c["escuro"], W)

    # preco
    por, d = camada(W, 230)
    texto_central(d, "por", fonte("Bold", 46), 0, c["escuro"], W)
    texto_central(d, reais(item["preco"]), fonte("Black", 160), 40, c["destaque"], W,
                  stroke_width=8, stroke_fill=(255, 255, 255))

    carimbo = None
    if item.get("desconto", 0) >= 5:
        carimbo, d = camada(270, 270)
        d.ellipse([12, 12, 258, 258], fill=c["carimbo"])
        texto_central(d, f"-{item['desconto']}%", fonte("Black", 70), 92, c["escuro"], 270)
        carimbo = carimbo.rotate(-14, resample=Image.BICUBIC)

    # destaques com DADOS REAIS da oferta
    fatos = [f"Nota {str(item['nota']).replace('.', ',')} de 5", f"+{_milhar(item['vendas'])} vendidos"]
    if item.get("desconto", 0) >= 5:
        fatos.append(f"{item['desconto']}% off hoje")
    else:
        fatos.append("Link na bio")
    itens = []
    for txt in fatos:
        im, d = camada(W, 90)
        f = fonte("ExtraBold", 46)
        tw = largura(txt, f)
        x0 = (W - tw) / 2 - 50
        d.rounded_rectangle([x0 - 22, 4, (W + tw) / 2 + 32, 84], radius=40, fill=(255, 255, 255, 240))
        d.ellipse([x0, 23, x0 + 42, 65], fill=c["destaque"])
        d.line([(x0 + 10, 44), (x0 + 19, 54), (x0 + 33, 33)], fill=c["sobre_destaque"], width=6)
        d.text((x0 + 62, 17), txt, font=f, fill=c["escuro"])
        itens.append(im)

    cta, d = camada(W, 340)
    d.rounded_rectangle([70, 10, W - 70, 236], radius=42, fill=c["escuro"])
    texto_central(d, "LINK NA BIO", fonte("Black", 86), 36, (255, 255, 255), W)
    texto_central(d, "toque no link do perfil e aproveite", fonte("SemiBold", 38), 150, c["claro"], W)
    texto_central(d, perfil["arroba"] + "  ·  link de afiliado", fonte("SemiBold", 32), 268, c["escuro"], W)

    brilhos = [(150, 640, 26, 0.0), (930, 600, 20, 0.7), (880, 1240, 30, 1.3), (200, 1280, 18, 2.1), (540, 450, 16, 1.7)]
    k = max(1.0, dur / 10.0)  # estica a linha do tempo conforme a narracao

    def T(x):
        return x * k

    enc = Codificador(destino, W, H, FPS)
    melhor = int(T(4.0) * 1000)
    for i in range(int(dur * FPS)):
        s = i / FPS
        fr = fundo.copy()
        dd = ImageDraw.Draw(fr)
        for (bx, by, br, fase) in brilhos:
            kk = (math.sin(s * 3 + fase * 3) + 1) / 2
            _estrela(dd, bx, by, br * (0.45 + 0.55 * kk), (255, 255, 255))
        colar(fr, selo, W / 2, 300 - 60 * (1 - ease(s / 0.5)), ease(s / 0.5))

        a = back((s - 0.25) / 0.7)
        sobe = ease((s - T(4.6)) / 0.5)
        esc = (1.0 - 0.2 * sobe) * (1 + 0.012 * math.sin(s * 2.2))  # leve "respiracao" da foto
        py = 870 + 320 * (1 - a) - 110 * sobe + math.sin(s * 2.0) * 8
        colar(fr, cartao, W / 2, py, min(1, max(0, (s - 0.25) / 0.3)), esc)

        some1 = 1 - ease((s - T(4.4)) / 0.3)
        colar(fr, nome, W / 2, 1345, ease((s - T(1.3)) / 0.4) * some1)
        ap = back((s - T(2.6)) / 0.45)
        colar(fr, por, W / 2, 1560, min(1, max(0, (s - T(2.6)) / 0.2)) * some1, max(0.01, ap))
        if carimbo is not None:
            ac = back((s - T(3.2)) / 0.35)
            colar(fr, carimbo, 875, 610 + 90 * sobe * 0, min(1, max(0, (s - T(3.2)) / 0.15)),
                  max(0.01, ac) * (1 + 0.05 * math.sin(s * 6)))
        some2 = 1 - ease((s - T(7.3)) / 0.3)
        for j, im in enumerate(itens):
            ab = ease((s - T(4.9) - j * 0.4) / 0.35)
            colar(fr, im, W / 2 - 80 * (1 - ab), 1200 + j * 104, ab * some2)
        ac = back((s - T(7.5)) / 0.5)
        pulso = 1 + 0.03 * math.sin(max(0, s - T(7.5) - 0.6) * 7)
        colar(fr, cta, W / 2, 1360, min(1, max(0, (s - T(7.5)) / 0.2)), max(0.01, ac) * pulso)
        enc.quadro(fr)
        if i == int(melhor / 1000 * FPS):
            fr.convert("RGB").resize((540, 960), Image.LANCZOS).save(capa, "JPEG", quality=85)
    enc.fechar()
    return melhor
