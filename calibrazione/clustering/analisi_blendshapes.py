"""
SCRIPT 2: analisi_blendshapes.py
Posizione: calibrazione/clustering/analisi_blendshapes.py

COSA FA DI NUOVO (non hai niente di simile):
- Carica la matrice picchi_raw.json prodotta da Script 1
- Per ogni blendshape calcola:
    * frequenza_attivazione: in quante parole su 96+ ha valore > 0.05
      → se è bassa, la blendshape è rara e forse non è linguistica
    * media: quanto è attiva in media quando è presente
    * varianza_tra_parole: quanto varia tra parole diverse
      → ALTA varianza = discriminante, utile per il clustering
      → BASSA varianza = costante (sempre attiva o mai attiva), non utile
- Produce un ranking delle blendshapes da "più discriminanti" a "meno utili"
- Genera output/blendshapes_selezionate.json con la lista finale da usare nel clustering
- Genera output/matrice_clustering.json: matrice parole × blendshapes selezionate
- Stampa un report leggibile con la interpretazione di ogni gruppo
"""

import json
import numpy as np
from pathlib import Path

# --- PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent.parent
CLUSTERING_DIR = BASE_DIR / "calibrazione" / "clustering"
OUTPUT_DIR = CLUSTERING_DIR / "output"

INPUT_PATH = OUTPUT_DIR / "picchi_raw.json"
OUTPUT_RANKING = OUTPUT_DIR / "ranking_blendshapes.json"
OUTPUT_SELEZIONE = OUTPUT_DIR / "blendshapes_selezionate.json"
OUTPUT_MATRICE = OUTPUT_DIR / "matrice_clustering.json"

# Soglie configurabili
SOGLIA_ATTIVAZIONE = 0.05      # Valore minimo per considerare una BS "attiva"
SOGLIA_FREQUENZA_MIN = 0.05    # BS attiva in almeno 5% delle parole (>= ~5/96)
SOGLIA_VARIANZA_MIN = 0.005    # Varianza minima per essere discriminante


def carica_dati(path):
    with open(path, "r", encoding="utf-8") as f:
        dati = json.load(f)
    return dati


def costruisci_matrice(dati):
    """
    Costruisce una matrice numpy (n_parole × n_blendshapes)
    e restituisce anche le liste ordinate di parole e blendshapes.
    """
    parole = sorted(dati["parole"].keys())
    bs_list = dati["metadata"]["blendshapes_usate"]

    matrice = np.zeros((len(parole), len(bs_list)), dtype=np.float32)

    for i, parola in enumerate(parole):
        bsmap = dati["parole"][parola]["blendshapes"]
        for j, bs in enumerate(bs_list):
            matrice[i, j] = bsmap.get(bs, 0.0)

    return matrice, parole, bs_list


def analizza_blendshapes(matrice, parole, bs_list):
    n_parole = len(parole)
    risultati = []

    for j, bs in enumerate(bs_list):
        colonna = matrice[:, j]

        # Frequenza: quante parole hanno questa BS attiva
        n_attive = np.sum(colonna > SOGLIA_ATTIVAZIONE)
        frequenza = float(n_attive) / n_parole

        # Statistiche generali
        media = float(np.mean(colonna))
        std = float(np.std(colonna))
        varianza = float(np.var(colonna))
        massimo = float(np.max(colonna))

        # Media solo sulle parole dove è attiva (ignora gli zeri)
        valori_attivi = colonna[colonna > SOGLIA_ATTIVAZIONE]
        media_quando_attiva = float(np.mean(valori_attivi)) if len(valori_attivi) > 0 else 0.0

        # Score discriminabilità: varianza pesata per frequenza
        # Alta varianza + buona frequenza = molto discriminante
        score = varianza * (frequenza ** 0.5)

        risultati.append({
            "blendshape": bs,
            "frequenza": round(frequenza, 3),
            "n_parole_attive": int(n_attive),
            "media": round(media, 4),
            "media_quando_attiva": round(media_quando_attiva, 4),
            "varianza": round(varianza, 5),
            "std": round(std, 4),
            "massimo": round(massimo, 4),
            "score_discriminabilita": round(score, 6),
        })

    # Ordina per score discriminabilità decrescente
    risultati.sort(key=lambda x: x["score_discriminabilita"], reverse=True)
    return risultati


