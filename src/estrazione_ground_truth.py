import cv2
import json
import os
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from pathlib import Path

# --- CONFIGURAZIONE PERCORSI ---
BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "face_landmarker.task"
VIDEO_IN_DIR = BASE_DIR / "calibrazione" / "video_raw"
GT_OUT_DIR = BASE_DIR / "calibrazione" / "ground_truth"

GT_OUT_DIR.mkdir(parents=True, exist_ok=True)

base_options = python.BaseOptions(model_asset_path=str(MODEL_PATH))
options = vision.FaceLandmarkerOptions(
    base_options=base_options,
    output_face_blendshapes=True,
    running_mode=vision.RunningMode.VIDEO)

def elabora_video_intelligente():
    video_files = [f for f in os.listdir(VIDEO_IN_DIR) if f.endswith(".mp4")]
    
    if not video_files:
        print(f"⚠️ Nessun video trovato in: {VIDEO_IN_DIR}")
        return

    for video_name in video_files:
        output_json_name = video_name.replace(".mp4", ".json")
        output_path = GT_OUT_DIR / output_json_name
        video_path = VIDEO_IN_DIR / video_name
        
        with vision.FaceLandmarker.create_from_options(options) as landmarker:
            cap = cv2.VideoCapture(str(video_path))
            data = []
            frame_count = 0
            print(f"🎬 Elaborando: {video_name}...", end=" ", flush=True)
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret: break
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))
                results = landmarker.detect_for_video(mp_image, timestamp_ms)
                
                if results.face_blendshapes:
                    bs_dict = {}
                    MIN_THRESHOLD = 0.02
                    MAX_RANGE = 0.6
                    
                    for bs in results.face_blendshapes[0]:
                        val = bs.score
                        nome_bs = bs.category_name
                        
                        # --- MODIFICA CHIAVE: PROTEZIONE OCCHI ---
                        if "eyeLook" in nome_bs:
                            # Non filtriamo i movimenti oculari, sono piccoli ma vitali
                            pass 
                        else:
                            # Applichiamo la soglia di rumore per bocca e sopracciglia
                            if val < MIN_THRESHOLD:
                                val = 0.0
                            else:
                                val = (val - MIN_THRESHOLD) / (MAX_RANGE - MIN_THRESHOLD)
                        
                        val = max(0.0, min(1.0, val))
                        bs_dict[nome_bs] = round(val, 3)
                        
                    data.append({"frame": frame_count, "blendshapes": bs_dict})
                frame_count += 1
            
            cap.release()
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            print(f"✅")

if __name__ == "__main__":
    elabora_video_intelligente()