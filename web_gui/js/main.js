import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

let scene, camera, renderer, face, morphDictionary;

// Variabili per il Player JSON
let timelineData =[];
let currentFrame = 0;
let isPlaying = false;
let lastFrameTime = 0;
const FPS = 24;
const frameDuration = 1000 / FPS; // 41.6ms a frame

function init() {
    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x222222);

    // Telecamera (distanza 10 per vedere la testa intera)
    camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 100);
    camera.position.set(0, 0, 3);

    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    document.body.appendChild(renderer.domElement);

    const light = new THREE.AmbientLight(0xffffff, 2);
    scene.add(light);

    // Caricatore KTX2 (La magia che ha risolto gli errori)
    const ktx2Loader = new KTX2Loader();
    ktx2Loader.setTranscoderPath('https://unpkg.com/three@0.160.0/examples/jsm/libs/basis/');
    ktx2Loader.detectSupport(renderer);

    const loader = new GLTFLoader();
    loader.setKTX2Loader(ktx2Loader);
    loader.setMeshoptDecoder(MeshoptDecoder);

    // Carichiamo la testa 3D
    loader.load('models/face_model.glb', (gltf) => {
        scene.add(gltf.scene);

        gltf.scene.traverse((child) => {
            if (child.isMesh && child.morphTargetDictionary) {
                face = child;
                morphDictionary = child.morphTargetDictionary;
                document.getElementById('status').innerText = "Pronto";
            }
        });
        
        // Avviamo il motore grafico
        animate(); 
    }, undefined, (err) => {
        console.error("ERRORE:", err);
        document.getElementById('status').innerText = "Errore: " + err.message;
    });

    // --- CARICHIAMO IL TUO JSON ---
    fetch('data/timeline.json')
        .then(response => response.json())
        .then(data => {
            timelineData = data;
            console.log("Timeline caricata! Frame totali:", timelineData.length);
            // Mostriamo il tasto Play solo quando il JSON è pronto
            document.getElementById('playBtn').style.display = "block";
        })
        .catch(error => console.error("Errore nel caricamento del JSON:", error));

    // Cosa fa il tasto PLAY
    document.getElementById('playBtn').addEventListener('click', () => {
        if (timelineData.length > 0) {
            currentFrame = 0; // Ripartiamo dall'inizio
            isPlaying = true;
            lastFrameTime = performance.now();
            console.log("Animazione partita!");
        }
    });
}

// Funzione che sposta fisicamente i muscoli
window.applyFaceData = function(data) {
    if (!face || !morphDictionary) return;
    for (const [key, val] of Object.entries(data)) {
        const index = morphDictionary[key];
        if (index !== undefined) face.morphTargetInfluences[index] = val;
    }
};

// Il "Motore" che gira di continuo e gestisce i Frame
function animate() {
    requestAnimationFrame(animate);

    if (isPlaying) {
        let now = performance.now();
        
        // Se è passato 1/24 di secondo, passiamo al frame successivo
        if (now - lastFrameTime >= frameDuration) {
            let frameInfo = timelineData[currentFrame];
            
            // Applichiamo i dati del JSON
            applyFaceData(frameInfo.blendshapes);
            
            // Mostriamo il testo della Glossa
            let displayObj = document.getElementById('glossaDisplay');
            if(displayObj) {
                displayObj.innerText = "Glossa: " + frameInfo.glossa + " (Frame: " + currentFrame + ")";
            }

            currentFrame++;
            lastFrameTime = now;

            // Finiamo l'animazione se abbiamo raggiunto l'ultimo frame
            if (currentFrame >= timelineData.length) {
                isPlaying = false;
                console.log("Animazione terminata.");
            }
        }
    }

    renderer.render(scene, camera);
}

// Facciamo partire tutto
init();