import json
import cv2
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"

def draw_puppet(frame_data, width=600, height=600):
    img = np.zeros((height, width, 3), dtype=np.uint8)
    bs = frame_data['blendshapes']
    glossa = frame_data.get('glossa', "")

    # Centro del volto
    cx, cy = width // 2, height // 2

    # 1. DISEGNO SOPRACCIGLIA (browDown, browInnerUp)
    # Calcolo altezza base
    brow_y_base = cy - 150
    # Modificatori
    offset_l = (bs.get('browDownLeft', 0) * 40) - (bs.get('browInnerUp', 0) * 30)
    offset_r = (bs.get('browDownRight', 0) * 40) - (bs.get('browInnerUp', 0) * 30)
    
    cv2.line(img, (cx - 150, int(brow_y_base + offset_l)), (cx - 50, int(brow_y_base + offset_l/2)), (255, 255, 255), 5)
    cv2.line(img, (cx + 150, int(brow_y_base + offset_r)), (cx + 50, int(brow_y_base + offset_r/2)), (255, 255, 255), 5)

    # 2. DISEGNO OCCHI (eyeBlink)
    eye_y = cy - 80
    blink_l = 1.0 - bs.get('eyeBlinkLeft', 0)
    blink_r = 1.0 - bs.get('eyeBlinkRight', 0)
    
    cv2.ellipse(img, (cx - 100, eye_y), (30, int(20 * blink_l)), 0, 0, 360, (0, 255, 255), -1 if blink_l > 0.1 else 2)
    cv2.ellipse(img, (cx + 100, eye_y), (30, int(20 * blink_r)), 0, 0, 360, (0, 255, 255), -1 if blink_r > 0.1 else 2)

    # 3. DISEGNO BOCCA (jawOpen, mouthPucker, mouthStretch, mouthShrug)
    mouth_y = cy + 100
    
    # Parametri bocca
    open_val = bs.get('jawOpen', 0) * 100
    pucker_val = bs.get('mouthPucker', 0) * 60
    stretch_val = (bs.get('mouthStretchLeft', 0) + bs.get('mouthStretchRight', 0)) * 40
    shrug_val = bs.get('mouthShrugLower', 0) * 30

    # Dimensioni ellisse bocca
    m_width = int(80 + stretch_val - pucker_val)
    m_height = int(10 + open_val + shrug_val)

    # Colore bocca (diventa rossa se molto attiva)
    color = (0, 0, 255) if pucker_val > 30 else (0, 255, 0)
    
    cv2.ellipse(img, (cx, mouth_y), (m_width, m_height), 0, 0, 360, color, 3)

    # Testi info
    cv2.putText(img, f"Glossa: {glossa}", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    cv2.putText(img, f"Frame: {frame_data['frame']}", (50, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
    
    return img

def avvia_player():
    if not INPUT_FILE.exists():
        print(f"❌ Errore: Non trovo {INPUT_FILE}")
        return

    with open(INPUT_FILE, 'r') as f:
        timeline = json.load(f)

    print("🎬 Avvio visualizzazione... Premi 'q' per uscire.")
    
    for frame in timeline:
        img = draw_puppet(frame)
        
        cv2.imshow("LIS Avatar Puppet - Validazione Visiva", img)
        
        # 24 fps = ~41ms per frame
        if cv2.waitKey(41) & 0xFF == ord('q'):
            break

    cv2.destroyAllWindows()
    print("Visualizzazione terminata.")

if __name__ == "__main__":
    avvia_player()