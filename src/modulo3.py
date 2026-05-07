import json
import random
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR    = Path(__file__).resolve().parent.parent
INPUT_FILE  = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"

# --- PARAMETRI ---
BLEND_ZONE  = 5
JITTER_INT  = 0.02
PAUSA_TRA_FRASI = 12

# Dizionario Scientifico delle Durate (in Frame a 24fps)
# Aggiorna questi valori in base ai tuoi cluster/tratti
DURATE_FISSE = {
    "neutral": 40,
    "negation": 25,
    "effort": 50,
    "size_plus": 80,
    "size_min": 50,
    "wh_question": 60,
    "joy": 50,
    "sadness": 50,
    "time_future": 60,
    "time_past": 60,
    "time_present": 50,
    "emphasis": 60,
    "surprise": 60,
    "doubt": 60
}

MUSCLE_GROUPS = {
    "FAST":   {"attack": 0.10, "hold": 0.75, "release": 0.15},
    "MEDIUM": {"attack": 0.20, "hold": 0.60, "release": 0.20},
    "SLOW":   {"attack": 0.30, "hold": 0.40, "release": 0.30},
}

def get_muscle_group(bs_name: str) -> str:
    if any(k in bs_name for k in ["brow", "eyeWide", "eyeSquint"]): return "FAST"
    if any(k in bs_name for k in ["jaw", "cheek", "nose"]): return "SLOW"
    return "MEDIUM"

def ease_out_back(x: float) -> float:
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * pow(x - 1, 3) + c1 * pow(x - 1, 2)

def get_ahr_value(frame_rel: int, durata: int, ampiezza: float, bs_name: str) -> float:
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

def processa_frase(sequenza: list, frame_offset: int) -> list:
    if not sequenza: return []

    all_bs_names = list(sequenza[0]["blendshapes"].keys())
    
    # --- LOGICA DURATE SCIENTIFICHE ---
    # Assegniamo la durata ad ogni glossa basandoci sul tratto
    for glossa in sequenza:
        tratto = glossa.get("tratto", "neutral")
        glossa["durata_frame"] = DURATE_FISSE.get(tratto, 40)
        
    tot_frames = sum(g["durata_frame"] for g in sequenza)
    timeline_bs = {name: np.zeros(tot_frames) for name in all_bs_names}
    frame_to_glossa = [""] * tot_frames
    
    current_start = 0
    for idx, glossa in enumerate(sequenza):
        durata = glossa["durata_frame"]
        target_bs = glossa["blendshapes"]
        nome_glossa = glossa.get("glossa", f"GLOSSA_{idx}")

        for i in range(durata):
            t_globale = current_start + i
            if t_globale >= tot_frames: break
            frame_to_glossa[t_globale] = nome_glossa
            
            for bs_name, target_val in target_bs.items():
                val = get_ahr_value(i, durata, target_val, bs_name)
                # Crossfade
                if i > durata - BLEND_ZONE and idx < len(sequenza) - 1:
                    next_val = sequenza[idx + 1]["blendshapes"].get(bs_name, 0.0)
                    weight = (i - (durata - BLEND_ZONE)) / BLEND_ZONE
                    val = val * (1.0 - weight) + next_val * weight
                timeline_bs[bs_name][t_globale] = val
        current_start += durata

    frames_frase = []
    for t in range(tot_frames):
        frame_data = {}
        for name in all_bs_names:
            base_val = timeline_bs[name][t]
            jitter = random.uniform(-JITTER_INT, JITTER_INT) * base_val
            frame_data[name] = round(max(0.0, min(1.0, base_val + jitter)), 3)
        frames_frase.append({
            "frame": frame_offset + t,
            "glossa": frame_to_glossa[t],
            "blendshapes": frame_data
        })
    return frames_frase

def genera_timeline(dataset_mappato: list) -> list:
    timeline_finale = []
    frame_corrente = 0
    all_bs_names = list(dataset_mappato[0]["sequenza_animazione"][0]["blendshapes"].keys())

    for i_frase, frase in enumerate(dataset_mappato):
        sequenza = frase.get("sequenza_animazione", [])
        if not sequenza: continue
        
        frames_frase = processa_frase(sequenza, frame_offset=frame_corrente)
        timeline_finale.extend(frames_frase)
        frame_corrente += len(frames_frase)

        if i_frase < len(dataset_mappato) - 1:
            pausa = []
            for t in range(PAUSA_TRA_FRASI):
                pausa.append({
                    "frame": frame_corrente + t,
                    "glossa": "PAUSA",
                    "blendshapes": {name: 0.0 for name in all_bs_names}
                })
            timeline_finale.extend(pausa)
            frame_corrente += PAUSA_TRA_FRASI
    return timeline_finale

if __name__ == "__main__":
    with open(INPUT_FILE, "r", encoding="utf-8") as f: data = json.load(f)
    timeline = genera_timeline(data)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(timeline, f, indent=4, ensure_ascii=False)
    print(f"✅ Timeline generata: {len(timeline)} frame")