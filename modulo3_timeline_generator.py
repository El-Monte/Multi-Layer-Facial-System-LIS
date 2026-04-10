import json
import random

# Lista delle 52 blendshapes (ARKit standard)
ALL_BS_KEYS = ["browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight", "jawOpen", "mouthShrugLower", "mouthFrownLeft", "mouthFrownRight", "mouthSmileLeft", "mouthSmileRight"] # Aggiungi qui le altre 42 se necessario

def smoothstep(t):
    return t * t * (3 - 2 * t)

def lerp(start, end, t):
    return start + (end - start) * t

def genera_timeline(dataset_mappato):
    timeline_finale = []
    current_bs = {key: 0.0 for key in ALL_BS_KEYS}

    for frase in dataset_mappato:
        for glossa in frase["sequenza_animazione"]:
            target_bs = glossa["blendshapes"]
            # LEGGIAMO LA DURATA DAL JSON (se non c'è, default 24 frame)
            num_frames = glossa.get("durata_frame", 24)
            
            for i in range(num_frames):
                # Easing per la fluidità
                t = smoothstep(i / num_frames)
                frame_data = {}
                
                for key in ALL_BS_KEYS:
                    start_val = current_bs.get(key, 0.0)
                    end_val = target_bs.get(key, 0.0)
                    
                    # Interpolazione + Jitter (micro-movimento umano)
                    val = lerp(start_val, end_val, t)
                    jitter = random.uniform(-0.005, 0.005) 
                    frame_data[key] = round(val + jitter, 3)
                
                timeline_finale.append({
                    "frame": len(timeline_finale), 
                    "blendshapes": frame_data
                })
            
            # Aggiorna lo stato attuale
            current_bs = target_bs

    return timeline_finale

# Carica e genera
with open("outputs/2_blendshapes_frames.json", "r") as f:
    data = json.load(f)

timeline = genera_timeline(data)

with open("outputs/3_timeline_animazione.json", "w") as f:
    json.dump(timeline, f, indent=4)

print(f"Timeline generata con {len(timeline)} frame.")