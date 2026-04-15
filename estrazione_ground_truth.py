import cv2
import json
import os
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# --- CONFIGURAZIONE PER IL TUO PC ---
MODEL_PATH = 'face_landmarker.task'
# Il tuo percorso reale trovato col debug:
VIDEO_PATH = 'calibrazione/video_raw/aspetta!_lis.mp4' 
# Salviamo il ground truth nella cartella dedicata
OUTPUT_PATH = 'calibrazione/ground_truth/aspetta!_lis.json'

# Crea la cartella se non esiste
os.makedirs('calibrazione/ground_truth', exist_ok=True)

# --- SETUP MODELLO ---
base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
options = vision.FaceLandmarkerOptions(
    base_options=base_options,
    output_face_blendshapes=True,
    running_mode=vision.RunningMode.VIDEO)

with vision.FaceLandmarker.create_from_options(options) as landmarker:
    cap = cv2.VideoCapture(VIDEO_PATH)
    data = []
    frame_count = 0
    
    print(f"Elaborazione: {VIDEO_PATH}")
    
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret: break
        
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        
        # Usiamo .detect_for_video (ora che il video è leggibile, funzionerà)
        # Il timestamp deve essere in ms per la modalità VIDEO
        timestamp_ms = int(cap.get(cv2.CAP_PROP_POS_MSEC))
        results = landmarker.detect_for_video(mp_image, timestamp_ms)
        
        if results.face_blendshapes:
            bs_dict = {bs.category_name: round(bs.score, 3) for bs in results.face_blendshapes[0]} ## Prende i pixel del video, identifica i punti (Landmarks), e poi applica una matrice di trasformazione (appresa durante l'addestramento) che mappa quei Landmark in 52 valori numerici.
            data.append({"frame": frame_count, "blendshapes": bs_dict})
            
            if frame_count % 30 == 0:
                print(f"Frame {frame_count} elaborato.")
        
        frame_count += 1
        
    cap.release()
    
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
        
    print(f"✅ Fatto! Salvato in: {OUTPUT_PATH}")