import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"

# --- DIZIONARIO CALIBRATO (Valori basati su dati reali estratti da MediaPipe) ---
LIS_TO_ARKIT_MAP = {
    # Sintassi: WH-Question (sa)
    # Abbiamo aggiornato browDown da 1.0 a 0.75 (media tra 0.74 e 0.77 del tutor)
    "sa": {"browDownLeft": 0.75, "browDownRight": 0.75, "browInnerUp": 0.0},
    
    # Sintassi: Yes/No (ss) - Manteniamo 1.0 perché il sopracciglio deve alzarsi bene
    "ss": {"browInnerUp": 1.0, "browOuterUpLeft": 1.0, "browOuterUpRight": 1.0},
    
    # Sintassi: Negazione (st)
    # Abbiamo aggiornato eyeSquint da 0.6 a 0.4 (media dei valori reali)
    "st": {"eyeSquintLeft": 0.4, "eyeSquintRight": 0.4},
    
    # Morfologia: Grande (gg)
    "gg": {"cheekPuff": 1.0},
    
    # Morfologia: Sottile (pl)
    # Aggiornato mouthPucker da 0.5 a 0.8 (valore estratto dal video)
    "pl": {"mouthRollUpper": 0.7, "mouthRollLower": 0.7, "mouthPucker": 0.8},
    
    "dl": {"jawOpen": 0.2, "mouthShrugLower": 0.8}
}

# --- DIZIONARIO FISSO (Mappatura Emozioni -> ARKit Blendshapes) ---
# Nota: definisce le regole affettive (es. l'emozione ANGER impone na tensione di base al volto)
EMO_TO_ARKIT_MAP = {
    "ANGER": {"browDownLeft": 0.3, "browDownRight": 0.3, "mouthFrownLeft": 0.2, "mouthFrownRight": 0.2},
    "JOY": {"mouthSmileLeft": 0.4, "mouthSmileRight": 0.4, "cheekSquintLeft": 0.2, "cheekSquintRight": 0.2},
    "SADNESS": {"browInnerUp": 0.3, "mouthFrownLeft": 0.4, "mouthFrownRight": 0.4},
    "SURPRISE": {"browOuterUpLeft": 0.4, "browOuterUpRight": 0.4, "jawOpen": 0.1},
    "FEAR": {"browInnerUp": 0.4, "eyeWideLeft": 0.3, "eyeWideRight": 0.3},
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