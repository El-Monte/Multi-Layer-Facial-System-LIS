import json
import matplotlib.pyplot as plt
import numpy as np
import os
from pathlib import Path

# --- 1. CONFIGURAZIONE PERCORSI (ULTRA-ROBUSTA) ---
def trova_base_progetto():
    percorso_attuale = Path(__file__).resolve().parent
    # Risaliamo fino a trovare la cartella che contiene 'outputs' o 'calibrazione'
    for _ in range(3):
        if (percorso_attuale / "outputs").exists() or (percorso_attuale / "calibrazione").exists():
            return percorso_attuale
        percorso_attuale = percorso_attuale.parent
    return Path(__file__).resolve().parent.parent

BASE_DIR = trova_base_progetto()
PIPELINE_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"
GT_DIR = BASE_DIR / "calibrazione" / "ground_truth"

# --- 2. LISTA BLENDSHAPES STANDARD ---
ALL_BS_KEYS = [
    "browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight",
    "eyeBlinkLeft", "eyeBlinkRight", "eyeLookDownLeft", "eyeLookDownRight", "eyeLookInLeft",
    "eyeLookInRight", "eyeLookOutLeft", "eyeLookOutRight", "eyeLookUpLeft", "eyeLookUpRight",
    "eyeSquintLeft", "eyeSquintRight", "eyeWideLeft", "eyeWideRight", "cheekPuff",
    "cheekSquintLeft", "cheekSquintRight", "noseSneerLeft", "noseSneerRight", "jawForward",
    "jawLeft", "jawRight", "jawOpen", "mouthClose", "mouthFunnel", "mouthPucker",
    "mouthLeft", "mouthRight", "mouthSmileLeft", "mouthSmileRight", "mouthFrownLeft",
    "mouthFrownRight", "mouthStretchLeft", "mouthStretchRight", "mouthDimpleLeft",
    "mouthDimpleRight", "mouthUpperUpLeft", "mouthUpperUpRight", "mouthLowerDownLeft",
    "mouthLowerDownRight", "mouthPressLeft", "mouthPressRight", "mouthShrugLower",
    "mouthShrugUpper", "mouthRollLower", "mouthRollUpper"
]

def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def esegui_confronto():
    print(f"\n--- DEBUG SISTEMA ---")
    print(f"Base Progetto: {BASE_DIR}")
    print(f"File Pipeline: {PIPELINE_FILE}")
    print(f"Cartella GT: {GT_DIR}\n")

    # Caricamento Dati Pipeline
    if not PIPELINE_FILE.exists():
        print(f"❌ Errore: Non trovo il file {PIPELINE_FILE}. Hai lanciato il Modulo 3?")
        return
    
    pipeline_data = load_json(PIPELINE_FILE)
    glosse_sintetiche = sorted(list(set(f.get('glossa') for f in pipeline_data if f.get('glossa'))))
    
    print("="*50)
    print("🎓 VALIDATORE SCIENTIFICO LIS - ACTIVE MSE 🎓")
    print("="*50)
    print(f"Glosse in pipeline: {', '.join(glosse_sintetiche)}")
    target_glossa = input("\nQuale glossa vuoi analizzare? > ").upper()
    
    p_frames = [f for f in pipeline_data if f.get('glossa') == target_glossa]
    if not p_frames:
        print(f"❌ Nessun dato trovato per {target_glossa}")
        return

    # Caricamento Ground Truth
    files_reali = sorted([f for f in os.listdir(GT_DIR) if f.endswith(".json")])
    if not files_reali:
        print(f"❌ Nessun Ground Truth trovato in {GT_DIR}")
        return

    print("\nFile reali disponibili:")
    for i, f in enumerate(files_reali):
        print(f"[{i}] {f}")
    
    idx = input(f"\nScegli il NUMERO del file reale (0-{len(files_reali)-1}) > ")
    try:
        real_data_full = load_json(GT_DIR / files_reali[int(idx)])
    except:
        print("❌ Scelta non valida."); return

    # Sincronizzazione (Offset)
    print(f"\nVideo Reale: {len(real_data_full)} frame | Pipeline: {len(p_frames)} frame.")
    offset_in = input("Frame di inizio nel video reale (es. 30) [Default 0] > ")
    offset = int(offset_in) if offset_in.isdigit() else 0
    
    real_frames = real_data_full[offset:]
    min_len = min(len(p_frames), len(real_frames))

    # --- CALCOLO ACTIVE MSE ---
    mse_validi = []
    muscoli_attivi = []

    for bs in ALL_BS_KEYS:
        p_vals = np.array([f['blendshapes'].get(bs, 0.0) for f in p_frames[:min_len]])
        r_vals = np.array([f['blendshapes'].get(bs, 0.0) for f in real_frames[:min_len]])
        
        # Consideriamo il muscolo solo se l'esperto lo ha mosso significativamente
        if np.max(r_vals) > 0.05:
            mse_bs = np.mean((p_vals - r_vals)**2)
            mse_validi.append(mse_bs)
            muscoli_attivi.append(bs)

    active_mse = np.mean(mse_validi) if mse_validi else 0.0
    
    print(f"\n📊 ACTIVE MSE: {active_mse:.5f}")
    print(f"🔎 Muscoli validati: {len(muscoli_attivi)}")

    # Visualizzazione
    default_bs = "mouthPucker, browDownLeft, jawOpen, mouthShrugLower"
    print(f"\nQuali muscoli vuoi vedere? (Default: {default_bs})")
    scelta = input("> ") or default_bs
    bs_to_plot = [b.strip() for b in scelta.split(",") if b.strip() in ALL_BS_KEYS]

    num_plots = len(bs_to_plot)
    cols = 2 if num_plots > 1 else 1
    rows = (num_plots + 1) // 2
    fig, axs = plt.subplots(rows, cols, figsize=(12, 4 * rows))
    fig.suptitle(f"Validazione: {target_glossa} (Offset: {offset}) | Active MSE: {active_mse:.4f}", fontsize=16)
    
    if num_plots == 1: axs = [axs]
    else: axs = axs.flatten()

    for i, bs in enumerate(bs_to_plot):
        p_vals = np.array([f['blendshapes'].get(bs, 0.0) for f in p_frames[:min_len]])
        r_vals = np.array([f['blendshapes'].get(bs, 0.0) for f in real_frames[:min_len]])
        local_mse = np.mean((p_vals - r_vals)**2)
        
        axs[i].plot(p_vals, label='Pipeline (Sintetica)', color='blue', linewidth=2)
        axs[i].plot(r_vals, label='Esperto (Reale)', color='red', linestyle='--', linewidth=2)
        axs[i].set_title(f'{bs} (Local MSE: {local_mse:.4f})')
        axs[i].set_ylim([-0.05, 1.05]); axs[i].grid(True, alpha=0.3); axs[i].legend()

    for j in range(i + 1, len(axs)): fig.delaxes(axs[j])
    plt.tight_layout(); plt.subplots_adjust(top=0.9); plt.show()

if __name__ == "__main__":
    esegui_confronto()