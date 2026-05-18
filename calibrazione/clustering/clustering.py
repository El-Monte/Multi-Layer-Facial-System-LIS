"""
SCRIPT 3: clustering.py
Posizione: calibrazione/clustering/clustering.py

COSA FA DI NUOVO (non hai niente di simile):
- Carica la matrice ridotta prodotta da Script 2
- Esegue K-Means su range di K (da 3 a 12) e usa il metodo del gomito +
  Silhouette Score per trovare il K ottimale automaticamente
- Per ogni cluster calcola:
    * Le blendshapes dominanti (media > soglia nel cluster)
    * La "firma" del cluster: nome leggibile basato sulle BS dominanti
    * Le parole che appartengono al cluster
- Produce output/clusters.json: le regole data-driven pronte per sostituire
  la tua KB hardcoded — ogni cluster è un prototipo espressivo reale
- Produce output/report_clustering.txt: report leggibile da includere nella tesi
- Genera due visualizzazioni:
    * Heatmap blendshapes × cluster (quali BS definiscono ogni cluster)
    * Grafico silhouette/gomito per giustificare la scelta di K
"""

import json
import numpy as np
import matplotlib
matplotlib.use("Agg")  # Necessario per ambienti senza display
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from pathlib import Path
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

# --- PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUTPUT_DIR = BASE_DIR / "calibrazione" / "clustering" / "output"

INPUT_MATRICE = OUTPUT_DIR / "matrice_clustering.json"
OUTPUT_CLUSTERS = OUTPUT_DIR / "clusters_raw.json"
OUTPUT_REPORT = OUTPUT_DIR / "report_clustering.txt"
OUTPUT_HEATMAP = OUTPUT_DIR / "heatmap_clusters.png"
OUTPUT_GOMITO = OUTPUT_DIR / "grafico_scelta_k.png"
OUTPUT_PCA = OUTPUT_DIR / "visualizzazione_pca.png"

# Configurazione clustering
K_MIN = 15
K_MAX = 25
RANDOM_STATE = 42
SOGLIA_BS_DOMINANTE = 0.15  # Una BS è "dominante" in un cluster se la media > 0.15


def carica_matrice(path):
    with open(path, "r", encoding="utf-8") as f:
        dati = json.load(f)

    parole = dati["metadata"]["parole"]
    bs_list = dati["metadata"]["blendshapes"]

    matrice = np.zeros((len(parole), len(bs_list)), dtype=np.float32)
    for i, parola in enumerate(parole):
        for j, bs in enumerate(bs_list):
            matrice[i, j] = dati["dati"][parola].get(bs, 0.0)

    return matrice, parole, bs_list


def trova_k_ottimale(matrice_scaled, k_min, k_max):
    """
    Testa K-Means per ogni K e calcola inertia (gomito) e silhouette.
    Restituisce il K con il miglior silhouette score.
    """
    inertie = []
    silhouettes = []
    k_range = range(k_min, k_max + 1)

    print("\n🔍 Ricerca K ottimale...")
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10)
        labels = km.fit_predict(matrice_scaled)
        inertie.append(km.inertia_)
        sil = silhouette_score(matrice_scaled, labels)
        silhouettes.append(sil)
        print(f"   K={k}: inertia={km.inertia_:.1f}, silhouette={sil:.4f}")

    k_ottimale = k_range[np.argmax(silhouettes)]
    print(f"\n✅ K ottimale suggerito: {k_ottimale} (silhouette={max(silhouettes):.4f})")

    return list(k_range), inertie, silhouettes, k_ottimale


def esegui_clustering(matrice_scaled, k):
    km = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=20)
    labels = km.fit_predict(matrice_scaled)
    return labels, km


def analizza_clusters(matrice, labels, parole, bs_list, k):
    """
    Per ogni cluster estrae:
    - Le parole che appartengono
    - La media di ogni BS nel cluster (centroide reale, non scaled)
    - Le BS dominanti
    """
    cluster_info = []

    for c in range(k):
        idx = np.where(labels == c)[0]
        parole_cluster = [parole[i] for i in idx]
        
        # Centroide sui valori originali (non scaled)
        sotto_matrice = matrice[idx, :]
        centroide = np.mean(sotto_matrice, axis=0)

        # BS dominanti: quelle con media > soglia nel cluster
        bs_dominanti = {}
        for j, bs in enumerate(bs_list):
            if centroide[j] > SOGLIA_BS_DOMINANTE:
                bs_dominanti[bs] = round(float(centroide[j]), 4)

        # Ordina per valore decrescente
        bs_dominanti = dict(sorted(bs_dominanti.items(), key=lambda x: x[1], reverse=True))

        # Nome automatico basato sulle BS più forti
        top_bs = list(bs_dominanti.keys())[:3] if bs_dominanti else ["neutro"]
        nome_cluster = _genera_nome(top_bs)

        cluster_info.append({
            "cluster_id": c,
            "nome": nome_cluster,
            "n_parole": len(parole_cluster),
            "parole": sorted(parole_cluster),
            "bs_dominanti": bs_dominanti,
            "centroide_completo": {
                bs: round(float(centroide[j]), 4)
                for j, bs in enumerate(bs_list)
            }
        })

    # Ordina cluster per numero di parole (dal più grande)
    cluster_info.sort(key=lambda x: x["n_parole"], reverse=True)

    # Rinumera dopo il sort
    for i, c in enumerate(cluster_info):
        c["cluster_id"] = i

    return cluster_info


