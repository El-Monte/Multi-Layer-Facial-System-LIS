import json, os
def check_blink():
    for f in os.listdir("calibrazione/ground_truth"):
        if f.endswith(".json"):
            with open(f"calibrazione/ground_truth/{f}") as f: data = json.load(f)
            # Conta quanti frame hanno blink > 0.5
            blinks = [1 for fr in data if fr['blendshapes'].get('eyeBlinkLeft', 0) > 0.5]
            print(f"{f}: {len(blinks)} frame con blink intenso su {len(data)}")

check_blink()