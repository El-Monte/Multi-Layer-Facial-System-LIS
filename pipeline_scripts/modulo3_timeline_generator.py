import json
import random
import math

# Lista completa standard ARKit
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

def get_gaussian_value(frame_relativo, durata_glossa, ampiezza):
    """Calcola l'impulso a campana per il marker grammaticale"""
    mu = durata_glossa / 2.0  # Il picco è a metà della parola
    # Aumentiamo leggermente sigma per rendere la curva più morbida (meno scattosa)
    sigma = durata_glossa / 3.5 
    if sigma == 0: return 0
    
    esponente = -0.5 * ((frame_relativo - mu) / sigma) ** 2
    return ampiezza * math.exp(esponente)

def genera_timeline(dataset_mappato):
    timeline_finale =[]
    
    for frase in dataset_mappato:
        
        for glossa in frase["sequenza_animazione"]:
            target_bs = glossa["blendshapes"]
            glossa_nome = glossa["glossa"]
            durata = glossa.get("durata_frame", 24)
            
            for i in range(durata):
                frame_data = {}
                
                for key in ALL_BS_KEYS:
                    # L'intensità target viene dal Modulo 2 (già smorzata dal Gain)
                    intensita_target = target_bs.get(key, 0.0)
                    
                    if intensita_target > 0:
                        impulso = get_gaussian_value(i, durata, intensita_target)
                        
                        # Jitter Dinamico: Il tremolio aumenta all'aumentare della contrazione
                        # Nessuna contrazione = nessun tremolio.
                        jitter = random.uniform(-0.005, 0.005) * impulso
                        val = impulso + jitter
                    else:
                        val = 0.0 # Valore neutro se il muscolo non è coinvolto nella glossa
                    
                    # Garantiamo che non superi mai 1.0 e non scenda sotto 0.0
                    frame_data[key] = round(max(0.0, min(1.0, val)), 3)
                
                timeline_finale.append({
                    "frame": len(timeline_finale),
                    "glossa": glossa_nome,
                    "blendshapes": frame_data
                })
    
    return timeline_finale
# Esecuzione
with open("outputs/2_blendshapes_frames.json", "r", encoding="utf-8") as f:
    data = json.load(f)

timeline = genera_timeline(data)

with open("outputs/3_timeline_animazione.json", "w", encoding="utf-8") as f:
    json.dump(timeline, f, indent=4, ensure_ascii=False)

print(f"✅ Timeline IBRIDA generata: {len(timeline)} frame.")