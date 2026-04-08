import json

def genera_timeline(dataset_mappato, fps=24, durata_per_glossa_sec=1.5):
    timeline = []
    
    for frase in dataset_mappato:
        frame_totali_frase = []
        for glossa in frase["sequenza_animazione"]:
            # Calcoliamo quanti frame deve durare questa glossa
            num_frame = int(fps * durata_per_glossa_sec)
            
            # Qui creeremmo l'interpolazione (le sfumature)
            for i in range(num_frame):
                frame_totali_frase.append({
                    "frame": len(frame_totali_frase),
                    "blendshapes": glossa["blendshapes"] # In futuro qui applicheremo l'interpolazione
                })
        
        timeline.append({
            "ita": frase["testo_originale_ita"],
            "frames": frame_totali_frase
        })
    return timeline

# Eseguiamo
with open("outputs/2_blendshapes_frames.json", "r", encoding="utf-8") as f:
    data = json.load(f)

timeline_animazione = genera_timeline(data)

with open("outputs/3_timeline_animazione.json", "w", encoding="utf-8") as out:
    json.dump(timeline_animazione, out, indent=4)

print("Timeline creata con successo in outputs/3_timeline_animazione.json")