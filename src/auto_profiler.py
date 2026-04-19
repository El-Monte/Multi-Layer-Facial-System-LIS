import json
import os
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI (Nuova Struttura) ---
BASE_DIR = Path(__file__).resolve().parent.parent
GT_DIR = BASE_DIR / "calibrazione" / "ground_truth"
# Questa è la variabile che mancava o era scritta male:
OUTPUT_PROFILES = BASE_DIR / "calibrazione" / "firme_muscolari.json"

def estrai_firme():
    if not GT_DIR.exists():
        print(f"❌ ERRORE: Non trovo la cartella ground_truth in: {GT_DIR}")
        return

    firme = {}
    file_trovati = [f for f in os.listdir(GT_DIR) if f.endswith(".json")]

    if not file_trovati:
        print(f"⚠️ Nessun file JSON trovato in {GT_DIR}")
        return

    print(f"🔍 Analizzando {len(file_trovati)} file di Ground Truth...")

    for file_name in file_trovati:
        # Pulizia nome: togliamo .json e convertiamo in maiuscolo
        # Gestiamo anche i suffissi tipo _LIS o _reale
        glossa = file_name.replace(".json", "").replace("_lis", "").replace("_LIS", "").upper()
        
        try:
            with open(GT_DIR / file_name, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if not data: continue

            faccia_al_picco = {}
            # Prendiamo le chiavi dei blendshapes dal primo frame disponibile
            tutti_i_bs = data[0]['blendshapes'].keys()
            
            for bs in tutti_i_bs:
                valori = [frame['blendshapes'].get(bs, 0.0) for frame in data]
                max_val = max(valori)
                
                # Salviamo solo i muscoli con attivazione significativa (> 0.1)
                if max_val > 0.1:
                    faccia_al_picco[bs] = round(max_val, 3)
            
            # Se la parola esiste già (es. abbiamo CHI.json e CHI_LIS.json), 
            # facciamo la media o teniamo il valore massimo
            if glossa in firme:
                for bs, val in faccia_al_picco.items():
                    firme[glossa][bs] = max(firme[glossa].get(bs, 0.0), val)
            else:
                firme[glossa] = faccia_al_picco
                
            print(f"✅ Firma archiviata per: {glossa}")
            
        except Exception as e:
            print(f"❌ Errore nel file {file_name}: {e}")

    # --- SALVATAGGIO FINALE ---
    with open(OUTPUT_PROFILES, "w", encoding='utf-8') as f:
        json.dump(firme, f, indent=4, ensure_ascii=False)
    
    print(f"\n✨ PROFILAZIONE COMPLETATA ✨")
    print(f"File generato: {OUTPUT_PROFILES}")
    print(f"Glossario reale ora include: {', '.join(firme.keys())}")

if __name__ == "__main__":
    estrai_firme()