"""Etapa 2: explora as APIs do IBGE e do Banco Central e mostra o formato das respostas.
Rode: python -m src.ingestao.explorar_apis
Não grava nada em banco; é só para entender os dados."""
import json
import time

import requests

IBGE = "https://servicodados.ibge.gov.br"
BCB = "https://api.bcb.gov.br/dados/serie"


def pegar(url: str):
    for tentativa in range(3):
        try:
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            print(f"  falhou ({e}); tentativa {tentativa + 1}/3")
            time.sleep(2 ** (tentativa + 1))
    return None


def periodos(agregado: int):
    dados = pegar(f"{IBGE}/api/v3/agregados/{agregado}/periodos")
    return [p["id"] for p in dados] if dados else []


def main():
    print("Municípios do Ceará (exemplo da exploração; o pipeline completo usa o Brasil inteiro, N6[all]):")
    muns = pegar(f"{IBGE}/api/v1/localidades/estados/23/municipios") or []
    print(f"  {len(muns)} municípios; exemplo: {muns[0]['id']} {muns[0]['nome']}" if muns else "  sem resposta")

    print("\nPeríodos da população (6579):", periodos(6579))
    print("Períodos do PIB (5938):", periodos(5938))

    print("\nPopulação 2025 (todos os municípios do CE, uma chamada):")
    pop = pegar(f"{IBGE}/api/v3/agregados/6579/periodos/2025/variaveis/9324?localidades=N6[N3[23]]")
    if pop:
        series = pop[0]["resultados"][0]["series"]
        print(f"  {len(series)} municípios; exemplo:", json.dumps(series[0], ensure_ascii=False))
        faltando = [s for s in series if not s["serie"]["2025"].isdigit()]
        print(f"  valores não numéricos (ausentes): {len(faltando)}")

    print("\nPIB 2023 (todos os municípios do CE):")
    pib = pegar(f"{IBGE}/api/v3/agregados/5938/periodos/2023/variaveis/37?localidades=N6[N3[23]]")
    if pib:
        series = pib[0]["resultados"][0]["series"]
        print(f"  {len(series)} municípios; exemplo:", json.dumps(series[0], ensure_ascii=False))

    print("\nIPCA mensal (7060, variável 63) — últimos 3 meses:")
    ipca = pegar(f"{IBGE}/api/v3/agregados/7060/periodos/-3/variaveis/63?localidades=N1[all]&classificacao=315[7169]")
    print("  " + (json.dumps(ipca[0]["resultados"][0]["series"][0]["serie"], ensure_ascii=False) if ipca else "sem resposta"))

    for nome, serie in (("Selic meta (432)", 432), ("Dólar venda (10813)", 10813)):
        d = pegar(f"{BCB}/bcdata.sgs.{serie}/dados?formato=json&dataInicial=01/11/2026&dataFinal=04/12/2026")
        print(f"\n{nome}: {len(d) if d else 0} registros; último:", d[-1] if d else None)


if __name__ == "__main__":
    main()
