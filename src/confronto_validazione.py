import json
import matplotlib.pyplot as plt
import numpy as np
import os
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
def trova_base_progetto():
    percorso_attuale = Path(__file__).resolve().parent
    for _ in range(3):
        if (percorso_attuale / "outputs").exists():
            return percorso_attuale
        percorso_attuale = percorso_attuale.parent
    return Path(__file__).resolve().parent

BASE_DIR = trova_base_progetto()
PIPELINE_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"
GT_DIR = BASE_DIR / "calibrazione" / "ground_truth"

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
    if not PIPELINE_FILE.exists():
        print(f"❌ Errore: Manca {PIPELINE_FILE}"); return
    
    pipeline_data = load_json(PIPELINE_FILE)
    glosse_sintetiche = sorted(list(set(f.get('glossa') for f in pipeline_data if f.get('glossa'))))
    
    print("\n" + "="*50)
    print("🎓 VALIDATORE FRASE COMPLETA LIS 🎓")
    print("="*50)
    print(f"Glosse rilevate nella timeline: {', '.join(glosse_sintetiche)}")
    print("\nScrivi 'TUTTO' per analizzare l'intera sequenza della frase,")
    print("oppure scrivi il nome di una singola glossa.")
    
    scelta = input("\nCosa vuoi analizzare? > ").upper()
    
    if scelta == "TUTTO":
        p_frames = pipeline_data
        target_nome = "FRASE COMPLETA"
    else:
        p_frames = [f for f in pipeline_data if f.get('glossa') == scelta]
        target_nome = scelta

    if not p_frames:
        print(f"❌ Nessun dato trovato per {scelta}"); return

    # Caricamento Ground Truth (il video della frase)
    files_reali = sorted([f for f in os.listdir(GT_DIR) if f.endswith(".json")])
    print("\nFile Ground Truth disponibili:")
    for i, f in enumerate(files_reali): print(f"[{i}] {f}")
    
    idx = input(f"\nScegli il NUMERO del file reale (frase) > ")
    try:
        real_data_full = load_json(GT_DIR / files_reali[int(idx)])
    except:
        print("❌ Scelta non valida."); return

    # Sincronizzazione (Offset)
    print(f"\nVideo Reale: {len(real_data_full)} frame | Pipeline: {len(p_frames)} frame.")
    offset_in = input("Offset per allineare l'inizio della frase > ")
    offset = int(offset_in) if offset_in.isdigit() else 0
    
    real_frames = real_data_full[offset:]
    min_len = min(len(p_frames), len(real_frames))

    # --- CALCOLO ACTIVE MSE ---
    mse_validi = []
    muscoli_attivi = []
    for bs in ALL_BS_KEYS:
        p_vals = np.array([f['blendshapes'].get(bs, 0.0) for f in p_frames[:min_len]])
        r_vals = np.array([f['blendshapes'].get(bs, 0.0) for f in real_frames[:min_len]])
        if np.max(r_vals) > 0.05:
            mse_validi.append(np.mean((p_vals - r_vals)**2))
            muscoli_attivi.append(bs)

    active_mse = np.mean(mse_validi) if mse_validi else 0.0
    print(f"\n📊 ACTIVE MSE (Su {target_nome}): {active_mse:.5f}")

    # Visualizzazione
    default_bs = "browDownLeft, mouthPucker, jawOpen, eyeSquintLeft"
    print(f"\nQuali muscoli vuoi vedere? (Default: {default_bs})")
    scelta_bs = input("> ") or default_bs
    bs_to_plot = [b.strip() for b in scelta_bs.split(",") if b.strip() in ALL_BS_KEYS]

    num_plots = len(bs_to_plot)
    rows = (num_plots + 1) // 2
    fig, axs = plt.subplots(rows, 2 if num_plots > 1 else 1, figsize=(12, 4 * rows))
    fig.suptitle(f"Validazione {target_nome} | MSE: {active_mse:.4f}", fontsize=16)
    if num_plots == 1: axs = [axs]
    else: axs = axs.flatten()

    for i, bs in enumerate(bs_to_plot):
        p_vals = np.array([f['blendshapes'].get(bs, 0.0) for f in p_frames[:min_len]])
        r_vals = np.array([f['blendshapes'].get(bs, 0.0) for f in real_frames[:min_len]])
        axs[i].plot(p_vals, label='Pipeline', color='blue')
        axs[i].plot(r_vals, label='Esperto', color='red', linestyle='--')
        axs[i].set_title(f'{bs}'); axs[i].set_ylim([-0.05, 1.05]); axs[i].legend()

    plt.tight_layout(); plt.show()

if __name__ == "__main__":
    esegui_confronto()