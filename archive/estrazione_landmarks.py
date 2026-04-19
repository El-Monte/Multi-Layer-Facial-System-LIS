import cv2
import json
import mediapipe as mp
import os
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
PROMPTS_DIR = BASE_DIR / "prompts"
OUTPUT_DIR = BASE_DIR / "outputs"
CALIB_DIR = BASE_DIR / "calibrazione"
GT_DIR = CALIB_DIR / "ground_truth"
VIDEO_DIR = CALIB_DIR / "video_raw"

# Caricamento variabili ambiente (per il modulo 1)
from dotenv import load_dotenv
load_dotenv(BASE_DIR / ".env")
# 1. Configurazione: ASSICURATI DI AVERE IL FILE 'face_landmarker.task' nella cartella principale
MODEL_PATH = 'face_landmarker.task'
VIDEO_PATH = 'calibrazione/video_raw/prima_lis.mp4'
OUTPUT_PATH = 'calibrazione/landmarks_extracted/prima_lis.json'
    
# Creazione cartella output se non esiste
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

# 2. Setup del modello
base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
options = vision.FaceLandmarkerOptions(
    base_options=base_options,
    output_face_blendshapes=True,
    running_mode=vision.RunningMode.VIDEO)

with vision.FaceLandmarker.create_from_options(options) as landmarker:
    cap = cv2.VideoCapture(VIDEO_PATH)
    data = []
    frame_count = 0
    
    print(f"Inizio elaborazione: {VIDEO_PATH}")
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break
        
        # MediaPipe richiede formato RGB
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        
        # Rilevamento
        results = landmarker.detect_for_video(mp_image, frame_count)
        
        if results.face_landmarks:
            for face_landmarks in results.face_landmarks:
                # Trasformiamo i landmark in una lista di coordinate
                landmarks = [{"x": lm.x, "y": lm.y, "z": lm.z} for lm in face_landmarks] #qui indichiamo che siamo interessati solo ai landmarks del volto
                
                # Salviamo i blendshapes
                blendshapes = []
                if results.face_blendshapes:
                    for bs in results.face_blendshapes[0]:
                        blendshapes.append({"name": bs.category_name, "score": bs.score})
                
                data.append({
                    "frame": frame_count, 
                    "landmarks": landmarks, 
                    "blendshapes": blendshapes
                })
            print(f"Frame {frame_count}: Volto rilevato")
        else:
            print(f"Frame {frame_count}: Volto NON rilevato")
        
        frame_count += 1
        
    cap.release()
    with open(OUTPUT_PATH, "w") as f:
        json.dump(data, f, indent=4)
    print(f"Estrazione completata! Dati salvati in: {OUTPUT_PATH}")