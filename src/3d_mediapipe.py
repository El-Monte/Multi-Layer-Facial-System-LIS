import json
import cv2
import numpy as np
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_FILE = BASE_DIR / "outputs" / "3_timeline_animazione.json"

def get_face_structure(bs):
    """
    Deforma la struttura facciale basandosi sui 52 Blendshapes ARKit.
    I punti sono organizzati per simulare la topologia di MediaPipe.
    """
    pts = {}
    # Estrazione parametri principali dalla pipeline
    jaw = bs.get('jawOpen', 0)
    puck = bs.get('mouthPucker', 0)
    smile = (bs.get('mouthSmileLeft', 0) + bs.get('mouthSmileRight', 0)) / 2
    b_down = (bs.get('browDownLeft', 0) + bs.get('browDownRight', 0)) / 2
    b_inner_up = bs.get('browInnerUp', 0)
    squint = bs.get('eyeSquintLeft', 0)
    eye_wide = (bs.get('eyeWideLeft', 0) + bs.get('eyeWideRight', 0)) / 2

    cx, cy = 300, 320 # Centro del volto nel canvas

    # 1. OVALE VISO (Mascella dinamica)
    face_oval = []
    for a in np.linspace(0, 2*np.pi, 32):
        r_x = 160
        # La parte bassa dell'ovale si allunga se la mascella si apre
        r_y = 220 + (jaw * 50 if np.pi/2 < a < 3*np.pi/2 else 0)
        x = cx + r_x * np.cos(a)
        y = cy + r_y * np.sin(a)
        face_oval.append([int(x), int(y)])
    pts['oval'] = face_oval

    # 2. SOPRACCIGLIA
    for side in [-1, 1]: 
        brow = []
        for i in range(5):
            x = cx + (70 * side) + (i*25 - 50)*side
            # Movimento asimmetrico: giù (grammaticale) o su (sorpresa)
            y_move = (b_down * 45) - (b_inner_up * 35 if i < 2 else 0)
            y = cy - 140 + y_move + (i**2 * 2)
            brow.append([int(x), int(y)])
        pts[f'brow_{side}'] = brow

    # 3. OCCHI (Apertura variabile)
    for side in [-1, 1]:
        eye = []
        h = 14 + (eye_wide * 16) - (squint * 12)
        for a in np.linspace(0, 2*np.pi, 12):
            x = cx + (85 * side) + 28 * np.cos(a)
            y = cy - 75 + h * np.sin(a)
            eye.append([int(x), int(y)])
        pts[f'eye_{side}'] = eye

    # 4. BOCCA (Inviluppo labiale denso)
    m_out, m_in = [], []
    r_x = 65 + (smile * 35) - (puck * 40)
    r_y = 12 + (jaw * 85)
    for a in np.linspace(0, 2*np.pi, 20):
        x_base = cx + r_x * np.cos(a)
        y_base = cy + 110 + r_y * np.sin(a)
        m_out.append([int(x_base), int(y_base)])
        m_in.append([int(cx + r_x*0.6*np.cos(a)), int(cy + 110 + r_y*0.5*np.sin(a))])
    pts['mouth_out'] = m_out
    pts['mouth_in'] = m_in

    return pts

def render_frame(frame_data):
    # Canvas 1000x700 per ospitare volto e dashboard
    img = np.full((700, 1000, 3), (28, 28, 28), dtype=np.uint8)
    
    bs = frame_data['blendshapes']
    glossa = frame_data['glossa']
    struct = get_face_structure(bs)

    # Helper per il colore: verde se attivo, grigio se fermo
    def act_col(val, thr=0.1):
        return (0, 255, 120) if val > thr else (70, 70, 70)

    # --- DISEGNO ELEMENTI MESH ---
    cv2.polylines(img, [np.array(struct['oval'])], True, (80, 80, 80), 1)
    
    # Sopracciglia (Evidenziate se attive)
    b_val = max(bs.get('browDownLeft',0), bs.get('browInnerUp',0))
    cv2.polylines(img, [np.array(struct['brow_-1'])], False, act_col(b_val), 3)
    cv2.polylines(img, [np.array(struct['brow_1'])], False, act_col(b_val), 3)

    # Occhi
    cv2.polylines(img, [np.array(struct['eye_-1'])], True, (220, 220, 220), 1)
    cv2.polylines(img, [np.array(struct['eye_1'])], True, (220, 220, 220), 1)

    # Bocca (Interno ed Esterno)
    m_val = max(bs.get('jawOpen',0), bs.get('mouthPucker',0))
    cv2.polylines(img, [np.array(struct['mouth_out'])], True, act_col(m_val), 2)
    cv2.polylines(img, [np.array(struct['mouth_in'])], True, act_col(m_val, 0.05), 1)

    # --- DASHBOARD LATERALE ---
    cv2.rectangle(img, (650, 0), (1000, 700), (40, 40, 40), -1)
    cv2.putText(img, "DASHBOARD BIOMETRICA", (680, 40), cv2.FONT_HERSHEY_DUPLEX, 0.6, (255,255,255), 1)
    
    # Visualizziamo solo i blendshape che si stanno muovendo
    active_bs = sorted([(k,v) for k,v in bs.items() if v > 0.01], key=lambda x: x[1], reverse=True)
    
    y_offset = 80
    for name, val in active_bs[:18]: # Mostriamo i primi 18 più attivi
        color = (0, 255, 150) if val > 0.4 else (180, 180, 180)
        cv2.putText(img, f"{name.upper()}", (680, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.35, color, 1)
        # Barra di intensità
        cv2.rectangle(img, (680, y_offset+5), (680 + int(val*280), y_offset+12), color, -1)
        y_offset += 32

    # --- TESTI DI STATO ---
    cv2.putText(img, f"GLOSSA: {glossa}", (40, 60), cv2.FONT_HERSHEY_TRIPLEX, 1.3, (255, 255, 255), 2)
    cv2.putText(img, "Retargeting: ARKit to MediaPipe Topology", (40, 95), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 100), 1)

    return img

def main():
    if not INPUT_FILE.exists():
        print(f"❌ Errore: Non trovo {INPUT_FILE}"); return
        
    with open(INPUT_FILE, 'r') as f:
        timeline = json.load(f)

    glosse = sorted(list(set(f['glossa'] for f in timeline if f['glossa'])))
    print(f"\n✅ Timeline caricata. Glosse disponibili: {glosse}")
    scelta = input("Quale parola vuoi analizzare in 3D? > ").upper()
    
    frames = [f for f in timeline if f['glossa'] == scelta]
    if not frames: 
        print("Parola non trovata."); return

    print(f"🎬 Riproduzione di '{scelta}'. Premi 'q' per uscire.")
    
    while True:
        for f in frames:
            img = render_frame(f)
            cv2.imshow("LIS Biometric Viewer", img)
            # 24 fps = ~40ms
            if cv2.waitKey(40) & 0xFF == ord('q'): return

if __name__ == "__main__":
    main()