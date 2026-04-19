import cv2
import json
import os
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from pathlib import Path

# --- 1. CONFIGURAZIONE UNIVERSALE ---
# Assumendo che lo script sia in LIS-AGENT/src/
BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_PATH = BASE_DIR / "face_landmarker.task"
VIDEO_IN_DIR = BASE_DIR / "calibrazione" / "video_raw"
GT_OUT_DIR = BASE_DIR / "calibrazione" / "ground_truth"

GT_OUT_DIR.mkdir(parents=True, exist_ok=True)

# --- 2. SETUP OPZIONI ---
base_options = python.BaseOptions(model_asset_path=str(MODEL_PATH))
options = vision.FaceLandmarkerOptions(
    base_options=base_options,
    output_face_blendshapes=True,
    running_mode=vision.RunningMode.VIDEO)

def elabora_tutti_i_video():
    video_files = [f for f in os.listdir(VIDEO_IN_DIR) if f.endswith(".mp4")]
    
    if not video_files:
        print(f"⚠️ Nessun video trovato in: {VIDEO_IN_DIR}")
        return

    print(f"🚀 Trovati {len(video_files)} video. Inizio estrazione...")

    for video_name in video_files:
        video_path = VIDEO_IN_DIR / video_name
        output_json_path = GT_OUT_DIR / video_name.replace(".mp4", ".json")
        
        # --- LA SOLUZIONE: Creiamo il landmarker DENTRO il loop ---
        # Questo forza il reset del timestamp per ogni video
        with vision.FaceLandmarker.create_from_options(options) as landmarker:
            cap = cv2.VideoCapture(str(video_path))
            data = []
            frame_count = 0
            
            print(f"🎬 Elaborando: {video_name}...", end=" ", flush=True)
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret: break
                
                # Conversione immagine
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                
                # Calcolo timestamp basato sui millisecondi reali del video
                timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))
                
                # Esecuzione rilevamento
                results = landmarker.detect_for_video(mp_image, timestamp_ms)
                
                if results.face_blendshapes:
                    bs_dict = {bs.category_name: round(bs.score, 3) for bs in results.face_blendshapes[0]}
                    data.append({"frame": frame_count, "blendshapes": bs_dict})
                
                frame_count += 1
            
            cap.release()
            
            # Salvataggio
            with open(output_json_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            
            print(f"✅") # Fine riga per il video corrente

    print(f"\n✨ Operazione completata! File salvati in: {GT_OUT_DIR}")

if __name__ == "__main__":
    elabora_tutti_i_video()