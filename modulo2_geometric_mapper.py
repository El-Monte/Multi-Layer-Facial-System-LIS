import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
DIZIONARIO_PATH = BASE_DIR / "calibrazione" / "dizionario_calibrato_globale.json"

# Dizionario che associa i tag LIS alle Blendshape che devono essere attivate
# Usiamo i nomi esatti che trovi nel tuo dizionario_calibrato_globale.json
LIS_MAP_CONFIG = {
    "sa": ["browDownLeft", "browDownRight", "eyeSquintLeft", "eyeSquintRight"],
    "ss": ["browInnerUp", "browOuterUpLeft", "browOuterUpRight"],
    "st": ["mouthShrugLower", "eyeSquintLeft", "eyeSquintRight"]
}

def carica_dizionario_range():
    with open(DIZIONARIO_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

RANGE_MAP = carica_dizionario_range()

def calcola_blendshapes_glossa(glossa_data, emo_globale):
    # 1. Partiamo dai valori minimi (stato di riposo) presi dal file globale
    blendshapes_attivi = {k: v.get("min", 0.0) for k, v in RANGE_MAP.items()}
    
    peso = glossa_data.get("peso", 0.5)
    
    # 2. Applichiamo la logica dei range se il tag è presente
    tag_sintattico = glossa_data.get("sint")
    
    if tag_sintattico in LIS_MAP_CONFIG:
        muscoli_da_attivare = LIS_MAP_CONFIG[tag_sintattico]
        
        for bs_name in muscoli_da_attivare:
            if bs_name in RANGE_MAP:
                r = RANGE_MAP[bs_name]
                # Formula: min + (peso * (max - min))
                valore = r["min"] + (peso * (r["max"] - r["min"]))
                blendshapes_attivi[bs_name] = round(valore, 3)
            
    return blendshapes_attivi

def esegui_mappatura():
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

    print(f"✅ Mappatura completata! Salvato in: {OUTPUT_FILE}")

if __name__ == "__main__":
    esegui_mappatura()