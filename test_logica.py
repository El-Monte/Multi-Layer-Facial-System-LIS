import json

def test_logica():
    with open("outputs/2_blendshapes_frames.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    
    for frase in data:
        print(f"\n--- Analisi: {frase['testo_originale_ita']} ---")
        for g in frase['sequenza_animazione']:
            if g['blendshapes']:
                muscoli = ", ".join(g['blendshapes'].keys())
                print(f"Glossa: {g['glossa']} -> Attiva muscoli: {muscoli} (Peso: {g['peso_llm']})")
            else:
                print(f"Glossa: {g['glossa']} -> Neutra")

test_logica()