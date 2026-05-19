"""
valutazione_scientifica.py
Versione corretta: Fix KeyError metadata e gestione timeline robusta.
"""

import json
import csv
import numpy as np
from pathlib import Path

# --- PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
KB_PATH          = BASE_DIR / "calibrazione" / "conoscenza_biometrica.json"
PICCHI_RAW_PATH  = BASE_DIR / "calibrazione" / "clustering" / "output" / "picchi_raw.json"
TIMELINE_PATH    = BASE_DIR / "outputs" / "3_timeline_animazione.json"
OUTPUT_JSON      = BASE_DIR / "outputs" / "valutazione_risultati.json"
OUTPUT_CSV       = BASE_DIR / "outputs" / "valutazione_risultati.csv"

# --- GRUPPI ANATOMICI ---
GRUPPI = {
    "sopracciglia": [
        "browDownLeft", "browDownRight", "browInnerUp",
        "browOuterUpLeft", "browOuterUpRight"
    ],
    "occhi": [
        "eyeBlinkLeft", "eyeBlinkRight",
        "eyeSquintLeft", "eyeSquintRight",
        "eyeWideLeft", "eyeWideRight",
        "eyeLookDownLeft", "eyeLookDownRight",
        "eyeLookInLeft", "eyeLookInRight",
        "eyeLookOutLeft", "eyeLookOutRight",
        "eyeLookUpLeft", "eyeLookUpRight"
    ],
    "bocca": [
        "mouthClose", "mouthDimpleLeft", "mouthDimpleRight",
        "mouthFrownLeft", "mouthFrownRight", "mouthFunnel",
        "mouthLeft", "mouthLowerDownLeft", "mouthLowerDownRight",
        "mouthPressLeft", "mouthPressRight", "mouthPucker",
        "mouthRight", "mouthRollLower", "mouthRollUpper",
        "mouthShrugLower", "mouthShrugUpper",
        "mouthSmileLeft", "mouthSmileRight",
        "mouthStretchLeft", "mouthStretchRight",
        "mouthUpperUpLeft", "mouthUpperUpRight"
    ],
    "mascella": [
        "jawForward", "jawLeft", "jawOpen", "jawRight",
        "cheekPuff", "cheekSquintLeft", "cheekSquintRight",
        "noseSneerLeft", "noseSneerRight"
    ]
}

TUTTE_BS = [bs for gruppo in GRUPPI.values() for bs in gruppo]

def carica_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def calcola_mse_gruppi(vettore_generato: dict, vettore_reale: dict) -> dict:
    risultati = {}
    for nome_gruppo, bs_list in GRUPPI.items():
        errori = []
        for bs in bs_list:
            val_reale = vettore_reale.get(bs, 0.0)
            val_gen   = vettore_generato.get(bs, 0.0)
            if val_reale > 0.05:
                errori.append((val_gen - val_reale) ** 2)
        risultati[nome_gruppo] = round(float(np.mean(errori)), 5) if errori else None

    errori_globali = []
    for bs in TUTTE_BS:
        val_reale = vettore_reale.get(bs, 0.0)
        val_gen   = vettore_generato.get(bs, 0.0)
        if val_reale > 0.05:
            errori_globali.append((val_gen - val_reale) ** 2)

    risultati["globale"] = round(float(np.mean(errori_globali)), 5) if errori_globali else None
    return risultati

def calcola_cluster_consistency(vettore_generato: dict, cluster_corretto: str, mappa_cluster: dict, bs_list: list) -> dict:
    if not bs_list or cluster_corretto not in mappa_cluster:
        return {"score": None, "cluster_trovato": None, "rank": None}

    vec_gen = np.array([vettore_generato.get(bs, 0.0) for bs in bs_list])
    distanze = {}
    for nome, info in mappa_cluster.items():
        centroide = np.array(info["centroide_vettore"])
        # Fix broadcast error: se le lunghezze differiscono, ignoriamo il calcolo
        if len(vec_gen) != len(centroide):
            continue
        distanze[nome] = float(np.linalg.norm(vec_gen - centroide))

    if not distanze:
        return {"score": None, "cluster_trovato": None, "rank": None}

    ranking = sorted(distanze.items(), key=lambda x: x[1])
    nomi_ordinati = [r[0] for r in ranking]
    cluster_trovato = nomi_ordinati[0]
    n_cluster = len(nomi_ordinati)

    if cluster_corretto in nomi_ordinati:
        rank = nomi_ordinati.index(cluster_corretto)
        score = round(1.0 - (rank / (n_cluster - 1)), 3) if n_cluster > 1 else 1.0
        return {
            "score": score, "cluster_trovato": cluster_trovato, "cluster_corretto": cluster_corretto, "rank": rank,
            "distanza_corretta": round(distanze.get(cluster_corretto, -1), 4),
            "distanza_trovata": round(ranking[0][1], 4)
        }
    return {"score": None, "cluster_trovato": cluster_trovato, "rank": None}

