import json
import os
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
GT_DIR = BASE_DIR / "calibrazione" / "ground_truth"
ETICHETTE_PATH = BASE_DIR / "calibrazione" / "etichette_video.json"
OUTPUT_KB = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"

def estrai_conoscenza():
    # 1. Caricamento Etichette (se esiste)
    etichette = {}
    if ETICHETTE_PATH.exists():
        with open(ETICHETTE_PATH, 'r', encoding='utf-8') as f:
            etichette = {k.upper(): v for k, v in json.load(f).items()}

    firme_individuali = {}
    database_per_tratto = {} 
    
    files_presenti = [f for f in os.listdir(GT_DIR) if f.endswith(".json")]
    
    print(f"\n🚀 AVVIO COSTRUZIONE KNOWLEDGE BASE")
    print(f"File JSON rilevati in cartella: {len(files_presenti)}")

    for f_name in files_presenti:
        glossa = f_name.replace(".json", "").upper()
        
        # Determiniamo i tratti (se non in etichette, è neutral)
        tratti = etichette.get(glossa, ["neutral"])

        try:
            with open(GT_DIR / f_name, 'r', encoding='utf-8') as f:
                frames = json.load(f)

            if not frames: continue

            # LOGICA SYNC-PEAK
            max_sum = -1
            best_frame = None
            for fr in frames:
                somma = sum(v for k, v in fr['blendshapes'].items() if "Blink" not in k and not k.startswith("_"))
                if somma > max_sum:
                    max_sum = somma
                    best_frame = fr['blendshapes']

            if best_frame:
                firma_pulita = {k: v for k, v in best_frame.items() if v > 0.05}
                firme_individuali[glossa] = {
                    "blendshapes": firma_pulita,
                    "durata_originale": len(frames)
                }
                for t in tratti:
                    if t not in database_per_tratto: database_per_tratto[t] = []
                    database_per_tratto[t].append(firma_pulita)
            
            print(f"   ✅ Processato: {glossa}")

        except Exception as e:
            print(f"   ❌ Errore in {f_name}: {e}")

    # 2. CALCOLO PROTOTIPI (Media di categoria)
    prototipi = {}
    for tratto, lista in database_per_tratto.items():
        all_bs = set()
        for f in lista: all_bs.update(f.keys())
        media = {bs: round(float(np.mean([f.get(bs, 0.0) for f in lista])), 3) for bs in all_bs}
        prototipi[tratto] = {k: v for k, v in media.items() if v > 0.08}

    # 3. SALVATAGGIO
    conoscenza_totale = {
        "firme_singole": firme_individuali,
        "prototipi_categoria": prototipi
    }

    with open(OUTPUT_KB, "w", encoding="utf-8") as f:
        json.dump(conoscenza_totale, f, indent=4, ensure_ascii=False)
    
    print(f"\n✨ KB GENERATA CON SUCCESSO!")
    print(f"Parole totali caricate: {len(firme_individuali)}")
    print(f"Tratti distintivi imparati: {list(prototipi.keys())}")

if __name__ == "__main__":
    estrai_conoscenza()