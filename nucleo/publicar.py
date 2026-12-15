"""Publicacao: Instagram (Reels pela API oficial) e guarda do video para o TikTok."""
import json
import subprocess
import time
from pathlib import Path

from .util import RAIZ, http

API = "https://graph.instagram.com/v22.0"


def _aguardar(cid, token, tentativas=72):
    for _ in range(tentativas):
        st = json.loads(http(f"{API}/{cid}?fields=status_code,status&access_token={token}"))
        if st.get("status_code") == "FINISHED":
            return
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram recusou o video: {st}")
        time.sleep(5)
    raise RuntimeError("Instagram demorou demais para processar o video")


def instagram_reel(arquivo, legenda, token, uid, capa_ms=None):
    params = {"media_type": "REELS", "upload_type": "resumable", "caption": legenda,
              "share_to_feed": "true", "access_token": token}
    if capa_ms:
        params["thumb_offset"] = str(capa_ms)
    cid = json.loads(http(f"{API}/{uid}/media", params))["id"]
    dados = Path(arquivo).read_bytes()
    http(f"https://rupload.facebook.com/ig-api-upload/v22.0/{cid}", dados, {
        "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(dados))}, timeout=600)
    _aguardar(cid, token)
    pub = json.loads(http(f"{API}/{uid}/media_publish", {"creation_id": cid, "access_token": token}))
    try:
        link = json.loads(http(f"{API}/{pub['id']}?fields=permalink&access_token={token}")).get("permalink")
    except Exception:
        link = None
    return pub["id"], link


def instagram_carrossel(urls_imagens, legenda, token, uid):
    """Publica um carrossel (2 a 10 imagens ja hospedadas em URLs publicas)."""
    filhos = []
    for url in urls_imagens[:10]:
        cid = json.loads(http(f"{API}/{uid}/media", {
            "image_url": url, "is_carousel_item": "true", "access_token": token}))["id"]
        _aguardar(cid, token)
        filhos.append(cid)
    pai = json.loads(http(f"{API}/{uid}/media", {
        "media_type": "CAROUSEL", "children": ",".join(filhos), "caption": legenda,
        "access_token": token}))["id"]
    _aguardar(pai, token)
    pub = json.loads(http(f"{API}/{uid}/media_publish", {"creation_id": pai, "access_token": token}))
    try:
        link = json.loads(http(f"{API}/{pub['id']}?fields=permalink&access_token={token}")).get("permalink")
    except Exception:
        link = None
    return pub["id"], link


def renovar_token_instagram(token):
    try:
        http("https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token=" + token)
    except Exception as e:
        print("  aviso: nao renovou token:", e)


def guardar_para_tiktok(arquivo, perfil_id, manter=12):
    """Envia o MP4 para a 'Release' videos-<perfil> do GitHub (nao pesa no repositorio).
    De la voce baixa no celular e posta no TikTok. Mantem so os mais recentes."""
    tag = f"videos-{perfil_id}"
    rodar = lambda *a: subprocess.run(["gh", *a], cwd=RAIZ, capture_output=True, text=True)
    if rodar("release", "view", tag).returncode != 0:
        rodar("release", "create", tag, "--title", f"Videos {perfil_id}", "--notes",
              "Videos prontos para postar no TikTok.")
    r = rodar("release", "upload", tag, str(arquivo), "--clobber")
    if r.returncode != 0:
        print("  aviso: nao guardou video para o TikTok:", r.stderr[-200:])
        return None
    lista = rodar("release", "view", tag, "--json", "assets")
    try:
        assets = sorted(json.loads(lista.stdout)["assets"], key=lambda a: a["name"], reverse=True)
        for a in assets[manter:]:
            rodar("release", "delete-asset", tag, a["name"], "-y")
    except Exception:
        pass
    repo = subprocess.run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
                          cwd=RAIZ, capture_output=True, text=True).stdout.strip()
    return f"https://github.com/{repo}/releases/download/{tag}/{Path(arquivo).name}" if repo else None
