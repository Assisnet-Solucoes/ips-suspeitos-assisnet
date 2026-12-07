"""Junta botnet-list-manual (equipe) e botnet-list-soc (automacao do SOC) em botnet-list-assisnet.

- Aceita IP ou rede (CIDR), um por linha; linha vazia e linha comecando com # sao ignoradas.
- Linha invalida e ignorada e aparece como aviso no log da Action (a lista final nunca recebe lixo).
- Sem repetidos, em ordem numerica, fim de linha LF sem quebra no final (mesmo formato que a lista sempre teve).
- Se a lista do SOC sumir ou a juncao ficar vazia, falha sem gravar nada.
"""
import ipaddress
import pathlib
import sys

MANUAL = pathlib.Path("botnet-list-manual")
SOC = pathlib.Path("botnet-list-soc")
FINAL = pathlib.Path("botnet-list-assisnet")


def ler(caminho, obrigatorio):
    if not caminho.exists():
        if obrigatorio:
            sys.exit(f"::error::{caminho} nao existe; nada foi gravado.")
        return []
    redes = []
    for n, linha in enumerate(caminho.read_text(encoding="utf-8-sig").splitlines(), 1):
        v = linha.strip()
        if not v or v.startswith("#"):
            continue
        try:
            r = ipaddress.ip_network(v, strict=False)
        except ValueError:
            print(f"::warning file={caminho},line={n}::linha ignorada, nao e IP nem rede: {v!r}")
            continue
        if not r.is_global or r.prefixlen < 16 + (r.version == 6) * 16:
            # IP interno/reservado ou faixa grande demais derrubaria a rede do proprio cliente
            print(f"::warning file={caminho},line={n}::linha ignorada, IP interno/reservado ou faixa grande demais: {v!r}")
            continue
        redes.append(r)
    return redes


manual, soc = ler(MANUAL, False), ler(SOC, True)
todos = set(manual) | set(soc)
if not todos:
    sys.exit("::error::juncao vazia; nada foi gravado.")


def texto(r):
    return str(r.network_address) if r.prefixlen == r.max_prefixlen else str(r)


ordenados = sorted(todos, key=lambda r: (r.version, int(r.network_address), r.prefixlen))
FINAL.write_bytes("\n".join(texto(r) for r in ordenados).encode("ascii"))
print(f"manual={len(manual)} soc={len(soc)} final={len(ordenados)}")
