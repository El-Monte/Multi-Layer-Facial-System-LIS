import json
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE      = BASE_DIR / "outputs"      / "1_analisi_llm.json"
OUTPUT_FILE     = BASE_DIR / "outputs"      / "2_blendshapes_frames.json"
DIZIONARIO_PATH = BASE_DIR / "calibrazione" / "dizionario_calibrato_globale.json"
FIRME_PATH      = BASE_DIR / "calibrazione" / "firme_muscolari.json"
NORM_MAP_PATH   = BASE_DIR / "calibrazione" / "gloss_normalization.json"  # NUOVO

# --- CARICAMENTO DATI ---
with open(DIZIONARIO_PATH, 'r', encoding='utf-8') as f:
    RANGE_MAP = json.load(f)

FIRME_ESPERTO = {}
if FIRME_PATH.exists():
    with open(FIRME_PATH, 'r', encoding='utf-8') as f:
        FIRME_ESPERTO = json.load(f)
    print(f"Modulo 2: Caricate {len(FIRME_ESPERTO)} firme muscolari.")

# --- LAYER DI NORMALIZZAZIONE (NUOVO) ---
# Carica la mappa e rimuove le chiavi di commento (quelle che iniziano con "_")
GLOSS_NORM_MAP = {}
if NORM_MAP_PATH.exists():
    with open(NORM_MAP_PATH, 'r', encoding='utf-8') as f:
        raw = json.load(f)
    GLOSS_NORM_MAP = {k: v for k, v in raw.items() if not k.startswith("_")}
    print(f"Modulo 2: Caricate {len(GLOSS_NORM_MAP)} regole di normalizzazione.")

def normalizza_glossa(nome_raw: str) -> str:
    """
    Converte la forma prodotta dal LLM nella chiave canonica usata da firme_muscolari.

    Ordine di priorità:
      1. Corrispondenza esatta in FIRME_ESPERTO  → usa direttamente
      2. Corrispondenza in GLOSS_NORM_MAP        → rimappa al nome canonico
      3. Nessuna corrispondenza                  → restituisce il nome raw
         (il fallback tag-based gestirà il caso)
    """
    nome = nome_raw.upper().strip("?!., ")

    if nome in FIRME_ESPERTO:
        return nome  # gia canonico

    if nome in GLOSS_NORM_MAP:
        canonico = GLOSS_NORM_MAP[nome]
        print(f"  Normalizzazione: '{nome}' -> '{canonico}'")
        return canonico

    print(f"  AVVISO: '{nome}' non trovata in firme ne in normalizzazione. "
          f"Usa fallback tag-based.")
    return nome


# --- CONFIGURAZIONE TAG NMM (fallback quando manca la firma) ---
LIS_MAP_CONFIG = {
    "sa": ["browDownLeft", "browDownRight", "eyeSquintLeft", "eyeSquintRight"],
    "ss": ["browInnerUp", "browOuterUpLeft", "browOuterUpRight"],
    "st": ["mouthShrugLower", "mouthFrownLeft", "mouthFrownRight"],
    "gg": ["cheekPuff", "mouthPucker"],
    "pl": ["browDownLeft", "browDownRight", "mouthShrugLower", "mouthPucker"]
}


def calcola_blendshapes_glossa(glossa_data: dict) -> dict:
    """
    Mappa una glossa LIS in un dizionario di 52 blendshapes ARKit.

    Logica (in ordine di priorità):
      1. Firma reale (da firme_muscolari): usa i valori biometrici dell'esperto,
         modulati dal peso LLM come fattore di scala.
         Formula: val_reale * (0.75 + peso * 0.25)
         → peso=1.0: 100% del valore reale  (segno focale/enfatico)
         → peso=0.7: 92.5% del valore reale (segno standard)
         → peso=0.5: 87.5% del valore reale (segno neutro)
         → peso=0.3: 82.5% del valore reale (segno funzionale, es. TU)
         Floor a 0.75: anche i segni funzionali restano riconoscibili.

      2. Fallback tag-based: se la firma manca, attiva i muscoli associati
         ai tag NMM (sint/morf) usando i range del dizionario calibrato.

      3. Baseline: tutti i BS restano al valore minimo del dizionario calibrato.
    """
    glossa_nome = normalizza_glossa(glossa_data.get("p", ""))
    peso = glossa_data.get("peso", 0.5)

    # Inizializza tutti i BS al valore minimo (baseline a riposo)
    blendshapes_attivi = {k: v.get("min", 0.0) for k, v in RANGE_MAP.items()}

    if glossa_nome in FIRME_ESPERTO:
        # PERCORSO 1: firma reale disponibile
        for bs_name, val_reale in FIRME_ESPERTO[glossa_nome].items():
            if bs_name in blendshapes_attivi:
                fattore_scala = 0.75 + (peso * 0.25)
                blendshapes_attivi[bs_name] = round(val_reale * fattore_scala, 3)
    else:
        # PERCORSO 2: fallback solo su tag NMM
        tag_sint = glossa_data.get("sint")
        tag_morf = glossa_data.get("morf")

        for tag in [tag_sint, tag_morf]:
            if tag in LIS_MAP_CONFIG:
                for bs_name in LIS_MAP_CONFIG[tag]:
                    if bs_name in RANGE_MAP:
                        r = RANGE_MAP[bs_name]
                        blendshapes_attivi[bs_name] = round(
                            r["min"] + (peso * 0.65 * (r["max"] - r["min"])), 3
                        )

    return blendshapes_attivi


def esegui_mappatura():
    if not INPUT_FILE.exists():
        print(f"Errore: file non trovato: {INPUT_FILE}")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        dataset_llm = json.load(f)

    dataset_mappato = []
    for frase_data in dataset_llm:
        print(f"\nElaborazione: {frase_data.get('testo_originale_ita')}")
        anim_seq = []

        for glossa in frase_data.get("sequenza", []):
            anim_seq.append({
                "glossa":       glossa["p"].upper().strip("?!., "),
                "glossa_norm":  normalizza_glossa(glossa.get("p", "")),
                "morf":         glossa.get("morf", ""),
                "sint":         glossa.get("sint", ""),
                "blendshapes":  calcola_blendshapes_glossa(glossa),
                "durata_frame": glossa.get("durata_frame", 24)
            })

        dataset_mappato.append({
            "testo_originale_ita": frase_data.get("testo_originale_ita"),
            "metadata":            frase_data.get("metadata", {}),
            "sequenza_animazione": anim_seq
        })

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out_file:
        json.dump(dataset_mappato, out_file, indent=4, ensure_ascii=False)

    print(f"\nMappatura completata. Output: {OUTPUT_FILE}")


if __name__ == "__main__":
    esegui_mappatura()