"""
Script padrão para edição da coluna CATEGORIA (J) em planilhas AnyMarket.
Preserva 100% da formatação original usando openpyxl.
"""
import openpyxl
import pandas as pd
import json
import re
from copy import copy

# ── Configuração ──────────────────────────────────────────────────────────────
INPUT_XLSX  = "/mnt/user-data/uploads/<nome_da_planilha>.xlsx"
INPUT_JSON  = "/mnt/user-data/uploads/<nome_do_json>.json"
OUTPUT_XLSX = "/mnt/user-data/outputs/planilha_corrigida.xlsx"
COLUNA_CATEGORIA = 10  # Coluna J (1-indexed)
COLUNA_SKU       = 1   # Ajustar conforme planilha

# ── Normalização ──────────────────────────────────────────────────────────────
def normalizar_cat(cat: str) -> str:
    """Uniformiza separadores: ' > ' e '/' → ' > '"""
    return re.sub(r'\s*[>/]\s*', ' > ', str(cat).strip())

# ── Carregar mapa de categorias do JSON ───────────────────────────────────────
def carregar_mapa_json(path_json: str) -> dict:
    """
    Retorna dict: { categoria_any_normalizada: categoria_meli_correta }
    Estrutura esperada do JSON AnyMarket:
    [{ "categoriaAnuncio": "...", "categoriaMeli": "..." }, ...]
    Ajustar chaves conforme estrutura real do JSON.
    """
    with open(path_json, encoding="utf-8") as f:
        data = json.load(f)
    
    mapa = {}
    for item in data:
        cat_any  = normalizar_cat(item.get("categoriaAnuncio", ""))
        cat_meli = item.get("categoriaMeli", "").strip()
        if cat_any and cat_meli:
            mapa[cat_any] = cat_meli
    return mapa

# ── Editar planilha preservando formatação ────────────────────────────────────
def corrigir_planilha(input_path: str, output_path: str, mapa: dict):
    wb = openpyxl.load_workbook(input_path)
    ws = wb.active

    alterados    = 0
    mantidos     = 0
    sem_vinculo  = []

    for row in ws.iter_rows(min_row=2):  # Pula cabeçalho
        cell_cat = row[COLUNA_CATEGORIA - 1]  # 0-indexed
        cat_atual = normalizar_cat(cell_cat.value or "")

        if cat_atual in mapa:
            nova_cat = mapa[cat_atual]
            if cell_cat.value != nova_cat:
                cell_cat.value = nova_cat
                alterados += 1
            else:
                mantidos += 1
        else:
            sem_vinculo.append({
                "linha": cell_cat.row,
                "categoria": cell_cat.value
            })

    wb.save(output_path)
    
    print(f"✅ Planilha salva em: {output_path}")
    print(f"   Alterados : {alterados}")
    print(f"   Mantidos  : {mantidos}")
    print(f"   Sem vínculo: {len(sem_vinculo)}")
    
    if sem_vinculo:
        print("\n⚠️  Produtos sem correspondência no JSON:")
        for item in sem_vinculo[:20]:  # Limitar output
            print(f"   Linha {item['linha']}: {item['categoria']}")
    
    return {"alterados": alterados, "mantidos": mantidos, "sem_vinculo": sem_vinculo}

# ── Execução ──────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    mapa = carregar_mapa_json(INPUT_JSON)
    print(f"📦 {len(mapa)} vínculos carregados do JSON")
    resultado = corrigir_planilha(INPUT_XLSX, OUTPUT_XLSX, mapa)