def calcola_smoothness(timeline: list, glossa: str) -> dict:
    frames_glossa = [f for f in timeline if f.get("glossa") == glossa]
    if len(frames_glossa) < 2:
        return {"smoothness_score": None, "n_frames": len(frames_glossa)}

    variazioni = []
    for i in range(1, len(frames_glossa)):
        frame_curr = frames_glossa[i]["blendshapes"]
        frame_prev = frames_glossa[i-1]["blendshapes"]
        delta = np.mean([abs(frame_curr.get(bs, 0.0) - frame_prev.get(bs, 0.0)) for bs in TUTTE_BS])
        variazioni.append(delta)
    return {"smoothness_score": round(float(np.mean(variazioni)), 5), "n_frames": len(frames_glossa)}

def esegui_valutazione():
    print("🔬 VALUTAZIONE SCIENTIFICA BATCH")
    print("=" * 60)

    kb = carica_json(KB_PATH)
    picchi_raw = carica_json(PICCHI_RAW_PATH)
    firme = kb.get("firme_singole", {})
    mappa_cluster = kb.get("mappa_cluster", {})
    
    # FIX: Cerca la chiave corretta nei metadati
    metadata = kb.get("metadata", {})
    bs_clustering = metadata.get("bs_per_clustering") or metadata.get("blendshapes_usate") or []

    if not bs_clustering:
        print("❌ Errore: Lista blendshapes usate non trovata nei metadati della KB.")
        return

    timeline_data = []
    if TIMELINE_PATH.exists():
        timeline_data = carica_json(TIMELINE_PATH)

    parole_valutabili = [p for p in firme.keys() if p in picchi_raw.get("parole", {})]
    print(f"Parole valutabili: {len(parole_valutabili)}")
    print(f"BS usate per consistenza: {len(bs_clustering)}")

    risultati_parole = {}
    for parola in sorted(parole_valutabili):
        vettore_gen = firme[parola]["blendshapes"]
        picco_raw = picchi_raw["parole"][parola]["blendshapes"]
        cluster = firme[parola].get("cluster", "NEUTRO_DEFAULT")

        mse = calcola_mse_gruppi(vettore_gen, picco_raw)
        ccs = calcola_cluster_consistency(vettore_gen, cluster, mappa_cluster, bs_clustering)
        
        smoothness = {"smoothness_score": None, "n_frames": 0}
        if timeline_data:
            smoothness = calcola_smoothness(timeline_data, parola)

        risultati_parole[parola] = {
            "cluster": cluster, "mse_globale": mse.get("globale"),
            "ccs_score": ccs.get("score"), "ccs_cluster_trovato": ccs.get("cluster_trovato"),
            "smoothness": smoothness.get("smoothness_score"), "n_frames": smoothness.get("n_frames", 0)
        }

    # Riassunto Cluster
    cluster_stats = {}
    for p, r in risultati_parole.items():
        c = r["cluster"]
        if c not in cluster_stats: cluster_stats[c] = {"mse": [], "ccs": []}
        if r["mse_globale"]: cluster_stats[c]["mse"].append(r["mse_globale"])
        if r["ccs_score"]: cluster_stats[c]["ccs"].append(r["ccs_score"])

    print(f"\n{'='*60}\nRIASSUNTO PER CLUSTER\n{'='*60}")
    for c, s in sorted(cluster_stats.items()):
        m_mse = round(np.mean(s["mse"]), 4) if s["mse"] else "N/D"
        m_ccs = round(np.mean(s["ccs"]), 3) if s["ccs"] else "N/D"
        print(f"  {c:30s} | MSE: {m_mse:<8} | CCS: {m_ccs:<5}")

    # Salvataggio
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f: json.dump(risultati_parole, f, indent=2)
    print(f"\n✅ Valutazione completata. Risultati in {OUTPUT_JSON.name}")

if __name__ == "__main__":
    esegui_valutazione()