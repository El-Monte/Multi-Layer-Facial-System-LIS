import json
import cv2
import numpy as np
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"

def disegna_avatar_chiaro(frame_data):
    # Creiamo uno sfondo elegante
    img = np.full((600, 800, 3), (40, 40, 40), dtype=np.uint8)
    bs = frame_data['blendshapes']
    glossa = frame_data['glossa']
    
    cx, cy = 300, 300 # Centro del volto

    # 1. DISEGNO TESTA (Cerchio semplice)
    cv2.circle(img, (cx, cy), 180, (100, 100, 100), 2)

    # 2. OCCHI E SOPRACCIGLIA
    # Sopracciglia (Rosse se si muovono)
    b_l = bs.get('browDownLeft', 0)
    b_r = bs.get('browDownRight', 0)
    b_up = bs.get('browInnerUp', 0)
    
    col_b = (0, 0, 255) if (b_l > 0.1 or b_up > 0.1) else (150, 150, 150)
    # Sinistra
    cv2.line(img, (cx-120, cy-120 + int(b_l*40 - b_up*30)), (cx-40, cy-130 + int(b_l*40)), col_b, 6)
    # Destra
    cv2.line(img, (cx+120, cy-120 + int(b_r*40 - b_up*30)), (cx+40, cy-130 + int(b_r*40)), col_b, 6)

    # 3. BOCCA (Verde se si muove)
    jaw = bs.get('jawOpen', 0)
    puck = bs.get('mouthPucker', 0)
    stretch = bs.get('mouthStretchLeft', 0)
    
    col_m = (0, 255, 0) if (jaw > 0.1 or puck > 0.1) else (150, 150, 150)
    m_w = int(60 + stretch*40 - puck*30)
    m_h = int(10 + jaw*80)
    cv2.ellipse(img, (cx, cy+100), (m_w, m_h), 0, 0, 360, col_m, 4)

    # --- PANNELLO INFORMATIVO (DASHBOARD) ---
    cv2.rectangle(img, (550, 0), (800, 600), (30, 30, 30), -1)
    cv2.putText(img, "STATO MUSCOLARE", (570, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    # Mostriamo solo i 5 muscoli più forti in questo momento
    attivi = sorted([(k, v) for k, v in bs.items() if v > 0.05], key=lambda x: x[1], reverse=True)
    y = 80
    for nome, val in attivi[:8]:
        cv2.putText(img, f"{nome[:15]}", (570, y), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (200, 200, 200), 1)
        cv2.rectangle(img, (570, y+5), (570 + int(val*150), y+15), (0, 255, 0), -1)
        y += 40

    # Testo principale
    cv2.putText(img, f"PAROLA: {glossa}", (30, 50), cv2.FONT_HERSHEY_TRIPLEX, 1.2, (255, 255, 255), 2)
    
    return img

def avvia():
    with open(INPUT_FILE, 'r') as f: timeline = json.load(f)
    print("Riproduzione avviata. Premi 'q' per uscire.")
    for frame in timeline:
        img = disegna_avatar_chiaro(frame)
        cv2.imshow("Traduttore LIS - Dashboard di Validazione", img)
        if cv2.waitKey(40) & 0xFF == ord('q'): break
    cv2.destroyAllWindows()

if __name__ == "__main__":
    avvia()