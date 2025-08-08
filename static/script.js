STABILITY_API_KEY = "sk-yd9SqyuzKzjD3GBfSkMpTDJFXBMG36Ds99KHz0Q2desMHDDa"
class AudioToImageConverter {
    constructor() {
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.isRecording = false;
        this.currentAudioBlob = null;

        this.initializeElements();
        this.setupEventListeners();
    }

    initializeElements() {
        // Boutons et contrôles
        this.recordBtn = document.getElementById('recordBtn');
        this.convertBtn = document.getElementById('convertBtn');
        this.downloadBtn = document.getElementById('downloadBtn');
        this.retryBtn = document.getElementById('retryBtn');

        // Inputs
        this.audioFileInput = document.getElementById('audioFile');

        // Status et preview
        this.recordingStatus = document.getElementById('recordingStatus');
        this.audioPreview = document.getElementById('audioPreview');
        this.fileName = document.getElementById('fileName');

        // Sections
        this.progressSection = document.getElementById('progressSection');
        this.resultSection = document.getElementById('resultSection');
        this.errorSection = document.getElementById('errorSection');

        // Progress elements
        this.step1 = document.getElementById('step1');
        this.step2 = document.getElementById('step2');
        this.progressFill = document.getElementById('progressFill');

        // Result elements
        this.transcriptionText = document.getElementById('transcriptionText');
        this.generatedImage = document.getElementById('generatedImage');

        // Error elements
        this.errorMessage = document.getElementById('errorMessage');
    }

    setupEventListeners() {
        // Enregistrement audio
        this.recordBtn.addEventListener('click', () => this.toggleRecording());

        // Upload de fichier
        this.audioFileInput.addEventListener('change', (e) => this.handleFileUpload(e));

        // Conversion
        this.convertBtn.addEventListener('click', () => this.convertAudioToImage());

        // Téléchargement
        this.downloadBtn.addEventListener('click', () => this.downloadImage());

        // Retry
        this.retryBtn.addEventListener('click', () => this.resetInterface());
    }

    async toggleRecording() {
        if (!this.isRecording) {
            await this.startRecording();
        } else {
            this.stopRecording();
        }
    }

