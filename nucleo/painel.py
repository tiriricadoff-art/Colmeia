"""Gera o painel da Colmeia (docs/index.html) e a pagina de 'link na bio' de cada perfil de ofertas.
Tudo estatico: o GitHub Pages publica a pasta docs/ de graca."""
import html
import json
import os
from datetime import datetime, timedelta

from .textos import reais
from .util import FUSO, RAIZ, agora

E = html.escape

CSS_PAINEL = """
:root{--mel:#F5B400;--mel2:#FFD45C;--fundo:#14110A;--cartao:#211C12;--linha:#3A311E;--txt:#F7F1E3;--suave:#B9AE95;--ok:#5BD08A;--erro:#FF6B6B}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--fundo);color:var(--txt)}
header{padding:28px 20px 18px;background:radial-gradient(120% 140% at 0% 0%,#3B2D08 0%,var(--fundo) 60%)}
h1{margin:0;font-size:30px;letter-spacing:-.5px}h1 span{color:var(--mel)}
.sub{color:var(--suave);font-size:14px;margin-top:6px}
.selo{display:inline-block;margin-top:10px;padding:4px 10px;border-radius:99px;background:#3a2a00;color:var(--mel2);font-size:12px;font-weight:700}
main{padding:8px 14px 40px;max-width:760px;margin:auto}
.resumo{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:6px 0 18px}
.num{background:var(--cartao);border:1px solid var(--linha);border-radius:16px;padding:14px}
.num b{display:block;font-size:26px;color:var(--mel)}.num small{color:var(--suave);font-size:12px}
.perfil{background:var(--cartao);border:1px solid var(--linha);border-radius:22px;padding:18px;margin-bottom:16px}
.topo{display:flex;align-items:center;gap:12px}
.hex{width:46px;height:52px;clip-path:polygon(50% 0,100% 25%,100% 75%,50% 100%,0 75%,0 25%);display:grid;place-items:center;font-weight:800;color:#111;flex:none}
.nome{font-weight:800;font-size:18px}.arroba{color:var(--suave);font-size:13px}
.estado{margin-left:auto;font-size:12px;font-weight:700;padding:5px 10px;border-radius:99px}
.on{background:#123a22;color:var(--ok)}.off{background:#3a1a1a;color:var(--erro)}
.stats{display:flex;gap:16px;margin:14px 0 4px;color:var(--suave);font-size:13px}.stats b{color:var(--txt)}
.grade{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:12px}
.grade a{position:relative;display:block;aspect-ratio:9/16;border-radius:12px;overflow:hidden;background:#000}
.grade img{width:100%;height:100%;object-fit:cover}
.grade em{color:#fff;position:absolute;left:6px;bottom:6px;font-style:normal;font-size:10px;background:#000a;padding:2px 6px;border-radius:6px}
details{margin-top:12px;border-top:1px solid var(--linha);padding-top:10px}summary{cursor:pointer;font-weight:700;font-size:14px}
.tk{display:flex;align-items:center;gap:8px;margin:10px 0;font-size:13px}.tk span{flex:1;color:var(--suave)}
.btn{display:inline-block;padding:9px 13px;border-radius:12px;background:var(--mel);color:#1a1200;font-weight:800;font-size:13px;text-decoration:none;border:0;cursor:pointer}
.btn.sec{background:transparent;color:var(--txt);border:1px solid var(--linha)}
.acoes{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.erro{color:var(--erro);font-size:12px;margin:6px 0}.vazio{color:var(--suave);font-size:13px;margin-top:10px}
"""


def _repo():
    return os.environ.get("GITHUB_REPOSITORY", "")


def _quando(iso):
    try:
        d = datetime.fromisoformat(iso).astimezone(FUSO)
        return d.strftime("%d/%m %H:%M")
    except Exception:
        return ""


def _contar(posts, dias):
    lim = agora() - timedelta(days=dias)
    return sum(1 for p in posts if datetime.fromisoformat(p["quando"]) >= lim)


