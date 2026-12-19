"""Monta o zip da entrega do Assessment e recusa qualquer arquivo de uso privado.

Inclui os arquivos que o Git considera parte do projeto (versionados ou novos e não
ignorados, respeitando `.gitignore` e `.git/info/exclude`) e o PDF indicado em `--pdf`.
Antes de gravar, confere nomes e conteúdo de texto contra uma lista de bloqueio. Depois
de gravar, reabre o zip e repete a conferência. Não altera o estado do repositório.

Exemplo:
    venv/bin/python scripts/empacotar_entrega.py --pdf caminho/nome_sobrenome_PB.PDF \
        --saida ../nome_sobrenome_PB.zip
    venv/bin/python scripts/empacotar_entrega.py --listar
"""

import argparse
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import unquote

RAIZ = Path(__file__).resolve().parents[1]
PDF_VALIDO = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)+_PB\.pdf$", re.IGNORECASE)

# Termos montados por partes para que este arquivo não contenha os próprios termos bloqueados.
TERMOS = [
    "enun" + "ciado",
    "AGENTS" + ".md",
    "AGENTS" + ".override.md",
    "SKILL" + ".md",
    ".local" + "-instructions",
    "E-ComShield-" + "roteiro",
    "analise_" + "professor",
    "docs/" + "pdf/",
]
PADRAO_CONTEUDO = re.compile("|".join(re.escape(termo) for termo in TERMOS), re.IGNORECASE)
PARTES_PROIBIDAS = ["venv", ".git", ".local" + "-instructions", ".pytest_cache", "__pycache__", "node_modules"]
PREFIXOS_PROIBIDOS = ["docs/" + "pdf/"]
NOMES_PROIBIDOS = ["AGENTS" + ".md", "SKILL" + ".md", ".env"]
SUFIXOS_PROIBIDOS = [".zip", ".db", ".sqlite", ".sqlite3", ".pyc"]
TERMOS_NO_NOME = ["enun" + "ciado", "roteiro", "analise_" + "professor", "private", "privado"]
SUFIXOS_TEXTO = {".md", ".py", ".txt", ".json", ".yml", ".yaml", ".csv", ".html", ".ipynb", ".toml", ".cfg", ".mmd", ".svg"}


def motivo_nome(caminho):
    texto = caminho.replace("\\", "/")
    partes = texto.split("/")
    nome = partes[-1]
    if texto != caminho or ":" in texto or any(parte in {"", ".", ".."} for parte in partes):
        return "caminho inválido"
    if any(parte in PARTES_PROIBIDAS for parte in partes):
        return "diretório proibido"
    if any(texto.startswith(prefixo) for prefixo in PREFIXOS_PROIBIDOS):
        return "diretório proibido"
    if nome in NOMES_PROIBIDOS or (nome.startswith(".env") and nome != ".env.example"):
        return "arquivo de configuração ou instrução privada"
    if any(nome.lower().endswith(sufixo) for sufixo in SUFIXOS_PROIBIDOS):
        return "extensão proibida"
    if any(termo in nome.lower() for termo in TERMOS_NO_NOME):
        return "nome com termo proibido"
    return None


def motivo_conteudo(caminho, dados):
    if Path(caminho).suffix.lower() not in SUFIXOS_TEXTO:
        return None
    achado = PADRAO_CONTEUDO.search(dados.decode("utf-8", errors="ignore"))
    return f"conteúdo cita '{achado.group(0)}'" if achado else None


def listar_arquivos():
    saida = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=RAIZ, check=True, capture_output=True,
    ).stdout
    return sorted({item.decode() for item in saida.split(b"\0") if item})


def caminhos_excluidos_localmente():
    regra = subprocess.run(
        ["git", "rev-parse", "--git-path", "info/exclude"],
        cwd=RAIZ, check=True, capture_output=True, text=True,
    ).stdout.strip()
    if not (RAIZ / regra).is_file():
        return set()
    resultado = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--ignored", f"--exclude-from={regra}"],
        cwd=RAIZ, check=True, capture_output=True,
    )
    return {caminho.decode() for caminho in resultado.stdout.split(b"\0") if caminho}


def ler_arquivos():
    arquivos = listar_arquivos()
    excluidos = caminhos_excluidos_localmente()
    entradas = {}
    problemas = []
    for caminho in arquivos:
        origem = RAIZ / caminho
        motivo = motivo_nome(caminho)
        if caminho in excluidos:
            motivo = "arquivo excluído pelas regras locais"
        if motivo:
            problemas.append(f"{caminho}: {motivo}")
        elif origem.is_symlink() or origem.resolve() != origem:
            problemas.append(f"{caminho}: links simbólicos são proibidos")
        elif origem.is_file():
            entradas[caminho] = origem.read_bytes()
        else:
            problemas.append(f"{caminho}: arquivo indisponível")
    return entradas, problemas


