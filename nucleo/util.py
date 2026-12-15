"""Ferramentas comuns da Colmeia."""
import json
import os
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
FUSO = timezone(timedelta(hours=-3))
UA = {"User-Agent": "Mozilla/5.0 (Colmeia/1.0)"}
_FONTE = RAIZ / "fonts" / "Montserrat.ttf"
_cache_fontes = {}


def agora():
    return datetime.now(FUSO)


def segredos():
    """Le os Secrets do GitHub (passados como JSON) ou variaveis de ambiente soltas."""
    s = {}
    try:
        s.update(json.loads(os.environ.get("SEGREDOS_JSON") or "{}"))
    except Exception:
        pass
    for k, v in os.environ.items():
        s.setdefault(k, v)
    return {k: v for k, v in s.items() if v}


def http(url, data=None, headers=None, timeout=40, binario=False):
    h = dict(UA)
    h.update(headers or {})
    if isinstance(data, dict):
        data = urllib.parse.urlencode(data).encode()
    elif isinstance(data, str):
        data = data.encode()
    req = urllib.request.Request(url, data=data, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            corpo = r.read()
            return corpo if binario else corpo.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} em {url.split('?')[0]}: {e.read().decode('utf-8', 'replace')[:400]}")


def ler_json(caminho, padrao):
    p = Path(caminho)
    if p.exists():
        try:
            return json.loads(p.read_text())
        except Exception:
            pass
    return padrao


def salvar_json(caminho, dados):
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    Path(caminho).write_text(json.dumps(dados, ensure_ascii=False, indent=1))


def cor(hexa):
    hexa = hexa.lstrip("#")
    return tuple(int(hexa[i:i + 2], 16) for i in (0, 2, 4))


def fonte(peso, tamanho):
    k = (peso, tamanho)
    if k not in _cache_fontes:
        f = ImageFont.truetype(str(_FONTE), tamanho)
        try:
            f.set_variation_by_name(peso)
        except Exception:
            pass
        _cache_fontes[k] = f
    return _cache_fontes[k]


_med = ImageDraw.Draw(Image.new("RGB", (1, 1)))


def largura(txt, f):
    return _med.textlength(txt, font=f)


def quebrar(texto, f, max_larg):
    linhas, atual = [], ""
    for p in texto.split():
        teste = (atual + " " + p).strip()
        if largura(teste, f) <= max_larg or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = p
    if atual:
        linhas.append(atual)
    return linhas


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def back(x, c=1.7):
    x = max(0.0, min(1.0, x))
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def camada(w, h):
    im = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def colar(fr, im, cx, cy, alfa=1.0, escala=1.0):
    """Cola uma camada RGBA centrada em (cx, cy), com transparencia e escala."""
    if alfa <= 0.003 or escala <= 0.01:
        return
    if abs(escala - 1) > 0.002:
        im = im.resize((max(1, int(im.width * escala)), max(1, int(im.height * escala))), Image.BILINEAR)
    if alfa < 0.997:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alfa)))
    fr.alpha_composite(im, (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))))


def texto_central(d, txt, f, y, cor_txt, larg_total, **kw):
    d.text(((larg_total - largura(txt, f)) / 2, y), txt, font=f, fill=cor_txt, **kw)


class Codificador:
    """Recebe quadros RGB e grava MP4 H.264 de alta qualidade (sem audio)."""

    def __init__(self, destino, w=1080, h=1920, fps=30):
        self.p = subprocess.Popen([
            "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destino)], stdin=subprocess.PIPE)

    def quadro(self, img):
        self.p.stdin.write(img.convert("RGB").tobytes())

    def fechar(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise RuntimeError("ffmpeg falhou ao gravar o video")


def git(*args, check=True):
    return subprocess.run(["git", *args], cwd=RAIZ, check=check, capture_output=True, text=True)


ACENTOS = {"EDUCACAO": "EDUCAÇÃO", "SAUDE": "SAÚDE", "POLICIA": "POLÍCIA", "POLITICA": "POLÍTICA"}


def categoria(txt):
    t = (txt or "CIDADE").upper().strip()
    return ACENTOS.get(t, t)[:16]
