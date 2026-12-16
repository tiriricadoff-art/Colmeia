"""Perfil 'Adivinha o Bicho!': escolhe o animal, escreve pistas, narra, monta o video e guarda para postar."""
import io
import json
import random
import subprocess

from PIL import Image, ImageDraw, ImageFont

from . import publicar, textos, voz
from .modelos import adivinha
from .musica import gerar_musica
from .util import RAIZ, agora, http

# Desenhos: Noto Emoji do Google (licenca Apache 2.0, uso comercial liberado). Codigo do emoji de corpo inteiro.
BICHOS = {
    "zebra": "1f993", "leão": "1f981", "elefante": "1f418", "girafa": "1f992", "macaco": "1f412",
    "panda": "1f43c", "pinguim": "1f427", "tartaruga": "1f422", "jacaré": "1f40a", "polvo": "1f419",
    "baleia": "1f40b", "golfinho": "1f42c", "coruja": "1f989", "tigre": "1f405", "camelo": "1f42b",
    "canguru": "1f998", "coala": "1f428", "flamingo": "1f9a9", "hipopótamo": "1f99b", "rinoceronte": "1f98f",
    "preguiça": "1f9a5", "lontra": "1f9a6", "porco-espinho": "1f994", "abelha": "1f41d", "borboleta": "1f98b",
    "joaninha": "1f41e", "caracol": "1f40c", "tubarão": "1f988", "galinha": "1f414", "vaca": "1f404",
    "porco": "1f416", "ovelha": "1f411", "cavalo": "1f40e", "cachorro": "1f415", "gato": "1f408",
    "coelho": "1f407", "rato": "1f401", "sapo": "1f438", "cobra": "1f40d", "águia": "1f985",
    "papagaio": "1f99c", "pavão": "1f99a", "cisne": "1f9a2", "pato": "1f986", "morcego": "1f987",
    "raposa": "1f98a", "lobo": "1f43a", "urso": "1f43b", "esquilo": "1f43f", "caranguejo": "1f980",
    "baleia-azul": "1f433", "foca": "1f9ad", "mamute": "1f9a3", "dinossauro": "1f995", "tiranossauro": "1f996",
    "lagosta": "1f99e", "formiga": "1f41c", "aranha": "1f577", "minhoca": "1fab1", "castor": "1f9ab",
    "bisão": "1f9ac", "lhama": "1f999", "texugo": "1f9a1", "gorila": "1f98d", "orangotango": "1f9a7",
    "peru": "1f983", "pombo": "1f54a", "dodô": "1f9a4", "água-viva": "1fabc", "baiacu": "1f421",
}

PROMPT = """Voce cria o video infantil "Adivinha o Bicho!" para criancas de 4 a 9 anos, em portugues do Brasil.
O animal de hoje: {bicho}.

Regras:
- Tudo precisa ser VERDADE sobre esse animal e bem estabelecido (nada inventado, nada de hipotese).
- Frases curtas, simples e alegres, faceis para criancas pequenas.
- As pistas vao da mais dificil para a mais facil; nenhuma diz o nome do animal.
- Nada assustador, violento ou triste.

Responda apenas com JSON:
{{"nome_com_artigo": "o nome com artigo, ex: a zebra, o leao (com acentos corretos)",
  "pistas": ["pista 1 em primeira pessoa, ate 40 caracteres", "pista 2, ate 40 caracteres", "pista 3, a mais facil, ate 40 caracteres"],
  "curiosidade": "uma curiosidade verdadeira e surpreendente, ate 100 caracteres"}}"""


PROMPT_DIFICIL = """Voce cria o quiz "Voce Acertaria?" para adolescentes e adultos (13+), em portugues do Brasil.
O animal de hoje: {bicho}.

Regras:
- Tudo precisa ser VERDADE sobre esse animal e bem estabelecido pela ciencia (nada inventado ou exagerado).
- NAO use hipoteses, estudos isolados ou "lendas" populares sem comprovacao. Na duvida, escolha outro fato.
- As pistas sao fatos SURPREENDENTES e pouco conhecidos, da mais dificil para a mais facil; nenhuma diz o nome.
- A ultima pista pode ser mais reconhecivel, mas ainda inteligente.
- Linguagem jovem e direta, sem girias pesadas e sem nada violento ou nojento.

Responda apenas com JSON:
{{"nome_com_artigo": "o nome com artigo, ex: o polvo, a girafa (com acentos)",
  "pistas": ["pista 1, a mais dificil, ate 42 caracteres", "pista 2, ate 42 caracteres", "pista 3, ate 42 caracteres"],
  "curiosidade": "o fato mais chocante e verdadeiro sobre ele, ate 100 caracteres"}}"""


