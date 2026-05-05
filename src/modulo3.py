import json
import random
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR    = Path(__file__).resolve().parent.parent
INPUT_FILE  = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"

# --- PARAMETRI ---
BLEND_ZONE  = 5    # Frame di crossfade
JITTER_INT  = 0.02  # Jitter proporzionale (aumentato per essere percepibile)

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
    """Effetto 'overshoot' per naturalezza muscolare."""
    c1 = 1.70158
    c3 = c1 + 1
    # x è tra 0 e 1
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
        return ampiezza * (1.0 - ratio) # Rilascio lineare per stabilità

def genera_timeline(dataset_mappato: list) -> list:
    timeline_finale = []
    for frase in dataset_mappato:
        sequenza = frase["sequenza_animazione"]
        tot_frames = sum(g.get("durata_frame", 24) for g in sequenza)
        all_bs_names = list(sequenza[0]["blendshapes"].keys())
        timeline_bs = {name: np.zeros(tot_frames) for name in all_bs_names}
        frame_to_glossa = [""] * tot_frames
        
        current_start = 0
        for idx, glossa in enumerate(sequenza):
            durata = glossa.get("durata_frame", 24)
            target_bs = glossa["blendshapes"]
            
            for i in range(durata):
                t_globale = current_start + i
                if t_globale >= tot_frames: break
                frame_to_glossa[t_globale] = glossa.get("glossa", "")
                
                for bs_name, target_val in target_bs.items():
                    val = get_ahr_value(i, durata, target_val, bs_name)
                    
                    # Crossfade
                    if i > durata - BLEND_ZONE and idx < len(sequenza) - 1:
                        next_val = sequenza[idx+1]["blendshapes"].get(bs_name, 0.0)
                        weight = (i - (durata - BLEND_ZONE)) / BLEND_ZONE
                        val = val * (1.0 - weight) + next_val * weight
                    
                    timeline_bs[bs_name][t_globale] = val
            current_start += durata

        # Applicazione Jitter Proporzionale
        for t in range(tot_frames):
            frame_data = {}
            for name in all_bs_names:
                base_val = timeline_bs[name][t]
                # Jitter basato sul valore: più il muscolo è teso, più vibra
                jitter = random.uniform(-JITTER_INT, JITTER_INT) * base_val
                frame_data[name] = round(max(0.0, min(1.0, base_val + jitter)), 3)
            
            timeline_finale.append({"frame": t, "glossa": frame_to_glossa[t], "blendshapes": frame_data})
            
    return timeline_finale

if __name__ == "__main__":
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    timeline = genera_timeline(data)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(timeline, f, indent=4, ensure_ascii=False)
    print(f"✅ Timeline generata: {len(timeline)} frame in {OUTPUT_FILE}")