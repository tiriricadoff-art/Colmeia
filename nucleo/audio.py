"""Mixagem final: musica abaixa sozinha quando a voz fala (ducking), volume padrao de redes (-14 LUFS)."""
import subprocess


def finalizar(video_mudo, musica_wav, voz_mp3, destino, atraso_voz=0.6):
    if voz_mp3:
        ms = int(atraso_voz * 1000)
        filtro = (f"[2:a]aresample=48000,adelay={ms}|{ms},apad,asplit=2[v1][v2];"
                  "[1:a]volume=0.55[m];"
                  "[m][v1]sidechaincompress=threshold=0.015:ratio=9:attack=15:release=400:makeup=1[md];"
                  "[md][v2]amix=inputs=2:normalize=0:duration=first,"
                  "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]")
        entradas = ["-i", str(video_mudo), "-i", str(musica_wav), "-i", str(voz_mp3)]
    else:
        filtro = "[1:a]loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[a]"
        entradas = ["-i", str(video_mudo), "-i", str(musica_wav)]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *entradas, "-filter_complex", filtro,
           "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
           "-ar", "48000", "-shortest", "-movflags", "+faststart", str(destino)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("Mixagem falhou: " + r.stderr[-400:])
