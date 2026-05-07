"""
aggiorna_kb.py
Posizione: calibrazione/clustering/aggiorna_kb.py

Cosa fa:
- Legge clusters.json (output del clustering) e picchi_raw.json (picchi reali per parola)
- Produce una nuova conoscenza_biometrica.json compatibile col Modulo 2
- Le FIRME_SINGOLE ora usano i valori raw (senza boost artificiale)
- I PROTOTIPI_CATEGORIA ora sono i centroidi reali dei cluster (non più regole hardcoded)
- Aggiunge una nuova sezione MAPPA_CLUSTER che permette al Modulo 2 di assegnare
  una parola sconosciuta al cluster più vicino per distanza euclidea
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

# Mappa manuale: nome_cluster → tratto semantico usato dal Modulo 1
# Modifica questi valori se il tuo LLM usa nomi di tratti diversi
CLUSTER_A_TRATTO = {
    "NEUTRO_DEFAULT":    "neutral",
    "ASSERTIVO":         "negation",
    "MOUTHING_OU":       "mouthing_ou",
    "LABBRA_AVANZATE":   "neutral_tense",
    "TOPIC_MARKER":      "topic",
    "CONCENTRAZIONE":    "effort",
    "PRESS_DIMPLE":      "press",
    "DUBITATIVO":        "doubt",
    "MOUTHING_OU_PURO":  "mouthing_ou_pure",
    "ENFASI_FORTE":      "emphasis",
    "PRESS_NEUTRO":      "press_neutral",
    "DISAGIO":           "discomfort",
    "SORRISO_APERTO":    "joy",
    "SORPRESA_EMOTIVA":  "surprise",
    "GRANDE_FISICO":     "size_plus",
    # aggiungi altri se hai rinominato diversamente
}


def carica_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def costruisci_firme(picchi_raw):
    """
    Costruisce le firme singole dal file raw.
    Differenza dalla vecchia KB: nessun boost, nessun taglio soglia aggressivo.
    Mantiene durata_originale per compatibilità col Modulo 2.
    """
    firme = {}
    for glossa, dati in picchi_raw["parole"].items():
        # Filtra solo le BS con valore > 0.05 (soglia minima, non boost)
        bs_pulite = {
            bs: val
            for bs, val in dati["blendshapes"].items()
            if val > 0.05
        }
        firme[glossa] = {
            "blendshapes": bs_pulite,
            "durata_originale": dati["n_frames_totali"],
            "cluster": dati.get("cluster_assegnato", "NEUTRO_DEFAULT")
        }
    return firme


def costruisci_prototipi(clusters_data):
    """
    Costruisce i prototipi di categoria dai centroidi reali dei cluster.
    Differenza dalla vecchia KB: i valori vengono dai dati video reali,
    non da regole scritte a mano.
    """
    prototipi = {}
    for cluster in clusters_data["clusters"]:
        nome = cluster["nome"]
        tratto = CLUSTER_A_TRATTO.get(nome, nome.lower())

        # Usa le BS dominanti come prototipo (già filtrate per soglia)
        prototipi[tratto] = cluster["bs_dominanti"]

    return prototipi


def costruisci_mappa_cluster(clusters_data):
    """
    Struttura nuova: permette al Modulo 2 di trovare il cluster più vicino
    per una parola sconosciuta usando distanza euclidea sui centroidi.
    """
    bs_list = clusters_data["metadata"]["blendshapes_usate"]
    mappa = {}

    for cluster in clusters_data["clusters"]:
        nome = cluster["nome"]
        tratto = CLUSTER_A_TRATTO.get(nome, nome.lower())

        # Vettore completo del centroide (tutte le BS, non solo dominanti)
        vettore = [
            cluster["centroide_completo"].get(bs, 0.0)
            for bs in bs_list
        ]

        mappa[nome] = {
            "tratto": tratto,
            "cluster_id": cluster["cluster_id"],
            "n_parole": cluster["n_parole"],
            "parole": cluster["parole"],
            "centroide_vettore": vettore,
            "bs_dominanti": cluster["bs_dominanti"]
        }

    return mappa, bs_list


def assegna_cluster_a_firme(firme, mappa_cluster, bs_list):
    """
    Per ogni firma singola, registra a quale cluster appartiene.
    Utile per il Modulo 2 quando vuole trovare parole simili.
    """
    for glossa in firme:
        for nome_cluster, info in mappa_cluster.items():
            if glossa in info["parole"]:
                firme[glossa]["cluster"] = nome_cluster
                firme[glossa]["tratto_cluster"] = info["tratto"]
                break
    return firme


def main():
    print("🔄 AGGIORNAMENTO KNOWLEDGE BASE")
    print(f"Sorgente cluster: {CLUSTERS_PATH.name}")
    print(f"Sorgente picchi:  {PICCHI_RAW_PATH.name}")

    if not CLUSTERS_PATH.exists():
        print(f"❌ {CLUSTERS_PATH} non trovato. Esegui prima clustering.py")
        return
    if not PICCHI_RAW_PATH.exists():
        print(f"❌ {PICCHI_RAW_PATH} non trovato. Esegui prima estrai_picchi_raw.py")
        return

    clusters_data = carica_json(CLUSTERS_PATH)
    picchi_raw = carica_json(PICCHI_RAW_PATH)

    # Costruzione componenti
    firme = costruisci_firme(picchi_raw)
    prototipi = costruisci_prototipi(clusters_data)
    mappa_cluster, bs_list = costruisci_mappa_cluster(clusters_data)
    firme = assegna_cluster_a_firme(firme, mappa_cluster, bs_list)

    # Assembla KB finale
    kb = {
        "metadata": {
            "versione": "2.0_data_driven",
            "n_firme": len(firme),
            "n_prototipi": len(prototipi),
            "n_cluster": len(mappa_cluster),
            "bs_per_clustering": bs_list,
            "nota": "Generata da clustering data-driven. Firme raw senza boost."
        },
        "firme_singole": firme,
        "prototipi_categoria": prototipi,
        "mappa_cluster": mappa_cluster
    }

    with open(OUTPUT_KB, "w", encoding="utf-8") as f:
        json.dump(kb, f, indent=4, ensure_ascii=False)

    print(f"\n✅ KB aggiornata: {OUTPUT_KB}")
    print(f"   Firme singole:      {len(firme)}")
    print(f"   Prototipi cluster:  {len(prototipi)}")
    print(f"   Cluster mappati:    {len(mappa_cluster)}")

    # Verifica copertura tratti
    print(f"\n📋 Mappa cluster → tratto semantico:")
    for nome, info in mappa_cluster.items():
        print(f"   {nome:25s} → {info['tratto']:20s} ({info['n_parole']} parole)")

    print(f"\n⚠️  Verifica che i tratti in CLUSTER_A_TRATTO corrispondano")
    print(f"   a quelli usati dal tuo Modulo 1 (LLM).")


if __name__ == "__main__":
    main()