LIS Facial Agent 

Questo modulo è il "cervello" della pipeline. Prende frasi in italiano e genera una sequenza di metadati per muovere il volto dell'avatar seguendo le regole della Grammatica LIS.

Cosa fa

L'agente analizza il testo su 3 livelli gerarchici (secondo il manuale Branchini/Mantovan) e produce un JSON strutturato:
Sintassi (Priorità 1): Gestisce le sopracciglia per domande e negazioni (es. [sa], [ss]).
Morfologia (Priorità 2): Gestisce intensità e dimensioni (es. [gg] per "grande", [pl] per "sottile").
Emozione (Priorità 3): Colora l'espressione generale (base emotiva).

Struttura del Progetto

main.py: Lo script principale che interroga l'LLM e salva i risultati.
prompts/system_prompt.txt: La logica linguistica
data/frasi_test.json: Il mini-dataset di 10 frasi per lo stress-test. Generato usando i casi d'uso del LIS più comuni.
outputs/dataset_analizzato.json: Il risultato finale pronto per essere mappato su MediaPipe.
.env: Contiene la GOOGLE_API_KEY (da configurare).

Analisi dei primi risultati

Nel file dataset_analizzato.json si nota come l'agente:
Applica lo Spreading: L'espressione grammaticale (es. sa per le domande) non "scatta" solo sulla prima parola, ma persiste su tutta la frase.
Risolve i conflitti: Se una frase è una domanda (sopracciglia giù) ma l'emozione è sorpresa (sopracciglia su), l'agente dà priorità alla regola sintattica LIS.
Usa tag morfologici specifici: Riconosce correttamente quando gonfiare le guance (gg) o protrudere la lingua (pl) in base agli aggettivi di dimensione.
⏭ Prossimo Step
I dati nel JSON (tag + pesi) possono essere usati per calcolare gli spostamenti reali dei 478 punti di MediaPipe. 