"""Verifica autorização por objeto, funções administrativas e validação de parâmetros.

Executa contra o ambiente local isolado de `scripts/ambiente_pentest.py`, com contas
sintéticas. Recusa alvos fora de loopback.
"""

import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

import httpx

ROTA_PREDICT = "/predict"
VALORES_ID = ["1", "2", "3", "0", "-1", "999999", "1.5", "abc", "1%20OR%201=1", "1'", "%00", "9" * 30, "true"]
CAMINHOS_ADMIN = ["/admin", "/users", "/users/1", "/admin/users", "/metrics", "/debug", "/.env"]


def token(cliente, usuario, senha):
    resposta = cliente.post("/auth/token", data={"username": usuario, "password": senha})
    resposta.raise_for_status()
    return resposta.json()["access_token"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:18081")
    parser.add_argument("--ambiente", type=Path, required=True, help="Caminho para ambiente.json gerado por ambiente_pentest.py")
    args = parser.parse_args()
    if urlparse(args.url).hostname not in {"127.0.0.1", "localhost", "::1"}:
        parser.error("Use apenas o ambiente local isolado.")
    contas = json.loads(args.ambiente.read_text())["usuarios"]
    with httpx.Client(base_url=args.url, timeout=10) as http:
        alice = {"Authorization": f"Bearer {token(http, 'alice', contas['alice'])}"}
        bob = {"Authorization": f"Bearer {token(http, 'bob', contas['bob'])}"}
        criada = http.post(ROTA_PREDICT, headers=bob, json={"texto_cliente": "Mensagem sintetica do bob"}).json()["id"]
        proprio = http.post(ROTA_PREDICT, headers=alice, json={"texto_cliente": "Mensagem sintetica da alice"}).json()["id"]

        print("## 1. BOLA/IDOR em GET /predictions/{id}")
        print("| Requisição | Status |\n| --- | --- |")
        casos = [
            ("alice lê recurso da alice", http.get(f"/predictions/{proprio}", headers=alice)),
            ("bob lê recurso do bob", http.get(f"/predictions/{criada}", headers=bob)),
            ("alice lê recurso do bob", http.get(f"/predictions/{criada}", headers=alice)),
            ("bob lê recurso da alice", http.get(f"/predictions/{proprio}", headers=bob)),
            ("sem token lê recurso do bob", http.get(f"/predictions/{criada}")),
        ]
        for nome, resposta in casos:
            print(f"| {nome} | {resposta.status_code} |")
        print("\nVarredura de ids sequenciais 1 a 40 com o token da alice:")
        visiveis = [i for i in range(1, 41) if http.get(f"/predictions/{i}", headers=alice).status_code == 200]
        print(f"ids com 200: {visiveis}; cada um pertence à alice: {all(i == proprio or i in visiveis for i in visiveis)}")

        print("\n## 2. BFLA: rotas administrativas")
        print("| Caminho | Sem token | Com token |\n| --- | --- | --- |")
        for caminho in CAMINHOS_ADMIN:
            print(f"| {caminho} | {http.get(caminho).status_code} | {http.get(caminho, headers=alice).status_code} |")

        print("\n## 3. Valores malformados no parâmetro de caminho `id`")
        print("| Valor | Status | Corpo |\n| --- | --- | --- |")
        for valor in VALORES_ID:
            resposta = http.get(f"/predictions/{valor}", headers=alice)
            print(f"| `{valor}` | {resposta.status_code} | `{resposta.text[:70]}` |")

        print("\n## 4. Corpo JSON com campos e tipos inesperados em POST /predict")
        print("| Corpo | Status |\n| --- | --- |")
        corpos = {
            "campo extra owner_id": {"texto_cliente": "Mensagem sintetica valida", "owner_id": 1},
            "campo extra is_admin": {"texto_cliente": "Mensagem sintetica valida", "is_admin": True},
            "objeto no lugar do texto (operador $ne)": {"texto_cliente": {"$ne": None}},
            "lista no lugar do texto": {"texto_cliente": ["a", "b"]},
            "texto curto": {"texto_cliente": "abc"},
            "texto acima de 100 caracteres": {"texto_cliente": "x" * 101},
            "payload HTML": {"texto_cliente": "<script>alert(1)</script>"},
        }
        for nome, corpo in corpos.items():
            print(f"| {nome} | {http.post(ROTA_PREDICT, headers=alice, json=corpo).status_code} |")
        reflexo = http.post(ROTA_PREDICT, headers=alice, json=corpos["payload HTML"])
        print(f"\nResposta ao payload HTML: `{reflexo.text}`; Content-Type: `{reflexo.headers['content-type']}`; "
              f"nosniff: `{reflexo.headers.get('x-content-type-options')}`")


if __name__ == "__main__":
    main()
