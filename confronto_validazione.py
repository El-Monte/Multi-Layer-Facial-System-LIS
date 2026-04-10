import json
import matplotlib.pyplot as plt
import numpy as np

def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

# Carica i file
pipeline_data = load_json('outputs/3_timeline_animazione.json')
real_data = load_json('calibrazione/ground_truth/chi_sei_lis_reale.json')

# Scegliamo una blendshape chiave per il confronto (es. il sopracciglio, fondamentale in LIS)
bs_name = "browDownLeft"

# Estraiamo i valori per ogni frame
pipeline_vals = [f['blendshapes'].get(bs_name, 0.0) for f in pipeline_data]
real_vals = [f['blendshapes'].get(bs_name, 0.0) for f in real_data]

# Sincronizzazione: rendiamo le due liste della stessa lunghezza
# Usiamo la lunghezza del file più corto per evitare errori
min_len = min(len(pipeline_vals), len(real_vals))
pipeline_vals = pipeline_vals[:min_len]
real_vals = real_vals[:min_len]

# Calcolo dell'errore (MSE - Mean Squared Error)
mse = np.mean((np.array(pipeline_vals) - np.array(real_vals))**2)

# Creazione del grafico
plt.figure(figsize=(12, 6))
plt.plot(pipeline_vals, label='Tua Pipeline (Sintetico)', color='blue', linewidth=2)
plt.plot(real_vals, label='Esperto (Ground Truth)', color='red', linestyle='--', linewidth=2)
plt.title(f'Validazione Biometrica: {bs_name}\nErrore Quadratico Medio (MSE): {mse:.4f}')
plt.xlabel('Frame')
plt.ylabel('Intensità Blendshape')
plt.legend()
plt.grid(True)
plt.show()