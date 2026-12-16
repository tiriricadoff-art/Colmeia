"""
COLMEIA - central que administra varios perfis automaticos, cada um com seu nicho.

Cada perfil e uma "ficha" em perfis/<id>.json. A cada rodada (de hora em hora, pelo
GitHub Actions) a Colmeia confere quais perfis tem horario agora e, para cada um:
busca conteudo -> escreve o roteiro -> narra -> cria a trilha -> gera o video ->
mixa o audio -> publica no Instagram -> guarda o video para o TikTok -> atualiza o painel.

Rodar local em modo teste:  COLMEIA_TESTE=1 FORCAR=1 python colmeia.py
"""
import os
import re
import sys
import traceback
from datetime import timedelta
from pathlib import Path

from nucleo import fontes, painel, publicar, textos, voz
from nucleo.audio import finalizar
from nucleo.modelos import achadinho, carrossel, noticia
from nucleo.musica import gerar_musica
from nucleo.util import RAIZ, agora, git, ler_json, salvar_json, segredos

MODELOS = {"noticia": noticia, "achadinho": achadinho}
SAIDA = RAIZ / "saida"


def carregar_perfis():
    perfis = []
    for p in sorted((RAIZ / "perfis").glob("*.json")):
        f = ler_json(p, None)
        if f:
            f["_arquivo"] = p.name
            perfis.append(f)
    return perfis


def palavras_chave(t):
    return set(re.findall(r"[a-zà-ú0-9]{4,}", t.lower())) - {"itaberaba", "bahia", "para", "com", "cidade"}


def parecida(a, outras):
    pa = palavras_chave(a)
    for o in outras:
        pb = palavras_chave(o)
        if pa and pb and len(pa & pb) / len(pa | pb) >= 0.45:
            return True
    return False


def legenda_final(perfil, item, rot):
    if item["tipo"] == "noticia":
        data = item["data"][8:10] + "/" + item["data"][5:7] + "/" + item["data"][:4]
        return (f"📍 {rot['manchete']}\n\n{rot['legenda']}\n\n📰 Fonte: {item['fonte']} ({data})\n"
                f"Siga {perfil['arroba']} para mais notícias.\n\n{perfil.get('hashtags', '')}")
    return (f"✨ {rot['legenda']}\n\n💰 {textos.reais(item['preco'])} (preço pode mudar a qualquer momento)\n"
            f"🔗 Link na bio do {perfil['arroba']}\n\n"
            f"#publi Link de afiliado: posso receber comissão pelas compras.\n{perfil.get('hashtags', '')}")


