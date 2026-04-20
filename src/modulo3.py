import json
import random
import math
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"

# --- 1. DEFINIZIONE COSTANTI BIOMECCANICHE (Muscle Groups) ---
# k_attack: velocità di contrazione (più alto = più scattante)
# k_release: velocità di rilascio (più basso = più lento/inerziale)
MUSCLE_GROUPS = {
    "FAST":   {"k_attack": 8.0, "k_release": 4.5}, # Sopracciglia, Occhi (Segnali Grammaticali)
    "MEDIUM": {"k_attack": 6.0, "k_release": 3.0}, # Labbra, Bocca (Mouthing/Articolazione)
    "SLOW":   {"k_attack": 4.0, "k_release": 3.5}  # Mascella, Guance (Massa Ossea/Adiposa)
}

# Mappatura dei 52 Blendshapes nei gruppi
def get_muscle_group(bs_name):
    fast_keys = ["brow", "eyeWide", "eyeSquint"]
    slow_keys = ["jaw", "cheek", "nose"]
    
    if any(k in bs_name for k in fast_keys): return "FAST"
    if any(k in bs_name for k in slow_keys): return "SLOW"
    return "MEDIUM" # Default per tutta l'area della bocca

# --- 2. FUNZIONE GAUSSIANA ASIMMETRICA E GRUPPO-DIPENDENTE ---
def get_gaussian_value(frame_relativo, durata_glossa, ampiezza, bs_name):
    mu = durata_glossa / 2.0
    group_name = get_muscle_group(bs_name)
    cfg = MUSCLE_GROUPS[group_name]
    
    # Calcolo Sigma basato sul gruppo muscolare
    if frame_relativo < mu:
        sigma = durata_glossa / cfg["k_attack"]
    else:
        sigma = durata_glossa / cfg["k_release"]
        
    if sigma == 0: return 0
    
    esponente = -0.5 * ((frame_relativo - mu) / sigma) ** 2
    return ampiezza * math.exp(esponente)

def genera_timeline(dataset_mappato):
    timeline_finale = []
    
    for frase in dataset_mappato:
        metadata = frase.get("metadata", {})
        tipo_frase = metadata.get("tipo_frase", "statement")
        
        for glossa in frase["sequenza_animazione"]:
            target_bs = glossa["blendshapes"]
            glossa_nome = glossa["glossa"]
            durata = glossa.get("durata_frame", 24)
            
            # --- NOVITÀ: RILEVAMENTO TAG DALL'INPUT ---
            # Dobbiamo sapere se la glossa ha tag morfologici (pl, gg)
            # Nota: assicurati che il Modulo 2 passi i tag originali!
            morf = glossa.get("morf", "") 

            for i in range(durata):
                frame_data = {}
                for bs_name, intensita_target in target_bs.items():
                    
                    # 1. BASE DEFAULT
                    base = 0.05 

                    # 2. BIAS MORFOLOGICO (POSTURA TENUTA)
                    # Se è PICCOLO, teniamo gli occhi strizzati di base
                    if morf == "pl":
                        if "eyeSquint" in bs_name: base = 0.35 # L'occhio non scende sotto 0.35
                        if "mouthPucker" in bs_name: base = 0.15 # Le labbra restano tese
                    
                    # Se è GRANDE, teniamo le guance o le labbra un po' più gonfie
                    elif morf == "gg":
                        if "cheekPuff" in bs_name or "mouthPucker" in bs_name: base = 0.30

                    # 3. IMPULSO GAUSSIANO (Si somma alla base)
                    impulso = 0
                    if intensita_target > 0:
                        # Usiamo la nostra funzione asimmetrica e muscle-group dependent
                        impulso = get_gaussian_value(i, durata, intensita_target, bs_name)
                    
                    val = base + impulso
                    
                    # JITTER PROPORZIONALE
                    jitter = random.uniform(-0.005, 0.005) * (val + 0.1)
                    
                    frame_data[bs_name] = round(max(0.0, min(1.0, val + jitter)), 3)
                
                timeline_finale.append({
                    "frame": len(timeline_finale),
                    "glossa": glossa_nome,
                    "blendshapes": frame_data
                })
    return timeline_finale

if __name__ == "__main__":
    if not INPUT_FILE.exists():
        print(f"❌ Errore: Manca {INPUT_FILE}")
    else:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        timeline = genera_timeline(data)
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(timeline, f, indent=4, ensure_ascii=False)
        print(f"✅ Timeline BIOMETRICA generata: {len(timeline)} frame.")