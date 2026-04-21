import json
import random
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR    = Path(__file__).resolve().parent.parent
INPUT_FILE  = BASE_DIR / "outputs" / "2_blendshapes_frames.json"
OUTPUT_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"

# --- PARAMETRI GLOBALI ---
BLEND_ZONE  = 5      # frame di crossfade tra una glossa e la successiva
JITTER      = 0.003  # ampiezza del rumore stocastico per simulare micro-variabilità

# =============================================================================
# GRUPPI MUSCOLARI — Attack / Hold / Release
# =============================================================================
# Ogni gruppo definisce le proporzioni delle tre fasi come frazione [0,1]
# della durata totale della glossa. La somma attack+hold+release deve essere 1.0.
#
# I valori sono calibrati empiricamente sui dati ground truth:
#
#   FAST  — sopracciglia (brow*), occhi allargati (eyeWide*), squint (eyeSquint*)
#           Muscoli piccoli e precisi, a controllo volontario diretto.
#           Nel GT: già al massimo in pochissimi frame, tenuti stabili a lungo.
#           → attack brevissimo (10%), hold dominante (75%), release corto (15%).
#
#   MEDIUM — labbra, angoli bocca, guance, palpebre, movimenti oculari
#             Dinamica standard. Nessuna asimmetria marcata.
#             → 20 / 60 / 20.
#
#   SLOW  — mascella (jaw*), naso (nose*), guance gonfie (cheekPuff)
#           Muscoli grandi (massetere) o legati a strutture cartilaginee.
#           Nel GT: rampa di apertura più lunga, picco breve, ritorno graduale.
#           → attack lungo (30%), hold ridotto (40%), release lungo (30%).
#
MUSCLE_GROUPS: dict[str, dict[str, float]] = {
    "FAST":   {"attack": 0.10, "hold": 0.75, "release": 0.15},
    "MEDIUM": {"attack": 0.20, "hold": 0.60, "release": 0.20},
    "SLOW":   {"attack": 0.30, "hold": 0.40, "release": 0.30},
}


def get_muscle_group(bs_name: str) -> str:
    """Classifica un blendshape nel gruppo muscolare corretto."""
    if any(k in bs_name for k in ["brow", "eyeWide", "eyeSquint"]):
        return "FAST"
    if any(k in bs_name for k in ["jaw", "cheek", "nose"]):
        return "SLOW"
    return "MEDIUM"


# =============================================================================
# FUNZIONE AHR — Attack-Hold-Release
# =============================================================================

def ease_in_out(x: float) -> float:
    """
    Smoothstep cubico: f(x) = x²(3 - 2x).

    Produce un'accelerazione graduale all'inizio (ease-in) e una
    decelerazione graduale alla fine (ease-out), senza discontinuità
    nella derivata — i muscoli non si attivano né si rilassano di scatto.

    Esempi:
        ease_in_out(0.0) = 0.0
        ease_in_out(0.5) = 0.5
        ease_in_out(1.0) = 1.0
    """
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def get_ahr_value(frame_rel: int, durata: int,
                  ampiezza: float, bs_name: str) -> float:
    """
    Restituisce il valore AHR per un muscolo in un dato frame.

    Sostituisce la Gaussiana del Modulo 3 originale.

    La Gaussiana produceva una campana simmetrica: il muscolo saliva,
    picchava al centro e ridiscendeva. I segnanti reali invece attivano
    il muscolo, lo tengono stabile per la maggior parte della glossa
    e lo rilasciano solo alla fine — una forma a trapezio arrotondato.

    Fasi:
        ATTACK  [0, attack_end]       : sale da 0 ad ampiezza con ease-in-out
        HOLD    [attack_end, hold_end]: resta costante ad ampiezza
        RELEASE [hold_end, durata]    : scende da ampiezza a 0 con ease-out

    Le proporzioni delle fasi dipendono dal gruppo muscolare del BS.
    """
    cfg        = MUSCLE_GROUPS[get_muscle_group(bs_name)]
    attack_end = durata * cfg["attack"]
    hold_end   = durata * (cfg["attack"] + cfg["hold"])

    if frame_rel <= attack_end:
        ratio = frame_rel / attack_end if attack_end > 0 else 1.0
        return ampiezza * ease_in_out(ratio)

    elif frame_rel <= hold_end:
        return ampiezza

    else:
        release_dur = durata - hold_end
        ratio = (frame_rel - hold_end) / release_dur if release_dur > 0 else 1.0
        return ampiezza * (1.0 - ease_in_out(ratio))


# =============================================================================
# FLOOR GRAMMATICALE — NMM sostenuti per tipo di frase
# =============================================================================
# Alcuni marcatori non-manuali (NMM) devono essere sostenuti per tutta
# la durata della frase, non solo per la glossa che li porta.
# Es: in una wh_question, le sopracciglia rimangono abbassate dall'inizio alla fine.
# Il floor impedisce al muscolo di scendere sotto un valore minimo.

