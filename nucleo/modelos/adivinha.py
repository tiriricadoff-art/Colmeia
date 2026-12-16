"""Modelo 'Adivinha o Bicho!' (1080x1920): silhueta, 3 pistas, contagem, revelacao com confete, curiosidade."""
import math
import random

from PIL import Image, ImageDraw

from ..util import Codificador, back, camada, colar, ease, fonte, quebrar, texto_central

W, H, FPS = 1080, 1920, 30
AZUL, VERDE, AMARELO, ROSA, ROXO, BRANCO, ESCURO = (
    (88, 190, 255), (140, 220, 120), (255, 205, 40), (255, 105, 150), (120, 90, 220), (255, 255, 255), (35, 30, 70))


def _pata(d, cx, cy, r, c):
    d.ellipse([cx - r, cy - r * 0.6, cx + r, cy + r * 0.9], fill=c)
    for dx, dy in ((-0.9, -1.1), (-0.32, -1.55), (0.32, -1.55), (0.9, -1.1)):
        d.ellipse([cx + dx * r - r * .35, cy + dy * r - r * .35, cx + dx * r + r * .35, cy + dy * r + r * .35], fill=c)


def silhueta(img):
    s = Image.new("RGBA", img.size, ESCURO + (255,))
    s.putalpha(img.getchannel("A"))
    return s


