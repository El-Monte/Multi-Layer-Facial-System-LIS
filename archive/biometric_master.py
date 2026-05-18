import json
import os
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
GT_DIR = BASE_DIR / "calibrazione" / "ground_truth"
ETICHETTE_PATH = BASE_DIR / "calibrazione" / "etichette_video.json"
OUTPUT_KB = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"

def estrai_conoscenza():
    # 1. Caricamento Etichette
    etichette = {}
    if ETICHETTE_PATH.exists():
        with open(ETICHETTE_PATH, 'r', encoding='utf-8') as f:
            etichette = {k.upper(): v for k, v in json.load(f).items()}

    firme_individuali = {}
    database_per_tratto = {} 
    
    if not GT_DIR.exists():
        print(f"❌ ERRORE: Cartella {GT_DIR} non trovata.")
        return
        
    files_presenti = [f for f in os.listdir(GT_DIR) if f.endswith(".json")]
    
    print(f"\n🚀 AVVIO COSTRUZIONE KNOWLEDGE BASE (CON NORMALIZZAZIONE)")
    print(f"File JSON rilevati in cartella: {len(files_presenti)}")

    for f_name in files_presenti:
        glossa = f_name.replace(".json", "").upper()
        tratti = etichette.get(glossa, ["neutral"])

        try:
            with open(GT_DIR / f_name, 'r', encoding='utf-8') as f:
                frames = json.load(f)

            if not frames: continue

            # --- A. LOGICA SYNC-PEAK ---
            max_sum = -1
            best_frame = None
            for fr in frames:
                somma = sum(v for k, v in fr['blendshapes'].items() 
                            if "Blink" not in k and not k.startswith("_"))
                if somma > max_sum:
                    max_sum = somma
                    best_frame = fr['blendshapes']

            if best_frame:
                # --- B. NUOVA LOGICA: NORMALIZZAZIONE DELL'INTENSITÀ ---
                # Cerchiamo il valore massimo reale registrato in questo video
                valori_frame = [v for k, v in best_frame.items() if not k.startswith("_") and "Blink" not in k]
                max_reale = max(valori_frame) if valori_frame else 0
                
                firma_boosted = {}
                if max_reale > 0.02: # Se c'è almeno un minimo di movimento
                    # Calcoliamo un moltiplicatore per portare il picco massimo a 0.85 (valore ideale)
                    multiplier = 0.85 / max_reale
                    # Limitiamo il moltiplicatore per evitare rumore eccessivo (max 5x)
                    multiplier = min(multiplier, 5.0) 

                    for k, v in best_frame.items():
                        if not k.startswith("_"):
                            val_scalato = v * multiplier
                            # Teniamo solo ciò che è significativo dopo il boost
                            if val_scalato > 0.08:
                                firma_boosted[k] = round(min(val_scalato, 1.0), 3)

                # Salvataggio firma individuale
                firme_individuali[glossa] = {
                    "blendshapes": firma_boosted,
                    "durata_originale": len(frames)
                }

                # Aggiunta al database dei tratti per i prototipi
                for t in tratti:
                    if t not in database_per_tratto: database_per_tratto[t] = []
                    database_per_tratto[t].append(firma_boosted)
            
            print(f"   ✅ Processato e Normalizzato: {glossa}")

        except Exception as e:
            print(f"   ❌ Errore in {f_name}: {e}")

    # --- 2. CALCOLO PROTOTIPI (Media di categoria) ---
    print("\n🧬 Calcolo prototipi sintetici...")
    prototipi = {}
    for tratto, lista in database_per_tratto.items():
        all_bs = set()
        for f in lista: all_bs.update(f.keys())
        
        media_bs = {}
        for bs in all_bs:
            val = np.mean([f.get(bs, 0.0) for f in lista])
            if val > 0.1: # Soglia di pulizia per i prototipi
                media_bs[bs] = round(float(val), 3)
        prototipi[tratto] = media_bs

    # --- 3. SALVATAGGIO ---
    conoscenza_totale = {
        "firme_singole": firme_individuali,
        "prototipi_categoria": prototipi
    }

    with open(OUTPUT_KB, "w", encoding="utf-8") as f:
        json.dump(conoscenza_totale, f, indent=4, ensure_ascii=False)
    
    print(f"\n✨ KB GENERATA CON SUCCESSO!")
    print(f"Parole caricate: {len(firme_individuali)} | Prototipi: {len(prototipi)}")

if __name__ == "__main__":
    estrai_conoscenza()