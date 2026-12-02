"""Espía de stdio: se coloca entre el host y el servidor MCP, reenvía cada línea SIN cambiarla y la guarda.

Uso (lo lanza el host en lugar del servidor):
    python espia.py --salida trazas/mcp_trafico.jsonl -- python servidor_mcp/votoepis_mcp.py
Cada línea del archivo es un JSON: {"t_ms", "direccion": "host->servidor" | "servidor->host", "mensaje": <JSON-RPC>}.
"""
import argparse
import json
import pathlib
import subprocess
import sys
import threading
import time


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--salida", required=True, help="archivo .jsonl donde se guarda el tráfico")
    ap.add_argument("comando", nargs=argparse.REMAINDER, help="-- COMANDO ARGS... del servidor")
    args = ap.parse_args(argv)
    comando = args.comando[1:] if args.comando and args.comando[0] == "--" else args.comando
    if not comando:
        ap.error("falta el comando del servidor (después de --)")

    salida = pathlib.Path(args.salida)
    salida.parent.mkdir(parents=True, exist_ok=True)
    registro, candado, t0 = open(salida, "w", encoding="utf-8"), threading.Lock(), time.perf_counter()

    def anotar(direccion: str, linea: bytes) -> None:
        texto = linea.decode("utf-8", errors="replace").strip()
        try:
            mensaje = json.loads(texto)
        except json.JSONDecodeError:
            mensaje = texto
        with candado:
            registro.write(json.dumps({"t_ms": round((time.perf_counter() - t0) * 1000, 1), "direccion": direccion,
                                       "mensaje": mensaje}, ensure_ascii=False) + "\n")
            registro.flush()

    servidor = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE)   # stderr: heredado

    def servidor_a_host() -> None:
        for linea in servidor.stdout:
            anotar("servidor->host", linea)
            sys.stdout.buffer.write(linea)
            sys.stdout.buffer.flush()

    hilo = threading.Thread(target=servidor_a_host, daemon=True)
    hilo.start()
    for linea in sys.stdin.buffer:                                  # host -> servidor
        anotar("host->servidor", linea)
        servidor.stdin.write(linea)
        servidor.stdin.flush()
    servidor.stdin.close()
    servidor.wait()
    hilo.join(5)
    registro.close()
    return servidor.returncode or 0


if __name__ == "__main__":
    sys.exit(main())
