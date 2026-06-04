import json
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
KB_PATH = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
ARKIT_LIMITS = BASE_DIR / "calibrazione" / "dizionario_calibrato_globale.json"
DURATE_CLUSTER_PATH = BASE_DIR / "calibrazione" / "durate_cluster.json"

# --- PARAMETRI ---
VELOCITY_FACTOR = 0.75 
DURATA_MINIMA = 20
DURATA_DEFAULT = 40

# Blendshapes della bocca per il boost del Layer 1 e 2
MOUTH_BS = [
    "cheekPuff", "mouthPucker", "mouthFunnel", "jawOpen", "mouthClose",
    "mouthLowerDownLeft", "mouthLowerDownRight", "mouthRollLower",
    "mouthFrownLeft", "mouthFrownRight", "mouthPressLeft", "mouthPressRight"
]

# --- DEFINIZIONI LAYER (Valori fissi per L0) ---
SINTASSI_RULES = {
    "polar_question": {"browInnerUp": 0.8, "browOuterUpLeft": 0.7, "browOuterUpRight": 0.7},
    "wh_question":    {"browDownLeft": 0.9, "browDownRight": 0.9},
    "negation":       {"mouthFrownLeft": 0.6, "mouthFrownRight": 0.6},
    "topic":          {"browInnerUp": 0.6, "eyeSquintLeft": 0.4, "eyeSquintRight": 0.4},
    "conditional":    {"browInnerUp": 0.8, "jawForward": 0.3},
    "statement":      {}
}

MOUTH_GESTURES_RULES = {
    "lp":    {"mouthPucker": 0.9, "mouthFunnel": 0.4},
    "pc":    {"cheekPuff": 1.0, "mouthClose": 0.5},
    "lp_pc": {"mouthPucker": 0.8, "cheekPuff": 0.8},
    "om":    {"jawOpen": 0.8, "mouthClose": 0.0},
    "tl":    {"mouthLowerDownLeft": 0.8, "mouthLowerDownRight": 0.8},
    "null":  {}
}

def carica_risorse():
    with open(ARKIT_LIMITS, 'r', encoding='utf-8') as f: rm = json.load(f)
    with open(KB_PATH, 'r', encoding='utf-8') as f: kb = json.load(f)
    durate_c = {}
    if DURATE_CLUSTER_PATH.exists():
        with open(DURATE_CLUSTER_PATH, 'r', encoding='utf-8') as f: durate_c = json.load(f)
    return rm, kb, durate_c

RANGE_MAP, KB, DURATE_CLUSTER = carica_risorse()
FIRME = KB.get("firme_singole", {})
PROTOTIPI = KB.get("prototipi_categoria", {})

def calcola_durata_ottimizzata(id_firma, tratto_llm):
    """Fix Problema 3: Logica di lookup corretta."""
    id_upper = id_firma.upper()
    durata_base = DURATA_DEFAULT
    
    if id_upper in FIRME:
        durata_base = FIRME[id_upper]["durata_originale"]
    else:
        # Se non c'è la firma, cerchiamo se il tratto LLM corrisponde a un cluster noto
        # Cerchiamo tra i nomi dei cluster salvati nella KB (es: ASSERTIVO, MOUTH_OU...)
        # Nota: tratto_llm deve essere mappato correttamente al nome del cluster
        for nome_cluster, dur in DURATE_CLUSTER.items():
            if tratto_llm.lower() in nome_cluster.lower():
                durata_base = dur
                break
                
    return max(int(durata_base * VELOCITY_FACTOR), DURATA_MINIMA)

def fondi_livelli_gerarchici(l0_sint, l1_less, l2_morf, peso_llm):
    """Fix Problema 1 e 2: Gerarchia corretta e Boost selettivo."""
    # 1. Inizializzazione (Pavimento)
    faccia = {bs: limit["min"] for bs, limit in RANGE_MAP.items()}
    
    # 2. LAYER 1: LESSICO (Data-driven)
    # Applichiamo boost 1.4 solo alla bocca, 1.0 al resto
    for bs, val_less in l1_less.items():
        boost = 1.4 if bs in MOUTH_BS else 1.0
        faccia[bs] = val_less * peso_llm * boost
        
    # 3. LAYER 2: MOUTH GESTURES (Morfemi)
    # Sovrascrivono la bocca di L1, ma non toccano L0
    for bs, val_morf in l2_morf.items():
        if bs in MOUTH_BS:
            faccia[bs] = val_morf # Valore già "carico" dal dizionario
            
    # 4. LAYER 0: SINTASSI (Grammatica)
    # Sovrascrittura finale e assoluta. Valori fissi, NO BOOST.
    for bs, val_sint in l0_sint.items():
        faccia[bs] = val_sint

    # Clipping finale di sicurezza
    for bs in faccia:
        faccia[bs] = round(float(np.clip(faccia[bs], RANGE_MAP[bs]["min"], RANGE_MAP[bs]["max"])), 3)
        
    return faccia

def esegui_mappatura():
    print(f"🎬 Modulo 2: Fix Gerarchia Layer e Durate...")
    with open(INPUT_FILE, "r", encoding="utf-8") as f: dataset = json.load(f)
    if isinstance(dataset, dict): dataset = [dataset]

    output = []
    for frase in dataset:
        tipo_sintassi = frase.get("metadata", {}).get("costruzione_sintattica", "statement")
        l0 = SINTASSI_RULES.get(tipo_sintassi, {})
        
        seq_animata = []
        for g in frase.get("sequenza", []):
            # Recupero L1 (Lessico/KB)
            l1 = FIRME[g.get("firma", "").upper()]["blendshapes"].copy() if g.get("firma", "").upper() in FIRME else PROTOTIPI.get(g.get("tratto", "neutral"), PROTOTIPI.get("neutral", {})).copy()
            # Recupero L2 (Mouth Gesture)
            l2 = MOUTH_GESTURES_RULES.get(g.get("mouth_gesture", "null"), {})
            
            # Fusione corretta
            posa = fondi_livelli_gerarchici(l0, l1, l2, g.get("peso", 1.0))
            durata = calcola_durata_ottimizzata(g.get("firma", ""), g.get("tratto", "neutral"))
            
            seq_animata.append({
                "glossa": g["p"].upper(),
                "blendshapes": posa,
                "durata_frame": durata
            })
            
        output.append({
            "metadata": {"costruzione_sintattica": tipo_sintassi},
            "sequenza_animazione": seq_animata
        })

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"✅ Modulo 2 Aggiornato.")

if __name__ == "__main__":
    esegui_mappatura()