    async startRecording() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });

            this.mediaRecorder = new MediaRecorder(stream);
            this.audioChunks = [];

            this.mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    this.audioChunks.push(event.data);
                }
            };

            this.mediaRecorder.onstop = () => {
                const audioBlob = new Blob(this.audioChunks, { type: 'audio/wav' });
                this.currentAudioBlob = audioBlob;

                // Créer une URL pour la prévisualisation
                const audioUrl = URL.createObjectURL(audioBlob);
                this.audioPreview.src = audioUrl;
                this.audioPreview.classList.remove('hidden');

                // Activer le bouton de conversion
                this.convertBtn.disabled = false;

                // Arrêter tous les tracks
                stream.getTracks().forEach(track => track.stop());
            };

            this.mediaRecorder.start();
            this.isRecording = true;

            // Mettre à jour l'UI
            this.recordBtn.querySelector('.btn-text').textContent = 'Arrêter l\'enregistrement';
            this.recordBtn.classList.add('recording');
            this.recordingStatus.classList.remove('hidden');

        } catch (error) {
            console.error('Erreur lors de l\'accès au microphone:', error);
            this.showError('Impossible d\'accéder au microphone. Vérifiez les permissions.');
        }
    }

    stopRecording() {
        if (this.mediaRecorder && this.mediaRecorder.state === 'recording') {
            this.mediaRecorder.stop();
            this.isRecording = false;

            // Mettre à jour l'UI
            this.recordBtn.querySelector('.btn-text').textContent = 'Commencer l\'enregistrement';
            this.recordBtn.classList.remove('recording');
            this.recordingStatus.classList.add('hidden');
        }
    }

    handleFileUpload(event) {
        const file = event.target.files[0];
        if (file) {
            this.currentAudioBlob = file;
            this.fileName.textContent = `📄 ${file.name}`;
            this.fileName.classList.remove('hidden');
            this.convertBtn.disabled = false;

            // Reset l'enregistrement si un fichier est sélectionné
            this.resetRecording();
        }
    }

    resetRecording() {
        if (this.isRecording) {
            this.stopRecording();
        }
        this.audioPreview.classList.add('hidden');
        this.audioPreview.src = '';
    }

    async convertAudioToImage() {
        if (!this.currentAudioBlob) {
            this.showError('Aucun audio sélectionné');
            return;
        }

        // Masquer les sections précédentes
        this.resultSection.classList.add('hidden');
        this.errorSection.classList.add('hidden');

        // Afficher la progression
        this.progressSection.classList.remove('hidden');
        this.resetProgress();

        try {
            // Étape 1: Transcription
            this.updateProgress(1, 'active');
            this.progressFill.style.width = '25%';

            const transcription = await this.transcribeAudio();

            this.updateProgress(1, 'completed');
            this.progressFill.style.width = '50%';

            // Étape 2: Génération d'image
            this.updateProgress(2, 'active');
            this.progressFill.style.width = '75%';

            const imageUrl = await this.generateImage(transcription);

            this.updateProgress(2, 'completed');
            this.progressFill.style.width = '100%';

            // Afficher les résultats
            setTimeout(() => {
                this.showResults(transcription, imageUrl);
            }, 500);

        } catch (error) {
            console.error('Erreur lors de la conversion:', error);
            this.showError(error.message || 'Une erreur est survenue lors de la conversion');
        }
    }

    async transcribeAudio() {
        const formData = new FormData();
        formData.append('audio', this.currentAudioBlob, 'audio.wav');

        const response = await fetch('/transcribe', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Erreur lors de la transcription');
        }

        const data = await response.json();
        return data.transcription;
    }

    async generateImage(transcription) {
        const response = await fetch('/generate-image', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ text: transcription })
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || 'Erreur lors de la génération d\'image');
        }

        const data = await response.json();
        return data.image_url;
    }

    updateProgress(step, status) {
        const stepElement = document.getElementById(`step${step}`);
        stepElement.classList.remove('active', 'completed');
        stepElement.classList.add(status);
    }

    resetProgress() {
        [this.step1, this.step2].forEach(step => {
            step.classList.remove('active', 'completed');
        });
        this.progressFill.style.width = '0%';
    }

    showResults(transcription, imageUrl) {
        this.progressSection.classList.add('hidden');

        this.transcriptionText.textContent = transcription;
        this.generatedImage.src = imageUrl;
        this.generatedImage.onload = () => {
            this.resultSection.classList.remove('hidden');
        };
    }

    showError(message) {
        this.progressSection.classList.add('hidden');
        this.resultSection.classList.add('hidden');

        this.errorMessage.textContent = message;
        this.errorSection.classList.remove('hidden');
    }

    async downloadImage() {
        if (!this.generatedImage.src) return;

        try {
            const response = await fetch(this.generatedImage.src);
            const blob = await response.blob();

            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `generated-image-${Date.now()}.png`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
        } catch (error) {
            console.error('Erreur lors du téléchargement:', error);
            this.showError('Erreur lors du téléchargement de l\'image');
        }
    }

    resetInterface() {
        // Masquer toutes les sections
        this.progressSection.classList.add('hidden');
        this.resultSection.classList.add('hidden');
        this.errorSection.classList.add('hidden');

        // Reset les inputs
        this.audioFileInput.value = '';
        this.fileName.classList.add('hidden');
        this.audioPreview.classList.add('hidden');
        this.audioPreview.src = '';

        // Reset les variables
        this.currentAudioBlob = null;
        this.convertBtn.disabled = true;

        // Reset l'enregistrement
        if (this.isRecording) {
            this.stopRecording();
        }
    }
}

// Initialiser l'application quand le DOM est chargé
document.addEventListener('DOMContentLoaded', () => {
    new AudioToImageConverter();
});

// Gestion des erreurs globales
window.addEventListener('error', (event) => {
    console.error('Erreur JavaScript:', event.error);
});

// Gestion des erreurs de promesses non catchées
window.addEventListener('unhandledrejection', (event) => {
    console.error('Promesse rejetée:', event.reason);
});