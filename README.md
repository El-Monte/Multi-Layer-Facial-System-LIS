# Pipeline Text-to-LIS: Traduzione Automatica e Animazione 3D

Progetto di tesi magistrale per la traduzione automatica da Italiano a Lingua dei Segni Italiana (LIS), con generazione procedurale di animazioni facciali 3D basate su standard ARKit.

## Architettura del Sistema
La pipeline è suddivisa in tre moduli principali che trasformano il testo in una sequenza temporale di Blendshapes:

1.  **Modulo 1 (NLP Agent):** Utilizza GPT-4o per l'analisi sintattica (grammatica Branchini & Mantovan) e semantica. Output: JSON con glosse, marcatori NMM (Non-Manual Markers) e pesi di enfasi.
2.  **Modulo 2 (Geometric Mapper):** Motore procedurale che mappa i tag linguistici in 52 Blendshapes ARKit. Utilizza range dinamici (min/max) calibrati su dati biometrici reali.
3.  **Modulo 3 (Timeline Generator):** Trasforma le pose statiche in una serie temporale (24 fps). Utilizza una funzione Sigmoide per modellare l'inerzia muscolare e introduce un jitter stocastico per simulare la naturale instabilità del volto umano.

## Validazione Empirica
Il sistema è validato tramite confronto biometrico:
- **Ground Truth:** Dataset di video di segnanti esperti analizzati tramite MediaPipe FaceLandmarker.
- **Metrica:** Calcolo dell'Errore Quadratico Medio (MSE) tra la curva di attivazione sintetica (Pipeline) e quella reale (Esperto).

## Setup e Requisiti
- Python 3.11+
- MediaPipe Tasks (FaceLandmarker)
- OpenAI API (GPT-4o)
- OpenCV (per elaborazione video)