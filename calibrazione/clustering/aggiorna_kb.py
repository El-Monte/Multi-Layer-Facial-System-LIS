"""
aggiorna_kb.py - FIX: Cluster Assignment
Corregge il bug che assegnava tutto a NEUTRO_DEFAULT.
"""

import json
import numpy as np
from pathlib import Path

# --- PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent.parent
CLUSTERING_DIR = BASE_DIR / "calibrazione" / "clustering" / "output"
CLUSTERS_PATH = CLUSTERING_DIR / "clusters_rinominati.json"
PICCHI_RAW_PATH = CLUSTERING_DIR / "picchi_raw.json"
OUTPUT_KB = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"

CLUSTER_A_TRATTO = {
    "NEUTRO_DEFAULT": "neutral", "ASSERTIVO": "negation", "MOUTHING_OU": "mouthing_ou",
    "LABBRA_AVANZATE": "neutral_tense", "TOPIC_MARKER": "topic", "CONCENTRAZIONE": "effort",
    "PRESS_DIMPLE": "press", "DUBITATIVO": "doubt", "MOUTHING_OU_NO_BROWS": "mouthing_ou_pure",
    "ENFASI_FORTE": "emphasis", "PRESS_NEUTRO": "press_neutral", "DISAGIO": "discomfort",
    "SORRISO_APERTO": "joy", "SORPRESA_EMOTIVA": "surprise", "GRANDE_FISICO": "size_plus"
}

def carica_json(path):
    if not path.exists(): return None
    with open(path, "r", encoding="utf-8") as f: return json.load(f)

def filtra_blink(bs_dict):
    res = bs_dict.copy()
    for b in ["eyeBlinkLeft", "eyeBlinkRight"]:
        if b in res and res[b] > 0.4: res[b] = 0.3
    return res

def main():
    print("🔄 AGGIORNAMENTO KNOWLEDGE BASE (Robust Cluster Matching)")
    clusters_data = carica_json(CLUSTERS_PATH)
    picchi_raw = carica_json(PICCHI_RAW_PATH)

    if not clusters_data or not picchi_raw:
        print(f"❌ Errore: File mancanti in {CLUSTERING_DIR}")
        return

    # 1. CREIAMO UNA MAPPA INVERSA (PAROLA -> NOME CLUSTER) PER IL MATCHING
    # Questa è la chiave per risolvere il bug.
    mappa_parola_a_cluster = {}
    for cluster in clusters_data["clusters"]:
        nome_c = cluster["nome"]
        for p in cluster.get("parole", []):
            # Normalizziamo la parola (MAIUSCOLO e senza spazi)
            mappa_parola_a_cluster[p.upper().strip()] = nome_c

    bs_list = clusters_data.get("metadata", {}).get("blendshapes_usate", [])

    # 2. FIRME SINGOLE CON MATCHING ROBUSTO
    firme = {}
    count_success = 0
    count_default = 0
    
    for glossa, dati in picchi_raw["parole"].items():
        glossa_norm = glossa.upper().strip()
        
        # Cerchiamo il cluster nella nostra mappa inversa
        cluster_assegnato = mappa_parola_a_cluster.get(glossa_norm, "NEUTRO_DEFAULT")
        
        if cluster_assegnato != "NEUTRO_DEFAULT":
            count_success += 1
        else:
            count_default += 1
            # print(f"      ⚠️  {glossa_norm} non trovata nel clustering, assegnato NEUTRO")

        bs_pulite = {bs: val for bs, val in dati["blendshapes"].items() if val > 0.05 or "eyeLook" in bs}
        
        firme[glossa_norm] = {
            "blendshapes": filtra_blink(bs_pulite),
            "durata_originale": dati["n_frames_totali"],
            "cluster": cluster_assegnato,
            "tratto_cluster": CLUSTER_A_TRATTO.get(cluster_assegnato, "neutral")
        }

    # 3. PROTOTIPI E MAPPA CLUSTER
    prototipi = {}
    mappa_cluster_output = {}
    for cluster in clusters_data["clusters"]:
        nome = cluster["nome"]
        tratto = CLUSTER_A_TRATTO.get(nome, nome.lower())
        vettore = [cluster["centroide_completo"].get(bs, 0.0) for bs in bs_list]
        
        prototipi[tratto] = filtra_blink(cluster["bs_dominanti"])
        mappa_cluster_output[nome] = {
            "tratto": tratto,
            "centroide_vettore": vettore,
            "bs_dominanti": filtra_blink(cluster["bs_dominanti"]),
            "parole": [p.upper().strip() for p in cluster.get("parole", [])]
        }

    # 4. SALVATAGGIO KB
    kb_finale = {
        "metadata": {
            "versione": "2.4_fixed_clusters",
            "blendshapes_usate": bs_list,
            "n_firme": len(firme)
        },
        "firme_singole": firme,
        "prototipi_categoria": prototipi,
        "mappa_cluster": mappa_cluster_output
    }

    with open(OUTPUT_KB, "w", encoding="utf-8") as f:
        json.dump(kb_finale, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ KB SALVATA: {OUTPUT_KB.name}")
    print(f"   📊 Report Assegnazione:")
    print(f"      - Parole assegnate a cluster specifici: {count_success}")
    print(f"      - Parole rimaste in NEUTRO_DEFAULT:     {count_default}")

if __name__ == "__main__":
    main()