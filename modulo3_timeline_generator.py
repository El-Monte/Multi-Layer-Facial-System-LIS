import json

# Lista completa delle 52 blendshapes ARKit
ALL_BS_KEYS = [
    "browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight",
    "cheekPuff", "cheekSquintLeft", "cheekSquintRight", "eyeBlinkLeft", "eyeBlinkRight",
    "eyeLookDownLeft", "eyeLookDownRight", "eyeLookInLeft", "eyeLookInRight",
    "eyeLookOutLeft", "eyeLookOutRight", "eyeLookUpLeft", "eyeLookUpRight",
    "eyeSquintLeft", "eyeSquintRight", "eyeWideLeft", "eyeWideRight",
    "jawForward", "jawLeft", "jawOpen", "jawRight", "mouthClose", "mouthDimpleLeft",
    "mouthDimpleRight", "mouthFrownLeft", "mouthFrownRight", "mouthFunnel",
    "mouthLeft", "mouthLowerDownLeft", "mouthLowerDownRight", "mouthPressLeft",
    "mouthPressRight", "mouthPucker", "mouthRight", "mouthRollLower", "mouthRollUpper",
    "mouthShrugLower", "mouthShrugUpper", "mouthSmileLeft", "mouthSmileRight",
    "mouthStretchLeft", "mouthStretchRight", "mouthUpperUpLeft", "mouthUpperUpRight",
    "noseSneerLeft", "noseSneerRight"
]

def smoothstep(t):
    return t * t * (3 - 2 * t)

def lerp(start, end, t):
    return start + (end - start) * t
LOOKAHEAD = 5 # Il viso inizia l'espressione 5 frame prima del segno
def genera_timeline(dataset_mappato):
    timeline_finale = []
    
    # Stato iniziale: neutro (tutto a 0)
    current_bs = {key: 0.0 for key in ALL_BS_KEYS}

    for frase in dataset_mappato:
        for glossa in frase["sequenza_animazione"]:
            target_bs = glossa["blendshapes"]
            peso = glossa.get("peso_llm", 0.5)
            num_frames = int(5 + (peso * 20))
            
            for i in range(num_frames):
                t = smoothstep(i / num_frames)
                frame_data = {}
                
                # Applichiamo l'interpolazione su TUTTE le 52 chiavi
                for key in ALL_BS_KEYS:
                    start_val = current_bs.get(key, 0.0)
                    end_val = target_bs.get(key, 0.0) # Se non c'è nel target, è 0.0
                    frame_data[key] = round(lerp(start_val, end_val, t), 3)
                
                timeline_finale.append({"frame": len(timeline_finale), "blendshapes": frame_data})
                current_bs = frame_data # Aggiorniamo la memoria per il prossimo frame

    return timeline_finale

# Carica ed esegui
with open("outputs/2_blendshapes_frames.json", "r") as f:
    dataset = json.load(f)

timeline = genera_timeline(dataset)

with open("outputs/3_timeline_animazione.json", "w") as f:
    json.dump(timeline, f, indent=4)