import json
from cv2 import norm
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
KB_PATH = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
ARKIT_LIMITS = BASE_DIR / "calibrazione" / "dizionario_calibrato_globale.json"
GLOSS_NORM_PATH = BASE_DIR / "calibrazione" / "gloss_normalization.json"

def carica_risorse():
    with open(ARKIT_LIMITS, 'r', encoding='utf-8') as f: rm = json.load(f)
    with open(KB_PATH, 'r', encoding='utf-8') as f: kb = json.load(f)
    with open(GLOSS_NORM_PATH, 'r', encoding='utf-8') as f:
        norm = {k.upper(): v.upper() for k, v in json.load(f).items() 
            if not k.startswith("_comment")}
    return rm, kb, norm
    
RANGE_MAP, KB, GLOSS_NORM = carica_risorse()
FIRME = KB.get("firme_singole", {})
PROTOTIPI = KB.get("prototipi_categoria", {})

def determina_posa_muscolare(glossa_data):
    # ESTRAZIONE CHIAVI (dal Modulo 1)
    id_firma = glossa_data.get("firma", "").upper()
    id_glossa = glossa_data.get("p", "").upper()
    tratto_llm = glossa_data.get("tratto", "neutral")
    intensita = glossa_data.get("peso", 1.0)
    
    bs_target = {bs: dati["min"] for bs, dati in RANGE_MAP.items()}
    dati_muscolari = None
    # Normalizzazione morfologica: VUOLE → VOLERE, VIENI → VENIRE, ecc.
    id_firma   = GLOSS_NORM.get(id_firma, id_firma)
    id_glossa  = GLOSS_NORM.get(id_glossa, id_glossa)

    # --- LOGICA DI MATCHING GERARCHICA ---
    if id_firma in FIRME:
        dati_muscolari = FIRME[id_firma]["blendshapes"]
        print(f"   [FIRMA]  Trovata corrispondenza esatta per firma: {id_firma}")
    elif id_glossa in FIRME:
        dati_muscolari = FIRME[id_glossa]["blendshapes"]
        print(f"   [GLOSSA] Trovata firma tramite nome glossa: {id_glossa}")
    elif tratto_llm in PROTOTIPI:
        dati_muscolari = PROTOTIPI[tratto_llm]
        print(f"   [TRATTO] Fallback su prototipo cluster: {tratto_llm}")
    else:
        dati_muscolari = PROTOTIPI.get("neutral", {})
        print(f"   [DEF]    Fallback estremo su Neutral")

    # APPLICAZIONE VALORI
    for bs, val_raw in dati_muscolari.items():
        if bs not in RANGE_MAP: continue
        
        # Boost standard (possiamo alzare GAZE_BOOST qui se serve)
        boost = 1.4
        if "eyeLook" in bs: boost = 1.0 # Per ora teniamo 1.0 per gli occhi
        
        val_finale = val_raw * intensita * boost
        bs_target[bs] = float(np.clip(val_finale, RANGE_MAP[bs]["min"], RANGE_MAP[bs]["max"]))
        
        

    return {k: round(v, 3) for k, v in bs_target.items()}

def esegui_mappatura():
    print(f"🎬 Modulo 2: Avvio mappatura Biomeccanica...")
    with open(INPUT_FILE, "r", encoding="utf-8") as f: dataset = json.load(f)
    
    output = []
    for frase in dataset:
        seq = []
        for g in frase.get("sequenza", []):
            posa = determina_posa_muscolare(g)
            
            # Durata: priorità alla firma originale, altrimenti 80 frame
            durata = FIRME.get(g.get("firma", "").upper(), {}).get("durata_originale", 80)
            
            seq.append({
                "glossa": g["p"].upper(),
                "blendshapes": posa,
                "durata_frame": durata
            })
        output.append({"sequenza_animazione": seq})

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f: 
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"✅ Generato: {OUTPUT_FILE}")

if __name__ == "__main__": esegui_mappatura()