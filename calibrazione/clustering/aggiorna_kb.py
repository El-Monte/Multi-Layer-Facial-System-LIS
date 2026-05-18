import json
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE ---
CAP_BLINK = 0.3  
SOGLIA_ATTIVAZIONE_BLINK = 0.4 

# --- PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent.parent
CLUSTERING_DIR = BASE_DIR / "calibrazione" / "clustering" / "output"
CLUSTERS_PATH = CLUSTERING_DIR / "clusters_rinominati.json"
PICCHI_RAW_PATH = CLUSTERING_DIR / "picchi_raw.json"
OUTPUT_KB = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"

CLUSTER_A_TRATTO = {
    "NEUTRO_DEFAULT":    "neutral",
    "ASSERTIVO":         "negation",
    "MOUTHING_OU":       "mouthing_ou",
    "LABBRA_AVANZATE":   "neutral_tense",
    "TOPIC_MARKER":      "topic",
    "CONCENTRAZIONE":    "effort",
    "PRESS_DIMPLE":      "press",
    "DUBITATIVO":        "doubt",
    "MOUTHING_OU_NO_BROWS":  "mouthing_ou_pure",
    "ENFASI_FORTE":      "emphasis",
    "PRESS_NEUTRO":      "press_neutral",
    "DISAGIO":           "discomfort",
    "SORRISO_APERTO":    "joy",
    "SORPRESA_EMOTIVA":  "surprise",
    "GRANDE_FISICO":     "size_plus",
}

def carica_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f: return json.load(f)
    except FileNotFoundError: return None

def filtra_blink(blendshapes_dict):
    bs_pulite = blendshapes_dict.copy()
    for bs in ["eyeBlinkLeft", "eyeBlinkRight"]:
        if bs in bs_pulite and bs_pulite[bs] > SOGLIA_ATTIVAZIONE_BLINK:
            bs_pulite[bs] = CAP_BLINK
    return bs_pulite

def costruisci_firme(picchi_raw):
    firme = {}
    for glossa, dati in picchi_raw["parole"].items():
        # --- MODIFICA CHIAVE: Includiamo eyeLook anche se piccoli ---
        bs_attive = {
            bs: val
            for bs, val in dati["blendshapes"].items()
            if val > 0.05 or "eyeLook" in bs
        }
        bs_corrette = filtra_blink(bs_attive)
        firme[glossa] = {
            "blendshapes": bs_corrette,
            "durata_originale": dati["n_frames_totali"],
            "cluster": dati.get("cluster_assegnato", "NEUTRO_DEFAULT")
        }
    return firme

def costruisci_prototipi(clusters_data):
    prototipi = {}
    for cluster in clusters_data["clusters"]:
        nome = cluster["nome"]
        tratto = CLUSTER_A_TRATTO.get(nome, nome.lower())
        prototipi[tratto] = filtra_blink(cluster["bs_dominanti"])
    return prototipi

def costruisci_mappa_cluster(clusters_data):
    bs_list = clusters_data["metadata"]["blendshapes_usate"]
    mappa = {}
    for cluster in clusters_data["clusters"]:
        nome = cluster["nome"]
        tratto = CLUSTER_A_TRATTO.get(nome, nome.lower())
        vettore = [cluster["centroide_completo"].get(bs, 0.0) for bs in bs_list]
        mappa[nome] = {
            "tratto": tratto,
            "centroide_vettore": vettore,
            "bs_dominanti": filtra_blink(cluster["bs_dominanti"])
        }
    return mappa, bs_list

def assegna_cluster_a_firme(firme, mappa_cluster):
    for glossa in firme:
        for nome_cluster, info in mappa_cluster.items():
            if glossa in info.get("parole", []):
                firme[glossa]["cluster"] = nome_cluster
                firme[glossa]["tratto_cluster"] = info["tratto"]
    return firme

def main():
    print("🔄 AGGIORNAMENTO KB - Sguardo protetto")
    clusters_data, picchi_raw = carica_json(CLUSTERS_PATH), carica_json(PICCHI_RAW_PATH)
    if not clusters_data or not picchi_raw: return

    firme = costruisci_firme(picchi_raw)
    prototipi = costruisci_prototipi(clusters_data)
    mappa_cluster, bs_list = costruisci_mappa_cluster(clusters_data)

    kb_finale = {
        "metadata": {"versione": "2.2_gaze_protected", "n_firme": len(firme)},
        "firme_singole": firme,
        "prototipi_categoria": prototipi,
        "mappa_cluster": mappa_cluster
    }

    with open(OUTPUT_KB, "w", encoding="utf-8") as f:
        json.dump(kb_finale, f, indent=2, ensure_ascii=False)
    print(f"✅ KB aggiornata con dati oculari: {OUTPUT_KB}")

if __name__ == "__main__": main()