def imagem_bicho(codigo):
    """Baixa o desenho (SVG) e converte em PNG grande; sem internet, usa a fonte de emoji local (teste)."""
    try:
        svg = http(f"https://raw.githubusercontent.com/googlefonts/noto-emoji/main/svg/emoji_u{codigo}.svg",
                   binario=True, timeout=30)
        png = subprocess.run(["rsvg-convert", "-w", "640", "-h", "640", "--keep-aspect-ratio"],
                             input=svg, capture_output=True, check=True).stdout
        return Image.open(io.BytesIO(png)).convert("RGBA")
    except Exception as e:
        print("  desenho via SVG indisponivel, usando fonte local:", str(e)[:100])
    f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), chr(int(codigo, 16)), font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((640, int(640 * im.height / im.width)), Image.LANCZOS)


def caber(im, lado=540):
    im = im.crop(im.getbbox()) if im.getbbox() else im
    k = lado / max(im.size)
    return im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)


def produzir(perfil, estado, seg, teste, pasta_saida, capa_dir):
    usados = set(estado.get("bichos_usados", []))
    livres = [b for b in BICHOS if b not in usados] or list(BICHOS)
    if len(livres) == len(BICHOS):
        estado["bichos_usados"] = []
    bicho = random.Random(agora().isoformat()).choice(livres)
    ep = textos.ia((PROMPT_DIFICIL if perfil.get("nivel") == "dificil" else PROMPT).format(bicho=bicho), seg)
    if not ep or len(ep.get("pistas", [])) < 3 or not ep.get("curiosidade"):
        raise RuntimeError(f"IA nao gerou as pistas para {bicho}")
    ep["pistas"] = [p.strip()[:1].upper() + p.strip()[1:] for p in ep["pistas"]]
    ep["imagem"] = caber(imagem_bicho(BICHOS[bicho]))

    import unicodedata
    slug = unicodedata.normalize("NFKD", bicho).encode("ascii", "ignore").decode()
    nome = f"{agora():%Y%m%d-%H%M}-{perfil['id']}-{slug}"
    fx = perfil.get("falas", {})
    falas = [("titulo", fx.get("titulo", "Adivinha o bicho!")), ("pergunta", fx.get("pergunta", "Que bicho é esse?")),
             ("p1", "Pista um: " + ep["pistas"][0]), ("p2", "Pista dois: " + ep["pistas"][1]),
             ("p3", "Pista três: " + ep["pistas"][2]), ("c3", "Três..."), ("c2", "Dois..."), ("c1", "Um!"),
             ("resposta", f"É {ep['nome_com_artigo']}!"), ("curio", "Você sabia? " + ep["curiosidade"]),
             ("fim", fx.get("fim", "Amanhã tem outro bicho! Qual você acha que vai ser?"))]
    audios = {}
    for chave, txt in falas:
        arq = pasta_saida / f"{nome}-{chave}.mp3"
        d, _ = voz.narrar(txt, perfil["voz"], arq, velocidade=perfil.get("velocidade_voz", "+4%"))
        audios[chave] = (arq, d or 0)

    # linha do tempo a partir da duracao real de cada fala
    t = 0.4
    tl_fala = {"titulo": t}
    t += audios["titulo"][1] + 0.4
    tl_fala["pergunta"] = max(t, 2.2)
    t = tl_fala["pergunta"] + audios["pergunta"][1] + 0.7
    pist = []
    for k in ("p1", "p2", "p3"):
        tl_fala[k] = t
        pist.append(t)
        t += audios[k][1] + 1.0
    cont = t + 0.2
    tl_fala.update(c3=cont, c2=cont + 1.07, c1=cont + 2.14)
    revela = cont + 3.2
    tl_fala["resposta"] = revela + 2.3
    tl_fala["curio"] = tl_fala["resposta"] + audios["resposta"][1] + 0.5
    tl_fala["fim"] = tl_fala["curio"] + audios["curio"][1] + 0.6
    dur = tl_fala["fim"] + audios["fim"][1] + 1.2
    tl = {"sil": tl_fala["pergunta"], "pistas": pist, "contagem": cont, "revela": revela,
          "curio": tl_fala["curio"], "fim": tl_fala["fim"], "dur": dur}

    mudo = pasta_saida / f"{nome}-mudo.mp4"
    capa = capa_dir / f"{nome}.jpg"
    adivinha.render(ep, perfil, tl, mudo, capa)
    trilha = pasta_saida / f"{nome}.wav"
    gerar_musica(dur + 0.5, trilha, perfil.get("musica", "casa"), semente=random.randint(0, 9999))

    final = pasta_saida / f"{nome}.mp4"
    ins, fl = ["-i", str(mudo), "-i", str(trilha)], []
    n = 0
    for chave, (arq, d) in audios.items():
        if d:
            ins += ["-i", str(arq)]
            ms = int(tl_fala[chave] * 1000)
            fl.append(f"[{n + 2}:a]aresample=48000,adelay={ms}|{ms}[v{n}]")
            n += 1
    torc = RAIZ / "assets" / "sons" / "torcida.wav"
    ins += ["-i", str(torc)]
    ms = int((revela - 0.05) * 1000)
    fl.append(f"[{n + 2}:a]aresample=48000,adelay={ms}|{ms},volume=1.7,apad[tor]")
    if n:
        fl.append("".join(f"[v{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,volume=1.6,apad[voz]")
        fl.append("[voz]asplit=2[va][vb]")
        fl.append("[1:a]volume=0.55[m];[m][va]sidechaincompress=threshold=0.015:ratio=9:attack=15:release=400[md];"
                  "[md][vb][tor]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.9:level=disabled[a]")
    else:
        fl.append("[1:a]volume=0.6[m];[m][tor]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.9:level=disabled[a]")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(fl),
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", str(final)], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("mixagem falhou: " + r.stderr[-300:])
    for arq, _ in audios.values():
        arq.unlink(missing_ok=True)
    mudo.unlink(missing_ok=True)
    trilha.unlink(missing_ok=True)

    if perfil.get("nivel") == "dificil":
        legenda = (f"🧠 Você acertaria? Comenta em qual pista você descobriu! 👇\n\n"
                   f"Resposta: {ep['nome_com_artigo']}! {ep['curiosidade']}\n\n"
                   f"Siga {perfil['arroba']} para um desafio novo todo dia.\n{perfil.get('hashtags', '')}")
    else:
        legenda = (f"🐾 Adivinha o bicho! Você acertou antes da contagem? 🎉\n\n"
                   f"Hoje: {ep['nome_com_artigo']}! {ep['curiosidade']}\n\n{perfil.get('hashtags', '')}")
    estado.setdefault("bichos_usados", []).append(bicho)
    res = {"titulo": f"Adivinha o bicho: {bicho}", "quando": agora().isoformat(),
           "capa": f"thumbs/{perfil['id']}/{capa.name}", "status": "teste", "legenda_tiktok": legenda}
    if not teste:
        token = seg.get(f"IG_TOKEN_{perfil['id'].upper()}")
        uid = seg.get(f"IG_USER_ID_{perfil['id'].upper()}")
        if token and uid and perfil.get("instagram", True):
            try:
                abertura = ("🧠 Você acertaria? Conta nos comentários em qual pista você descobriu! 👇"
                            if perfil.get("nivel") == "dificil" else
                            "🐾 Adivinha o bicho! Brinque com seu pequeno: quem acerta antes da contagem? 🎉")
                legenda_ig = (f"{abertura}\n\n"
                              f"Resposta: {ep['nome_com_artigo']}! {ep['curiosidade']}\n\n"
                              f"Siga {perfil['arroba']} para um desafio novo todo dia.\n{perfil.get('hashtags', '')}")
                _, link = publicar.instagram_reel(final, legenda_ig, token, uid, int((tl["sil"] + 1.0) * 1000))
                res.update(instagram=link, status="publicado")
                print("  publicado no Instagram:", link)
            except Exception as e:
                textos.AVISOS.append(f"Instagram falhou: {e}")
        if perfil.get("tiktok", True):
            res["video"] = publicar.guardar_para_tiktok(final, perfil["id"])
            if res["status"] == "teste":
                res["status"] = "pronto_para_postar"
    print(f"  video pronto: {final.name} ({dur:.1f}s)")
    return res