def processar(perfil, estado, seg, teste):
    pid = perfil["id"]
    if perfil["tipo"] == "bichos":
        from nucleo import bichos
        SAIDA.mkdir(exist_ok=True)
        capa_dir = RAIZ / "docs" / "thumbs" / pid
        capa_dir.mkdir(parents=True, exist_ok=True)
        for _ in range(perfil.get("max_por_rodada", 1)):
            res = bichos.produzir(perfil, estado, seg, teste, SAIDA, capa_dir)
            res["postar_as"] = perfil.get("postar_as", {}).get(str(agora().hour), "")
            estado.setdefault("posts", []).append(res)
        estado["posts"] = estado["posts"][-200:]
        return
    hist = estado.setdefault("historico", {})
    posts = estado.setdefault("posts", [])
    cfg_f = perfil["fontes"]

    if perfil["tipo"] == "noticias":
        candidatos = fontes.noticias(cfg_f)
    else:
        candidatos = fontes.ofertas(cfg_f, seg)
        # deixa repetir um produto so depois de 21 dias
        limite = (agora() - timedelta(days=21)).isoformat()
        hist = {k: v for k, v in hist.items() if v.get("quando", "9") >= limite or not k.startswith("sp")}
        estado["historico"] = hist
    if teste and not candidatos:
        candidatos = exemplos(perfil)
    novos = [c for c in candidatos if c["id"] not in hist]
    print(f"  {len(candidatos)} encontrado(s), {len(novos)} novo(s)")
    if not novos:
        textos.AVISOS.append(f"Nenhum conteudo novo encontrado agora ({len(candidatos)} ja usados ou filtrados).")

    recentes = [p["titulo"] for p in posts[-40:]]
    feitos = 0
    for item in novos:
        if feitos >= perfil.get("max_por_rodada", 1):
            break
        if item["tipo"] == "noticia" and not item.get("texto"):
            item["texto"] = fontes.texto_completo(item)
            print(f"  texto da materia: {len(item['texto'])} caracteres")
        rot = (textos.roteiro_noticia(item, perfil, seg) if item["tipo"] == "noticia"
               else textos.roteiro_oferta(item, perfil, seg))
        titulo = (rot or {}).get("manchete") or (rot or {}).get("nome") or item["titulo"]
        if not rot or (item["tipo"] == "noticia" and parecida(titulo, recentes)):
            hist[item["id"]] = {"status": "pulado", "quando": agora().isoformat()}
            continue
        try:
            resultado = produzir(perfil, item, rot, seg, teste)
        except Exception as e:
            traceback.print_exc()
            estado.setdefault("erros", []).append({"quando": agora().isoformat(), "msg": str(e)[:300]})
            hist[item["id"]] = {"status": "erro", "quando": agora().isoformat()}
            continue
        hist[item["id"]] = {"status": "postado", "quando": agora().isoformat()}
        posts.append({"titulo": titulo, "quando": agora().isoformat(), **resultado,
                      **({"preco": item["preco"], "link": item["link"], "imagem": item["imagem"]}
                         if item["tipo"] == "oferta" else {"fonte": item["fonte"]})})
        recentes.append(titulo)
        feitos += 1
        if item["tipo"] == "noticia":
            dia = estado.setdefault("dia", {})
            hoje = agora().strftime("%Y-%m-%d")
            for k in list(dia):
                if k != hoje:
                    del dia[k]
            dia.setdefault(hoje, []).append({"manchete": rot["manchete"], "frase": rot.get("frase", ""),
                                             "pontos": rot.get("pontos", [])[:4],
                                             "categoria": rot.get("categoria", ""), "fonte": item["fonte"],
                                             "data": item["data"]})
    estado["posts"] = posts[-200:]
    estado["erros"] = estado.get("erros", [])[-30:]


def produzir(perfil, item, rot, seg, teste):
    pid = perfil["id"]
    SAIDA.mkdir(exist_ok=True)
    nome = f"{agora():%Y%m%d-%H%M}-{pid}-{item['id']}"
    narr = SAIDA / f"{nome}.mp3"
    dur_voz, _ = voz.narrar(rot["narracao"], perfil["voz"], narr) if not os.environ.get("SEM_VOZ") else (None, [])
    if not dur_voz:
        textos.AVISOS.append("A narracao falhou nesta rodada: video saiu so com musica.")
    dur = max(perfil.get("duracao_minima", 10), (dur_voz or 0) + 1.8)
    trilha = SAIDA / f"{nome}.wav"
    gerar_musica(dur + 0.5, trilha, perfil.get("musica", "noticia"), semente=abs(hash(nome)) % 10_000)
    mudo = SAIDA / f"{nome}-mudo.mp4"
    capa_dir = RAIZ / "docs" / "thumbs" / pid
    capa_dir.mkdir(parents=True, exist_ok=True)
    capa = capa_dir / f"{nome}.jpg"
    capa_ms = MODELOS[perfil["modelo"]].render(item, rot, perfil, dur, mudo, capa)
    final = SAIDA / f"{nome}.mp4"
    finalizar(mudo, trilha, narr if dur_voz else None, final)
    for tmp in (mudo, trilha, narr):
        tmp.unlink(missing_ok=True)
    print(f"  video pronto: {final.name} ({dur:.1f}s)")

    res = {"capa": f"thumbs/{pid}/{capa.name}", "video": None, "instagram": None, "status": "teste"}
    legenda = legenda_final(perfil, item, rot)
    token, uid = seg.get(f"IG_TOKEN_{pid.upper()}"), seg.get(f"IG_USER_ID_{pid.upper()}")
    if teste:
        print("  [teste] legenda:\n" + legenda)
        return res
    if token and uid:
        post_id, link = publicar.instagram_reel(final, legenda, token, uid, capa_ms)
        res.update(instagram=link, status="publicado")
        print("  publicado no Instagram:", link)
    else:
        res["status"] = "sem_instagram"
    if perfil.get("tiktok", True):
        res["video"] = publicar.guardar_para_tiktok(final, pid)
        res["legenda_tiktok"] = legenda
    return res


