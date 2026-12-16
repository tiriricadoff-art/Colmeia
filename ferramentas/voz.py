"""Gera narracoes pedidas em pedidos/voz/<nome>.json -> pedidos/voz/saida/<nome>/NN.mp3 (vozes neurais gratuitas)."""
import asyncio
import json
from pathlib import Path

import edge_tts

RAIZ = Path(__file__).resolve().parent.parent / "pedidos" / "voz"


async def falar(texto, voz, destino, rate, pitch):
    await edge_tts.Communicate(texto, voz, rate=rate, pitch=pitch).save(str(destino))


for pedido in sorted(RAIZ.glob("*.json")):
    cfg = json.loads(pedido.read_text())
    saida = RAIZ / "saida" / pedido.stem
    if saida.exists():
        continue
    saida.mkdir(parents=True)
    for i, trecho in enumerate(cfg["trechos"], 1):
        destino = saida / f"{i:02d}.mp3"
        item = trecho if isinstance(trecho, dict) else {"texto": trecho}
        for tentativa in range(3):
            try:
                pitch = item.get("pitch", cfg.get("pitch", "+0Hz")) if tentativa < 2 else "+0Hz"
                asyncio.run(falar(item["texto"], item.get("voz", cfg.get("voz", "pt-BR-FranciscaNeural")), destino,
                                  item.get("rate", cfg.get("rate", "+0%")), pitch))
                print("ok", pedido.stem, i)
                break
            except Exception as e:
                print("falhou", pedido.stem, i, tentativa, repr(e))
