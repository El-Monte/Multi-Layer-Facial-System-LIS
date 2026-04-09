import json

def calcola_massimi(json_path):
    with open(json_path, 'r') as f:
        data = json.load(f)
        
    massimi = {}
    for frame in data:
        for bs in frame["blendshapes"]:
            name = bs["name"]
            score = bs["score"]
            if score > massimi.get(name, 0):
                massimi[name] = score
    
    return massimi

# Eseguiamo per il segno "GRANDE"
valori_reali = calcola_massimi("calibrazione/landmarks_extracted/sorpresa_lis.json")
print("Valori massimi rilevati dal segnante esperto:")
print(json.dumps(valori_reali, indent=4))