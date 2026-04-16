import json
import matplotlib.pyplot as plt
import numpy as np
import os
from pathlib import Path

def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

# Configurazione percorsi
BASE_DIR = Path(__file__).resolve().parent
PIPELINE_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"
GT_DIR = BASE_DIR / "calibrazione" / "ground_truth"

def esegui_confronto():
    # 1. Carica Pipeline
    pipeline_data = load_json(PIPELINE_FILE)
    glosse_sintetiche = sorted(list(set(f.get('glossa') for f in pipeline_data)))
    
    # 2. Mostra opzioni all'utente
    print("\n--- VALIDATORE SMART ---")
    print("Glosse prodotte dalla tua pipeline:", glosse_sintetiche)
    target_glossa = input("Quale glossa vuoi analizzare? (es. GRANDE): ").upper()
    
    # 3. Trova file Ground Truth
    files_reali = [f for f in os.listdir(GT_DIR) if f.endswith(".json")]
    print("\nFile reali (Ground Truth) disponibili:", files_reali)
    gt_file_name = input("Copia e incolla il nome del file reale da usare: ")
    real_data = load_json(GT_DIR / gt_file_name)

    # 4. Scelta Blendshape
    bs_name = input("\nQuale blendshape vuoi confrontare? (default: browDownLeft): ") or "browDownLeft"

    # 5. Estrazione e Sincronizzazione
    p_vals = [f['blendshapes'].get(bs_name, 0.0) for f in pipeline_data if f.get('glossa') == target_glossa]
    r_vals = [f['blendshapes'].get(bs_name, 0.0) for f in real_data]

    if not p_vals or not r_vals:
        print("❌ Errore: Dati mancanti per la glossa o la blendshape scelta.")
        return

    # Normalizzazione lunghezze
    min_len = min(len(p_vals), len(r_vals))
    p_array = np.array(p_vals[:min_len])
    r_array = np.array(r_vals[:min_len])

    # 6. Calcolo MSE e Grafico
    mse = np.mean((p_array - r_array)**2)
    
    plt.figure(figsize=(10, 5))
    plt.plot(p_array, label=f'Pipeline ({target_glossa})', color='blue', linewidth=2)
    plt.plot(r_array, label='Esperto (Reale)', color='red', linestyle='--', linewidth=2)
    plt.title(f'Confronto: {target_glossa} | BS: {bs_name}\nMSE: {mse:.4f}')
    plt.legend()
    plt.show()

if __name__ == "__main__":
    esegui_confronto()