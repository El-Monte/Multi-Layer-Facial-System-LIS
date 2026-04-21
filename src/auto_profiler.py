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
    if not file_trovati: return

    print(f"Analizzando {len(file_trovati)} file di Ground Truth...")
    
    # contributi[glossa] = {"firme": [], "durate": []} # <--- NUOVO: struttura per raccogliere durate
    contributi = {}

    for file_name in file_trovati:
        glossa = file_name.replace(".json", "").replace("_lis", "").replace("_LIS", "").upper()

        try:
            with open(GT_DIR / file_name, "r", encoding="utf-8") as f:
                data = json.load(f)

            if not data: continue

            durata_video = len(data) # <--- NUOVO: Contiamo i frame del video reale
            peak_idx = trova_picco(data)
            firma = estrai_firma_contigua(data, peak_idx)

            if glossa not in contributi:
                contributi[glossa] = {"firme": [], "durate": []}
            
            contributi[glossa]["firme"].append(firma)
            contributi[glossa]["durate"].append(durata_video) # <--- NUOVO

            print(f"  {glossa:<25} durata={durata_video} frame")

        except Exception as e:
            print(f"  ERRORE nel file {file_name}: {e}")

    # --- CONSOLIDAMENTO ---
    firme_finali = {}
    for glossa, dati in contributi.items():
        # Calcolo media dei blendshapes
        tutti_bs = set()
        for f in dati["firme"]: tutti_bs.update(f.keys())
        
        firma_media = {}
        for bs in tutti_bs:
            media = float(np.mean([f.get(bs, 0.0) for f in dati["firme"]]))
            if media > SOGLIA_MINIMA:
                firma_media[bs] = round(media, 3)
        
        # Calcolo media delle durate
        durata_media = int(np.mean(dati["durate"])) # <--- NUOVO

        firme_finali[glossa] = {
            "blendshapes": firma_media,
            "durata_originale": durata_media # <--- NUOVO: Salviamo nel JSON finale
        }

    with open(OUTPUT_PROFILES, "w", encoding="utf-8") as f:
        json.dump(firme_finali, f, indent=4, ensure_ascii=False)
    print(f"\nPROFILAZIONE COMPLETATA. Durate salvate in: {OUTPUT_PROFILES}")

if __name__ == "__main__":
    estrai_firme()