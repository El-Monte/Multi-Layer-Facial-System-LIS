import json
import random
import math

# Lista delle 52 blendshapes (ARKit standard)
# Assicurati che questa lista sia completa rispetto al tuo dataset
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
    "mouthShrugUpper", "mouthRollLower", "mouthRollUpper", "mouthFrownLeft"
]
def sigmoid(t):
    """
    Funzione Sigmoide: parte lenta, accelera al centro, rallenta alla fine.
    Simula l'inerzia muscolare.
    """
    # k = 12 controlla quanto è "ripida" la curva
    return 1 / (1 + math.exp(-12 * (t - 0.5)))

def lerp(start, end, t):
    """Interpolazione lineare"""
    return start + (end - start) * t

def genera_timeline(dataset_mappato):
    timeline_finale = []
    # Stato iniziale neutro
    current_bs = {key: 0.0 for key in ALL_BS_KEYS}

    for frase in dataset_mappato:
        for glossa in frase["sequenza_animazione"]:
            target_bs = glossa["blendshapes"]
            # Durata dinamica letta dall'LLM (se non c'è, default 24 frame)
            num_frames = glossa.get("durata_frame", 24)
            
            for i in range(num_frames):
                # t normalizzato (0 a 1)
                t_raw = i / num_frames
                # Applichiamo la sigmoide
                t = sigmoid(t_raw)
                
                frame_data = {}
                for key in ALL_BS_KEYS:
                    start_val = current_bs.get(key, 0.0)
                    end_val = target_bs.get(key, 0.0)
                    
                    # Interpolazione
                    val = lerp(start_val, end_val, t)
                    
                    # Jitter: micro-oscillazione naturale (rumore biologico)
                    jitter = random.uniform(-0.005, 0.005)
                    frame_data[key] = round(max(0.0, val + jitter), 3)
                
                timeline_finale.append({
                    "frame": len(timeline_finale), 
                    "blendshapes": frame_data
                })
            
            # Aggiorniamo lo stato corrente per la glossa successiva
            current_bs = target_bs

    return timeline_finale

# Carica e genera
try:
    with open("outputs/2_blendshapes_frames.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    timeline = genera_timeline(data)

    with open("outputs/3_timeline_animazione.json", "w", encoding="utf-8") as f:
        json.dump(timeline, f, indent=4, ensure_ascii=False)

    print(f"✅ Timeline generata con {len(timeline)} frame.")
except FileNotFoundError:
    print("❌ ERRORE: Non trovo il file 'outputs/2_blendshapes_frames.json'. Esegui prima il Modulo 2!")