import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai 

# 1. Configurazione Iniziale
load_dotenv()
BASE_DIR = Path(__file__).resolve().parent

# Inizializziamo il client Gemini (Nuova versione SDK)
client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
MODEL_ID = "gemini-2.5-flash" # Utilizziamo l'ultima versione disponibile per massima precisione

def leggi_file(percorso_relativo):
    percorso_assoluto = BASE_DIR / percorso_relativo
    with open(percorso_assoluto, 'r', encoding='utf-8') as f:
        return f.read()

def analizza_testo_lis(item_dataset):
    """
    Invia a Gemini il contesto italiano e le glosse LIS.
    Il prompt di sistema è istruito a mappare le emozioni sulle glosse.
    """
    system_prompt = leggi_file("prompts/system_prompt.txt")
    
    # Prepariamo la stringa di input combinata
    testo_ita = item_dataset["ita"]
    glosse_lis = ", ".join(item_dataset["lis"])
    input_str = f"FRASE ITALIANA: {testo_ita}\nGLOSSE LIS: [{glosse_lis}]"
    
    try:
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=f"{system_prompt}\n\nAnalizza questa coppia:\n{input_str}",
            config={
                'response_mime_type': 'application/json',
            }
        )
        return json.loads(response.text)
    except Exception as e:
        return {"errore": f"Errore API: {str(e)}"}

if __name__ == "__main__":
    # Carichiamo il dataset (Assicurati che data/frasi_test.json sia aggiornato con ita e lis)
    dataset_path = BASE_DIR / "data" / "frasi_test.json"
    
    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    output_dir = BASE_DIR / "outputs"
    output_dir.mkdir(exist_ok=True)

    print(f"--- Inizio analisi su base LIS (Sincronizzazione Glosse) ---")
    risultati_finali = []

    for i, item in enumerate(dataset):
        print(f"[{i+1}/{len(dataset)}] Elaborazione: {item['ita']}")
        
        tentativi = 0
        successo = False
        
        while tentativi < 3 and not successo:
            analisi = analizza_testo_lis(item)
            
            if isinstance(analisi, dict) and "errore" in analisi and "429" in analisi["errore"]:
                print("   ⚠️ Quota raggiunta. Attesa 15 secondi...")
                time.sleep(15)
                tentativi += 1
            else:
                # Aggiungiamo il riferimento originale per comodità nel file di output
                if "metadata" in analisi:
                    analisi["metadata"]["testo_originale_ita"] = item["ita"]
                risultati_finali.append(analisi)
                successo = True
        
        # Pausa tra le richieste per la versione free
        time.sleep(10) 
        
    output_file = output_dir / "dataset_analizzato_lis.json"
    with open(output_file, "w", encoding="utf-8") as out_file:
        json.dump(risultati_finali, out_file, indent=4, ensure_ascii=False)

    print(f"\n✅ Operazione completata! Risultati in: {output_file}")