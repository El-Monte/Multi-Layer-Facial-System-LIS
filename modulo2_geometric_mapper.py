import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"

# --- DIZIONARIO FISSO LIS (Valori calibrati su dati empirici MediaPipe) ---
LIS_TO_ARKIT_MAP = {
    # Sintassi: WH-Question (sa) - Basato su segno "CHI"
    "sa": {
        "browDownLeft": 0.84, 
        "browDownRight": 0.84, 
        "eyeSquintLeft": 0.53, 
        "eyeSquintRight": 0.53
    },
    
    # Sintassi: Yes/No (ss) - Manteniamo alti i valori per sollevamento
    "ss": {
        "browInnerUp": 0.90, 
        "browOuterUpLeft": 0.90, 
        "browOuterUpRight": 0.90
    },
    
    # Sintassi: Negazione (st) - Basato su segno "NO"
    "st": {
        "mouthShrugLower": 0.70, 
        "eyeSquintLeft": 0.32, 
        "eyeSquintRight": 0.32
    },
    
    # Morfologia: Grande (gg) - Basato su segno "GRANDE"
    "gg": {
        "jawOpen": 0.33, 
        "cheekPuff": 0.15 # Leggermente alzato per visibilità 3D
    },
    
    # Morfologia: Piccolo (pl) - Basato su segno "PICCOLO"
    "pl": {
        "browDownLeft": 0.90, 
        "browDownRight": 0.90, 
        "mouthShrugLower": 0.64, 
        "mouthPucker": 0.26
    },
    
    # Denti su labbro (sforzo)
    "dl": {
        "jawOpen": 0.2, 
        "mouthShrugLower": 0.8
    }
}

# --- DIZIONARIO EMOZIONI (Fondo emotivo) ---
EMO_TO_ARKIT_MAP = {
    "ANGER": {"browDownLeft": 0.4, "browDownRight": 0.4, "mouthFrownLeft": 0.3, "mouthFrownRight": 0.3},
    "JOY": {"mouthSmileLeft": 0.5, "mouthSmileRight": 0.5, "cheekSquintLeft": 0.3, "cheekSquintRight": 0.3},
    "SADNESS": {"browInnerUp": 0.4, "mouthFrownLeft": 0.5, "mouthFrownRight": 0.5},
    "FEAR": {"browInnerUp": 0.5, "eyeWideLeft": 0.4, "eyeWideRight": 0.4},
    # Sorpresa basata su dati reali estratti!
    "SURPRISE": {
        "browInnerUp": 0.95, 
        "browOuterUpLeft": 0.95, 
        "browOuterUpRight": 0.95, 
        "jawOpen": 0.48
    },
    "DISGUST": {"noseSneerLeft": 0.5, "noseSneerRight": 0.5, "mouthUpperUpLeft": 0.3, "mouthUpperUpRight": 0.3}
}
# Creazione di un nuovo dizionario partendo dall'emozione globale 
def calcola_blendshapes_glossa(glossa_data, emo_globale):
    # Inizializziamo con i valori dell'emozione globale (il tono di base)
    blendshapes_attivi = EMO_TO_ARKIT_MAP.get(emo_globale, {}).copy()
    
    # Ora sommiamo i contributi grammaticali
    peso_corrente = glossa_data.get("peso", 1.0)
    
    # Sintassi
    if "sint" in glossa_data and glossa_data["sint"] in LIS_TO_ARKIT_MAP:
        for bs_name, bs_max_val in LIS_TO_ARKIT_MAP[glossa_data["sint"]].items():
            # Sommiamo il valore grammaticale al tono emotivo
            valore_grammaticale = bs_max_val * peso_corrente
            blendshapes_attivi[bs_name] = round(blendshapes_attivi.get(bs_name, 0) + valore_grammaticale, 3)

    # Morfologia
    if "morf" in glossa_data and glossa_data["morf"] in LIS_TO_ARKIT_MAP:
        for bs_name, bs_max_val in LIS_TO_ARKIT_MAP[glossa_data["morf"]].items():
            valore_morfologico = bs_max_val * peso_corrente # Prende valore di base, aggiugne il valore della regola grammaticale (es.sa) e lo somma al tono emotivo
            blendshapes_attivi[bs_name] = round(blendshapes_attivi.get(bs_name, 0) + valore_morfologico, 3)
            
    return blendshapes_attivi

def esegui_mappatura():
    if not INPUT_FILE.exists():
        print(f"ERRORE: Non trovo il file {INPUT_FILE}. Esegui prima il Modulo 1.")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        dataset_llm = json.load(f)

    dataset_mappato =[]
    
def esegui_mappatura():
    if not INPUT_FILE.exists():
        print(f"ERRORE: Non trovo il file {INPUT_FILE}. Esegui prima il Modulo 1.")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        dataset_llm = json.load(f)

    dataset_mappato = []

    for frase_data in dataset_llm:
        # 1. Recuperiamo l'emozione globale definita dall'LLM per questa frase
        # Se non c'è, usiamo 'NEUTRAL' come default
        emo_globale = frase_data.get("metadata", {}).get("emo_globale", "NEUTRAL")

        frase_mappata = {
            "testo_originale_ita": frase_data.get("testo_originale_ita"),
            "metadata": frase_data.get("metadata"),
            "sequenza_animazione": []
        }

        # 2. Elabora ogni glossa passando anche l'emozione globale
        for glossa in frase_data.get("sequenza", []):
            nuova_glossa = {
                "glossa": glossa["p"],
                "peso_llm": glossa.get("peso", 1.0),
                "blendshapes": calcola_blendshapes_glossa(glossa, emo_globale)
            }
            frase_mappata["sequenza_animazione"].append(nuova_glossa)
            
        dataset_mappato.append(frase_mappata)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out_file:
        json.dump(dataset_mappato, out_file, indent=4, ensure_ascii=False)

    print(f"Mappatura completata! Risultati salvati in: {OUTPUT_FILE}")
if __name__ == "__main__":
    esegui_mappatura()