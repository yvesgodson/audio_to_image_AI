import os
import uuid
import subprocess
import tempfile
from pathlib import Path
from flask import Flask, request, jsonify, render_template, send_file
from werkzeug.utils import secure_filename
import whisper #
import requests
import base64
from datetime import datetime
import logging

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = 'sk-yd9SqyuzKzjD3GBfSkMpTDJFXBMG36Ds99KHz0Q2desMHDDa'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['GENERATED_IMAGES_FOLDER'] = 'generated_images'

# Clé API Stability AI (à configurer dans vos variables d'environnement)
STABILITY_API_KEY = 'sk-yd9SqyuzKzjD3GBfSkMpTDJFXBMG36Ds99KHz0Q2desMHDDa'
if not STABILITY_API_KEY:
    logger.error("STABILITY_API_KEY n'est pas définie dans les variables d'environnement")

# Formats audio supportés
ALLOWED_EXTENSIONS = {'wav', 'mp3', 'm4a', 'ogg', 'flac', 'aac', 'wma'}

# Initialisation de Whisper
logger.info("Chargement du modèle Whisper...")
try:
    whisper_model = whisper.load_model("base")  # Vous pouvez utiliser "small", "medium", "large" selon vos besoins
    logger.info("Modèle Whisper chargé avec succès")
except Exception as e:
    logger.error(f"Erreur lors du chargement de Whisper: {e}")
    whisper_model = None

# Créer les dossiers nécessaires
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['GENERATED_IMAGES_FOLDER'], exist_ok=True)
os.makedirs('static', exist_ok=True)

def allowed_file(filename):
    """Vérifier si le fichier a une extension autorisée"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def convert_audio_to_wav(input_path, output_path):
    """Convertir un fichier audio en WAV en utilisant FFmpeg"""
    try:
        command = [
            'ffmpeg',
            '-i', input_path,
            '-acodec', 'pcm_s16le',
            '-ar', '16000',  
            '-ac', '1', 
            '-y',            
            output_path
        ]
        
        result = subprocess.run(command, capture_output=True, text=True, timeout=60)
        
        if result.returncode != 0:
            logger.error(f"Erreur FFmpeg: {result.stderr}")
            return False
        
        return True
    except subprocess.TimeoutExpired:
        logger.error("Timeout lors de la conversion audio")
        return False
    except FileNotFoundError:
        logger.error("FFmpeg non trouvé. Assurez-vous qu'il est installé et dans le PATH")
        return False
    except Exception as e:
        logger.error(f"Erreur lors de la conversion audio: {e}")
        return False

def transcribe_audio_file(audio_path):
    """Transcrire un fichier audio avec Whisper"""
    if not whisper_model:
        raise Exception("Modèle Whisper non disponible")
    
    try:
        # Créer un fichier temporaire WAV
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_wav:
            temp_wav_path = temp_wav.name
        
        # Convertir en WAV si nécessaire
        if not audio_path.lower().endswith('.wav'):
            if not convert_audio_to_wav(audio_path, temp_wav_path):
                raise Exception("Erreur lors de la conversion audio")
            transcribe_path = temp_wav_path
        else:
            transcribe_path = audio_path
        
        # Transcrire avec Whisper
        logger.info(f"Transcription du fichier: {transcribe_path}")
        result = whisper_model.transcribe(transcribe_path, language='fr')
        
        # Nettoyer le fichier temporaire
        if os.path.exists(temp_wav_path):
            os.unlink(temp_wav_path)
        
        transcription = result['text'].strip()
        logger.info(f"Transcription réussie: {transcription[:100]}...")
        
        return transcription
    
    except Exception as e:
        # Nettoyer le fichier temporaire en cas d'erreur
        if 'temp_wav_path' in locals() and os.path.exists(temp_wav_path):
            os.unlink(temp_wav_path)
        logger.error(f"Erreur lors de la transcription: {e}")
        raise

def generate_image_from_text(text, output_path):
    """Générer une image à partir de texte avec l'API Stability AI"""
    if not STABILITY_API_KEY:
        raise Exception("Clé API Stability AI non configurée")
    
    try:
        url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
        
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {STABILITY_API_KEY}"
        }
          
        enhanced_prompt = f"High quality, detailed, artistic representation of: {text}"
        
        payload = {
            "text_prompts": [
                {
                    "text": enhanced_prompt,
                    "weight": 1
                }
            ],
            "cfg_scale": 7,
            "height": 1024,
            "width": 1024,
            "samples": 1,
            "steps": 30,
            "style_preset": "photographic"
        }
        
        logger.info(f"Génération d'image pour: {text[:100]}...")
        
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        
        if response.status_code != 200:
            error_msg = f"Erreur API Stability: {response.status_code}"
            if response.text:
                error_msg += f" - {response.text}"
            logger.error(error_msg)
            raise Exception(error_msg)
        
        data = response.json()
        
        # Sauvegarder l'image
        if "artifacts" in data and len(data["artifacts"]) > 0:
            image_data = data["artifacts"][0]["base64"]
            
            with open(output_path, "wb") as f:
                f.write(base64.b64decode(image_data))
            
            logger.info(f"Image générée et sauvegardée: {output_path}")
            return True
        else:
            raise Exception("Aucune image générée par l'API")
    
    except requests.exceptions.Timeout:
        logger.error("Timeout lors de la génération d'image")
        raise Exception("Timeout lors de la génération d'image")
    except requests.exceptions.RequestException as e:
        logger.error(f"Erreur de requête API: {e}")
        raise Exception(f"Erreur de connexion à l'API: {e}")
    except Exception as e:
        logger.error(f"Erreur lors de la génération d'image: {e}")
        raise

