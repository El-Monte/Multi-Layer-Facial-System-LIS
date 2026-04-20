import json
import cv2
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"

# Definiamo i colori per i gruppi muscolari (BGR per OpenCV)
COLORS = {
    "FAST": (100, 100, 255),   # Rosso tenue (Sopracciglia)
    "MEDIUM": (100, 255, 100), # Verde tenue (Bocca)
    "SLOW": (255, 150, 100)    # Blu tenue (Mascella)
}

def get_muscle_group(bs_name):
    if any(k in bs_name for k in ["brow", "eyeWide", "eyeSquint"]): return "FAST"
    if any(k in bs_name for k in ["jaw", "cheek", "nose"]): return "SLOW"
    return "MEDIUM"

def get_mesh_points(bs):
    """Calcola i punti della ragnatela basandosi sui blendshapes"""
    points = []
    # Parametri core
    jaw = bs.get('jawOpen', 0)
    puck = bs.get('mouthPucker', 0)
    stretch = (bs.get('mouthStretchLeft', 0) + bs.get('mouthStretchRight', 0)) / 2
    b_down = (bs.get('browDownLeft', 0) + bs.get('browDownRight', 0)) / 2
    b_up = bs.get('browInnerUp', 0)
    squint = bs.get('eyeSquintLeft', 0)

    # Offset centro faccia (per la ragnatela)
    OFFSET_X, OFFSET_Y = 250, 300

    # 1. CONTORNO VISO
    for i in range(16):
        angle = np.pi + (i / 15) * np.pi
        x = OFFSET_X + 130 * np.cos(angle)
        y = OFFSET_Y + 180 * np.sin(angle) + (jaw * 60 if 4 < i < 12 else 0)
        points.append([int(x), int(y)])

    # 2. SOPRACCIGLIA
    y_brow = OFFSET_Y - 140 + (b_down * 30) - (b_up * 30)
    for i in range(5):
        points.append([OFFSET_X - 100 + i*15, int(y_brow)]) # L
        points.append([OFFSET_X + 40 + i*15, int(y_brow)])  # R

    # 3. OCCHI
    y_eye = OFFSET_Y - 80
    h_eye = 12 - (squint * 8)
    for i in range(8):
        angle = i * (2*np.pi / 8)
        points.append([OFFSET_X - 70 + 20*np.cos(angle), y_eye + h_eye*np.sin(angle)])
        points.append([OFFSET_X + 70 + 20*np.cos(angle), y_eye + h_eye*np.sin(angle)])

    # 4. BOCCA (Doppio anello)
    for i in range(12):
        angle = i * (2*np.pi / 12)
        r_x = 50 + stretch*30 - puck*25
        r_y = 15 + jaw*50
        points.append([OFFSET_X + r_x*np.cos(angle), OFFSET_Y + 80 + r_y*np.sin(angle)])
        
    return np.array(points, dtype=np.int32)

def visualizza():
    if not INPUT_FILE.exists():
        print("❌ File non trovato!"); return

    with open(INPUT_FILE, 'r') as f:
        timeline = json.load(f)

    print("🔵 Dashboard Biometrica avviata. Premi 'q' per chiudere.")

    for frame in timeline:
        # Immagine larga: 500px per la faccia + 300px per i dati
        img = np.zeros((650, 850, 3), dtype=np.uint8)
        bs = frame['blendshapes']
        
        # --- 1. DISEGNO RAGNATELA (LATO SINISTRO) ---
        pts = get_mesh_points(bs)
        for p in pts: cv2.circle(img, tuple(p), 2, (0, 200, 0), -1)
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                dist = np.linalg.norm(pts[i] - pts[j])
                if dist < 35: cv2.line(img, tuple(pts[i]), tuple(pts[j]), (0, 50, 0), 1)

        # --- 2. SIDEBAR DATI (LATO DESTRO) ---
        cv2.rectangle(img, (550, 0), (850, 650), (20, 20, 20), -1)
        cv2.putText(img, "ACTIVE BLENDSHAPES", (570, 40), cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 1)
        
        y_pos = 80
        # Ordiniamo i blendshapes per intensità per mostrare i più importanti in alto
        active_bs = sorted([(k, v) for k, v in bs.items() if v > 0.01], key=lambda x: x[1], reverse=True)
        
        for name, val in active_bs:
            if y_pos > 600: break # Evita di uscire dallo schermo
            group = get_muscle_group(name)
            color = COLORS.get(group, (200, 200, 200))
            
            # Disegno barra di intensità
            bar_w = int(val * 100)
            cv2.rectangle(img, (570, y_pos+5), (570 + bar_w, y_pos+15), color, -1)
            # Testo: Nome e Valore
            cv2.putText(img, f"{name}: {val:.3f}", (570, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)
            y_pos += 30

        # --- 3. INFO GENERALI ---
        cv2.putText(img, f"GLOSSA: {frame['glossa']}", (30, 50), cv2.FONT_HERSHEY_TRIPLEX, 1.2, (255, 255, 255), 2)
        cv2.putText(img, f"FRAME: {frame['frame']}", (30, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1)

        cv2.imshow("LIS Pipeline - Biometric Dashboard", img)
        if cv2.waitKey(41) & 0xFF == ord('q'): break

    cv2.destroyAllWindows()

if __name__ == "__main__":
    visualizza()