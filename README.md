# Audio vers Image - Convertisseur IA

Une application web qui convertit les enregistrements audio en images créatives en utilisant l'intelligence artificielle. L'application transcrit d'abord l'audio en texte avec Whisper d'OpenAI, puis génère une image correspondante avec l'API Stability AI.

## Fonctionnalités

- **Enregistrement direct** : Enregistrez directement depuis votre microphone
- **Upload de fichiers** : Supporte MP3, WAV, M4A, OGG, FLAC, AAC, WMA
- **Transcription automatique** : Utilise Whisper pour convertir l'audio en texte
- **Génération d'images** : Crée des images artistiques avec Stability AI
- **Interface moderne** : Interface utilisateur intuitive et responsive
- **Téléchargement** : Téléchargez vos images générées

## Technologies utilisées

- **Backend** : Python Flask
- **Transcription** : OpenAI Whisper
- **Génération d'images** : Stability AI API
- **Audio processing** : FFmpeg
- **Frontend** : HTML5, CSS3, JavaScript vanilla

### Requis
- FFmpeg

### Installation de FFmpeg

1. Téléchargez FFmpeg depuis https://ffmpeg.org/download.html
2. Extrayez et ajoutez le dossier `bin` au PATH système

2. **Créez un environnement virtuel**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

3. **Installez les dépendances**
```bash
pip install -r requirements.txt
```

4. **Configurez la clé API Stability AI**
```bash
# Windows
set STABILITY_API_KEY=votre_cle_api_ici
```

Pour obtenir une clé API :
1. Créez un compte sur https://platform.stability.ai/
2. Générez une clé API dans votre dashboard
3. Ajoutez des crédits à votre compte

## Utilisation

1. **Démarrez l'application**
```bash
python app.py
```

2. **Accédez à l'interface**
Ouvrez votre navigateur et allez sur `http://localhost:5000`

3. **Utilisez l'application**
- Enregistrez directement ou uploadez un fichier audio
- Cliquez sur "Convertir en Image"
- Attendez le traitement (transcription + génération)
- Téléchargez votre image générée

## 📁 Structure du projet

```
audio_to_image_ia/
├── app.py                 # Serveur Flask principal
├── static/
│   ├── script.js         # Logique frontend
│   └── style.css         # Styles CSS
├── templates/
│   └── index.html        # Interface utilisateur
├── uploads/              # Fichiers audio temporaires
├── generated_images/     # Images générées
├── requirements.txt      # Dépendances Python
└── README.md            # Ce fichier
```

## ⚙️ Configuration avancée

### Variables d'environnement
- `STABILITY_API_KEY` : Clé API Stability AI (obligatoire)
- `FLASK_ENV` : Environnement Flask (development/production)

### Modèles Whisper
Vous pouvez modifier le modèle Whisper dans `app.py` :
- `tiny` : Plus rapide, moins précis
- `base` : Équilibre performance/précision (par défaut)
- `small` : Meilleure précision
- `medium` : Très bonne précision
- `large` : Meilleure précision possible

```python
whisper_model = whisper.load_model("small")  # Changez ici
```

## 🔍 Dépannage

### Erreurs communes

**"FFmpeg non trouvé"**
- Vérifiez que FFmpeg est installé et dans le PATH

**"Modèle Whisper non disponible"**
- Première utilisation : le téléchargement du modèle peut prendre du temps
- Vérifiez votre connexion internet

**"Clé API Stability AI non configurée"**
- Définissez la variable d'environnement `STABILITY_API_KEY`
- Vérifiez que votre clé API est valide

**"Timeout lors de la génération d'image"**
- Vérifiez votre connexion internet
- Les prompts très longs peuvent prendre plus de temps
