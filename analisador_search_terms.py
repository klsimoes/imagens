import csv
import sys
from pathlib import Path

WHITELIST = {
    "marca": ["efacil"],
    "categorias": [
        "geladeira", "fogão", "ar condicionado", "notebook",
        "smart tv", "air fryer", "fralda", "brinquedo", "havaianas"
    ]
}

CUSTO_MINIMO = 10.0


def carregar_whitelist():
    termos = set()
    for grupo in WHITELIST.values():
        for termo in grupo:
            termos.add(termo.lower())
    return termos


def termo_na_whitelist(termo: str, whitelist: set) -> tuple[bool, str]:
    termo_lower = termo.lower()
    for protegido in whitelist:
        if protegido in termo_lower:
            if protegido in WHITELIST["marca"]:
                return True, f"Contém termo de marca protegido: '{protegido}'"
            else:
                return True, f"Contém categoria protegida: '{protegido}'"
    return False, ""


def analisar_termos(caminho_entrada: str, caminho_saida: str):
    entrada = Path(caminho_entrada)
    if not entrada.exists():
        print(f"Erro: arquivo '{caminho_entrada}' não encontrado.")
        sys.exit(1)

    whitelist = carregar_whitelist()
    resultados = []
    erros = []

    with open(entrada, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        colunas_esperadas = {"Termo", "Impressões", "Cliques", "Custo", "Conversões"}
        if not colunas_esperadas.issubset(set(reader.fieldnames or [])):
            faltando = colunas_esperadas - set(reader.fieldnames or [])
            print(f"Erro: colunas ausentes no CSV: {faltando}")
            sys.exit(1)

        for i, linha in enumerate(reader, start=2):
            termo = linha["Termo"].strip()
            try:
                custo = float(linha["Custo"].replace(",", ".").replace("R$", "").strip())
                conversoes = float(linha["Conversões"].replace(",", ".").strip())
            except ValueError as e:
                erros.append(f"Linha {i} ignorada (valor inválido): {e}")
                continue

            protegido, motivo_whitelist = termo_na_whitelist(termo, whitelist)

            if protegido:
                classificacao = "PROTEGIDO"
                motivo = motivo_whitelist
            elif custo > CUSTO_MINIMO and conversoes == 0:
                classificacao = "CANDIDATO A NEGATIVO"
                motivo = f"Custo R${custo:.2f} > R${CUSTO_MINIMO:.2f} e conversões = 0"
            else:
                classificacao = "NEUTRO"
                motivo = "Não atende critérios de negativação"

            resultados.append({
                "Termo": termo,
                "Custo": f"R${custo:.2f}",
                "Classificação": classificacao,
                "Motivo": motivo
            })

    if erros:
        print("Avisos durante o processamento:")
        for e in erros:
            print(f"  - {e}")

    saida = Path(caminho_saida)
    with open(saida, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["Termo", "Custo", "Classificação", "Motivo"])
        writer.writeheader()
        writer.writerows(resultados)

    total = len(resultados)
    negativos = sum(1 for r in resultados if r["Classificação"] == "CANDIDATO A NEGATIVO")
    protegidos = sum(1 for r in resultados if r["Classificação"] == "PROTEGIDO")
    neutros = sum(1 for r in resultados if r["Classificação"] == "NEUTRO")

    print(f"Relatório gerado: {caminho_saida}")
    print(f"  Total de termos analisados : {total}")
    print(f"  Candidatos a negativo      : {negativos}")
    print(f"  Protegidos (whitelist)     : {protegidos}")
    print(f"  Neutros                    : {neutros}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Uso: python analisador_search_terms.py <entrada.csv> <saida.csv>")
        print("Exemplo: python analisador_search_terms.py termos.csv relatorio.csv")
        sys.exit(1)

    analisar_termos(sys.argv[1], sys.argv[2])
