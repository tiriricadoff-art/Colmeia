"""Trilhas originais geradas por codigo (zero direitos autorais), em estilos por nicho.
Cada video recebe uma variacao diferente (tom e desenho do arpejo) para nao repetir."""
import wave

import numpy as np

SR = 48000

ESTILOS = {
    # bpm, acordes (graus MIDI), timbre do arpejo, intensidade da bateria
    "noticia": {"bpm": 118, "base": 57, "acordes": [(0, 3, 7), (-4, 0, 3), (-9, -5, -2), (-2, 2, 5)],
                "arpejo": "sintetico", "bateria": 1.0, "baixo": "pulsado"},
    "beleza": {"bpm": 104, "base": 60, "acordes": [(0, 4, 7), (-5, -1, 2), (-3, 0, 4), (-7, -3, 0)],
               "arpejo": "brilhante", "bateria": 0.7, "baixo": "suave"},
    "casa": {"bpm": 96, "base": 65, "acordes": [(0, 4, 7), (-5, -1, 2), (-3, 0, 4), (-7, -2, 2)],
             "arpejo": "marimba", "bateria": 0.55, "baixo": "suave"},
    "historia": {"bpm": 90, "base": 57, "acordes": [(0, 3, 7), (-4, 0, 3), (-2, 2, 5), (-5, -2, 2)],
                 "arpejo": "caixinha", "bateria": 0.4, "baixo": "suave"},
}


def hz(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def _env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def _passa_baixa(x, corte):
    a = np.exp(-2 * np.pi * corte / SR)
    try:
        from scipy.signal import lfilter
        return lfilter([1 - a], [1, -a], x)
    except ImportError:  # sem scipy: segue sem filtro
        return x


def _somar(buf, ini, sinal):
    if ini >= len(buf):
        return
    fim = min(len(buf), ini + len(sinal))
    buf[ini:fim] += sinal[: fim - ini]


def _nota(timbre, f, n):
    t = np.arange(n) / SR
    if timbre == "brilhante":
        s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
        return s * _env(n, 0.003, 0.16)
    if timbre == "marimba":
        s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t * 30)
        return s * _env(n, 0.002, 0.22)
    if timbre == "caixinha":
        s = np.sin(2 * np.pi * f * 2 * t) + 0.3 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 12)
        return s * _env(n, 0.002, 0.5)
    s = np.sign(np.sin(2 * np.pi * f * t)) * 0.25 + np.sin(2 * np.pi * f * t)
    return s * _env(n, 0.003, 0.08)


def gerar_musica(dur, destino, estilo="noticia", semente=0):
    cfg = ESTILOS.get(estilo, ESTILOS["noticia"])
    rng = np.random.default_rng(semente)
    transp = int(rng.choice([-3, -2, 0, 2, 3]))
    padrao = [[0, 1, 2, 1], [0, 2, 1, 2], [2, 1, 0, 1], [0, 1, 2, 2]][int(rng.integers(4))]
    beat = 60 / cfg["bpm"]
    N = int((dur + 0.5) * SR)
    L, R = np.zeros(N), np.zeros(N)
    n_beats = int(dur / beat) + 2

    for b in range(n_beats):
        ini = int(b * beat * SR)
        ac = [cfg["base"] + transp + g for g in cfg["acordes"][(b // 4) % 4]]
        dr = cfg["bateria"]
        # bumbo
        n = int(0.4 * SR)
        t = np.arange(n) / SR
        k = np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-t * 35)) / SR) * np.exp(-t * 8) * 0.9 * dr
        if cfg["bpm"] < 100 and b % 2 == 1:
            k *= 0.0  # estilos calmos: bumbo so no 1 e 3
        _somar(L, ini, k)
        _somar(R, ini, k)
        # palma/caixa nos tempos 2 e 4
        if b % 2 == 1:
            n = int(0.22 * SR)
            r = rng.standard_normal(n)
            r = (r - np.convolve(r, np.ones(6) / 6, "same")) * _env(n, 0.001, 0.06) * 0.28 * dr
            _somar(L, ini, r)
            _somar(R, ini + 40, r)
        # chimbal/shaker no contratempo
        meio = ini + int(beat / 2 * SR)
        n = int(0.07 * SR)
        r = rng.standard_normal(n)
        r = (r - np.convolve(r, np.ones(3) / 3, "same")) * _env(n, 0.001, 0.02) * 0.11 * dr
        _somar(L, meio, r * 0.7)
        _somar(R, meio, r)
        # baixo
        partes = 2 if cfg["baixo"] == "pulsado" else 1
        for p in range(partes):
            pi = ini + int(p * beat / partes * SR)
            n = int(beat / partes * SR)
            t = np.arange(n) / SR
            f = hz(ac[0] - 24)
            s = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * _env(n, 0.004, 0.25 if partes == 1 else 0.12)
            _somar(L, pi, s * 0.32)
            _somar(R, pi, s * 0.32)
        # arpejo em semicolcheias, levemente aberto no estereo
        for q in range(4):
            pi = ini + int(q * beat / 4 * SR)
            n = int(0.5 * SR)
            f = hz(ac[padrao[q]] + 12)
            s = _nota(cfg["arpejo"], f, n) * 0.085
            pan = 0.35 if q % 2 else -0.35
            _somar(L, pi, s * (1 - pan))
            _somar(R, pi, s * (1 + pan))

    # pad continuo, filtrado para soar macio
    t = np.arange(N) / SR
    pad = np.zeros(N)
    for b4 in range(0, n_beats, 4):
        ini = int(b4 * beat * SR)
        fim = min(N, int((b4 + 4) * beat * SR))
        if ini >= N:
            break
        ac = [cfg["base"] + transp + g for g in cfg["acordes"][(b4 // 4) % 4]]
        tt = t[ini:fim] - t[ini]
        seg = sum(np.sin(2 * np.pi * hz(n) * tt) + np.sin(2 * np.pi * hz(n) * 1.005 * tt) for n in ac)
        rampa = np.minimum(1, tt / 0.25) * np.minimum(1, (tt[-1] - tt) / 0.25 + 1e-3)
        pad[ini:fim] += seg * rampa * 0.03
    pad = _passa_baixa(pad, 1800)
    L += pad
    R += np.roll(pad, 220)

    # abertura com "whoosh" e final com fade
    n = int(0.7 * SR)
    w = np.convolve(rng.standard_normal(n), np.ones(40) / 40, "same") * np.linspace(0, 1, n) ** 2 * 0.5
    _somar(L, max(0, int(0.0 * SR)), w[::-1] * 0.6)
    _somar(R, 0, w[::-1] * 0.6)
    fo = int(1.0 * SR)
    L[-fo:] *= np.linspace(1, 0, fo)
    R[-fo:] *= np.linspace(1, 0, fo)

    est = np.stack([L, R], 1)
    est = np.tanh(est * 1.1)
    est = est / (np.max(np.abs(est)) + 1e-9) * 0.8
    with wave.open(str(destino), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((est * 32767).astype(np.int16).tobytes())