@app.route('/')
def index():
    """Page d'accueil"""
    return render_template('index.html')

@app.route('/transcribe', methods=['POST'])
def transcribe():
    """Endpoint pour transcrire l'audio"""
    try:
        if 'audio' not in request.files:
            return jsonify({'error': 'Aucun fichier audio fourni'}), 400
        
        file = request.files['audio']
        
        if file.filename == '':
            return jsonify({'error': 'Aucun fichier sélectionné'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Format de fichier non supporté'}), 400
        
        # Sauvegarder le fichier temporairement
        filename = secure_filename(f"{uuid.uuid4()}_{file.filename}")
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        try:
            # Transcrire l'audio
            transcription = transcribe_audio_file(filepath)
            
            if not transcription:
                return jsonify({'error': 'Aucune transcription obtenue'}), 400
            
            return jsonify({
                'transcription': transcription,
                'status': 'success'
            })
        
        finally:
            # Nettoyer le fichier temporaire
            if os.path.exists(filepath):
                os.unlink(filepath)
    
    except Exception as e:
        logger.error(f"Erreur lors de la transcription: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/generate-image', methods=['POST'])
def generate_image():
    """Endpoint pour générer une image à partir du texte"""
    try:
        data = request.get_json()
        
        if not data or 'text' not in data:
            return jsonify({'error': 'Texte manquant'}), 400
        
        text = data['text'].strip()
        
        if not text:
            return jsonify({'error': 'Texte vide'}), 400
        
        # Générer un nom de fichier unique
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        image_filename = f"generated_{timestamp}_{uuid.uuid4().hex[:8]}.png"
        image_path = os.path.join(app.config['GENERATED_IMAGES_FOLDER'], image_filename)
        
        # Générer l'image
        generate_image_from_text(text, image_path)
        
        # Retourner l'URL de l'image
        image_url = f"/image/{image_filename}"
        
        return jsonify({
            'image_url': image_url,
            'status': 'success'
        })
    
    except Exception as e:
        logger.error(f"Erreur lors de la génération d'image: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/image/<filename>')
def serve_image(filename):
    """Servir les images générées"""
    try:
        return send_file(
            os.path.join(app.config['GENERATED_IMAGES_FOLDER'], filename),
            as_attachment=False
        )
    except FileNotFoundError:
        return jsonify({'error': 'Image non trouvée'}), 404

@app.errorhandler(413)
def too_large(e):
    return jsonify({'error': 'Fichier trop volumineux (max 50MB)'}), 413

@app.errorhandler(500)
def internal_error(e):
    logger.error(f"Erreur interne du serveur: {e}")
    return jsonify({'error': 'Erreur interne du serveur'}), 500

if __name__ == '__main__':
    # Vérifier les dépendances
    dependencies_ok = True
    
    # Vérifier FFmpeg
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        logger.info("FFmpeg disponible")
    except (subprocess.CalledProcessError, FileNotFoundError):
        logger.error("FFmpeg non disponible. Veuillez l'installer.")
        dependencies_ok = False
    
    # Vérifier Whisper
    if not whisper_model:
        dependencies_ok = False
    
    # Vérifier la clé API
    if not STABILITY_API_KEY:
        logger.warning("Clé API Stability AI non configurée. Définissez STABILITY_API_KEY.")
        dependencies_ok = False
    
    if not dependencies_ok:
        logger.error("Des dépendances sont manquantes. Veuillez les installer avant de démarrer.")
        exit(1)
    
    logger.info("Démarrage du serveur Flask...")
    app.run(debug=True, host='0.0.0.0', port=5000)