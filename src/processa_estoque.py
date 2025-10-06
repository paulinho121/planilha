
import pandas as pd

def processar_planilhas(caminho_padrao, caminho_3ce, caminho_2sp, caminho_1sc, caminho_saida):
    # Carregar a planilha padrão com tratamento de erros de parsing
    try:
        df_padrao = pd.read_csv(caminho_padrao, sep=",", on_bad_lines="skip", engine="python")
    except Exception as e:
        print(f"Erro ao ler a planilha padrão: {e}")
        return

    # Limpar nomes de colunas (remover espaços em branco, etc.)
    df_padrao.columns = df_padrao.columns.str.strip()

    df_padrao["COD"] = df_padrao["COD"].astype(str).str.strip()

    # Garantir que as colunas de estado, TOTAL e RESERVA existam
    estados_cols = ["CEARÁ", "SANTA CATARINA", "SÃO PAULO"]
    for col in estados_cols + ["TOTAL"]:
        if col not in df_padrao.columns:
            df_padrao[col] = 0
    if 'RESERVA' not in df_padrao.columns:
        df_padrao['RESERVA'] = ''

    # Converter colunas de estoque para numérico, tratando erros como '#REF!' e '#VALUE!'
    for col in estados_cols + ["TOTAL"]:
        df_padrao[col] = df_padrao[col].astype(str).str.replace("#REF!", "0").str.replace("#VALUE!", "0")
        df_padrao[col] = pd.to_numeric(df_padrao[col], errors="coerce").fillna(0).astype(int)

    # Criar um dicionário para acesso rápido aos dados de estoque, inicializando com os dados da planilha padrão
    estoque_map = {}
    for _, row in df_padrao.iterrows():
        cod = row["COD"]
        estoque_map[cod] = {
            'NOME DO PRODUTO': row.get('NOME DO PRODUTO', ''),
            'MARCA': row.get('MARCA', ''),
            "CEARÁ": row.get("CEARÁ", 0),
            "SÃO PAULO": row.get("SÃO PAULO", 0),
            "SANTA CATARINA": row.get("SANTA CATARINA", 0),
            "RESERVA": row.get("RESERVA", '')
        }

    # Processar 3ce.csv (Ceará)
    df_3ce = pd.read_csv(caminho_3ce, sep=";", encoding="latin-1", header=None, names=["LOJA", "COD", "NOME DO PRODUTO", "QUANTIDADE"])
    df_3ce["COD"] = df_3ce["COD"].astype(str).str.strip()
    df_3ce["QUANTIDADE"] = pd.to_numeric(df_3ce["QUANTIDADE"], errors="coerce").fillna(0).astype(int)

    # Atualizar estoque com 3ce.csv
    for _, row in df_3ce.iterrows():
        cod = row["COD"]
        if cod not in estoque_map:
            estoque_map[cod] = {
                'NOME DO PRODUTO': row["NOME DO PRODUTO"],
                'MARCA': '',
                "CEARÁ": 0, "SÃO PAULO": 0, "SANTA CATARINA": 0,
                "RESERVA": ''
            }
        estoque_map[cod]["CEARÁ"] = row["QUANTIDADE"]

    # Processar 2sp.csv (São Paulo)
    df_2sp = pd.read_csv(caminho_2sp, sep=";", encoding="latin-1", header=None, names=["LOJA", "COD", "NOME DO PRODUTO", "QUANTIDADE"])
    df_2sp["COD"] = df_2sp["COD"].astype(str).str.strip()
    df_2sp["QUANTIDADE"] = pd.to_numeric(df_2sp["QUANTIDADE"], errors="coerce").fillna(0).astype(int)

    # Atualizar estoque com 2sp.csv
    for _, row in df_2sp.iterrows():
        cod = row["COD"]
        if cod not in estoque_map:
            estoque_map[cod] = {
                'NOME DO PRODUTO': row["NOME DO PRODUTO"],
                'MARCA': '',
                "CEARÁ": 0, "SÃO PAULO": 0, "SANTA CATARINA": 0,
                "RESERVA": ''
            }
        estoque_map[cod]["SÃO PAULO"] = row["QUANTIDADE"]

    # Processar 1sc.csv (Santa Catarina)
    df_1sc = pd.read_csv(caminho_1sc, sep=";", encoding="utf-8-sig", on_bad_lines="skip", engine="python")
    df_1sc.columns = df_1sc.columns.str.strip()
    df_1sc = df_1sc.rename(columns={
        "Produto": "COD",
        "Descrição do produto": "NOME DO PRODUTO",
        "Disponível": "QUANTIDADE"
    })
    df_1sc = df_1sc[df_1sc["COD"].notna()]
    df_1sc["COD"] = df_1sc["COD"].astype(str).str.strip()
    df_1sc["QUANTIDADE"] = df_1sc["QUANTIDADE"].astype(str).str.replace(",", ".", regex=True)
    df_1sc["QUANTIDADE"] = pd.to_numeric(df_1sc["QUANTIDADE"], errors="coerce").fillna(0).astype(int)

    # Agrupar por COD e somar as quantidades para 1sc.csv
    df_1sc_grouped = df_1sc.groupby("COD").agg({
        "NOME DO PRODUTO": "first", # Pega o primeiro nome de produto para cada COD
        "QUANTIDADE": "sum"
    }).reset_index()

    # Atualizar estoque com 1sc.csv (agrupado)
    for _, row in df_1sc_grouped.iterrows():
        cod = row["COD"]
        if cod not in estoque_map:
            estoque_map[cod] = {
                'NOME DO PRODUTO': row["NOME DO PRODUTO"],
                'MARCA': '',
                "CEARÁ": 0, "SÃO PAULO": 0, "SANTA CATARINA": 0,
                "RESERVA": ''
            }
        estoque_map[cod]["SANTA CATARINA"] = row["QUANTIDADE"]

    # Criar um novo DataFrame a partir do estoque_map
    df_final = pd.DataFrame.from_dict(estoque_map, orient='index')
    df_final = df_final.reset_index().rename(columns={'index': 'COD'})

    # Preencher valores NaN com 0 antes de somar e garantir que sejam inteiros
    for col in estados_cols:
        df_final[col] = pd.to_numeric(df_final[col], errors='coerce').fillna(0).astype(int)

    # Recalcular a coluna "TOTAL"
    df_final["TOTAL"] = df_final["CEARÁ"] + df_final["SÃO PAULO"] + df_final["SANTA CATARINA"]

    # Reordenar as colunas para corresponder ao formato original da planilha padrão
    # e garantir que todas as colunas originais estejam presentes
    original_cols = df_padrao.columns.tolist()
    final_cols = []
    for col in original_cols:
        if col in df_final.columns:
            final_cols.append(col)
        else:
            df_final[col] = '' # Adiciona colunas que podem ter sido perdidas
    df_final = df_final[final_cols]

    # Salvar a planilha atualizada
    df_final.to_csv(caminho_saida, sep=",", index=False, encoding="utf-8")
    print(f"Planilha atualizada salva em: {caminho_saida}")

if __name__ == "__main__":
    caminho_padrao = "/home/ubuntu/upload/padrão.csv"
    caminho_3ce = "/home/ubuntu/upload/3ce.csv"
    caminho_2sp = "/home/ubuntu/upload/2sp.csv"
    caminho_1sc = "/home/ubuntu/upload/1sc.csv"
    caminho_saida = "/home/ubuntu/estoque_atualizado.csv"

    processar_planilhas(caminho_padrao, caminho_3ce, caminho_2sp, caminho_1sc, caminho_saida)

