import json

def calibra_dizionario(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    stats = {}
    
    # Raccogliamo tutti i valori per ogni blendshape
    for frame in data:
        for bs_name, score in frame["blendshapes"].items():
            if bs_name not in stats:
                stats[bs_name] = []
            stats[bs_name].append(score)
            
    # Calcoliamo min e max reali
    dizionario_calibrato = {}
    for bs, valori in stats.items():
        dizionario_calibrato[bs] = {
            "min": round(min(valori), 3),
            "max": round(max(valori), 3)
        }
    
    return dizionario_calibrato

# Esegui la calibrazione sul file dell'esperto
risultati = calibra_dizionario('calibrazione/ground_truth/aspetta!_lis.json')
output_path = 'calibrazione/dizionario_calibrato.json'
with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(risultati, f, indent=4, ensure_ascii=False)
print(f"✅ Dizionario calibrato salvato in: {output_path}")