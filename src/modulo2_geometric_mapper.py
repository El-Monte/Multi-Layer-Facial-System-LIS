import json
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "1_analisi_llm.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
DIZIONARIO_PATH = BASE_DIR / "calibrazione" / "dizionario_calibrato_globale.json"
FIRME_PATH = BASE_DIR / "calibrazione" / "firme_muscolari.json"

# Caricamento dati
with open(DIZIONARIO_PATH, 'r', encoding='utf-8') as f:
    RANGE_MAP = json.load(f)

FIRME_ESPERTO = {}
if FIRME_PATH.exists():
    with open(FIRME_PATH, 'r', encoding='utf-8') as f:
        FIRME_ESPERTO = json.load(f)
    print(f"✅ Modulo 2: Caricate {len(FIRME_ESPERTO)} firme muscolari.")

def calcola_blendshapes_glossa(glossa_data):
    # PULIZIA NOME: Rimuove punteggiatura che rompe il match
    glossa_nome = glossa_data.get("p", "").upper().strip("?!., ")
    peso = glossa_data.get("peso", 0.5)
    
    blendshapes_attivi = {k: v.get("min", 0.0) for k, v in RANGE_MAP.items()}

    # LOGICA IBRIDA
    if glossa_nome in FIRME_ESPERTO:
        # SE TROVA LA FIRMA, LA FORZA (Boost al peso)
        for bs_name, val_reale in FIRME_ESPERTO[glossa_nome].items():
            if bs_name in blendshapes_attivi:
                # Usiamo il valore reale pesato (senza smorzarlo troppo)
                blendshapes_attivi[bs_name] = round(val_reale * max(peso, 0.8), 3)
    else:
        # SE NON LA TROVA, USA LE REGOLE STATICHE
        tag_sint = glossa_data.get("sint")
        tag_morf = glossa_data.get("morf")
        LIS_MAP_CONFIG = {
            "sa": ["browDownLeft", "browDownRight", "eyeSquintLeft", "eyeSquintRight"],
            "ss": ["browInnerUp", "browOuterUpLeft", "browOuterUpRight"],
            "st": ["mouthShrugLower", "mouthFrownLeft", "mouthFrownRight"],
            "gg": ["cheekPuff", "mouthPucker"],
            "pl": ["browDownLeft", "browDownRight", "mouthShrugLower", "mouthPucker"]
        }
        for tag in [tag_sint, tag_morf]:
            if tag in LIS_MAP_CONFIG:
                for bs_name in LIS_MAP_CONFIG[tag]:
                    if bs_name in RANGE_MAP:
                        r = RANGE_MAP[bs_name]
                        blendshapes_attivi[bs_name] = round(r["min"] + (peso * 0.7 * (r["max"] - r["min"])), 3)

    return blendshapes_attivi

def esegui_mappatura():
    if not INPUT_FILE.exists(): return
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        dataset_llm = json.load(f)

    dataset_mappato = []
    for frase_data in dataset_llm:
        anim_seq = []
        for glossa in frase_data.get("sequenza", []):
            anim_seq.append({
                "glossa": glossa["p"].upper().strip("?!., "), # Puliamo anche qui
                "blendshapes": calcola_blendshapes_glossa(glossa),
                "durata_frame": glossa.get("durata_frame", 24)
            })
        dataset_mappato.append({
            "testo_originale_ita": frase_data.get("testo_originale_ita"),
            "metadata": frase_data.get("metadata", {}),
            "sequenza_animazione": anim_seq
        })

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out_file:
        json.dump(dataset_mappato, out_file, indent=4, ensure_ascii=False)
    print(f"✅ Mappatura Ibrida completata.")

if __name__ == "__main__":
    esegui_mappatura()