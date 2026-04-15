import json
import matplotlib.pyplot as plt
import numpy as np
import csv
import os

def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

# 1. Carica i file
# Assicurati che i percorsi siano corretti per il tuo PC
pipeline_data = load_json('outputs/3_timeline_animazione.json')
real_data = load_json('calibrazione/ground_truth/aspetta!_lis.json')

# 2. Scegliamo la blendshape (es. browDownLeft)
bs_name = "browInnerUp"

# 3. Estraiamo i valori
# Nota: il file dell'esperto ha valori bs.score, il nostro JSON ha valori fissi
pipeline_vals = [f['blendshapes'].get(bs_name, 0.0) for f in pipeline_data]
real_vals = [f['blendshapes'].get(bs_name, 0.0) for f in real_data]

# 4. Sincronizzazione (Normalizzazione)
# Tagliamo alla lunghezza del più corto per confrontare frame per frame
min_len = min(len(pipeline_vals), len(real_vals))
pipeline_vals = pipeline_vals[:min_len]
real_vals = real_vals[:min_len]

# 5. Esportazione Tabella CSV (per il tutor)
with open('confronto_finale.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['Frame', 'Pipeline_Sintetica', 'Esperto_Reale', 'Delta_Assoluto'])
    for i in range(min_len):
        delta = abs(pipeline_vals[i] - real_vals[i])
        writer.writerow([i, pipeline_vals[i], real_vals[i], round(delta, 4)])

print("✅ Tabella 'confronto_finale.csv' creata con successo!")

# 6. Calcolo MSE e Grafico
mse = np.mean((np.array(pipeline_vals) - np.array(real_vals))**2)

plt.figure(figsize=(12, 6))
plt.plot(pipeline_vals, label='Tua Pipeline (Sintetico)', color='blue', linewidth=2)
plt.plot(real_vals, label='Esperto (Ground Truth)', color='red', linestyle='--', linewidth=2)
plt.title(f'Validazione Biometrica: {bs_name}\nErrore Quadratico Medio (MSE): {mse:.4f}')
plt.xlabel('Frame')
plt.ylabel('Intensità Blendshape')
plt.legend()
plt.grid(True)
plt.show()