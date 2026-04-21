import json
import os
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR        = Path(__file__).resolve().parent.parent
GT_DIR          = BASE_DIR / "calibrazione" / "ground_truth"
OUTPUT_PROFILES = BASE_DIR / "calibrazione" / "firme_muscolari.json"

# --- PARAMETRI DI ESTRAZIONE ---

# Ampiezza della finestra contigua attorno al picco: ±HALF_WINDOW frame.
# A 24fps, HALF_WINDOW=8 → finestra di 17 frame ≈ 0.7 secondi.
# Questo copre il "stroke + hold" del segno senza includere transizioni lontane.
HALF_WINDOW = 8

# Soglia minima: un muscolo viene incluso nella firma solo se la sua
# mediana nella finestra di picco supera questa soglia.
SOGLIA_MINIMA = 0.08

# Blendshapes esclusi dal calcolo della SOMMA usata per trovare il picco.
# - eyeBlink: i blink sono involontari e distorcerebbero la ricerca del picco.
# - _neutral: chiave tecnica di MediaPipe, non è un muscolo.
# NOTA: questi BS vengono comunque estratti e inclusi nella firma se
#       la loro mediana supera SOGLIA_MINIMA (sono parte dell'espressione del segno).
BS_ESCLUSI_DA_SOMMA = {"_neutral", "eyeBlinkLeft", "eyeBlinkRight"}


def trova_picco(frames: list) -> int:
    """
    Restituisce l'indice del frame di massima attivazione facciale.

    La "attivazione totale" di un frame è la somma di tutti i blendshapes
    esclusi quelli in BS_ESCLUSI_DA_SOMMA. Questo rappresenta il momento
    in cui il volto esprime il segno con maggiore intensità.
    """
    sums = np.array([
        sum(v for k, v in f["blendshapes"].items() if k not in BS_ESCLUSI_DA_SOMMA)
        for f in frames
    ])
    return int(np.argmax(sums))


def estrai_firma_contigua(frames: list, peak_idx: int) -> dict:
    """
    Estrae la firma muscolare come MEDIANA dei frame in una finestra
    contigua di ±HALF_WINDOW frame centrata sul picco.

    Perché una finestra CONTIGUA (e non top-N% sparso)?
      Una finestra temporalmente continua cattura la fase "stroke + hold"
      del segno in modo coerente. Il top-N% sparso invece aggrega frame
      da momenti distanti del video, dove muscoli diversi possono essere
      attivi per ragioni diverse (fasi successive del segno, ripetizioni,
      transizioni), rendendo la mediana non rappresentativa.

    Perché la MEDIANA e non la MEDIA?
      La mediana è robusta agli outlier. Se un frame della finestra ha
      un valore anomalo (micro-espressione, rumore di tracking), la mediana
      non viene trascinata da quel valore.

    Perché non il singolo frame di picco?
      Un frame singolo è rumoroso. La mediana di ~17 frame è più stabile
      e rappresenta meglio il "valore tipico" durante il picco del segno.
    """
    n = len(frames)
    start = max(0, peak_idx - HALF_WINDOW)
    end   = min(n, peak_idx + HALF_WINDOW + 1)
    finestra = frames[start:end]

    tutti_bs = set()
    for f in finestra:
        tutti_bs.update(f["blendshapes"].keys())

    firma = {}
    for bs in tutti_bs:
        if bs.startswith("_"):
            continue
        valori = [f["blendshapes"].get(bs, 0.0) for f in finestra]
        mediana = float(np.median(valori))
        if mediana > SOGLIA_MINIMA:
            firma[bs] = round(mediana, 3)

    return firma


def estrai_firme():
    if not GT_DIR.exists():
        print(f"ERRORE: cartella ground_truth non trovata: {GT_DIR}")
        return

    file_trovati = sorted([f for f in os.listdir(GT_DIR) if f.endswith(".json")])
    if not file_trovati:
        print(f"Nessun file JSON trovato in {GT_DIR}")
        return

    print(f"Analizzando {len(file_trovati)} file di Ground Truth...")
    print(f"Parametri: finestra=±{HALF_WINDOW} frame, soglia_minima={SOGLIA_MINIMA}")
    print()

    # Carica firme esistenti per preservare le entry manuali (es. bootstrap TU)
    # che non hanno ancora un video di ground truth
    firme_esistenti = {}
    if OUTPUT_PROFILES.exists():
        with open(OUTPUT_PROFILES, "r", encoding="utf-8") as f:
            firme_esistenti = json.load(f)

    # contributi[glossa] = lista di firme estratte da video diversi per la stessa glossa
    contributi: dict[str, list[dict]] = {}

    for file_name in file_trovati:
        glossa = (file_name
                  .replace(".json", "")
                  .replace("_lis", "")
                  .replace("_LIS", "")
                  .upper())

        try:
            with open(GT_DIR / file_name, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not data:
                print(f"  AVVISO: {file_name} è vuoto, saltato.")
                continue

            peak_idx = trova_picco(data)
            firma    = estrai_firma_contigua(data, peak_idx)

            if not firma:
                print(f"  AVVISO: {file_name} non ha prodotto muscoli attivi.")
                continue

            n_win = min(HALF_WINDOW, peak_idx) + min(HALF_WINDOW, len(data) - 1 - peak_idx) + 1
            print(f"  {glossa:<25} picco=frame {peak_idx:3d}  "
                  f"finestra={n_win} frame  →  {len(firma)} muscoli")

            if glossa not in contributi:
                contributi[glossa] = []
            contributi[glossa].append(firma)

        except Exception as e:
            print(f"  ERRORE nel file {file_name}: {e}")

    # --- CONSOLIDAMENTO (più video per stessa glossa → media delle firme) ---
    print()
    firme_finali = {}

    for glossa, lista_firme in contributi.items():
        if len(lista_firme) == 1:
            firme_finali[glossa] = lista_firme[0]
        else:
            print(f"  {glossa}: {len(lista_firme)} video → media delle firme")
            tutti_bs = set()
            for f in lista_firme:
                tutti_bs.update(f.keys())
            firma_media = {}
            for bs in tutti_bs:
                media = float(np.mean([f.get(bs, 0.0) for f in lista_firme]))
                if media > SOGLIA_MINIMA:
                    firma_media[bs] = round(media, 3)
            firme_finali[glossa] = firma_media

    # Preserva le firme manuali per segni senza video ancora disponibile
    for glossa, firma in firme_esistenti.items():
        if glossa not in firme_finali:
            firme_finali[glossa] = firma
            print(f"  {glossa:<25} (firma bootstrap mantenuta, nessun video disponibile)")

    firme_finali = dict(sorted(firme_finali.items()))

    with open(OUTPUT_PROFILES, "w", encoding="utf-8") as f:
        json.dump(firme_finali, f, indent=4, ensure_ascii=False)

    print()
    print(f"PROFILAZIONE COMPLETATA")
    print(f"File: {OUTPUT_PROFILES}")
    print(f"Segni: {', '.join(firme_finali.keys())}")


if __name__ == "__main__":
    estrai_firme()