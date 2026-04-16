import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
DIZIONARIO_PATH = BASE_DIR / "calibrazione" / "dizionario_calibrato_globale.json"

# Caricamento del dizionario globale
with open(DIZIONARIO_PATH, 'r', encoding='utf-8') as f:
    RANGE_MAP = json.load(f)

# Configurazione muscoli per ogni tag LIS
# Nota: puoi aggiungere qui tutte le combinazioni che ti servono
LIS_MAP_CONFIG = {
    "sa": ["browDownLeft", "browDownRight", "eyeSquintLeft", "eyeSquintRight"],
    "ss": ["browInnerUp", "browOuterUpLeft", "browOuterUpRight"],
    "st": ["mouthShrugLower", "mouthFrownLeft", "mouthFrownRight"],
    "gg": ["jawOpen", "cheekPuff"],
    "pl": ["browDownLeft", "browDownRight", "mouthShrugLower", "mouthPucker"]
}

GAIN_FISIOLOGICO = 0.55  # <-- CALIBRA QUESTO PER L'MSE. Se 0.55 è troppo basso, alza a 0.6

def calcola_blendshapes_glossa(glossa_data, emo_globale):
    # 1. Inizializziamo con i valori minimi (Base Neutra)
    blendshapes_attivi = {k: v.get("min", 0.0) for k, v in RANGE_MAP.items()}
    
    peso = glossa_data.get("peso", 0.5)
    
    # 2. Applichiamo le regole (Sintassi e Morfologia)
    # Se il tag esiste in LIS_MAP_CONFIG, aggiorniamo i valori
    for tipo in ["sint", "morf"]:
        tag = glossa_data.get(tipo)
        if tag in LIS_MAP_CONFIG:
            for bs_name in LIS_MAP_CONFIG[tag]:
                if bs_name in RANGE_MAP:
                    r = RANGE_MAP[bs_name]
                    # Formula: min + (peso * (max - min))
                    valore = r["min"] + (peso * (r["max"] - r["min"]))
                    blendshapes_attivi[bs_name] = round(valore, 3)
            
    return blendshapes_attivi

def esegui_mappatura():
    if not INPUT_FILE.exists():
        print(f"ERRORE: Non trovo {INPUT_FILE}")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        dataset_llm = json.load(f)

    dataset_mappato = []
    
    for frase_data in dataset_llm:
        frase_mappata = {
            "testo_originale_ita": frase_data.get("testo_originale_ita"),
            "sequenza_animazione": []
        }
        
        for glossa in frase_data.get("sequenza", []):
            nuova_glossa = {
                "glossa": glossa["p"],
                "peso_llm": glossa.get("peso", 0.5),
                "durata_frame": glossa.get("durata_frame", 24),
                "blendshapes": calcola_blendshapes_glossa(glossa, "NEUTRAL")
            }
            frase_mappata["sequenza_animazione"].append(nuova_glossa)
        dataset_mappato.append(frase_mappata)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out_file:
        json.dump(dataset_mappato, out_file, indent=4, ensure_ascii=False)
    print(f"✅ Mappatura completata. Risultati in: {OUTPUT_FILE}")

if __name__ == "__main__":
    esegui_mappatura()