def conferir(entradas):
    """entradas: iterável de (caminho_no_zip, bytes). Retorna lista de problemas."""
    problemas = []
    for caminho, dados in entradas:
        for motivo in (motivo_nome(caminho), motivo_conteudo(caminho, dados)):
            if motivo:
                problemas.append(f"{caminho}: {motivo}")
    return problemas


def conteudo_do_pdf(dados):
    import pymupdf

    if not dados.startswith(b"%PDF-"):
        raise ValueError("o arquivo não tem um cabeçalho PDF válido")
    with pymupdf.open(stream=dados, filetype="pdf") as documento:
        if not documento.is_pdf or documento.needs_pass:
            raise ValueError("o PDF é inválido ou protegido por senha")
        if documento.embfile_count():
            raise ValueError("o PDF contém arquivos anexados")
        textos = []
        vinculos = []
        for pagina in documento:
            if any(anotacao.type[0] == pymupdf.PDF_ANNOT_FILE_ATTACHMENT for anotacao in pagina.annots()):
                raise ValueError("o PDF contém arquivos anexados")
            textos.append(pagina.get_text())
            for link in pagina.get_links():
                uri = link.get("uri", "")
                if link["kind"] != pymupdf.LINK_GOTO and not uri.startswith(("https://", "http://")):
                    raise ValueError("o PDF contém um vínculo externo a arquivo")
                vinculos.append(unquote(uri))
        if not any(texto.strip() for texto in textos):
            raise ValueError("o texto do PDF está vazio ou não pôde ser extraído")
        metadados = [valor for valor in documento.metadata.values() if valor]
        return "\n".join(textos + vinculos + metadados)


def conferir_pdf(pdf, parser):
    if pdf.is_symlink() or not pdf.is_file():
        parser.error(f"PDF não encontrado: {pdf}")
    if not PDF_VALIDO.fullmatch(pdf.name):
        parser.error("O PDF deve se chamar nome_sobrenome_PB.PDF")

    dados = pdf.read_bytes()
    try:
        extraido = conteudo_do_pdf(dados)
    except ImportError:
        return dados, ["instale PyMuPDF para conferir o PDF antes de empacotar"]
    except (RuntimeError, ValueError) as erro:
        return dados, [f"{pdf.name}: {erro}"]

    achado = PADRAO_CONTEUDO.search(extraido)
    problemas = [f"{pdf.name}: texto do PDF cita '{achado.group(0)}'"] if achado else []
    return dados, problemas


def gravar_zip(saida, entradas):
    with tempfile.NamedTemporaryFile(dir=saida.parent, delete=False) as temporario:
        caminho_temporario = Path(temporario.name)
    try:
        with zipfile.ZipFile(caminho_temporario, "w", zipfile.ZIP_DEFLATED) as pacote:
            for caminho, dados in entradas.items():
                pacote.writestr(caminho, dados)
        with zipfile.ZipFile(caminho_temporario) as pacote:
            if len(pacote.namelist()) != len(entradas) or any(
                pacote.read(caminho) != dados for caminho, dados in entradas.items()
            ):
                raise ValueError("a revisão do ZIP encontrou entradas diferentes")
        saida.hardlink_to(caminho_temporario)
    finally:
        caminho_temporario.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pdf", type=Path, help="PDF final, com nome no formato nome_sobrenome_PB.PDF")
    parser.add_argument("--saida", type=Path, help="Caminho do zip a gerar")
    parser.add_argument("--listar", action="store_true", help="Só lista os arquivos que entrariam e os problemas")
    args = parser.parse_args()

    entradas, problemas = ler_arquivos()
    problemas.extend(conferir(entradas.items()))

    dados_pdf = None
    if args.pdf is not None:
        dados_pdf, problemas_pdf = conferir_pdf(args.pdf, parser)
        problemas.extend(problemas_pdf)

    print(f"{len(entradas)} arquivos do projeto" + (f" e o PDF {args.pdf.name}" if args.pdf else ""))
    if args.listar:
        print("\n".join(entradas))
    if problemas:
        print("\nBloqueado. Corrija antes de empacotar:", file=sys.stderr)
        print("\n".join(f"- {item}" for item in problemas), file=sys.stderr)
        return 1
    if args.listar and not args.saida:
        print("\nNenhum problema encontrado.")
        return 0
    if not args.saida or args.pdf is None or dados_pdf is None:
        parser.error("Informe --pdf e --saida para gerar o zip.")
    if args.pdf.name in entradas:
        parser.error("O PDF já consta do inventário do projeto.")
    entradas[args.pdf.name] = dados_pdf
    try:
        gravar_zip(args.saida, entradas)
    except FileExistsError:
        parser.error(f"{args.saida} já existe; escolha outro nome.")
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as erro:
        parser.exit(1, f"Falha ao gravar ou conferir o ZIP: {erro}\n")
    print(f"Zip gerado e conferido: {args.saida} ({len(entradas)} arquivos, {args.saida.stat().st_size / 1_048_576:.1f} MiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
