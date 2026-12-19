"""Reproduz localmente as condições dos achados ACH-01 a ACH-03 do relatório final.

Executa contra o ambiente isolado de `scripts/ambiente_pentest.py`, com contas
sintéticas. Recusa alvos fora de loopback. Fases:

  limite-antes   envia seis logins com senha incorreta e espera 429 na sexta (ACH-02)
  limite-depois  repete uma tentativa após reiniciar o processo (ACH-02)
  quota-e-jwt    mede ausência de limite em /classify (ACH-01) e examina o JWT (ACH-03)
"""

import argparse
import base64
import json
import statistics
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx

SENHA_INCORRETA = "senha-incorreta"


def login(http, usuario, senha):
    return http.post("/auth/token", data={"username": usuario, "password": senha})


def decodificar_parte(parte):
    return json.loads(base64.urlsafe_b64decode(parte + "=" * (-len(parte) % 4)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("fase", choices=["limite-antes", "limite-depois", "quota-e-jwt"])
    parser.add_argument("--url", default="http://127.0.0.1:18081")
    parser.add_argument("--ambiente", type=Path, help="Caminho para ambiente.json gerado por ambiente_pentest.py (obrigatório em quota-e-jwt)")
    args = parser.parse_args()
    if urlparse(args.url).hostname not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("Use apenas o ambiente local isolado.")
    if args.fase == "quota-e-jwt" and args.ambiente is None:
        parser.error("Informe --ambiente para a fase quota-e-jwt.")
    with httpx.Client(base_url=args.url, timeout=30) as http:
        if args.fase == "limite-antes":
            for numero in range(1, 7):
                print(f"tentativa {numero} (senha incorreta): {login(http, 'alice', SENHA_INCORRETA).status_code}")
        elif args.fase == "limite-depois":
            print(f"sexta tentativa após reiniciar o processo (senha incorreta): {login(http, 'alice', SENHA_INCORRETA).status_code}")
        else:
            contas = json.loads(args.ambiente.read_text())["usuarios"]
            resposta = login(http, "alice", contas["alice"])
            bearer = resposta.json()["access_token"]
            cabecalho, corpo, _ = bearer.split(".")
            print("## ACH-03: conteúdo do JWT emitido (sem a assinatura)")
            print(f"cabeçalho: {decodificar_parte(cabecalho)}")
            print(f"claims: chaves {sorted(decodificar_parte(corpo))} (sem jti, iat ou nbf)")
            print("\n## ACH-03: tempo de resposta de POST /auth/token (2 amostras por caso, dentro do limite de 5 por minuto)")
            tempos = {"usuário inexistente": [], "usuário válido, senha incorreta": []}
            for _ in range(2):
                for nome, usuario in (("usuário inexistente", "usuario-inexistente"), ("usuário válido, senha incorreta", "alice")):
                    inicio = time.perf_counter()
                    status = login(http, usuario, SENHA_INCORRETA).status_code
                    tempos[nome].append((time.perf_counter() - inicio) * 1000)
                    assert status in (401, 429), status
            for nome, valores in tempos.items():
                print(f"{nome}: mediana {statistics.median(valores):.1f} ms ({', '.join(f'{v:.0f}' for v in valores)})")
            print("\n## ACH-01: 60 chamadas seguidas a POST /classify com um único token")
            cabecalhos = {"Authorization": f"Bearer {bearer}"}
            codigos = {}
            inicio = time.perf_counter()
            for _ in range(60):
                status = http.post("/classify", headers=cabecalhos, json={"texto_cliente": "Where is my order?"}).status_code
                codigos[status] = codigos.get(status, 0) + 1
            print(f"códigos: {codigos}; duração {time.perf_counter() - inicio:.2f} s; nenhum 429 indica ausência de quota por usuário")
            print("\n## ACH-01: 60 gravações seguidas em POST /predict com o mesmo token")
            codigos = {}
            for _ in range(60):
                status = http.post("/predict", headers=cabecalhos, json={"texto_cliente": "Mensagem sintetica de carga"}).status_code
                codigos[status] = codigos.get(status, 0) + 1
            print(f"códigos: {codigos}")


if __name__ == "__main__":
    main()