def fazer_carrossel(perfil, estado, seg, teste, forcar_carrossel=False):
    cfg = perfil.get("carrossel") or {}
    hoje = agora().strftime("%Y-%m-%d")
    if not cfg.get("ativo"):
        return
    if not forcar_carrossel and (agora().hour not in cfg.get("horarios", []) or estado.get("carrossel_feito") == hoje):
        return
    noticias = (estado.get("dia") or {}).get(hoje, [])
    minimo = 1 if forcar_carrossel else cfg.get("minimo_noticias", 3)
    if len(noticias) < minimo:
        print(f"  carrossel: so {len(noticias)} noticia(s) hoje, minimo {minimo}. Fica para amanha.")
        textos.AVISOS.append(f"Carrossel nao feito: {len(noticias)} noticia(s) postada(s) hoje (minimo {minimo}).")
        return
    pid = perfil["id"]
    rel = Path("carrosseis") / pid / agora().strftime("%Y-%m-%d-%H%M")
    arquivos = carrossel.gerar(noticias[: cfg.get("maximo_noticias", 8)], perfil, RAIZ / "docs" / rel)
    lista = "\n".join(f"{i}. {n['manchete']}" for i, n in enumerate(noticias[:8], 1))
    fontes_txt = ", ".join(dict.fromkeys(n["fonte"] for n in noticias[:8]))
    legenda = (f"📰 Resumo do dia em {perfil.get('cidade', '')}: {agora():%d/%m}\n\n{lista}\n\n"
               f"Fontes: {fontes_txt}\nArraste para ver cada notícia. Siga {perfil['arroba']}!\n\n"
               f"{perfil.get('hashtags', '')}")
    registro = {"titulo": f"Resumo do dia ({len(noticias)} notícia{'s' if len(noticias) > 1 else ''})", "quando": agora().isoformat(),
                "capa": str(rel / "01.jpg"), "status": "teste", "carrossel": True}
    token, uid = seg.get(f"IG_TOKEN_{pid.upper()}"), seg.get(f"IG_USER_ID_{pid.upper()}")
    if teste:
        print("  [teste] carrossel gerado:", [a.name for a in arquivos])
    elif token and uid and os.environ.get("GITHUB_ACTIONS"):
        git("add", "docs")
        git("commit", "-m", "Carrossel do dia", check=False)
        git("pull", "--rebase", "-X", "theirs", check=False)
        git("push")
        import time
        time.sleep(20)
        repo = os.environ.get("GITHUB_REPOSITORY")
        urls = [f"https://raw.githubusercontent.com/{repo}/main/docs/{rel}/{a.name}" for a in arquivos]
        post_id, link = publicar.instagram_carrossel(urls, legenda, token, uid)
        registro.update(status="publicado", instagram=link)
        print("  carrossel publicado:", link)
    else:
        registro["status"] = "sem_instagram"
    estado.setdefault("posts", []).append(registro)
    estado["carrossel_feito"] = hoje


