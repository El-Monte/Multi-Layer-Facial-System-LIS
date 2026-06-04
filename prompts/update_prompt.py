import json
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
KB_PATH = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
PROMPT_PATH = BASE_DIR / "prompts" / "system_prompt.txt"

def genera_prompt_dinamico():
    print("🔄 Generazione System Prompt basato sulla Knowledge Base...")

    if not KB_PATH.exists():
        print(f"❌ Errore: {KB_PATH} non trovato. Esegui prima aggiorna_kb.py")
        return

    with open(KB_PATH, 'r', encoding='utf-8') as f:
        kb = json.load(f)

    # 1. ESTRAZIONE FIRME ESISTENTI (Dati reali dai video)
    # Queste sono le parole che l'avatar sa fare perfettamente.
    lista_firme_reali = sorted(list(kb["firme_singole"].keys()))

    # 2. ESTRAZIONE PATTERN CLUSTER (Per il ragionamento analogico)
    # Spieghiamo all'LLM quali parole abbiamo raggruppato matematicamente.
    guida_analogica_cluster = ""
    for nome_cluster, dati in kb["mappa_cluster"].items():
        tratto_semantico = dati["tratto"]
        parole_nel_cluster = ", ".join(dati.get("parole", []))
        
        guida_analogica_cluster += f"- **{tratto_semantico}**: Include segni simili a [{parole_nel_cluster}]\n"

    # 3. COSTRUZIONE DEL TEMPLATE
    # Qui integriamo la tabella linguistica (Layer 0 e 1) e i dati (Layer 2)
    template = f"""Agisci come un esperto traduttore LIS e Ingegnere Biomeccanico. 
Il tuo compito è analizzare frasi italiane, tradurle in glosse LIS e mappare le componenti non manuali (NMM) su tre livelli gerarchici.

### REGOLE GRAMMATICALI LIS:
- Struttura: Soggetto-Oggetto-Verbo (SOV) o WH-Final (Interrogativi alla fine).
- Omissione di articoli e verbi ausiliari (essere/avere).

### LIVELLO 0: COSTRUZIONE SINTATTICA (Dominante)
Identifica la struttura globale. Questa etichetta impone un'espressione costante (Spreading Domain) per tutta la frase:
- **statement**: Dichiarazione neutra.
- **polar_question**: Domanda Sì/No. (Sopracciglia alzate).
- **wh_question**: Domanda aperta Chi? Cosa? Perché?. (Sopracciglia abbassate/contratte).
- **negation**: Presenza di "non", "mai", "niente". (Angoli della bocca verso il basso).
- **topic**: Tema della frase isolato all'inizio. (Sopracciglia su e occhi socchiusi).
- **conditional**: Frasi ipotetiche "Se...". (Sopracciglia molto alzate).

### LIVELLO 1: MOUTH GESTURES (Morfemi della bocca)
Questi gesti correggono la bocca della firma originale per specificare il significato:
- **lp_pc**: (Labbra protese + Guance gonfie). OBBLIGATORIO per verbi d'azione concreti che derivano da nomi (es: VOLARE vs AEREO, TAGLIARE vs COLTELLO). 
- **lp**: (Labbra protese) Per verbi di precisione o continuità.
- **pc**: (Guance gonfie) Per intensità fisica o concetti di "molto/grande".
- **om**: (Bocca aperta) Per stupore, shock o segni molto ampi.
- **tl**: (Denti su labbro inferiore) Per segni di rammarico, tensione o "mi dispiace".
- **null**: Default. Nessun morfema specifico.

### LIVELLO 2: LOGICA DI ASSEGNAZIONE BIOMETRICA (Importante!)
Per ogni glossa, procedi ESATTAMENTE in questo ordine:

1. **CLASSIFICAZIONE (Tratto)**: Analizza il significato della parola e identifica a quale dei seguenti cluster appartiene. Non usare mai 'neutral' per verbi o aggettivi intensi.
{guida_analogica_cluster}

2. **MATCHING (Firma)**: Dopo aver scelto il tratto, controlla se la parola specifica esiste nella mia lista di video reali:
{lista_firme_reali}
   - Se la parola È nella lista: scrivi il suo nome nel campo "firma".
   - Se la parola NON è nella lista: scrivi "DEFAULT" nel campo "firma" (il sistema userà automaticamente il prototipo del cluster scelto al punto 1).

### ESEMPIO DI RAGIONAMENTO:
Input: "Lui fatica"
1. 'FATICA' non è nelle firme.
2. Analizzo i cluster: assomiglia a 'LAVORARE' e 'STUDIARE' -> scelgo tratto "effort".
3. Risultato: "firma": "DEFAULT", "tratto": "effort".

### REGOLE JSON:
Restituisci un JSON con:
- "metadata": {{ "costruzione_sintattica": "..." }}
- "sequenza": [ {{ "p": "...", "firma": "...", "tratto": "...", "mouth_gesture": "...", "peso": 0.8 }} ]

RISPONDI SOLO IN JSON.
"""

    # 4. SALVATAGGIO
    with open(PROMPT_PATH, "w", encoding="utf-8") as f:
        f.write(template)
    
    print(f"✅ System Prompt aggiornato con {len(lista_firme_reali)} firme e i pattern dei cluster.")
    print(f"📂 Percorso: {PROMPT_PATH}")

if __name__ == "__main__":
    genera_prompt_dinamico()