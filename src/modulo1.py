import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Usiamo GPT-4o per la mappatura semantica (è molto più preciso di mini)
MODEL_ID = "gpt-4o" 

def analizza_testo_lis(testo_italiano):
    """
    Invia la frase a GPT usando il prompt dinamico aggiornato dalla Knowledge Base
    """
    # Leggiamo il prompt aggiornato da update_prompt.py
    prompt_path = BASE_DIR / "prompts" / "system_prompt.txt"
    with open(prompt_path, 'r', encoding='utf-8') as f:
        system_prompt = f.read()
    
    try:
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Traduci e analizza questa frase: {testo_italiano}"}
            ],
            response_format={"type": "json_object"},
            temperature=0
        )
        return json.loads(response.choices[0].message.content)
    
    except Exception as e:
        print(f"❌ Errore API: {e}")
        return None

if __name__ == "__main__":
    # Carichiamo la frase/frasi da data/frasi_test.json
    input_path = BASE_DIR / "data" / "frasi.json"
    if not input_path.exists():
        print(f"❌ Errore: Manca il file {input_path}")
        exit()

    with open(input_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    print(f"🚀 Inizio analisi Biometrica con {MODEL_ID}...")
    risultati_finali = []

    for i, frase in enumerate(dataset):
        print(f"[{i+1}/{len(dataset)}] Elaborazione: {frase}")
        analisi = analizza_testo_lis(frase)
        
        if analisi:
            analisi["testo_originale_ita"] = frase
            risultati_finali.append(analisi)
        
        time.sleep(1) # Rispetto dei rate limit

    # Salvataggio in outputs
    output_file = BASE_DIR / "outputs" / "1_analisi_llm.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(risultati_finali, f, indent=4, ensure_ascii=False)

    print(f"\n✅ Analisi completata. Risultati in: {output_file}")