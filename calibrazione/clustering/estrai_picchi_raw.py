"""
estrai_picchi_raw.py
Correzione: Ripristinato nome chiave 'blendshapes_usate' per compatibilità con analisi_blendshapes.py
"""

import json
import os
import numpy as np
from pathlib import Path

# --- PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent.parent
GT_DIR = BASE_DIR / "calibrazione" / "ground_truth"
OUTPUT_DIR = BASE_DIR / "calibrazione" / "clustering" / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PATH = OUTPUT_DIR / "picchi_raw.json"

# ESCLUDI dal calcolo del picco (ma salviamo i dati per la KB)
GAZE_BS = {
    "_neutral",
    "eyeLookDownLeft", "eyeLookDownRight",
    "eyeLookInLeft",   "eyeLookInRight",
    "eyeLookOutLeft",  "eyeLookOutRight",
    "eyeLookUpLeft",   "eyeLookUpRight",
}

# Blendshapes linguisticamente rilevanti (NMM)
BS_PER_CLUSTERING = [
    "browDownLeft", "browDownRight", "browInnerUp",
    "browOuterUpLeft", "browOuterUpRight",
    "cheekPuff", "cheekSquintLeft", "cheekSquintRight",
    "eyeBlinkLeft", "eyeBlinkRight",
    "eyeSquintLeft", "eyeSquintRight",
    "eyeWideLeft", "eyeWideRight",
    "jawForward", "jawLeft", "jawOpen", "jawRight",
    "mouthClose", "mouthDimpleLeft", "mouthDimpleRight",
    "mouthFrownLeft", "mouthFrownRight", "mouthFunnel",
    "mouthLeft", "mouthLowerDownLeft", "mouthLowerDownRight",
    "mouthPressLeft", "mouthPressRight", "mouthPucker",
    "mouthRight", "mouthRollLower", "mouthRollUpper",
    "mouthShrugLower", "mouthShrugUpper", "mouthSmileLeft", "mouthSmileRight",
    "mouthStretchLeft", "mouthStretchRight", "mouthUpperUpLeft", "mouthUpperUpRight",
    "noseSneerLeft", "noseSneerRight"
]

def trova_picco_raw(frames):
    max_sum = -1
    best_frame = None
    best_frame_idx = -1
    for fr in frames:
        bs = fr["blendshapes"]
        # Calcolo picco basato solo su NMM (no sguardo)
        somma = sum(v for k, v in bs.items() if k in BS_PER_CLUSTERING)
        if somma > max_sum:
            max_sum = somma
            best_frame = bs
            best_frame_idx = fr["frame"]
    return best_frame, best_frame_idx, max_sum

def estrai_tutti_picchi():
    files = sorted([f for f in os.listdir(GT_DIR) if f.endswith(".json")])
    if not files:
        print(f"❌ Nessun file trovato in {GT_DIR}")
        return
    
    risultati = {}
    for fname in files:
        glossa = fname.replace(".json", "").upper()
        try:
            with open(GT_DIR / fname, "r", encoding="utf-8") as f:
                frames = json.load(f)
            if not frames: continue

            best_frame, frame_idx, intensita = trova_picco_raw(frames)
            
            # Salviamo tutte le blendshapes (compresi gli occhi) per la firma finale
            tutte_le_bs = {k: round(float(v), 4) for k, v in best_frame.items()}

            risultati[glossa] = {
                "blendshapes": tutte_le_bs,
                "frame_picco": frame_idx,
                "n_frames_totali": len(frames)
            }
            print(f"   ✅ {glossa:25s} elaborata.")
        except Exception as e:
            print(f"   ❌ Errore in {fname}: {e}")

    # --- CORREZIONE CHIAVE METADATA ---
    output = {
        "metadata": {
            "n_parole": len(risultati),
            "blendshapes_usate": BS_PER_CLUSTERING # Deve chiamarsi così per analisi_blendshapes.py
        },
        "parole": risultati
    }
    
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\n✨ Picchi salvati in: {OUTPUT_PATH}")

if __name__ == "__main__":
    estrai_tutti_picchi()