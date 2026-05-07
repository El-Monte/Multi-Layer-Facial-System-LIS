import json
import numpy as np
from pathlib import Path

# --- PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUTPUT_DIR = BASE_DIR / "calibrazione" / "clustering" / "output"
CLUSTERS_IN = OUTPUT_DIR / "clusters_rinominati.json"
KB_PATH = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
OUTPUT_DURATE = BASE_DIR / "calibrazione" / "durate_cluster.json"

def calcola_durate_per_cluster():
    # Verifica esistenza file
    if not CLUSTERS_IN.exists():
        print(f"❌ Errore: {CLUSTERS_IN} non trovato. Esegui prima rinomina_clusters.py")
        return
    
    with open(CLUSTERS_IN, 'r', encoding='utf-8') as f: 
        clusters_data = json.load(f)
    with open(KB_PATH, 'r', encoding='utf-8') as f: 
        kb = json.load(f)
    
    firme = kb.get("firme_singole", {})
    durate_cluster = {}
    
    print("\n📊 CALCOLO DURATE MEDIE PER CLUSTER...")
    
    for cluster in clusters_data["clusters"]:
        nome_cluster = cluster["nome"]
        parole = cluster["parole"]
        
        # Recupera le durate delle parole che appartengono a questo cluster
        # Usa il valore salvato nella tua Knowledge Base
        durate = [firme[p]["durata_originale"] for p in parole if p in firme]
        
        if durate:
            media = int(np.mean(durate))
            durate_cluster[nome_cluster] = media
            print(f"  {nome_cluster:30s} -> {media} frame")
        else:
            durate_cluster[nome_cluster] = 60 # Default se nessuna parola ha durata nota
            print(f"  {nome_cluster:30s} -> {60} frame (default)")
            
    # Salva il file per il Modulo 2
    with open(OUTPUT_DURATE, 'w', encoding='utf-8') as f:
        json.dump(durate_cluster, f, indent=4)
        
    print(f"\n✅ File {OUTPUT_DURATE.name} generato con successo!")

if __name__ == "__main__":
    calcola_durate_per_cluster()