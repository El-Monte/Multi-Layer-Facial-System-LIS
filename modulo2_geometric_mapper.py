import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"

# --- DIZIONARIO FISSO LIS (Valori calibrati su dati empirici MediaPipe) ---
LIS_TO_ARKIT_MAP = {
    # 1. DOMINIO SINTATTICO (Tipi di frase)
    
    # WH-Question (sa) - Calibrato su segno "CHI"
    "sa": {
        "browDownLeft": 0.84, 
        "browDownRight": 0.84, 
        "eyeSquintLeft": 0.53, 
        "eyeSquintRight": 0.53
    },
    
    # Yes/No Question (ss) - Manteniamo alti i valori per sollevamento estremo
    "ss": {
        "browInnerUp": 0.90, 
        "browOuterUpLeft": 0.90, 
        "browOuterUpRight": 0.90
    },
    
    # Negazione (st) - Calibrato su segno "NO"
    "st": {
        "mouthShrugLower": 0.70, # Il labbro inferiore partecipa attivamente alla negazione
        "eyeSquintLeft": 0.32, 
        "eyeSquintRight": 0.32
    },

    # 2. DOMINIO MORFOLOGICO (Classificatori)
    
    # Classificatore Grande (gg) - Calibrato su segno "GRANDE"
    "gg": {
        "jawOpen": 0.33, 
        "cheekPuff": 0.15 # Valore reale bassissimo, enfasi spostata sull'apertura mascellare
    },
    
    # Classificatore Piccolo/Sottile (pl) - Calibrato su segno "PICCOLO"
    "pl": {
        "browDownLeft": 0.90,   # Sguardo di estrema concentrazione/precisione
        "browDownRight": 0.90, 
        "mouthShrugLower": 0.64, 
        "mouthPucker": 0.26
    },
    
    # Sforzo / Denti su labbro (dl)
    "dl": {
        "jawOpen": 0.20, 
        "mouthShrugLower": 0.80
    },

    # 3. DOMINIO PRAGMATICO E DISCORSIVO (Flusso conversazionale)

    # Focus / Contrasto (foc) - Calibrato su segno "INVECE"
    "foc": {
        "mouthShrugLower": 0.98, # Tensione massima mai registrata nel labbro inferiore!
        "browDownLeft": 0.82,    # Media tra 0.76 e 0.87
        "browDownRight": 0.82,
        "mouthPressLeft": 0.18,  # Labbra pressate per indicare contrapposizione
        "mouthPressRight": 0.18
    },

    # Imperativo / Ordine (imp) - Calibrato su segno "ASPETTA"
    "imp": {
        "browDownLeft": 0.82,
        "browDownRight": 0.82,
        "mouthPressLeft": 0.44,  # Media tra 0.51 e 0.37 (Labbra serrate con forza)
        "mouthPressRight": 0.44,
        "eyeSquintLeft": 0.46,   # Sguardo autoritario
        "eyeSquintRight": 0.46
    },

    # Topic Marking (top) - Calibrato su segno "LIBRO"
    "top": {
        "browInnerUp": 0.94,     # Sollevamento pressoché totale per isolare l'argomento
        "browOuterUpLeft": 0.97, 
        "browOuterUpRight": 0.97
    },

    # Marcatore Temporale (tmp) - Calibrato su segno "PRIMA/IERI"
    "tmp": {
        "browDownLeft": 0.67,    # Media tra 0.60 e 0.73
        "browDownRight": 0.67,
        "mouthShrugLower": 0.82,
        "eyeLookInRight": 0.62,  # SCOPERTA: Tracciamento dello sguardo verso il "passato" (linea temporale LIS)
        "eyeLookOutLeft": 0.60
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
# Aggiungi questa costante all'inizio del file
NEUTRAL_BASE = {
    "browDownLeft": 0.35,  # Valore medio di riposo estratto dal video
    "browDownRight": 0.35,
    "mouthFrownLeft": 0.25, # Esempio di tono neutro della bocca
    "mouthFrownRight": 0.25
    # Aggiungi qui le altre blendshape che vedi avere un valore di base nel JSON
}

def calcola_blendshapes_glossa(glossa_data, emo_globale):
    # INIZIALIZZAZIONE: Invece di partire da 0, partiamo dalla base neutra
    blendshapes_attivi = NEUTRAL_BASE.copy()
    
    # Aggiungiamo l'emozione globale (il tono di base)
    emo_data = EMO_TO_ARKIT_MAP.get(emo_globale, {})
    for bs, val in emo_data.items():
        blendshapes_attivi[bs] = round(blendshapes_attivi.get(bs, 0) + val, 3)
    
    # Ora sommiamo i contributi grammaticali (il resto del codice rimane uguale)
    peso_corrente = glossa_data.get("peso", 1.0)
    
    # Sintassi e Morfologia...
    # (Tutto il resto della funzione resta invariato)
    return blendshapes_attivi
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
                "durata_frame": glossa.get("durata_frame", 24), 
                "blendshapes": calcola_blendshapes_glossa(glossa, emo_globale)
            }
            frase_mappata["sequenza_animazione"].append(nuova_glossa)
            
        dataset_mappato.append(frase_mappata)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out_file:
        json.dump(dataset_mappato, out_file, indent=4, ensure_ascii=False)

    print(f"Mappatura completata! Risultati salvati in: {OUTPUT_FILE}")
if __name__ == "__main__":
    esegui_mappatura()