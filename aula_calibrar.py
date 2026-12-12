#!/usr/bin/python3
"""Calibração rápida: acende uma tecla; você aperta; já acende a próxima. Grava aula_mapa.json {índice: [usage, bit_modificador]}."""
import os, sys, json, time, select
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aula_f108 as a

ARQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aula_mapa.json")
mapa = json.load(open(ARQ)) if os.path.exists(ARQ) else {}
fd = os.open(a.achar(0), os.O_RDONLY | os.O_NONBLOCK)
LIMITE = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0

def ler_evento(timeout):
    r, _, _ = select.select([fd], [], [], timeout)
    if not r: return None
    d = os.read(fd, 64)
    return d if len(d) >= 8 else None

def esperar_aperto(t, k):
    """Mantém a tecla k acesa e devolve (usage, bit) do primeiro aperto, ou None."""
    cor = {k: (254, 254, 254)}
    fim = time.time() + LIMITE; ult = 0; ant_mod = 0
    while time.time() < fim:
        if time.time() - ult > 0.3: t.quadro(cor); ult = time.time()
        d = ler_evento(0.05)
        if not d: continue
        novas = [x for x in d[2:8] if x]
        novo_mod = d[0] & ~ant_mod; ant_mod = d[0]
        if novas: return novas[0], -1
        if novo_mod: return 0, (novo_mod & -novo_mod).bit_length() - 1
    return None

def esperar_soltar(t):
    fim = time.time() + 1.5
    while time.time() < fim:
        d = ler_evento(0.05)
        if d and d[0] == 0 and not any(d[2:8]): return

with a.Teclado() as t:
    try:
        t.modo_personalizado(5)
        lista = [int(x) for x in sys.argv[2:]] or [k for k in a.TECLAS_VALIDAS if str(k) not in mapa]
        print(f"{len(lista)} teclas para calibrar (já confirmadas: {len(mapa)}).", flush=True)
        for n, k in enumerate(lista, 1):
            while select.select([fd], [], [], 0)[0]: os.read(fd, 64)      # limpa eventos antigos
            print(f"[{n}/{len(lista)}] índice {k}: aperte a tecla ACESA", flush=True)
            r = esperar_aperto(t, k)
            if r is None: print("   pulada", flush=True); continue
            mapa[str(k)] = list(r); json.dump(mapa, open(ARQ, "w"))
            esperar_soltar(t)
    finally:
        cor = {k: (0, 0, 255) for k in a.TECLAS_VALIDAS}
        for k in (39, 56, 57, 58, 99, 100, 101, 102, 20, 22): cor[k] = (255, 0, 0)
        t.perfil(cor); t.modo_personalizado(5)
print("pronto:", len(mapa), "teclas mapeadas", flush=True)
