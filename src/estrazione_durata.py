import json
import os
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
GT_DIR = BASE_DIR / "calibrazione" / "ground_truth"
ETICHETTE = BASE_DIR / "calibrazione" / "etichette_video.json"

def calcola_durate_per_tratto():
    with open(ETICHETTE, 'r') as f:
        meta = json.load(f)
    
    statistiche = {} # Es: {"neutral": [50, 60], "joy": [40, 45]}
    
    for f_name in os.listdir(GT_DIR):
        if not f_name.endswith(".json"): continue
        
        glossa = f_name.replace(".json", "").upper()
        tratti = meta.get(glossa, ["neutral"])
        
        with open(GT_DIR / f_name, 'r') as f:
            frames = len(json.load(f))
            
        for t in tratti:
            if t not in statistiche: statistiche[t] = []
            statistiche[t].append(frames)
            
    # Calcolo medie
    medie = {t: int(np.mean(val)) for t, val in statistiche.items()}
    
    # Salva in un file che il modulo2 potrà leggere
    with open(BASE_DIR / "calibrazione" / "durate_per_tratto.json", 'w') as f:
        json.dump(medie, f, indent=4)
        
    print("✅ Durate calcolate per tratto:", medie)

calcola_durate_per_tratto()