import json
import csv
import numpy as np
from pathlib import Path

# --- PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
KB_PATH          = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
PICCHI_RAW_PATH  = BASE_DIR / "calibrazione" / "clustering" / "output" / "picchi_raw.json"
OUTPUT_JSON      = BASE_DIR / "outputs" / "valutazione_risultati.json"

GRUPPI = {
    "sopracciglia": ["browDownLeft", "browDownRight", "browInnerUp", "browOuterUpLeft", "browOuterUpRight"],
    "occhi": ["eyeBlinkLeft", "eyeBlinkRight", "eyeSquintLeft", "eyeSquintRight", "eyeWideLeft", "eyeWideRight", 
              "eyeLookDownLeft", "eyeLookDownRight", "eyeLookInLeft", "eyeLookInRight", "eyeLookOutLeft", "eyeLookOutRight"],
    "bocca": ["mouthClose", "mouthFunnel", "mouthPressLeft", "mouthPressRight", "mouthPucker", "mouthShrugLower", "mouthSmileLeft"]
}

def carica_json(path):
    with open(path, "r", encoding="utf-8") as f: return json.load(f)

def calcola_cluster_consistency(vettore_gen_dict, cluster_corretto, mappa_cluster, bs_list):
    """Calcola quanto la posa generata è vicina al suo cluster originale."""
    if not bs_list or cluster_corretto not in mappa_cluster: return 0.0
    
    # Crea il vettore numerico per la parola generata
    vec_gen = np.array([vettore_gen_dict.get(bs, 0.0) for bs in bs_list])
    
    distanze = {}
    for nome, info in mappa_cluster.items():
        centroide = np.array(info["centroide_vettore"])
        # CONTROLLO SHAPE: Se le lunghezze differiscono, saltiamo per evitare il crash
        if vec_gen.shape == centroide.shape:
            distanze[nome] = np.linalg.norm(vec_gen - centroide)
    
    if not distanze: return 0.0
    
    # Ranking: 1.0 se il cluster corretto è il più vicino
    ranking = sorted(distanze.items(), key=lambda x: x[1])
    nomi_ordinati = [r[0] for r in ranking]
    
    if cluster_corretto in nomi_ordinati:
        rank = nomi_ordinati.index(cluster_corretto)
        return round(1.0 - (rank / (len(nomi_ordinati) - 1)), 3)
    return 0.0

def esegui_valutazione():
    print("🔬 VALUTAZIONE SCIENTIFICA BATCH")
    kb = carica_json(KB_PATH)
    picchi_raw = carica_json(PICCHI_RAW_PATH)
    
    # Recupero robusto della lista BS
    metadata = kb.get("metadata", {})
    bs_list = metadata.get("blendshapes_usate") or metadata.get("bs_per_clustering") or []
    
    if not bs_list:
        print("❌ Errore: Lista blendshapes non trovata nella KB. Riesegui aggiorna_kb.py")
        return

    firme = kb["firme_singole"]
    mappa = kb["mappa_cluster"]
    parole_valutabili = [p for p in firme.keys() if p in picchi_raw["parole"]]
    
    risultati = {}
    print(f"Valutazione di {len(parole_valutabili)} parole...")

    for parola in parole_valutabili:
        v_gen = firme[parola]["blendshapes"]
        v_reale = picchi_raw["parole"][parola]["blendshapes"]
        cluster = firme[parola]["cluster"]
        
        # Calcolo MSE (Errore Medio Quadratico)
        errori = [(v_gen.get(bs,0) - v_reale.get(bs,0))**2 for bs in bs_list if v_reale.get(bs,0) > 0.05]
        mse = np.mean(errori) if errori else 0.0
        
        # Calcolo Consistenza Cluster
        ccs = calcola_cluster_consistency(v_gen, cluster, mappa, bs_list)
        
        risultati[parola] = {"mse": round(float(mse), 5), "ccs": ccs, "cluster": cluster}

    # Report finale in console
    print(f"\n{'PAROLA':25s} | {'MSE':>8} | {'CONSISTENZA'}")
    print("-" * 50)
    for p in sorted(risultati.keys())[:15]: # Mostra prime 15
        r = risultati[p]
        print(f"{p:25s} | {r['mse']:8.5f} | {r['ccs']:.3f}")
    
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(risultati, f, indent=2)
    print(f"\n✅ Risultati completi salvati in {OUTPUT_JSON.name}")

if __name__ == "__main__": esegui_valutazione()