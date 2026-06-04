import json
import random
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"

# --- PARAMETRI ANIMAZIONE ---
JITTER_INT = 0.012       # Micro-movimenti naturali
PAUSA_TRA_FRASI = 20     # Frame di pausa (circa 0.8s a 24fps)
FADE_DURATION = 12       # Quanti frame dura la sfumatura della pausa

# Blendshapes Sintattiche (Layer 0)
# Queste seguono la logica dello "Spreading": valore costante per tutta la frase.
SINTASSI_BS = [
    "browDownLeft", "browDownRight", "browInnerUp", 
    "browOuterUpLeft", "browOuterUpRight", 
    "eyeSquintLeft", "eyeSquintRight", "eyeWideLeft", "eyeWideRight"
]

# Curve di attivazione per i componenti pulsanti (Layer 1 e 2)
MUSCLE_GROUPS = {
    "FAST":   {"attack": 0.12, "hold": 0.73, "release": 0.15},
    "MEDIUM": {"attack": 0.20, "hold": 0.60, "release": 0.20},
    "SLOW":   {"attack": 0.30, "hold": 0.40, "release": 0.30},
}

def get_muscle_group(bs_name: str) -> str:
    if any(k in bs_name for k in ["brow", "eyeWide", "eyeSquint"]): return "FAST"
    if any(k in bs_name for k in ["jaw", "cheek", "nose"]): return "SLOW"
    return "MEDIUM"

def ease_out_back(x: float) -> float:
    """Funzione di smoothing per l'attacco dell'espressione."""
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * pow(x - 1, 3) + c1 * pow(x - 1, 2)

def get_ahr_value(frame_rel: int, durata: int, ampiezza: float, bs_name: str) -> float:
    """Calcola il valore AHR per i componenti che devono pulsare (Bocca/Lessico)."""
    cfg = MUSCLE_GROUPS[get_muscle_group(bs_name)]
    attack_end = durata * cfg["attack"]
    hold_end = durata * (cfg["attack"] + cfg["hold"])

    if frame_rel <= attack_end:
        ratio = frame_rel / attack_end if attack_end > 0 else 1.0
        return ampiezza * ease_out_back(ratio)
    elif frame_rel <= hold_end:
        return ampiezza
    else:
        release_dur = durata - hold_end
        ratio = (frame_rel - hold_end) / release_dur if release_dur > 0 else 1.0
        return ampiezza * (1.0 - ratio)

def processa_frase_multi_layer(frase_data, frame_offset):
    """Genera i frame di una singola frase distinguendo tra spreading e pulsing."""
    sequenza = frase_data.get("sequenza_animazione", [])
    if not sequenza: return []

    all_bs_names = list(sequenza[0]["blendshapes"].keys())
    timeline_frase = []
    
    current_start = 0
    for idx, glossa in enumerate(sequenza):
        durata = glossa["durata_frame"]
        target_bs = glossa["blendshapes"]
        nome_glossa = glossa["glossa"]

        for i in range(durata):
            t_globale = current_start + i
            frame_data = {
                "frame": frame_offset + t_globale, 
                "glossa": nome_glossa, 
                "blendshapes": {}
            }
            
            for bs_name in all_bs_names:
                val_target = target_bs.get(bs_name, 0.0)
                
                # --- LOGICA DI SEPARAZIONE LAYER ---
                if bs_name in SINTASSI_BS and val_target > 0.05:
                    # LAYER 0 (Sintassi): Valore costante (Spreading Domain)
                    val_finale = val_target
                else:
                    # LAYER 1 & 2 (Lessico/Morfemi): Valore pulsante (AHR)
                    val_finale = get_ahr_value(i, durata, val_target, bs_name)
                
                # Aggiunta di rumore bianco (jitter) per evitare l'effetto "statua"
                jitter = random.uniform(-JITTER_INT, JITTER_INT) if val_finale > 0.05 else 0
                frame_data["blendshapes"][bs_name] = round(max(0.0, min(1.0, val_finale + jitter)), 3)
            
            timeline_frase.append(frame_data)
        current_start += durata

    return timeline_frase

def genera_timeline_finale():
    print(f"🎬 Modulo 3: Generazione Timeline (Spreading Domain + Crossfade Pause)...")
    
    if not INPUT_FILE.exists():
        print(f"❌ Errore: {INPUT_FILE} non trovato. Esegui prima il Modulo 2.")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict): data = [data]

    timeline_globale = []
    frame_corrente = 0

    for i_frase, frase in enumerate(data):
        # 1. Generazione frame della frase (Segni + Sintassi)
        frames_frase = processa_frase_multi_layer(frase, frame_corrente)
        timeline_globale.extend(frames_frase)
        frame_corrente += len(frames_frase)

        # 2. Gestione Pausa con Fade-Out (Problema 5 fix)
        # Invece di resettare a zero, sfumiamo l'ultima posa sintattica
        ultima_posa_frase = frames_frase[-1]["blendshapes"]
        
        for f_pausa in range(PAUSA_TRA_FRASI):
            # Calcoliamo il decadimento lineare (da 1.0 a 0.0)
            # La sfumatura avviene nei primi FADE_DURATION frame della pausa
            ratio_fade = max(0.0, 1.0 - (f_pausa / FADE_DURATION))
            
            posa_faded = {}
            for bs, val in ultima_posa_frase.items():
                posa_faded[bs] = round(val * ratio_fade, 3)
            
            timeline_globale.append({
                "frame": frame_corrente,
                "glossa": "PAUSA_FADE",
                "blendshapes": posa_faded
            })
            frame_corrente += 1

    # Salvataggio finale
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(timeline_globale, f, indent=4, ensure_ascii=False)
    
    print(f"✅ Timeline completata: {len(timeline_globale)} frame.")
    print(f"📂 File pronto per Blender: {OUTPUT_FILE.name}")

if __name__ == "__main__":
    genera_timeline_finale()