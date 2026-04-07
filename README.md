# LIS-Agent: Pipeline Text-to-Sign (NLP to 3D-Facial-Animation)

## Obiettivo
Creazione di una pipeline end-to-end per la traduzione di frasi in italiano in **GLOSSE LIS** e la generazione automatica di **Marker Non-Manual (NMM)** per l'animazione facciale 3D basata su standard ARKit/MediaPipe.

## Architettura del Sistema
Il progetto è suddiviso in due moduli distinti per garantire modularità e tracciabilità linguistica:

1.  **Modulo 1 (NLP/LLM Agent):**
    - Utilizza `GPT-4o` con un sistema di regole rigorose basato sulla grammatica di *Branchini & Mantovan*.
    - **Funzionalità:** Ristrutturazione sintattica (SOV, WH-final), eliminazione di morfemi superflui e assegnazione di pesi espressivi (0.0 - 1.0) per ogni glossa.
    - **Output:** JSON strutturato e "Sparse" (ottimizzato).

2.  **Modulo 2 (Geometric Mapper):**
    - Traduce i marker linguistici (`sint`, `morf`) in parametri biometrici **ARKit Blendshapes**.
    - **Logica:** Approccio deterministico basato su un dizionario di mappatura (`LIS_TO_ARKIT_MAP`) che applica correzioni Delta rispetto alla posizione neutra, pesate in base all'intensità estratta dal Modulo 1.

## Key Features
- **Tracciabilità:** Ogni movimento facciale è riconducibile a una regola grammaticale precisa.
- **Parametrizzazione:** Il sistema non è binario (on/off), ma utilizza pesi continui per gestire l'enfasi espressiva.
- **Standardizzazione:** Output compatibile con i 52 Blendshapes standard ARKit, pronto per l'integrazione in Unity/Unreal/Blender.
