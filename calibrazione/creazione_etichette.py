import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
GT_DIR = BASE_DIR / "calibrazione" / "ground_truth"
ETICHETTE = BASE_DIR / "calibrazione" / "etichette_video.json"

def verifica():
    with open(ETICHETTE, 'r') as f: etichette = json.load(f)
    
    file_json = [f.replace(".json", "").upper() for f in os.listdir(GT_DIR) if f.endswith(".json")]
    
    mancanti = [f for f in file_json if f not in etichette]
    
    if mancanti:
        print("⚠️ Attenzione! Queste parole non hanno un tratto in etichette_video.json:")
        for m in mancanti: print(f" - {m}")
    else:
        print("✅ Tutte le parole in Ground Truth sono correttamente etichettate!")

if __name__ == "__main__": verifica()