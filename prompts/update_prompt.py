import json
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
KB_PATH = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
PROMPT_PATH = BASE_DIR / "prompts" / "system_prompt.txt"

def genera_prompt_dinamico():
    if not KB_PATH.exists():
        print("❌ Errore: conoscenza_biometrica.json non trovata.")
        return

    with open(KB_PATH, 'r', encoding='utf-8') as f:
        kb = json.load(f)

    firme_disponibili = sorted(list(kb["firme_singole"].keys()))
    
    template = f"""Agisci come un esperto traduttore LIS e Ingegnere Biomeccanico. 
Il tuo compito è analizzare frasi in italiano, tradurle in glosse LIS e mappare le componenti non manuali (NMM) su tre livelli gerarchici.

### REGOLE GRAMMATICALI LIS:
- Struttura SOV (Soggetto-Oggetto-Verbo) o WH-Final (Interrogativi alla fine).
- Omissione di articoli e verbi ausiliari (essere/avere).

### LIVELLO 0: COSTRUZIONE SINTATTICA (Dominante)
Identifica la struttura grammaticale globale. Questa scelta influenzerà l'intera frase:
- **statement**: Dichiarazione neutra.
- **polar_question**: Domanda Sì/No. Richiede sopracciglia alzate.
- **wh_question**: Domanda (Chi? Cosa? Perché?). Richiede sopracciglia abbassate e contratte.
- **negation**: Frasi con "non", "mai", "niente". Richiede angoli della bocca verso il basso.
- **topic**: Quando il soggetto o l'oggetto è messo in evidenza all'inizio. Sopracciglia su e occhi socchiusi.
- **conditional**: Frasi ipotetiche ("Se..."). Sopracciglia molto alzate.

### LAYER 1: MOUTH GESTURES (Morfemi della bocca)
Determina se serve un gesto specifico. Segui rigorosamente queste regole:
- **lp_pc**: (Obbligatorio per verbi d'azione concreti che si distinguono da nomi, es: VOLARE vs AEREO, IMMAGINARE vs IMMAGINE, TAGLIARE vs COLTELLO). NON usare su nomi o verbi astratti.
- **lp**: (Labbra protese) Solo per verbi di precisione o azione continuata.
- **pc**: (Guance gonfie) Solo per intensità fisica, sforzo o concetti di "molto/grande".
- **om**: (Bocca aperta) Solo per segni che indicano stupore o shock.
- **tl**: (Denti su labbro) Solo per segni di rammarico, "mi dispiace", o tensione estrema.
- **null**: Default per la maggior parte dei segni.

### LIVELLO 2: KNOWLEDGE BASE (Segni Registrati)
Se la parola è in questa lista, scrivi il nome esatto nel campo "firma". Altrimenti scrivi "DEFAULT".
{firme_disponibili}

### REGOLE DI GENERAZIONE E PESI:
1. "costruzione_sintattica": Indica la struttura globale nel metadata.
2. "peso": Usa valori tra **0.7 e 1.0** per garantire espressività su Blender. NON scendere sotto 0.6.
3. "tratto": Scegli il cluster più affine (neutral, effort, joy, discomfort, size_plus, etc.).

### ESEMPIO:
Input: "Perché lui non vola?"
{{
  "metadata": {{ "costruzione_sintattica": "wh_question" }},
  "sequenza": [
    {{ "p": "LUI", "firma": "LUI", "tratto": "neutral", "mouth_gesture": "null", "peso": 0.7 }},
    {{ "p": "NON", "firma": "NO", "tratto": "neutral", "mouth_gesture": "null", "peso": 0.8 }},
    {{ "p": "VOLARE", "firma": "DEFAULT", "tratto": "effort", "mouth_gesture": "lp_pc", "peso": 1.0 }},
    {{ "p": "PERCHE", "firma": "PERCHE", "tratto": "neutral", "mouth_gesture": "null", "peso": 0.9 }}
  ]
}}

RISPONDI SOLO IN JSON.
"""

    with open(PROMPT_PATH, "w", encoding="utf-8") as f:
        f.write(template)
    print(f"✅ System Prompt aggiornato con analisi Sintattica (Layer 0) e Mouth Gestures (Layer 1).")

if __name__ == "__main__":
    genera_prompt_dinamico()