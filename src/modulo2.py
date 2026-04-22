import json
import math
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE  = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
KB_PATH     = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
ARKIT_LIMITS_PATH = BASE_DIR / "calibrazione" / "dizionario_calibrato_globale.json"

# 1. Caricamento limiti fisici ARKit (Anatomia)
with open(ARKIT_LIMITS_PATH, 'r', encoding='utf-8') as f:
    RANGE_MAP = json.load(f)

# 2. Caricamento Conoscenza Biometrica (Cervello)
with open(KB_PATH, 'r', encoding='utf-8') as f:
    KB = json.load(f)
    FIRME = KB.get("firme_singole", {})
    PROTOTIPI = KB.get("prototipi_categoria", {})

# --- LOGICA 1: GENERAZIONE MOUTHING (Sillabico) ---
def genera_mouthing(parola_ita):
    prefisso = parola_ita.lower()[:3]
    if any(v in prefisso for v in ['a', 'e']):
        return {"jawOpen": 0.20, "mouthStretchLeft": 0.15, "mouthStretchRight": 0.15}
    if any(v in prefisso for v in ['o', 'u']):
        return {"mouthPucker": 0.35, "mouthFunnel": 0.20}
    if 'i' in prefisso:
        return {"mouthStretchLeft": 0.25, "mouthStretchRight": 0.25, "mouthClose": 0.1}
    return {}

# --- LOGICA 2: GESTIONE DURATA (Data-Driven) ---
def calcola_durata(glossa_data):
    nome = glossa_data.get("p", "").upper()
    tratto = glossa_data.get("tratto", "")
    
    # A. Se abbiamo la durata reale del sordo, usiamola
    if nome in FIRME:
        return FIRME[nome]["durata_originale"]
    
    # B. Se è un prototipo, usiamo la media della categoria (se implementata) o fallback
    durata_base = 24 # Default 1 secondo
    if tratto == "wh_question": durata_base = 32
    if tratto == "size_plus": durata_base = 35
    
    # C. Adattamento in base alla parola nuova
    return int(durata_base + (len(nome) * 0.5))

# --- LOGICA 3: CALCOLO BLENDSHAPES (Hierarchy) ---
def determina_posa_muscolare(glossa_data):
    nome = glossa_data.get("p", "").upper().strip("?!., ")
    tratto_richiesto = glossa_data.get("tratto", "")
    peso = glossa_data.get("peso", 0.5)
    
    # Baseline Neutra
    bs_target = {k: v.get("min", 0.0) for k, v in RANGE_MAP.items()}

    # LIVELLO 1: FIRMA REALE (Match esatto)
    if nome in FIRME:
        print(f"   🎯 Usando FIRMA REALE per: {nome}")
        for bs, val in FIRME[nome]["blendshapes"].items():
            bs_target[bs] = round(val * peso, 3)

    # LIVELLO 2: PROTOTIPO DI CATEGORIA (Generalizzazione)
    elif tratto_richiesto in PROTOTIPI:
        print(f"   🧬 Usando PROTOTIPO '{tratto_richiesto}' per: {nome}")
        for bs, val in PROTOTIPI[tratto_richiesto].items():
            bs_target[bs] = round(val * peso, 3)

    # LIVELLO 3: MOUTHING GENERATIVO (Sempre sommato)
    labiale = genera_mouthing(nome)
    for bs, val in labiale.items():
        # Il labiale si somma solo se non "rompe" la posa esistente
        bs_target[bs] = max(bs_target.get(bs, 0), round(val * peso, 3))

    return bs_target

def esegui_mappatura():
    if not INPUT_FILE.exists(): return
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        dataset_llm = json.load(f)

    dataset_mappato = []
    for frase in dataset_llm:
        anim_seq = []
        for glossa in frase.get("sequenza", []):
            anim_seq.append({
                "glossa": glossa["p"].upper(),
                "tratto": glossa.get("tratto", ""),
                "blendshapes": determina_posa_muscolare(glossa),
                "durata_frame": calcola_durata(glossa)
            })
        dataset_mappato.append({
            "testo_originale_ita": frase.get("testo_originale_ita"),
            "metadata": frase.get("metadata", {}),
            "sequenza_animazione": anim_seq
        })

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(dataset_mappato, f, indent=4, ensure_ascii=False)
    print(f"✅ Mappatura terminata. File generato: {OUTPUT_FILE}")

if __name__ == "__main__":
    esegui_mappatura()