def render(ep, perfil, tl, destino, capa):
    """ep: nome_com_artigo, pistas[3], curiosidade, imagem (RGBA ~640px). tl: tempos dos eventos (segundos)."""
    rng = random.Random(ep["nome_com_artigo"])
    real = ep["imagem"]
    sil = silhueta(real)

    tema = perfil.get("tema")
    tx = perfil.get("textos_tela", {})
    fundo = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(fundo)
    for y in range(H):
        a = y / H
        if tema:
            c1, c2 = tema["fundo1"], tema["fundo2"]
            d.line([(0, y), (W, y)], fill=tuple(int(c1[i] * (1 - a) + c2[i] * a) for i in range(3)))
        else:
            d.line([(0, y), (W, y)], fill=(int(120 + 60 * a), int(210 + 25 * a), 255 - int(90 * a)))
    d.ellipse([-300, 1500, 1380, 2600], fill=tuple(tema["morro"]) if tema else VERDE)
    d.ellipse([140, 560, 940, 1360], fill=tuple(tema["circulo"]) if tema else BRANCO)
    bolhas = [(rng.randint(0, W), rng.randint(0, 1500), rng.randint(10, 26)) for _ in range(24)]

    titulo, d = camada(W, 230)
    nome = perfil.get("titulo_tela", "ADIVINHA|O BICHO!").split("|")
    ft = fonte("Black", 92)
    texto_central(d, nome[0], ft, 0, AMARELO, W, stroke_width=10, stroke_fill=ESCURO)
    if len(nome) > 1:
        texto_central(d, nome[1], ft, 104, BRANCO, W, stroke_width=10, stroke_fill=ESCURO)
    if tema:  # versao 13+: pontos de interrogacao no lugar das patinhas
        fq = fonte("Black", 110)
        d.text((70, 40), "?", font=fq, fill=AMARELO, stroke_width=8, stroke_fill=ESCURO)
        d.text((W - 135, 40), "?", font=fq, fill=AMARELO, stroke_width=8, stroke_fill=ESCURO)
    else:
        _pata(d, 110, 120, 34, ROSA)
        _pata(d, W - 110, 120, 34, ROSA)

    pergunta, d = camada(W, 120)
    texto_central(d, tx.get("pergunta", "Que bicho é esse?"), fonte("Black", 70), 10,
                  BRANCO if tema else ESCURO, W, stroke_width=8 if tema else 0, stroke_fill=ESCURO)

    pistas = []
    for i, t in enumerate(ep["pistas"][:3], 1):
        im, d = camada(W, 170)
        d.rounded_rectangle([60, 10, W - 60, 160], radius=40, fill=[ROSA, ROXO, (255, 140, 40)][i - 1])
        d.ellipse([90, 35, 190, 135], fill=BRANCO)
        texto_central(d, str(i), fonte("Black", 64), 42, ESCURO, 280)
        f = fonte("ExtraBold", 46)
        ls = quebrar(t, f, W - 330)[:2]
        if len(ls) == 2 and len(quebrar(t, f, W - 330)) > 2:
            f = fonte("ExtraBold", 40)
            ls = quebrar(t, f, W - 330)[:2]
        for j, l in enumerate(ls):
            d.text((220, 85 - 29 * len(ls) + j * 58), l, font=f, fill=BRANCO)
        pistas.append(im)

    numeros = {}
    for n in (3, 2, 1):
        im, d = camada(420, 420)
        d.ellipse([10, 10, 410, 410], fill=AMARELO, outline=ESCURO, width=14)
        texto_central(d, str(n), fonte("Black", 260), 40, ESCURO, 420)
        numeros[n] = im

    resp_txt = f"É {ep['nome_com_artigo'].upper()}!"
    tam = 130
    while tam > 70 and fonte("Black", tam).getlength(resp_txt) > W - 80:
        tam -= 6
    resposta, d = camada(W, 180)
    texto_central(d, resp_txt, fonte("Black", tam), 10 + (130 - tam) // 2, AMARELO, W, stroke_width=12, stroke_fill=ESCURO)

    curio, d = camada(W, 340)
    d.rounded_rectangle([60, 0, W - 60, 330], radius=44, fill=BRANCO, outline=ESCURO, width=8)
    texto_central(d, "VOCÊ SABIA?", fonte("Black", 46), 30, ROXO, W)
    f = fonte("Bold", 42)
    for j, l in enumerate(quebrar(ep["curiosidade"], f, W - 220)[:4]):
        texto_central(d, l, f, 100 + j * 54, ESCURO, W)

    fim, d = camada(W, 260)
    d.rounded_rectangle([90, 0, W - 90, 250], radius=50, fill=ROXO)
    texto_central(d, tx.get("fim1", "Amanhã tem outro bicho!"), fonte("Black", 58), 40, BRANCO, W)
    fs = fonte("SemiBold", 44)
    sub = tx.get("fim2", "Qual você acha que vai ser?")
    if fs.getlength(sub) > W - 240:
        fs = fonte("SemiBold", 36)
    texto_central(d, sub, fs, 130, (230, 220, 255), W)

    cores = [ROSA, AMARELO, ROXO, (255, 140, 40), (60, 200, 150), AZUL]
    conf = [(rng.randint(0, W), rng.randint(-600, 0), rng.choice(cores), rng.uniform(250, 520), rng.uniform(0, 6.28))
            for _ in range(90)]

    T_SIL, T_P, T_CONT, T_REV, T_CUR, T_FIM, DUR = (tl["sil"], tl["pistas"], tl["contagem"], tl["revela"],
                                                    tl["curio"], tl["fim"], tl["dur"])
    enc = Codificador(destino, W, H, FPS)
    capa_f = int((T_SIL + 1.0) * FPS)
    for i in range(int(DUR * FPS)):
        s = i / FPS
        fr = fundo.copy()
        d = ImageDraw.Draw(fr)
        for (bx, by, br) in bolhas:
            y = (by - s * 40) % 1500
            d.ellipse([bx - br, y - br, bx + br, y + br], fill=BRANCO)
        colar(fr, titulo, W / 2, 330 + 8 * math.sin(s * 3), ease(s / 0.5), max(0.01, back(s / 0.6)))
        revel = s >= T_REV
        img = real if revel else sil
        sc = back((s - T_REV) / 0.5) * 1.05 if revel else back((s - T_SIL) / 0.6)
        if not revel:
            img = img.rotate(2.5 * math.sin(s * 2.2), resample=Image.BICUBIC)
        colar(fr, img, W / 2, 960 + 10 * math.sin(s * 2.6), min(1, max(0, (s - T_SIL) / 0.3)), max(0.01, sc))
        if not revel:
            colar(fr, pergunta, W / 2, 610, ease((s - T_SIL - 0.4) / 0.4))
        for k, (t0, im) in enumerate(zip(T_P, pistas)):
            a = ease((s - t0) / 0.35) * (1 - ease((s - T_CONT + 0.2) / 0.3))
            colar(fr, im, W / 2 + 120 * (1 - ease((s - t0) / 0.35)), 1420 + k * 175, a, max(0.01, back((s - t0) / 0.45)))
        if T_CONT <= s < T_REV:
            n = max(1, 3 - int((s - T_CONT) / 1.07))
            loc = (s - T_CONT) - (3 - n) * 1.07
            colar(fr, numeros[n], W / 2, 1600, 1 - ease((loc - 0.92) / 0.15), max(0.01, back(loc / 0.35)))
        if revel:
            colar(fr, resposta, W / 2, 1430, 1.0, max(0.01, back((s - T_REV) / 0.5)) * (1 + 0.03 * math.sin(s * 6)))
            dt = s - T_REV
            for (cx, cy, cc, vel, fase) in conf:
                y = cy + dt * vel
                if 0 < y < H:
                    x = cx + 30 * math.sin(dt * 3 + fase)
                    w2 = 18 * abs(math.cos(dt * 4 + fase)) + 4
                    d.rectangle([x - w2, y - 10, x + w2, y + 10], fill=cc)
            colar(fr, curio, W / 2, 1745, ease((s - T_CUR) / 0.5) * (1 - ease((s - T_FIM + 0.1) / 0.3)))
            colar(fr, fim, W / 2, 1720, ease((s - T_FIM) / 0.4), max(0.01, back((s - T_FIM) / 0.5)))
        enc.quadro(fr)
        if i == capa_f:
            fr.convert("RGB").resize((540, 960), Image.LANCZOS).save(capa, "JPEG", quality=85)
    enc.fechar()
    return int((T_SIL + 1.0) * 1000)