def _genera_nome(top_bs):
    """Genera un nome leggibile per il cluster basato sulle BS dominanti."""
    mapping = {
        "browDownLeft": "sopracciglia_abbassate",
        "browDownRight": "sopracciglia_abbassate",
        "browInnerUp": "sopracciglia_interne_su",
        "browOuterUpLeft": "sopracciglia_esterne_su",
        "browOuterUpRight": "sopracciglia_esterne_su",
        "eyeWideLeft": "occhi_spalancati",
        "eyeWideRight": "occhi_spalancati",
        "eyeSquintLeft": "occhi_socchiusi",
        "eyeSquintRight": "occhi_socchiusi",
        "eyeBlinkLeft": "ammiccamento",
        "eyeBlinkRight": "ammiccamento",
        "jawOpen": "bocca_aperta",
        "mouthPucker": "labbra_aggrottate",
        "mouthSmileLeft": "sorriso",
        "mouthSmileRight": "sorriso",
        "mouthFrownLeft": "bocca_verso_basso",
        "mouthFrownRight": "bocca_verso_basso",
        "mouthShrugLower": "labbro_inferiore_su",
        "mouthRollLower": "labbro_arrotolato",
        "cheekPuff": "guance_gonfie",
        "noseSneerLeft": "naso_arricciato",
        "noseSneerRight": "naso_arricciato",
    }
    nomi = list(dict.fromkeys([mapping.get(bs, bs) for bs in top_bs]))
    return "_+_".join(nomi[:2]) if nomi else "neutro"


