"""Narracao com vozes neurais gratuitas (edge-tts). Se falhar, o video sai so com musica."""
import asyncio
import subprocess


async def _falar(texto, voz, destino, velocidade):
    import edge_tts
    try:
        com = edge_tts.Communicate(texto, voz, rate=velocidade, boundary="WordBoundary")
    except TypeError:  # versoes antigas nao tem o parametro boundary
        com = edge_tts.Communicate(texto, voz, rate=velocidade)
    palavras = []
    with open(destino, "wb") as f:
        async for parte in com.stream():
            if parte["type"] == "audio":
                f.write(parte["data"])
            elif parte["type"] == "WordBoundary":
                palavras.append({"txt": parte["text"], "ini": parte["offset"] / 1e7,
                                 "fim": (parte["offset"] + parte["duration"]) / 1e7})
    return palavras


def duracao(arquivo):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(arquivo)], capture_output=True, text=True)
    return float(r.stdout.strip())


def narrar(texto, voz, destino, velocidade="+6%"):
    """Gera o MP3 da narracao. Retorna (duracao_em_segundos, palavras) ou (None, [])."""
    for tentativa in range(3):
        try:
            palavras = asyncio.run(_falar(texto, voz, str(destino), velocidade))
            return duracao(destino), palavras
        except Exception as e:
            print(f"  narracao falhou (tentativa {tentativa + 1}):", e)
    return None, []