def seleziona_blendshapes(ranking):
    """
    Seleziona le BS da usare nel clustering in base a frequenza e varianza.
    Esclude quelle che sono quasi sempre a zero o quasi costanti.
    """
    selezionate = []
    escluse = []

    for r in ranking:
        motivo_esclusione = None

        if r["frequenza"] < SOGLIA_FREQUENZA_MIN:
            motivo_esclusione = f"troppo rara (freq={r['frequenza']:.3f} < {SOGLIA_FREQUENZA_MIN})"
        elif r["varianza"] < SOGLIA_VARIANZA_MIN:
            motivo_esclusione = f"poca varianza ({r['varianza']:.5f} < {SOGLIA_VARIANZA_MIN})"

        if motivo_esclusione:
            escluse.append({"blendshape": r["blendshape"], "motivo": motivo_esclusione})
        else:
            selezionate.append(r["blendshape"])

    return selezionate, escluse


def stampa_report(ranking, selezionate, escluse, n_parole):
    print("\n" + "="*65)
    print("RANKING BLENDSHAPES PER DISCRIMINABILITÀ")
    print("="*65)
    print(f"{'BS':<25} {'Freq':>6} {'Var':>8} {'Score':>10} {'Stato'}")
    print("-"*65)

    for r in ranking:
        stato = "✅ USATA" if r["blendshape"] in selezionate else "❌ esclusa"
        print(
            f"{r['blendshape']:<25} "
            f"{r['frequenza']:>5.1%} "
            f"{r['varianza']:>8.5f} "
            f"{r['score_discriminabilita']:>10.6f}  "
            f"{stato}"
        )

    print("\n" + "="*65)
    print(f"RIEPILOGO")
    print("="*65)
    print(f"Parole totali:           {n_parole}")
    print(f"Blendshapes totali:      {len(ranking)}")
    print(f"Blendshapes selezionate: {len(selezionate)}")
    print(f"Blendshapes escluse:     {len(escluse)}")

    if escluse:
        print("\nBlendshapes escluse e perché:")
        for e in escluse:
            print(f"  - {e['blendshape']}: {e['motivo']}")

    print(f"\nBlendshapes selezionate per il clustering ({len(selezionate)}):")
    for bs in selezionate:
        print(f"  + {bs}")


def costruisci_matrice_ridotta(matrice_full, parole, bs_list_full, bs_selezionate):
    """Matrice ridotta con solo le BS selezionate."""
    idx_selezionate = [bs_list_full.index(bs) for bs in bs_selezionate]
    matrice_ridotta = matrice_full[:, idx_selezionate]

    # Serializza per JSON
    matrice_dict = {}
    for i, parola in enumerate(parole):
        matrice_dict[parola] = {
            bs: round(float(matrice_ridotta[i, j]), 4)
            for j, bs in enumerate(bs_selezionate)
        }

    return matrice_dict, matrice_ridotta


def main():
    print("📊 ANALISI FEATURE SELECTION BLENDSHAPES")

    if not INPUT_PATH.exists():
        print(f"❌ File non trovato: {INPUT_PATH}")
        print("   Esegui prima estrai_picchi_raw.py")
        return

    dati = carica_dati(INPUT_PATH)
    matrice, parole, bs_list = costruisci_matrice(dati)

    print(f"Matrice caricata: {len(parole)} parole × {len(bs_list)} blendshapes")

    # Analisi
    ranking = analizza_blendshapes(matrice, parole, bs_list)
    selezionate, escluse = seleziona_blendshapes(ranking)

    # Report
    stampa_report(ranking, selezionate, escluse, len(parole))

    # Salva ranking completo
    with open(OUTPUT_RANKING, "w", encoding="utf-8") as f:
        json.dump({
            "soglie_usate": {
                "attivazione": SOGLIA_ATTIVAZIONE,
                "frequenza_min": SOGLIA_FREQUENZA_MIN,
                "varianza_min": SOGLIA_VARIANZA_MIN,
            },
            "ranking": ranking
        }, f, indent=2, ensure_ascii=False)

    # Salva selezione
    with open(OUTPUT_SELEZIONE, "w", encoding="utf-8") as f:
        json.dump({
            "n_selezionate": len(selezionate),
            "blendshapes": selezionate,
            "escluse": escluse
        }, f, indent=2, ensure_ascii=False)

    # Salva matrice ridotta
    matrice_dict, _ = costruisci_matrice_ridotta(matrice, parole, bs_list, selezionate)
    with open(OUTPUT_MATRICE, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "n_parole": len(parole),
                "n_blendshapes": len(selezionate),
                "blendshapes": selezionate,
                "parole": parole
            },
            "dati": matrice_dict
        }, f, indent=2, ensure_ascii=False)

    print(f"\n✨ File salvati in {OUTPUT_DIR}:")
    print(f"   - ranking_blendshapes.json")
    print(f"   - blendshapes_selezionate.json")
    print(f"   - matrice_clustering.json  ← input per Script 3")


if __name__ == "__main__":
    main()