def genera_heatmap(cluster_info, bs_list):
    """Heatmap: cluster (righe) × blendshapes (colonne), valori = media nel cluster."""
    k = len(cluster_info)
    n_bs = len(bs_list)

    matrice_centroidi = np.zeros((k, n_bs))
    etichette_cluster = []

    for i, c in enumerate(cluster_info):
        etichette_cluster.append(f"C{c['cluster_id']}: {c['nome']}\n({c['n_parole']} parole)")
        for j, bs in enumerate(bs_list):
            matrice_centroidi[i, j] = c["centroide_completo"].get(bs, 0.0)

    fig, ax = plt.subplots(figsize=(max(16, n_bs * 0.45), max(6, k * 0.8)))
    im = ax.imshow(matrice_centroidi, cmap="YlOrRd", aspect="auto", vmin=0, vmax=0.7)

    ax.set_xticks(range(n_bs))
    ax.set_xticklabels(bs_list, rotation=90, fontsize=7)
    ax.set_yticks(range(k))
    ax.set_yticklabels(etichette_cluster, fontsize=8)

    plt.colorbar(im, ax=ax, label="Valore medio blendshape nel cluster")
    ax.set_title("Heatmap Cluster × Blendshapes\n(valori medi dei centroidi reali)", fontsize=12)
    plt.tight_layout()
    plt.savefig(OUTPUT_HEATMAP, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   💾 Heatmap salvata: {OUTPUT_HEATMAP.name}")


def genera_grafico_k(k_range, inertie, silhouettes, k_ottimale):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    ax1.plot(k_range, inertie, "bo-", linewidth=2, markersize=6)
    ax1.axvline(x=k_ottimale, color="red", linestyle="--", label=f"K={k_ottimale} (ottimale)")
    ax1.set_xlabel("Numero di cluster K")
    ax1.set_ylabel("Inertia (metodo del gomito)")
    ax1.set_title("Metodo del Gomito")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    ax2.plot(k_range, silhouettes, "go-", linewidth=2, markersize=6)
    ax2.axvline(x=k_ottimale, color="red", linestyle="--", label=f"K={k_ottimale} (ottimale)")
    ax2.set_xlabel("Numero di cluster K")
    ax2.set_ylabel("Silhouette Score")
    ax2.set_title("Silhouette Score per K")
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    plt.suptitle("Scelta del numero ottimale di cluster", fontsize=13)
    plt.tight_layout()
    plt.savefig(OUTPUT_GOMITO, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   💾 Grafico K salvato: {OUTPUT_GOMITO.name}")


def genera_pca_plot(matrice_scaled, labels, parole, cluster_info, k):
    """Visualizzazione 2D delle parole nello spazio PCA, colorate per cluster."""
    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    coords = pca.fit_transform(matrice_scaled)

    varianza = pca.explained_variance_ratio_
    colori = list(mcolors.TABLEAU_COLORS.values())[:k]

    fig, ax = plt.subplots(figsize=(14, 10))

    for c_idx, c in enumerate(cluster_info):
        idx = [parole.index(p) for p in c["parole"] if p in parole]
        ax.scatter(
            coords[idx, 0], coords[idx, 1],
            c=[colori[c_idx % len(colori)]] * len(idx),
            label=f"C{c['cluster_id']}: {c['nome']} ({c['n_parole']})",
            s=80, alpha=0.8, edgecolors="white", linewidths=0.5
        )
        # Etichetta ogni punto con il nome della parola
        for i in idx:
            ax.annotate(
                parole[i], (coords[i, 0], coords[i, 1]),
                fontsize=6, alpha=0.7,
                xytext=(3, 3), textcoords="offset points"
            )

    ax.set_xlabel(f"PC1 ({varianza[0]:.1%} varianza)", fontsize=10)
    ax.set_ylabel(f"PC2 ({varianza[1]:.1%} varianza)", fontsize=10)
    ax.set_title("Visualizzazione PCA dei segni LIS (colorati per cluster)", fontsize=12)
    ax.legend(loc="upper right", fontsize=8, bbox_to_anchor=(1.25, 1))
    ax.grid(True, alpha=0.2)
    plt.tight_layout()
    plt.savefig(OUTPUT_PCA, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"   💾 PCA plot salvato: {OUTPUT_PCA.name}")


def genera_report(cluster_info, k, k_range, silhouettes):
    lines = []
    lines.append("=" * 70)
    lines.append("REPORT CLUSTERING BLENDSHAPES LIS")
    lines.append("=" * 70)
    lines.append(f"K ottimale scelto: {k}")
    lines.append(f"Silhouette score: {silhouettes[k_range.index(k)]:.4f}")
    lines.append(f"Numero parole totali: {sum(c['n_parole'] for c in cluster_info)}")
    lines.append("")

    for c in cluster_info:
        lines.append(f"{'─'*70}")
        lines.append(f"CLUSTER {c['cluster_id']}: {c['nome'].upper()}")
        lines.append(f"Parole ({c['n_parole']}): {', '.join(c['parole'])}")
        lines.append("")
        lines.append("Blendshapes dominanti (media > soglia nel cluster):")
        if c["bs_dominanti"]:
            for bs, val in c["bs_dominanti"].items():
                barra = "█" * int(val * 20)
                lines.append(f"  {bs:<28} {val:.3f}  {barra}")
        else:
            lines.append("  Nessuna BS dominante (cluster a bassa intensità)")
        lines.append("")

    lines.append("=" * 70)
    lines.append("FINE REPORT")

    report_text = "\n".join(lines)
    with open(OUTPUT_REPORT, "w", encoding="utf-8") as f:
        f.write(report_text)

    print(report_text)
    print(f"\n   💾 Report salvato: {OUTPUT_REPORT.name}")


def main():
    print("🧮 CLUSTERING BLENDSHAPES LIS")

    if not INPUT_MATRICE.exists():
        print(f"❌ File non trovato: {INPUT_MATRICE}")
        print("   Esegui prima analisi_blendshapes.py")
        return

    matrice, parole, bs_list = carica_matrice(INPUT_MATRICE)
    print(f"Matrice: {len(parole)} parole × {len(bs_list)} blendshapes")

    # Scala i dati (necessario per K-Means)
    scaler = StandardScaler()
    matrice_scaled = scaler.fit_transform(matrice)

    # Trova K ottimale
    k_range, inertie, silhouettes, k_ottimale = trova_k_ottimale(
        matrice_scaled, K_MIN, K_MAX
    )

    # Esegui clustering finale
    print(f"\n🎯 Clustering finale con K={k_ottimale}...")
    labels, km = esegui_clustering(matrice_scaled, k_ottimale)

    # Analisi cluster
    cluster_info = analizza_clusters(matrice, labels, parole, bs_list, k_ottimale)

    # Salva clusters.json
    output = {
        "metadata": {
            "k": k_ottimale,
            "silhouette_score": round(silhouettes[k_range.index(k_ottimale)], 4),
            "soglia_bs_dominante": SOGLIA_BS_DOMINANTE,
            "n_parole_totali": len(parole),
            "blendshapes_usate": bs_list,
        },
        "clusters": cluster_info
    }

    with open(OUTPUT_CLUSTERS, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"   💾 Clusters salvati: {OUTPUT_CLUSTERS.name}")

    # Visualizzazioni
    print("\n📊 Generazione visualizzazioni...")
    genera_heatmap(cluster_info, bs_list)
    genera_grafico_k(k_range, inertie, silhouettes, k_ottimale)
    genera_pca_plot(matrice_scaled, labels, parole, cluster_info, k_ottimale)

    # Report testuale
    genera_report(cluster_info, k_ottimale, k_range, silhouettes)

    print(f"\n✨ CLUSTERING COMPLETATO")
    print(f"Output in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()