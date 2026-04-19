import json
import random
import math
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Definizione percorsi globali (comodi per tutti i moduli)
DATA_DIR = BASE_DIR / "data"
PROMPTS_DIR = BASE_DIR / "prompts"
OUTPUT_DIR = BASE_DIR / "outputs"
CALIB_DIR = BASE_DIR / "calibrazione"
GT_DIR = CALIB_DIR / "ground_truth"
VIDEO_DIR = CALIB_DIR / "video_raw"

# Caricamento variabili ambiente (per il modulo 1)
from dotenv import load_dotenv
load_dotenv(BASE_DIR / ".env")
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"

# Lista completa standard ARKit
ALL_BS_KEYS =[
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

def get_gaussian_value(frame_relativo, durata_glossa, ampiezza):
    mu = durata_glossa / 2.0
    # STRINGIAMO LA CURVA: sigma da 3.5 a 2.0 (diventa un picco più stretto)
    sigma = durata_glossa / 2.0 
    if sigma == 0: return 0
    
    esponente = -0.5 * ((frame_relativo - mu) / sigma) ** 2
    # MOLTIPLICATORE DI POTENZA: Forziamo il picco a raggiungere l'ampiezza target
    return ampiezza * math.exp(esponente)

def genera_timeline(dataset_mappato):
    timeline_finale =[]
    
    for frase in dataset_mappato:
        # Preleviamo i metadata della frase per il tono muscolare di base
        metadata = frase.get("metadata", {})
        emo_globale = metadata.get("emo_globale", "NEUTRAL")
        tipo_frase = metadata.get("tipo_frase", "statement")
        
        for glossa in frase["sequenza_animazione"]:
            target_bs = glossa["blendshapes"]
            glossa_nome = glossa["glossa"]
            durata = glossa.get("durata_frame", 24)
            
            for i in range(durata):
                frame_data = {}
                
                for key in ALL_BS_KEYS:
                    # 1. IMPOSTIAMO IL TONO MUSCOLARE DI BASE
                    base = 0.05
                    if key in ["browDownLeft", "browDownRight"]:
                        if emo_globale in ["ANGER", "SADNESS"] or tipo_frase == "wh_question":
                            base = 0.55  # Sopracciglia corrugate di default
                    elif key in ["browInnerUp", "browOuterUpLeft", "browOuterUpRight"]:
                        if emo_globale in ["SURPRISE", "FEAR"] or tipo_frase == "yn_question":
                            base = 0.55  # Sopracciglia alzate di default

                    # 2. CALCOLO IMPULSO GLOSSA
                    intensita_target = target_bs.get(key, 0.0)
                    
                    if intensita_target > 0:
                        impulso = get_gaussian_value(i, durata, intensita_target)
                        jitter = random.uniform(-0.005, 0.005) * impulso
                        val = base + impulso + jitter
                    else:
                        # Micro-jitter se il muscolo è a riposo ma il viso è in tensione
                        jitter = random.uniform(-0.002, 0.002) if base > 0.1 else 0.0
                        val = base + jitter
                    
                    # Garantiamo che i valori restino nello standard ARKit (0.0 - 1.0)
                    frame_data[key] = round(max(0.0, min(1.0, val)), 3)
                
                timeline_finale.append({
                    "frame": len(timeline_finale),
                    "glossa": glossa_nome,
                    "blendshapes": frame_data
                })
    
    return timeline_finale

# --- ESECUZIONE CON PERCORSI SICURI ---
if __name__ == "__main__":
    if not INPUT_FILE.exists():
        print(f"❌ ERRORE: Non trovo il file di input in {INPUT_FILE}")
        exit()

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    timeline = genera_timeline(data)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(timeline, f, indent=4, ensure_ascii=False)

    print(f"✅ Timeline IBRIDA generata: {len(timeline)} frame salvati in:\n{OUTPUT_FILE}")