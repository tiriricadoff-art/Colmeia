"""Roteiros e legendas escritos por IA: Claude (pago) ou Gemini (gratis), com plano B simples."""
import json

from .util import http

MODELO = "claude-haiku-5-5"


def _json(txt):
    return json.loads(txt[txt.find("{"): txt.rfind("}") + 1])


def _claude(prompt, chave_api, max_tokens=700):
    corpo = json.dumps({"model": MODELO, "max_tokens": max_tokens,
                        "messages": [{"role": "user", "content": prompt}]})
    resp = json.loads(http("https://api.anthropic.com/v1/messages", corpo, {
        "x-api-key": chave_api, "anthropic-version": "2023-06-01",
        "content-type": "application/json"}, timeout=90))
    return _json(resp["content"][0]["text"])


MODELOS_GEMINI = ["gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-flash-lite-latest"]


def _gemini(prompt, chave_api):
    import time
    corpo = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.7}})
    erros = []
    for m in MODELOS_GEMINI:
        for tentativa in range(2):
            try:
                resp = json.loads(http(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                                       corpo, {"x-goog-api-key": chave_api, "content-type": "application/json"}, timeout=90))
                return _json(resp["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e:
                msg = str(e)
                erros.append(f"{m}: {msg[:160]}")
                if "429" in msg and tentativa == 0:  # limite por minuto do plano gratis: espera e tenta de novo
                    time.sleep(35)
                    continue
                break
    raise RuntimeError(" | ".join(erros))


AVISOS = []  # problemas da IA nesta rodada (vao para o painel)


def ia(prompt, seg):
    """Usa o Claude se houver chave; senao o Gemini (tem plano gratuito). Retorna dict ou None."""
    if seg.get("ANTHROPIC_API_KEY"):
        try:
            return _claude(prompt, seg["ANTHROPIC_API_KEY"])
        except Exception as e:
            print("  Claude indisponivel:", e)
            AVISOS.append(f"Claude falhou: {e}")
    if seg.get("GEMINI_API_KEY"):
        try:
            return _gemini(prompt, seg["GEMINI_API_KEY"])
        except Exception as e:
            print("  Gemini indisponivel:", e)
            AVISOS.append(f"Gemini falhou: {e}")
    elif not seg.get("ANTHROPIC_API_KEY"):
        AVISOS.append("Nenhuma chave de IA (GEMINI_API_KEY) encontrada: usando texto simples.")
    return None


def reais(v):
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def reais_falado(v):
    r, c = int(v), int(round((v - int(v)) * 100))
    return f"{r} reais" + (f" e {c} centavos" if c else "")


# ------------------------------------------------------------ noticia
PROMPT_NOTICIA = """Voce e redator do perfil de noticias "{marca}", de {cidade}, no estado da {estado}.
Escreva a noticia abaixo com palavras proprias, em portugues do Brasil, de forma completa e clara.

Regras obrigatorias:
- Use SOMENTE os fatos do material abaixo. Nao invente numeros, nomes, datas, falas ou detalhes.
- Nao copie frases da fonte; reescreva tudo.
- Responda as perguntas que o material permitir: o que aconteceu, quando, onde, quem, como e o que muda para o morador.
- Em casos policiais, nao cite nomes de suspeitos ou vitimas; use "segundo a policia".
- Pule (responda {{"pular": true}}) se nao for noticia sobre {cidade} ({estado}). Cuidado com cidades de
  nome parecido em outros estados (ex.: Nova Itaberaba, em Santa Catarina): nesses casos, pule.
- Pule tambem se for propaganda, sorteio, aniversario, opiniao, boato sem confirmacao ou acusacao sem fonte oficial.

Material (fonte: {fonte}):
Titulo: {titulo}
Resumo: {resumo}
Texto da materia: {texto}

Responda apenas com JSON:
{{"pular": false,
  "categoria": "uma palavra em maiusculas: CIDADE, POLICIA, SAUDE, EDUCACAO, ESPORTE, CULTURA, TEMPO, ECONOMIA ou POLITICA",
  "manchete": "manchete clara e informativa, ate 80 caracteres",
  "frase": "uma frase que complementa a manchete com o dado mais importante, ate 110 caracteres",
  "pontos": ["2 a 4 fatos curtos e concretos do material (data, local, valor, quem pode participar, horario...), ate 80 caracteres cada"],
  "narracao": "texto para locucao em tom de jornal, de 45 a 75 palavras se houver material, contando os principais detalhes; termine com: Siga o {marca}.",
  "legenda": "texto completo para a legenda: 4 a 7 frases curtas com todos os detalhes uteis do material (o que, quando, onde, quem, como participar)"}}"""


def roteiro_noticia(n, perfil, seg):
    r = ia(PROMPT_NOTICIA.format(marca=perfil["nome"], cidade=perfil.get("cidade", ""), estado=perfil.get("estado", ""),
                                 fonte=n["fonte"], titulo=n["titulo"], resumo=n["resumo"][:1500],
                                 texto=(n.get("texto") or "(nao disponivel: use so titulo e resumo, com narracao curta)")[:5000]), seg)
    if r is not None and not isinstance(r.get("pontos", []), list):
        r["pontos"] = []
    if r is not None:
        return None if r.get("pular") else r
    return {"categoria": "CIDADE", "manchete": n["titulo"][:100], "frase": "",
            "narracao": f"{n['titulo']}. Siga o {perfil['nome']}.",
            "legenda": f"{n['titulo']}. Veja os detalhes na fonte original."}


# ------------------------------------------------------------ oferta
PROMPT_OFERTA = """Voce cria videos curtos de achadinhos para o perfil "{marca}" ({nicho}).
Produto da Shopee:
- Nome no anuncio: {titulo}
- Preco agora: {preco}
- Desconto informado pela loja: {desconto}%
- Nota: {nota} de 5 | Vendidos: {vendas}

Regras obrigatorias:
- Use SOMENTE esses dados. Nao invente beneficios, ingredientes, resultados, tamanhos ou promessas.
- Nada de promessa de saude ou estetica ("cura", "elimina", "emagrece", "clareia manchas").
- Tom animado e natural, como uma amiga indicando, sem exagero.
- Se o produto nao combinar com o nicho, responda {{"pular": true}}.

Responda apenas com JSON:
{{"pular": false,
  "nome": "nome curto e limpo do produto, ate 38 caracteres, sem marca de loja",
  "narracao": "locucao de 20 a 32 palavras: diga o que e, o preco ({preco_falado}), cite a nota ou os vendidos e termine com: o link ta na bio.",
  "legenda": "1 a 2 frases animadas sobre o achadinho, sem inventar nada"}}"""


def roteiro_oferta(o, perfil, seg):
    r = ia(PROMPT_OFERTA.format(
        marca=perfil["nome"], nicho=perfil.get("nicho", ""), titulo=o["titulo"],
        preco=reais(o["preco"]), preco_falado=reais_falado(o["preco"]), desconto=o["desconto"],
        nota=o["nota"], vendas=o["vendas"]), seg)
    if r is not None:
        return None if r.get("pular") else r
    nome = o["titulo"][:38]
    return {"nome": nome,
            "narracao": f"Olha esse achadinho: {nome}, por {reais_falado(o['preco'])}, "
                        f"com nota {str(o['nota']).replace('.', ',')}. O link ta na bio.",
            "legenda": f"Achadinho do dia: {nome}!"}
