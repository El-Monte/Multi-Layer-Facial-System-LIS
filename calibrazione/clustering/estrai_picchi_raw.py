"""
SCRIPT 1: estrai_picchi_raw.py
Posizione: calibrazione/clustering/estrai_picchi_raw.py

COSA FA DI DIVERSO DAL TUO SCRIPT ESISTENTE (estrai_conoscenza.py):
- NON applica il boost 0.85/max_reale che appiattisce le differenze di intensità tra parole
- NON applica la soglia di taglio >0.08 post-boost che elimina blendshapes deboli
- Salva il valore del picco COSÌ COM'È dai JSON frame-per-frame
- Output: un singolo JSON con tutte le 96+ parole, una riga per parola,
  con tutti i blendshapes (anche quelli a zero) → matrice completa pronta per il clustering
- Aggiunge metadati: frame del picco, intensità totale, durata video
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

# Blendshapes da ESCLUDERE: sono gaze (direzione sguardo) e neutro
# Non sono tratti linguistici, dipendono da dove guardava il segnante
ESCLUDI = {
    "_neutral",
    "eyeLookDownLeft", "eyeLookDownRight",
    "eyeLookInLeft",   "eyeLookInRight",
    "eyeLookOutLeft",  "eyeLookOutRight",
    "eyeLookUpLeft",   "eyeLookUpRight",
}

# Tutti i blendshapes linguisticamente rilevanti (ordine fisso per la matrice)
BS_PER_CLUSTERING = [
    "browDownLeft", "browDownRight", "browInnerUp",
    "browOuterUpLeft", "browOuterUpRight",
    "cheekPuff", "cheekSquintLeft", "cheekSquintRight",
    "eyeBlinkLeft", "eyeBlinkRight",
    "eyeSquintLeft", "eyeSquintRight",
    "eyeWideLeft", "eyeWideRight",
    "jawForward", "jawLeft", "jawOpen", "jawRight",
    "mouthClose",
    "mouthDimpleLeft", "mouthDimpleRight",
    "mouthFrownLeft", "mouthFrownRight",
    "mouthFunnel",
    "mouthLeft",
    "mouthLowerDownLeft", "mouthLowerDownRight",
    "mouthPressLeft", "mouthPressRight",
    "mouthPucker",
    "mouthRight",
    "mouthRollLower", "mouthRollUpper",
    "mouthShrugLower", "mouthShrugUpper",
    "mouthSmileLeft", "mouthSmileRight",
    "mouthStretchLeft", "mouthStretchRight",
    "mouthUpperUpLeft", "mouthUpperUpRight",
    "noseSneerLeft", "noseSneerRight",
]


def trova_picco_raw(frames):
    """
    Trova il frame con la massima attivazione escludendo gaze e neutral.
    Nel tuo script originale escludevi solo Blink — qui escludiamo tutto
    quello che non è linguistico, cosi il picco riflette l'espressione vera.
    """
    max_sum = -1
    best_frame = None
    best_frame_idx = -1

    for fr in frames:
        bs = fr["blendshapes"]
        somma = sum(
            v for k, v in bs.items()
            if k not in ESCLUDI and not k.startswith("_")
        )
        if somma > max_sum:
            max_sum = somma
            best_frame = bs
            best_frame_idx = fr["frame"]

    return best_frame, best_frame_idx, max_sum


def estrai_tutti_picchi():
    files = sorted([f for f in os.listdir(GT_DIR) if f.endswith(".json")])

    if not files:
        print(f"❌ Nessun file JSON trovato in {GT_DIR}")
        return

    print(f"\n🔍 ESTRAZIONE PICCHI RAW (senza boost, senza soglia di taglio)")
    print(f"File trovati: {len(files)}")
    print(f"Blendshapes per clustering: {len(BS_PER_CLUSTERING)} (gaze escluso)\n")

    risultati = {}

    for fname in files:
        glossa = fname.replace(".json", "").upper()

        try:
            with open(GT_DIR / fname, "r", encoding="utf-8") as f:
                frames = json.load(f)

            if not frames:
                print(f"   ⚠️  {glossa}: file vuoto, skip")
                continue

            best_frame, frame_idx, intensita_totale = trova_picco_raw(frames)

            if best_frame is None:
                print(f"   ⚠️  {glossa}: nessun frame valido, skip")
                continue

            # Vettore completo: tutti BS_PER_CLUSTERING, 0.0 se assente nel frame
            vettore = {
                bs: round(float(best_frame.get(bs, 0.0)), 4)
                for bs in BS_PER_CLUSTERING
            }

            risultati[glossa] = {
                "blendshapes": vettore,
                "frame_picco": frame_idx,
                "intensita_picco": round(float(intensita_totale), 4),
                "n_frames_totali": len(frames),
                "n_bs_attive": sum(1 for v in vettore.values() if v > 0.05)
            }

            print(f"   ✅ {glossa:25s} | frame {frame_idx:3d} | "
                  f"intensità {intensita_totale:.2f} | "
                  f"BS attive: {risultati[glossa]['n_bs_attive']}")

        except Exception as e:
            print(f"   ❌ Errore in {fname}: {e}")

    output = {
        "metadata": {
            "n_parole": len(risultati),
            "n_blendshapes": len(BS_PER_CLUSTERING),
            "blendshapes_usate": BS_PER_CLUSTERING,
            "blendshapes_escluse": list(ESCLUDI),
            "nota": (
                "Valori raw dal picco, normalizzati solo da estrazione_ground_truth.py "
                "(scala 0.02-0.6 → 0-1). Nessun boost applicato."
            )
        },
        "parole": risultati
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"\n✨ Salvato: {OUTPUT_PATH}")
    print(f"Parole processate: {len(risultati)}")


if __name__ == "__main__":
    estrai_tutti_picchi()