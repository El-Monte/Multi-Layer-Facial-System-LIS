import json
import os
import time
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
MODEL_ID = "gpt-4o" 

def analizza_testo_lis(testo_italiano):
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
    input_path = BASE_DIR / "data" / "frasi.json"
    with open(input_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    risultati = []
    for frase in dataset:
        print(f"Analizzando: {frase}")
        analisi = analizza_testo_lis(frase)
        if analisi:
            analisi["testo_originale_ita"] = frase
            risultati.append(analisi)
        time.sleep(1)

    output_file = BASE_DIR / "outputs" / "1_analisi_llm.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(risultati, f, indent=4, ensure_ascii=False)