def get_floor(bs_name: str, tipo_frase: str, morf: str) -> float:
    """Restituisce il valore di floor grammaticale per un blendshape."""
    if morf == "pl" and "eyeSquint" in bs_name:
        return 0.40   # labbra piatte: occhi strizzati sostenuti
    if tipo_frase == "wh_question" and "brow" in bs_name:
        return 0.60   # domanda WH: sopracciglia abbassate per tutta la frase
    return 0.05       # floor minimo per tutti i muscoli (evita zero secco)


# =============================================================================
# GENERAZIONE TIMELINE — Crossfade + AHR + Jitter
# =============================================================================

def genera_timeline(dataset_mappato: list) -> list:
    """
    Converte la sequenza di blendshapes statici (Modulo 2) in una timeline
    frame-per-frame (24fps) con transizioni fluide tra glosse.

    Pipeline per ogni glossa:
        1. AHR          — genera la curva temporale con le proporzioni del
                          gruppo muscolare
        2. Crossfade    — negli ultimi BLEND_ZONE frame, interpola verso il
                          valore target della glossa successiva (se il muscolo
                          è attivo anche nella prossima glossa)
        3. Floor gramm. — applica il minimo grammaticale per NMM sostenuti
        4. Jitter       — aggiunge un piccolo rumore casuale per naturalezza

    FIX: ogni frame viene etichettato con il nome canonico della glossa
         (glossa_norm) invece di "FRASE". Necessario per il word player e
         per la validazione per-glossa in confronto_validazione.py.
    """
    timeline_finale = []

    for frase in dataset_mappato:
        metadata   = frase.get("metadata", {})
        tipo_frase = metadata.get("tipo_frase", "statement")
        sequenza   = frase["sequenza_animazione"]

        if not sequenza:
            continue

        # Alloca la timeline in memoria come array numpy (frame × bs)
        tot_frames   = sum(g.get("durata_frame", 24) for g in sequenza)
        all_bs_names = list(sequenza[0]["blendshapes"].keys())
        timeline_bs  = {name: np.zeros(tot_frames) for name in all_bs_names}

        # FIX ETICHETTE: mappa ogni frame globale al nome canonico della glossa
        frame_to_glossa: list[str] = [""] * tot_frames

        current_start = 0

        for idx, glossa in enumerate(sequenza):
            durata      = glossa.get("durata_frame", 24)
            target_bs   = glossa["blendshapes"]
            morf        = glossa.get("morf", "")
            # Usa il nome canonico (post-normalizzazione) se disponibile
            glossa_nome = glossa.get("glossa_norm", glossa.get("glossa", ""))

            for i in range(durata):
                t_globale = current_start + i
                if t_globale >= tot_frames:
                    break

                # --- FIX: assegna etichetta glossa ---
                frame_to_glossa[t_globale] = glossa_nome

                for bs_name, target_val in target_bs.items():

                    # 1. CURVA AHR (sostituisce la Gaussiana)
                    val = get_ahr_value(i, durata, target_val, bs_name)

                    # 2. CROSSFADE verso la glossa successiva
                    #    Attivo solo negli ultimi BLEND_ZONE frame della glossa,
                    #    e solo se il muscolo è attivo anche nella prossima glossa.
                    if (i > durata - BLEND_ZONE
                            and idx < len(sequenza) - 1):
                        next_bs = sequenza[idx + 1]["blendshapes"]
                        next_val = next_bs.get(bs_name, 0.0)
                        if next_val > 0.08:
                            weight = (i - (durata - BLEND_ZONE)) / BLEND_ZONE
                            val = val * (1.0 - weight) + next_val * weight

                    # 3. FLOOR GRAMMATICALE
                    # Usa max(floor, val) invece di floor+val per evitare
                    # che valori alti di firma + floor elevato superino 1.0.
                    # Semantica: il floor è un MINIMO, non un'aggiunta.
                    floor_val = get_floor(bs_name, tipo_frase, morf)
                    final_v   = max(timeline_bs[bs_name][t_globale],
                                    floor_val, val)
                    timeline_bs[bs_name][t_globale] = final_v

            current_start += durata

        # 4. JITTER + serializzazione
        for t in range(tot_frames):
            frame_data = {
                name: round(
                    max(0.0, min(1.0,
                        timeline_bs[name][t] + random.uniform(-JITTER, JITTER)
                    )), 3
                )
                for name in all_bs_names
            }
            timeline_finale.append({
                "frame":       t,
                "glossa":      frame_to_glossa[t],   # FIX: nome reale
                "blendshapes": frame_data
            })

    return timeline_finale


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":
    if not INPUT_FILE.exists():
        print(f"Errore: file non trovato: {INPUT_FILE}")
    else:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        timeline = genera_timeline(data)

        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(timeline, f, indent=4, ensure_ascii=False)

        print(f"Timeline generata: {len(timeline)} frame → {OUTPUT_FILE}")