import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"

# --- DIZIONARIO FISSO (Mappatura Tag LIS -> ARKit Blendshapes) ---
LIS_TO_ARKIT_MAP = {
    # Sintassi
    "sa": {"browDownLeft": 1.0, "browDownRight": 1.0, "browInnerUp": 0.0},
    "ss": {"browInnerUp": 1.0, "browOuterUpLeft": 1.0, "browOuterUpRight": 1.0},
    "st": {"eyeSquintLeft": 0.6, "eyeSquintRight": 0.6},
    # Morfologia
    "gg": {"cheekPuff": 1.0},
    "pl": {"mouthRollUpper": 0.7, "mouthRollLower": 0.7, "mouthPucker": 0.5},
    "dl": {"jawOpen": 0.2, "mouthShrugLower": 0.8}
}

def calcola_blendshapes_glossa(glossa_data):
    blendshapes_attivi = {}
    peso_corrente = glossa_data.get("peso", 1.0)
    
    # tag sintattici
    if "sint" in glossa_data and glossa_data["sint"] in LIS_TO_ARKIT_MAP:
        for bs_name, bs_max_val in LIS_TO_ARKIT_MAP[glossa_data["sint"]].items():
            blendshapes_attivi[bs_name] = round(bs_max_val * peso_corrente, 3)

    # tag morfologici
    if "morf" in glossa_data and glossa_data["morf"] in LIS_TO_ARKIT_MAP:
        for bs_name, bs_max_val in LIS_TO_ARKIT_MAP[glossa_data["morf"]].items():
            blendshapes_attivi[bs_name] = round(bs_max_val * peso_corrente, 3)
            
    return blendshapes_attivi

def esegui_mappatura():
    if not INPUT_FILE.exists():
        print(f"ERRORE: Non trovo il file {INPUT_FILE}. Esegui prima il Modulo 1.")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        dataset_llm = json.load(f)

    dataset_mappato =[]

    for frase_data in dataset_llm:
        frase_mappata = {
            "testo_originale_ita": frase_data.get("testo_originale_ita"),
            "metadata": frase_data.get("metadata"),
            "sequenza_animazione":[]
        }

        for glossa in frase_data.get("sequenza",[]):
            nuova_glossa = {
                "glossa": glossa["p"],
                "peso_llm": glossa.get("peso", 1.0),
                "blendshapes": calcola_blendshapes_glossa(glossa)
            }
            frase_mappata["sequenza_animazione"].append(nuova_glossa)
            
        dataset_mappato.append(frase_mappata)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as out_file:
        json.dump(dataset_mappato, out_file, indent=4, ensure_ascii=False)

    print(f"Mappatura completata! Risultati salvati in: {OUTPUT_FILE}")

if __name__ == "__main__":
    esegui_mappatura()