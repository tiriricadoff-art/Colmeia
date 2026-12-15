"""Fontes de conteudo: noticias (Google Noticias) e ofertas (API de afiliados da Shopee)."""
import hashlib
import html
import json
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from .util import http


def chave(texto):
    t = re.sub(r"[^a-z0-9 ]", "", texto.lower())
    return hashlib.sha1(" ".join(t.split()[:12]).encode()).hexdigest()[:12]


def _limpar(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())


# ------------------------------------------------------------ noticias
def noticias(cfg):
    limite = datetime.now(timezone.utc) - timedelta(hours=cfg.get("horas_maximas", 36))
    obrig = [p.lower() for p in cfg.get("palavras_obrigatorias", [])]
    excluir = [p.lower() for p in cfg.get("excluir", [])]
    filtro_busca = " ".join(f'-"{e}"' for e in excluir if " " in e and not e.startswith(("(", "-", "/")))
    vistos, itens = set(), []
    for q in cfg["buscas"]:
        termo = q if " " in q else f'"{q}"'  # palavras soltas (frase exata quase nunca aparece)
        url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(f'{termo} {filtro_busca} when:2d')
               + "&hl=pt-BR&gl=BR&ceid=BR:pt-419")
        try:
            raiz = ET.fromstring(http(url))
        except Exception as e:
            print("  falha na busca", q, e)
            continue
        for it in raiz.iter("item"):
            titulo = (it.findtext("title") or "").strip()
            fonte_nome = (it.findtext("source") or "").strip()
            if fonte_nome and titulo.endswith(" - " + fonte_nome):
                titulo = titulo[: -len(fonte_nome) - 3].strip()
            resumo = _limpar(it.findtext("description"))
            try:
                data = parsedate_to_datetime(it.findtext("pubDate"))
            except Exception:
                continue
            texto = (titulo + " " + resumo + " " + fonte_nome).lower()
            if any(e in texto for e in excluir):
                continue  # ex.: Nova Itaberaba (SC), cidade homonima de outro estado
            if data < limite or (obrig and not any(p in texto for p in obrig)):
                continue
            k = chave(titulo)
            if k in vistos:
                continue
            vistos.add(k)
            src = it.find("source")
            itens.append({"id": k, "tipo": "noticia", "titulo": titulo, "resumo": resumo,
                          "site": (src.get("url") if src is not None else "") or "",
                          "fonte": fonte_nome or "imprensa local", "link": it.findtext("link"),
                          "data": data.isoformat()})
    itens.sort(key=lambda x: x["data"])
    return itens


def _parecido(a, b):
    pa = set(re.findall(r"\w{4,}", a.lower()))
    pb = set(re.findall(r"\w{4,}", b.lower()))
    return len(pa & pb) / max(1, len(pa)) if pa else 0


def texto_completo(item):
    """Busca o texto inteiro da materia no site da fonte (a maioria dos sites locais usa WordPress).
    Devolve texto limpo ou '' se nao encontrar. Nunca copiamos esse texto: ele so alimenta a reescrita."""
    site = (item.get("site") or "").rstrip("/")
    if not site.startswith("http"):
        return ""
    busca = urllib.parse.quote(" ".join(item["titulo"].split()[:8]))
    tentativas = [
        (f"{site}/wp-json/wp/v2/posts?search={busca}&per_page=3&_fields=title,content", "json"),
        (f"{site}/?s={busca}&feed=rss2", "rss"),
    ]
    for url, tipo in tentativas:
        try:
            corpo = http(url, timeout=25)
            if tipo == "json":
                for p in json.loads(corpo):
                    t = _limpar(p["title"]["rendered"])
                    if _parecido(item["titulo"], t) >= 0.5:
                        return _limpar(p["content"]["rendered"])[:6000]
            else:
                raiz = ET.fromstring(corpo)
                ns = {"content": "http://purl.org/rss/1.0/modules/content/"}
                for it in raiz.iter("item"):
                    t = it.findtext("title") or ""
                    if _parecido(item["titulo"], t) >= 0.5:
                        c = it.find("content:encoded", ns)
                        txt = _limpar(c.text if c is not None else it.findtext("description"))
                        if len(txt) > 200:
                            return txt[:6000]
        except Exception as e:
            print(f"  texto completo indisponivel ({tipo}):", str(e)[:120])
    return ""


# ------------------------------------------------------------ ofertas Shopee
SHOPEE_API = "https://open-api.affiliate.shopee.com.br/graphql"
_CAMPOS = ("itemId productName priceMin priceMax priceDiscountRate commissionRate "
           "imageUrl offerLink productLink sales ratingStar shopName")


def _shopee(consulta, app_id, segredo):
    corpo = json.dumps({"query": consulta}, separators=(",", ":"))
    ts = str(int(time.time()))
    assinatura = hashlib.sha256(f"{app_id}{ts}{corpo}{segredo}".encode()).hexdigest()
    resp = json.loads(http(SHOPEE_API, corpo, {
        "Content-Type": "application/json",
        "Authorization": f"SHA256 Credential={app_id}, Timestamp={ts}, Signature={assinatura}"}))
    if resp.get("errors"):
        raise RuntimeError(f"Shopee: {resp['errors']}")
    return resp["data"]


def ofertas(cfg, seg):
    """Busca produtos bem avaliados e muito vendidos para as palavras do nicho."""
    app_id, segredo = seg.get("SHOPEE_APP_ID"), seg.get("SHOPEE_SECRET")
    if not app_id or not segredo:
        print("  sem SHOPEE_APP_ID/SHOPEE_SECRET: pulando ofertas")
        return []
    itens = []
    for palavra in cfg["palavras"]:
        q = (f'{{productOfferV2(keyword: {json.dumps(palavra, ensure_ascii=False)}, sortType: 2, '
             f'page: 1, limit: 30) {{ nodes {{ {_CAMPOS} }} }} }}')
        try:
            nodes = _shopee(q, app_id, segredo)["productOfferV2"]["nodes"]
        except Exception as e:
            print("  falha Shopee", palavra, e)
            continue
        for n in nodes:
            try:
                preco = float(n.get("priceMin") or 0)
                nota = float(n.get("ratingStar") or 0)
                vendas = int(n.get("sales") or 0)
                desconto = int(n.get("priceDiscountRate") or 0)
            except (TypeError, ValueError):
                continue
            if (preco <= 0 or preco > cfg.get("preco_maximo", 150) or nota < cfg.get("nota_minima", 4.7)
                    or vendas < cfg.get("vendas_minimas", 100) or not n.get("imageUrl") or not n.get("offerLink")):
                continue
            itens.append({"id": "sp" + str(n["itemId"]), "tipo": "oferta", "titulo": n["productName"],
                          "preco": preco, "desconto": desconto, "nota": nota, "vendas": vendas,
                          "imagem": n["imageUrl"], "link": n["offerLink"], "loja": n.get("shopName", ""),
                          "palavra": palavra, "comissao": n.get("commissionRate")})
    # melhores primeiro: desconto e vendas
    itens.sort(key=lambda x: (x["desconto"] >= cfg.get("desconto_minimo", 15), x["vendas"]), reverse=True)
    return itens
