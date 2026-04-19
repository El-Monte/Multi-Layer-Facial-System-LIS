import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent.parent

# Definizione percorsi globali (comodi per tutti i moduli)
DATA_DIR = BASE_DIR / "data"
PROMPTS_DIR = BASE_DIR / "prompts"
OUTPUT_DIR = BASE_DIR / "outputs"
CALIB_DIR = BASE_DIR / "calibrazione"
GT_DIR = CALIB_DIR / "ground_truth"
VIDEO_DIR = CALIB_DIR / "video_raw"

# Caricamento variabili ambiente (per il modulo 1)
from dotenv import load_dotenv
load_dotenv(BASE_DIR / ".env")


client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

MODEL_ID = "gpt-4o-mini"

def leggi_file(percorso_relativo):
    """Legge un file usando un percorso assoluto sicuro."""
    percorso_assoluto = BASE_DIR / percorso_relativo
    try:
        with open(percorso_assoluto, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        print(f"\n ERRORE: Non trovo il file {percorso_assoluto}")
        exit()

def analizza_testo_lis(testo_italiano):
    """
    ITA --> LIS + TAG FACCIALI
    """
    system_prompt = leggi_file("prompts/system_prompt.txt")
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Traduci e analizza: {testo_italiano}"}
            ],
            response_format={"type": "json_object"},
            temperature=0,
            seed=42
        )
        return json.loads(response.choices[0].message.content)
    
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg:
            return {"errore": "429_RATE_LIMIT"}
        return {"errore": error_msg}

if __name__ == "__main__":
    dataset_path = BASE_DIR / "data" / "frasi_test.json"
    
    if not dataset_path.exists():
        print(f"ERRORE: Crea il file {dataset_path} con la lista delle frasi italiane.")
        exit()

    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    output_dir = BASE_DIR / "outputs"
    output_dir.mkdir(exist_ok=True)

    print(f"--- Inizio analisi End-to-End (OpenAI) ---")
    print(f"Modello in uso: {MODEL_ID}\n")

    risultati_finali = []

    for i, frase in enumerate(dataset):
        print(f"[{i+1}/{len(dataset)}] Elaborazione: {frase}")
        
        successo = False
        tentativi = 0
        
        while not successo and tentativi < 3:
            analisi = analizza_testo_lis(frase)
            
            if "errore" in analisi and analisi["errore"] == "429_RATE_LIMIT":
                print(" Limite raggiunto. Attesa 20 secondi...")
                time.sleep(20)
                tentativi += 1
            elif "errore" in analisi:
                print(f" Errore API: {analisi['errore']}")
                tentativi = 3 # Stop
            else:
                analisi["testo_originale_ita"] = frase
                risultati_finali.append(analisi)
                successo = True
        
       
        time.sleep(1)

   
    output_file = output_dir / "1_analisi_llm.json"
    with open(output_file, "w", encoding="utf-8") as out_file:
        json.dump(risultati_finali, out_file, indent=4, ensure_ascii=False)

    print(f"I risultati sono in: {output_file}")