def gerar(perfis, estados, teste=False):
    docs = RAIZ / "docs"
    docs.mkdir(exist_ok=True)
    repo = _repo()
    total_hoje = sum(_contar(estados.get(p["id"], {}).get("posts", []), 1) for p in perfis)
    total_semana = sum(_contar(estados.get(p["id"], {}).get("posts", []), 7) for p in perfis)
    ativos = sum(1 for p in perfis if p.get("ativo", True))

    cartoes = []
    for p in perfis:
        est = estados.get(p["id"], {})
        posts = est.get("posts", [])
        cor_d = p["cores"]["destaque"]
        ativo = p.get("ativo", True)
        grade = "".join(
            f'<a href="{E(x.get("instagram") or "#")}" target="_blank"><img loading="lazy" src="{E(x["capa"])}" alt="">'
            f'<em>{_quando(x["quando"])}</em></a>' for x in reversed(posts[-6:]) if x.get("capa"))
        videos = [x for x in reversed(posts) if x.get("video")][:5]
        tk = "".join(
            f'<div class="tk"><span>{E(x["titulo"][:60])}{(" · postar às " + E(x["postar_as"])) if x.get("postar_as") else ""}</span>'
            f'<a class="btn sec" href="{E(x["video"])}">Baixar</a>'
            f'<button class="btn" onclick=\'copiar({json.dumps(x.get("legenda_tiktok", ""))})\'>Copiar legenda</button></div>'
            for x in videos) or '<div class="vazio">Nenhum vídeo guardado ainda.</div>'
        erros = "".join(f'<div class="erro">{_quando(e["quando"])} · {E(e["msg"][:160])}</div>'
                        for e in reversed(est.get("erros", [])[-5:]))
        horarios = ", ".join(f"{h}h" for h in p.get("horarios", []))
        acoes = [f'<a class="btn" target="_blank" href="https://instagram.com/{E(p["arroba"].lstrip("@"))}">Abrir perfil</a>']
        if p["tipo"] == "ofertas":
            acoes.append(f'<a class="btn sec" href="{E(p["id"])}/">Página da bio</a>')
        if repo:
            acoes.append(f'<a class="btn sec" target="_blank" href="https://github.com/{E(repo)}/edit/main/perfis/{E(p["_arquivo"])}">'
                         f'{"Pausar / editar ficha" if ativo else "Reativar / editar ficha"}</a>')
        cartoes.append(f"""
<section class="perfil">
 <div class="topo"><div class="hex" style="background:{E(cor_d)}">{E(p['nome'][:1])}</div>
  <div><div class="nome">{E(p['nome'])}</div><div class="arroba">{E(p['arroba'])} · {E(p.get('nicho',''))}</div></div>
  <div class="estado {'on' if ativo else 'off'}">{'ATIVO' if ativo else 'PAUSADO'}</div></div>
 <div class="stats"><div><b>{_contar(posts, 1)}</b> hoje</div><div><b>{_contar(posts, 7)}</b> na semana</div><div><b>{len(posts)}</b> no total</div></div>
 <div class="arroba">Horários: {E(horarios)} · última rodada: {E(est.get('ultima_rodada','—').replace('T',' ') + ('h' if est.get('ultima_rodada') else ''))}</div>
 {f'<div class="grade">{grade}</div>' if grade else '<div class="vazio">Ainda sem posts.</div>'}
 <details><summary>Vídeos para o TikTok</summary>{tk}</details>
 {f'<details open><summary>Erros recentes</summary>{erros}</details>' if erros else ''}
 <div class="acoes">{''.join(acoes)}</div>
</section>""")

    pagina = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Colmeia</title>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🐝</text></svg>">
<style>{CSS_PAINEL}</style></head><body>
<header><h1>🐝 <span>Colmeia</span></h1>
<div class="sub">Atualizado em {agora():%d/%m/%Y às %H:%M}</div>
{'<div class="selo">MODO TESTE: nada foi publicado</div>' if teste else ''}</header>
<main>
<div class="resumo"><div class="num"><b>{ativos}</b><small>perfis ativos</small></div>
<div class="num"><b>{total_hoje}</b><small>posts hoje</small></div>
<div class="num"><b>{total_semana}</b><small>posts na semana</small></div></div>
{''.join(cartoes)}
</main>
<script>function copiar(t){{navigator.clipboard.writeText(t).then(()=>alert('Legenda copiada!'))}}</script>
</body></html>"""
    (docs / "index.html").write_text(pagina)
    (docs / ".nojekyll").write_text("")

    for p in perfis:
        if p["tipo"] == "ofertas":
            _pagina_bio(p, estados.get(p["id"], {}), docs / p["id"])


def _pagina_bio(p, est, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    c = p["cores"]
    ofertas = [x for x in reversed(est.get("posts", [])) if x.get("link")][:24]
    itens = "".join(f"""
<a class="item" href="{E(x['link'])}" target="_blank" rel="nofollow sponsored noopener">
 <img loading="lazy" src="{E(x.get('imagem') or '../' + x.get('capa', ''))}" alt="">
 <div><div class="n">{E(x['titulo'])}</div><div class="p">{E(reais(x['preco']))}</div>
 <div class="d">postado em {_quando(x['quando'])}</div></div><span class="ir">Ver oferta ›</span></a>"""
                    for x in ofertas) or '<p class="vazio">As ofertas aparecem aqui assim que forem postadas.</p>'
    html_bio = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{E(p['nome'])}: ofertas</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
background:linear-gradient(180deg,{c['fundo']} 0%,{c['fundo2']} 100%);min-height:100vh;color:{c['escuro']}}}
header{{text-align:center;padding:34px 18px 14px}}
.av{{width:84px;height:84px;border-radius:50%;margin:auto;background:{c['destaque']};display:grid;place-items:center;
font-size:38px;font-weight:900;color:{c['sobre_destaque']};box-shadow:0 8px 24px #0002}}
h1{{margin:12px 0 2px;font-size:24px}}.s{{opacity:.75;font-size:14px}}
main{{max-width:560px;margin:auto;padding:8px 14px 30px}}
.item{{display:flex;align-items:center;gap:12px;background:#fff;border-radius:20px;padding:10px;margin:10px 0;
text-decoration:none;color:inherit;box-shadow:0 6px 18px #0000000f}}
.item img{{width:84px;height:84px;object-fit:cover;border-radius:14px;flex:none}}
.item>div{{flex:1;min-width:0}}.n{{font-weight:700;font-size:15px;line-height:1.25}}
.p{{font-weight:900;font-size:19px;color:{c['destaque']};margin-top:4px}}.d{{font-size:11px;opacity:.6}}
.ir{{font-weight:800;font-size:13px;color:{c['destaque']};white-space:nowrap}}
footer{{text-align:center;font-size:12px;opacity:.7;padding:0 20px 30px;max-width:520px;margin:auto}}.vazio{{text-align:center}}
</style></head><body>
<header><div class="av">{E(p['nome'][:1])}</div><h1>{E(p['nome'])}</h1><div class="s">{E(p.get('slogan',''))}</div></header>
<main>{itens}</main>
<footer>Links de afiliado: posso receber comissão pelas compras, sem custo extra para você.
Preços e estoque podem mudar; confira na loja antes de comprar.</footer>
</body></html>"""
    (pasta / "index.html").write_text(html_bio)
