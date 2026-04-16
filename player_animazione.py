import json
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import numpy as np

# 1. Carica la tua timeline generata (Modulo 3)
with open("outputs/3_timeline_animazione.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# Scegliamo le blendshape più interessanti da guardare (le 10 principali)
keys_to_view = [
    "browDownLeft", "browDownRight", "browInnerUp", 
    "jawOpen", "mouthShrugLower", "mouthPucker", 
    "eyeSquintLeft", "mouthSmileLeft", "cheekPuff"
]

fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.bar(keys_to_view, [0]*len(keys_to_view), color='skyblue')
ax.set_ylim(0, 1.1)
title = ax.set_title("Inquadratura Facciale - Frame: 0 | Glossa: -")

def update(frame_idx):
    frame_data = data[frame_idx]
    bs_values = frame_data["blendshapes"]
    glossa = frame_data.get("glossa", "n/a")
    
    # Aggiorna le barre
    for bar, key in zip(bars, keys_to_view):
        val = bs_values.get(key, 0.0)
        bar.set_height(val)
        # Cambia colore se il muscolo è molto attivo (sopra 0.5)
        bar.set_color('salmon' if val > 0.5 else 'skyblue')
    
    title.set_text(f"Animazione LIS - Frame: {frame_idx} | Glossa Corrente: {glossa}")
    return bars

# Crea l'animazione (24 FPS = 41ms di intervallo)
ani = FuncAnimation(fig, update, frames=len(data), interval=41, blit=False)

print("🚀 Apertura del Player... Vedrai i muscoli muoversi!")
plt.show()