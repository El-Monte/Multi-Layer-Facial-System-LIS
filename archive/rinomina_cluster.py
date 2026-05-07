import json
from pathlib import Path

# --- PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUTPUT_DIR = BASE_DIR / "calibrazione" / "clustering" / "output"
CLUSTERS_IN = OUTPUT_DIR / "clusters_raw.json"
CLUSTERS_OUT = OUTPUT_DIR / "clusters.json"

def rinomina():
    with open(CLUSTERS_IN, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print("\n--- RINOMINA MANUALE CLUSTER ---")
    for cluster in data["clusters"]:
        print(f"\nID: {cluster['cluster_id']}")
        print(f"Parole: {', '.join(cluster['parole'])}")
        print(f"BS Dominanti: {list(cluster['bs_dominanti'].keys())}")
        
        nuovo_nome = input(f"Inserisci nome per Cluster {cluster['cluster_id']}: ")
        cluster["nome"] = nuovo_nome
        
    with open(CLUSTERS_OUT, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"\n✅ Salvato: {CLUSTERS_OUT}")

if __name__ == "__main__": rinomina()