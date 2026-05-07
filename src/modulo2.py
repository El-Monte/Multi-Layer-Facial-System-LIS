import json
from pathlib import Path

# --- CONFIGURAZIONE ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
KB_PATH = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
ARKIT_LIMITS = BASE_DIR / "calibrazione" / "dizionario_calibrato_globale.json"
DURATE_KB = BASE_DIR / "calibrazione" / "durate_per_tratto.json"

# --- PARAMETRI ---
BOOST_FACTOR = 1.4  # Moltiplicatore per amplificare solo le espressioni "generate"

# Caricamento dati esterni
with open(ARKIT_LIMITS, 'r', encoding='utf-8') as f: RANGE_MAP = json.load(f)
with open(KB_PATH, 'r', encoding='utf-8') as f:
    KB = json.load(f)
    FIRME = KB.get("firme_singole", {})
    PROTOTIPI = KB.get("prototipi_categoria", {})
with open(DURATE_KB, 'r', encoding='utf-8') as f: DURATE_KB = json.load(f)

def genera_mouthing(radice):
    """Crea la posa della bocca base (A, O, I) per la parola."""
    r = radice.lower()
    if any(v in r for v in ['a', 'e']): return {"jawOpen": 0.20, "mouthStretchLeft": 0.15, "mouthStretchRight": 0.15}
    if any(v in r for v in ['o', 'u']): return {"mouthFunnel": 0.35, "mouthPucker": 0.20}
    if 'i' in r: return {"mouthStretchLeft": 0.25, "mouthStretchRight": 0.25, "mouthClose": 0.1}
    return {}

def calcola_durata(glossa_data):
    """Recupera la durata media dal file creato dallo script scientifico."""
    tratto = glossa_data.get("tratto", "neutral")
    return DURATE_KB.get(tratto, 89)

def determina_posa_muscolare(glossa_data):
    nome = glossa_data.get("p", "").upper()
    tratto = glossa_data.get("tratto", "neutral")
    firma = glossa_data.get("firma", "DEFAULT")
    peso = glossa_data.get("peso", 0.5)
    
    # 1. Base Neutra
    bs_target = {k: v.get("min", 0.0) for k, v in RANGE_MAP.items()}

    # --- FIX 1: FILTRO ANTI-BLINK ---
    # Escludiamo i blink dai calcoli di posa fissa
    bs_da_escludere = ["eyeBlinkLeft", "eyeBlinkRight"]

    # 2. Logica Prototipo (Sinergia)
    if tratto in PROTOTIPI:
        for bs, val in PROTOTIPI[tratto].items():
            if bs in bs_da_escludere: continue # Salta i blink
            bs_target[bs] = min(1.0, val * peso * BOOST_FACTOR)

    # 3. Logica Firma (Firma Reale)
    if firma != "DEFAULT" and firma in FIRME:
        for bs, val in FIRME[firma]["blendshapes"].items():
            # FILTRO ANTI-BLINK: Ignora i blink salvati nella firma
            if bs in ["eyeBlinkLeft", "eyeBlinkRight"]: 
                continue 
            bs_target[bs] = min(1.0, bs_target.get(bs, 0) + (val * peso * BOOST_FACTOR))
    return {k: round(v, 3) for k, v in bs_target.items()}

def esegui_mappatura():
    with open(INPUT_FILE, "r", encoding="utf-8") as f: dataset_llm = json.load(f)
    dataset_mappato = []
    
    for frase in dataset_llm:
        anim_seq = []
        for glossa in frase.get("sequenza", []):
            anim_seq.append({
                "glossa": glossa["p"].upper(),
                "blendshapes": determina_posa_muscolare(glossa),
                "durata_frame": calcola_durata(glossa)
            })
        dataset_mappato.append({"sequenza_animazione": anim_seq})

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f: 
        json.dump(dataset_mappato, f, indent=4, ensure_ascii=False)

if __name__ == "__main__": esegui_mappatura()