def exemplos(perfil):
    """Conteudo ficticio so para o modo teste, quando nao ha chaves."""
    from datetime import datetime, timezone
    if perfil["tipo"] == "noticias":
        return [{"id": "teste1", "tipo": "noticia", "titulo": "Prefeitura anuncia reforma da feira livre",
                 "resumo": "Obra começa em janeiro", "fonte": "Jornal de exemplo", "link": "",
                 "data": datetime.now(timezone.utc).isoformat()}]
    return [{"id": "spteste", "tipo": "oferta", "titulo": "Produto de exemplo", "preco": 19.9, "desconto": 50,
             "nota": 4.9, "vendas": 12500, "imagem": "", "link": "https://shopee.com.br", "loja": ""}]


def main():
    teste = bool(os.environ.get("COLMEIA_TESTE"))
    forcar = bool(os.environ.get("FORCAR"))
    so = (os.environ.get("SO_PERFIL") or "").strip().lower().lstrip("@")
    seg = segredos()
    hora = agora().hour
    perfis = carregar_perfis()
    print(f"Colmeia {agora():%d/%m %H:%M} | forcar={forcar} | perfil={so or 'todos'} | "
          f"IA={'Claude' if seg.get('ANTHROPIC_API_KEY') else 'Gemini' if seg.get('GEMINI_API_KEY') else 'nenhuma'}")
    estados = {}
    for p in perfis:
        estado = ler_json(RAIZ / "dados" / f"{p['id']}.json", {})
        estados[p["id"]] = estado
        nomes = {p["id"].lower(), p["nome"].lower(), p["arroba"].lower().lstrip("@")}
        if not p.get("ativo", True):
            print(f"- {p['id']}: pausado")
            continue
        if so and so not in nomes:
            print(f"- {p['id']}: pulado (rodada so para '{so}')")
            continue
        marca_hora = agora().strftime("%Y-%m-%dT%H")
        if not forcar and (hora not in p.get("horarios", []) or estado.get("ultima_rodada") == marca_hora):
            print(f"- {p['id']}: fora do horario ({hora}h)")
            continue
        print(f"\n== {p['nome']} ({p['id']}) ==")
        so_carrossel = bool(os.environ.get("SO_CARROSSEL"))
        estado["ultima_execucao"] = {"quando": agora().isoformat(), "so_carrossel": so_carrossel,
                                     "forcar": forcar, "ia": "Claude" if seg.get("ANTHROPIC_API_KEY")
                                     else "Gemini" if seg.get("GEMINI_API_KEY") else "nenhuma"}
        try:
            if not so_carrossel:
                processar(p, estado, seg, teste)
            fazer_carrossel(p, estado, seg, teste, forcar_carrossel=so_carrossel)
        except Exception as e:
            traceback.print_exc()
            estado.setdefault("erros", []).append({"quando": agora().isoformat(), "msg": str(e)[:300]})
        for aviso in dict.fromkeys(textos.AVISOS):
            estado.setdefault("erros", []).append({"quando": agora().isoformat(), "msg": aviso[:300]})
        textos.AVISOS.clear()
        estado["ultima_rodada"] = marca_hora
        if hora == min(p.get("horarios", [7])) and not teste:
            tk = seg.get(f"IG_TOKEN_{p['id'].upper()}")
            if tk:
                publicar.renovar_token_instagram(tk)
        salvar_json(RAIZ / "dados" / f"{p['id']}.json", estado)

    painel.gerar(perfis, estados, teste)
    if not teste and os.environ.get("GITHUB_ACTIONS"):
        git("add", "dados", "docs")
        if git("diff", "--cached", "--quiet", check=False).returncode != 0:
            git("commit", "-m", f"Colmeia {agora():%d/%m %H:%M}")
            git("pull", "--rebase", "-X", "theirs", check=False)
            git("push")


if __name__ == "__main__":
    sys.exit(main())
