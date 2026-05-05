import json
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE  = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
KB_PATH     = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
ARKIT_LIMITS_PATH = BASE_DIR / "calibrazione" / "dizionario_calibrato_globale.json"
DURATE_KB   = BASE_DIR / "calibrazione" / "durate_per_tratto.json" 

# --- PARAMETRO DI OTTIMIZZAZIONE ---
BOOST_FACTOR = 1.4  # Amplifica l'espressività per renderla leggibile in 3D

# Caricamento Risorse
with open(ARKIT_LIMITS_PATH, 'r', encoding='utf-8') as f: RANGE_MAP = json.load(f)
with open(KB_PATH, 'r', encoding='utf-8') as f:
    KB = json.load(f)
    FIRME = KB.get("firme_singole", {})
    PROTOTIPI = KB.get("prototipi_categoria", {})

# Caricamento durate scientifiche basate sui tuoi dati reali
with open(DURATE_KB, 'r', encoding='utf-8') as f:
    DURATE_KB = json.load(f)

def genera_mouthing(radice):
    """Genera una posa base della bocca per il mouthing basato sulla radice."""
    r = radice.lower()
    if any(v in r for v in ['a', 'e']): return {"jawOpen": 0.20, "mouthStretchLeft": 0.15, "mouthStretchRight": 0.15}
    if any(v in r for v in ['o', 'u']): return {"mouthFunnel": 0.35, "mouthPucker": 0.20}
    if 'i' in r: return {"mouthStretchLeft": 0.25, "mouthStretchRight": 0.25, "mouthClose": 0.1}
    return {}

def calcola_durata(glossa_data):
    """Usa la media scientifica calcolata dai tuoi video per tratto."""
    tratto = glossa_data.get("tratto", "neutral")
    return DURATE_KB.get(tratto, 89) # Fallback alla media globale di 89 frame

def determina_posa_muscolare(glossa_data):
    """Crea la posa combinando Prototipo (Tratto) + Firma (Segno) + Mouthing."""
    nome = glossa_data.get("p", "").upper()
    tratto = glossa_data.get("tratto", "neutral")
    firma = glossa_data.get("firma", "DEFAULT")
    radice = glossa_data.get("radice_labiale", nome[:3])
    peso = glossa_data.get("peso", 0.5)
    
    # 1. Baseline Neutra (da RANGE_MAP)
    bs_target = {k: v.get("min", 0.0) for k, v in RANGE_MAP.items()}

    # 2. LOGICA PROTOTIPO (Base espressiva del tratto)
    if tratto in PROTOTIPI:
        for bs, val in PROTOTIPI[tratto].items():
            bs_target[bs] = min(1.0, val * peso * BOOST_FACTOR)

    # 3. LOGICA FIRMA (Additiva: aggiunge specificità)
    if firma != "DEFAULT" and firma in FIRME:
        for bs, val in FIRME[firma]["blendshapes"].items():
            bs_target[bs] = min(1.0, bs_target.get(bs, 0) + (val * peso * BOOST_FACTOR))

    # 4. LOGICA MOUTHING (Priorità linguistica)
    labiale = genera_mouthing(radice)
    for bs, val in labiale.items():
        bs_target[bs] = max(bs_target.get(bs, 0), min(1.0, val * peso * BOOST_FACTOR))

    return {k: round(v, 3) for k, v in bs_target.items()}

def esegui_mappatura():
    if not INPUT_FILE.exists(): 
        print("❌ File di analisi LLM non trovato.")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f: 
        dataset_llm = json.load(f)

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
    print(f"✅ Pipeline Mappatura completata. File generato: {OUTPUT_FILE}")

if __name__ == "__main__":
    esegui_mappatura()