import cv2
import json
import os
import glob
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# --- CONFIGURAZIONE ---
MODEL_PATH = 'face_landmarker.task'
VIDEO_DIR = 'calibrazione/video_raw' 
OUTPUT_DICT_PATH = 'calibrazione/dizionario_calibrato_globale.json'

# --- SETUP MODELLO (Modalità IMAGE per massima stabilità) ---
base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
options = vision.FaceLandmarkerOptions(
    base_options=base_options,
    output_face_blendshapes=True,
    running_mode=vision.RunningMode.IMAGE) # CAMBIATO IN IMAGE

def calibra_tutti_i_video():
    video_files = glob.glob(os.path.join(VIDEO_DIR, "*.mp4"))
    dati_accumulati = {}

    with vision.FaceLandmarker.create_from_options(options) as landmarker:
        for video_file in video_files:
            print(f"--- Elaborando: {os.path.basename(video_file)} ---")
            cap = cv2.VideoCapture(video_file)
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret: break
                
                # Conversione in formato MediaPipe
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                
                # Rilevamento come IMMAGINE (niente timestamp richiesto!)
                results = landmarker.detect(mp_image)
                
                if results.face_blendshapes:
                    for bs in results.face_blendshapes[0]:
                        name = bs.category_name
                        score = bs.score
                        if name not in dati_accumulati:
                            dati_accumulati[name] = []
                        dati_accumulati[name].append(score)
            cap.release()

    # Calcolo Min e Max globali
    dizionario_finale = {}
    for bs, valori in dati_accumulati.items():
        dizionario_finale[bs] = {
            "min": round(min(valori), 3),
            "max": round(max(valori), 3)
        }
    
    with open(OUTPUT_DICT_PATH, 'w', encoding='utf-8') as f:
        json.dump(dizionario_finale, f, indent=4)
    
    print(f"\n✅ Calibrazione completata su {len(video_files)} video.")
    print(f"📁 Dizionario salvato in: {OUTPUT_DICT_PATH}")

if __name__ == "__main__":
    calibra_tutti_i_video()