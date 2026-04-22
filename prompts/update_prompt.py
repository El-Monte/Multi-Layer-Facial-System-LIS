import json
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
KB_PATH = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
PROMPT_PATH = BASE_DIR / "prompts" / "system_prompt.txt"

# --- DEFINIZIONE ACCADEMICA DEI TRATTI (Rubrica) ---
TRATTI_DEFINIZIONI = {
    "wh_question": "Marcatore per pronomi interrogativi (chi, cosa, dove, quando, perché, quale, come). Richiede sopracciglia abbassate [sa].",
    "size_plus": "Morfema graduativo di accrescimento. Per aggettivi o concetti di volume, peso, intensità o grandezza elevata (es: enorme, caldissimo, molto). Richiede guance gonfie [gg].",
    "size_min": "Morfema diminutivo. Per concetti di piccolezza, sottigliezza, precisione o scarsità (es: piccolo, sottile, poco, difficile). Richiede labbra piatte [pl].",
    "negation": "Segnale sintattico di negazione (no, non, mai, niente, nessuno). Richiede scuotimento capo/tensione oculare [st].",
    "time_past": "Avverbi che spostano la linea del tempo all'indietro (ieri, prima, vecchio).",
    "time_future": "Avverbi che spostano la linea del tempo in avanti (domani, dopo, nuovo).",
    "effort": "Verbi o stati che implicano impegno fisico o mentale (studiare, lavorare, dovere).",
    "joy": "Stati emotivi positivi (felice, bello, buono).",
    "sadness": "Stati emotivi negativi (triste, cattivo, malato, stanco).",
    "neutral": "Default per nomi e verbi d'azione standard senza specifici Non-Manual Markers morfologici."
}

def genera_prompt_dinamico():
    if not KB_PATH.exists():
        print("❌ Errore: conoscenza_biometrica.json non trovata.")
        return

    with open(KB_PATH, 'r', encoding='utf-8') as f:
        kb = json.load(f)

    firme_disponibili = sorted(list(kb["firme_singole"].keys()))
    tratti_nella_kb = kb["prototipi_categoria"].keys()

    # Costruiamo la sezione delle regole basandoci solo sui tratti che abbiamo imparato dai video
    regole_tratti = ""
    for t in tratti_nella_kb:
        def_t = TRATTI_DEFINIZIONI.get(t, "Usa per concetti affini.")
        regole_tratti += f"- **{t}**: {def_t}\n"

    template = f"""Agisci come un esperto traduttore LIS e Ingegnere Biomeccanico. 
Il tuo compito è trasformare l'italiano in glosse LIS e classificare ogni glossa secondo la seguente logica biometrica.

### REGOLE GRAMMATICALI LIS:
- Omissione di articoli, preposizioni e verbo essere.
- Struttura SOV e WH-Final (Interrogativi e Negazioni in fondo).

### KNOWLEDGE BASE (Segni Reali):
Se la parola è in questa lista, inseriscila nel campo "firma". Se non c'è, scrivi "DEFAULT".
{firme_disponibili}

### RUBRICA DEI TRATTI SEMANTICI (Prototipi):
Per ogni glossa, identifica il tratto più corretto seguendo queste definizioni scientifiche:
{regole_tratti}

### REGOLE DI GENERAZIONE JSON:
Per ogni glossa restituisci:
- "p": Parola originale italiana (per il mouthing).
- "firma": Il nome della firma reale se presente nella lista sopra, altrimenti "DEFAULT".
- "tratto": Il nome del tratto scelto dalla rubrica.
- "peso": Intensità (0.1 - 1.0). Usa valori alti (0.8-1.0) per focus della frase o aggettivi intensi.
- "enfasi": "crescente" (picco alla fine), "decrescente" (picco all'inizio), "stabile".
- "ratio": Spiegazione linguistica della tua scelta (es: 'Assegnato size_plus perché superlativo assoluto').

### ESEMPIO:
Input: "Il gatto è enorme"
{{
  "metadata": {{"tipo_frase": "statement"}},
  "sequenza": [
    {{"p": "GATTO", "firma": "DEFAULT", "tratto": "neutral", "peso": 0.5, "ratio": "Nome comune neutro"}},
    {{"p": "ENORME", "firma": "DEFAULT", "tratto": "size_plus", "peso": 0.9, "ratio": "Morfema di volume (superlativo)"}}
  ]
}}

RISPONDI SOLO IN JSON.
"""

    with open(PROMPT_PATH, "w", encoding="utf-8") as f:
        f.write(template)
    
    print(f"✅ System Prompt aggiornato con {len(firme_disponibili)} parole e Rubrica dei Tratti.")

if __name__ == "__main__":
    genera_prompt_dinamico()