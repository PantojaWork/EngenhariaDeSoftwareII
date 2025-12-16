pip install Flask moviepy pillow gtts transformers
# Para executar o moviepy, você pode precisar de ffmpeg.
# No Ubuntu: sudo apt install ffmpeg
# No Windows/macOS: Baixe do site oficial do ffmpeg e adicione ao PATH.

import os
from flask import Flask, render_template, request, send_file, redirect, url_for
from moviepy.editor import VideoFileClip
from PIL import Image
from gtts import gTTS
import io
import tempfile
import numpy as np # Necessário para processar frames com PIL

# Importar para Image Captioning
from transformers import pipeline

# Inicializa o pipeline de image captioning (pode demorar um pouco na primeira execução para baixar o modelo)
# Escolhemos um modelo que gera descrições de imagens.
# Pode-se tentar outros modelos como "Salesforce/blip-image-captioning-large" para melhores resultados,
# mas são maiores e exigem mais RAM/GPU.
captioner = pipeline("image-to-text", model="nlpconnect/vit-gpt2-image-captioning")


app = Flask(__name__)
UPLOAD_FOLDER = 'uploads' # Para vídeos
OUTPUT_FOLDER = 'outputs' # Para frames, descrições e áudios
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER

def generate_video_description_and_audio(video_path, frames_to_sample=5):
    """
    Extrai frames de um vídeo, gera descrições para eles e as converte em áudio.
    """
    video_description_text = []
    
    try:
        clip = VideoFileClip(video_path)
        duration = clip.duration
        
        # Amostra frames uniformemente ao longo do vídeo
        sampling_interval = duration / (frames_to_sample + 1)
        
        for i in range(frames_to_sample):
            time_in_seconds = sampling_interval * (i + 1)
            frame = clip.get_frame(time_in_seconds)
            
            # Converte o frame (array numpy) para imagem PIL
            img_pil = Image.fromarray(frame)
            
            # Gera a descrição da imagem
            # O captioner retorna uma lista de dicionários, pegamos o 'generated_text' do primeiro
            caption_result = captioner(img_pil)
            frame_description = caption_result[0]['generated_text'] if caption_result else "Não foi possível descrever este frame."
            
            video_description_text.append(f"No tempo {int(time_in_seconds)}s: {frame_description}.")

        full_description = " ".join(video_description_text)
        
        # 2. Conversão de Texto para Fala (TTS)
        tts = gTTS(text=full_description, lang='pt', slow=False)
        
        # Salva o áudio em um objeto BytesIO em memória
        audio_fp = io.BytesIO()
        tts.write_to_fp(audio_fp)
        audio_fp.seek(0)
        
        clip.close() # Libera o recurso do vídeo
        return full_description, audio_fp

    except Exception as e:
        print(f"Erro no processamento do vídeo: {e}")
        return f"Erro ao processar o vídeo: {e}", None

@app.route('/', methods=['GET', 'POST'])
def upload_video():
    description = None
    audio_filename = None
    
    if request.method == 'POST':
        if 'file' not in request.files:
            return render_template('video_index.html', error='Nenhum arquivo enviado.')
        
        file = request.files['file']
        
        if file.filename == '':
            return render_template('video_index.html', error='Nenhum arquivo selecionado.')
            
        if file:
            # Salva o arquivo de vídeo temporariamente
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
            file.save(filepath)
            
            # Processa o vídeo para gerar a descrição e o áudio
            description, audio_fp = generate_video_description_and_audio(filepath, frames_to_sample=5) # Ajuste frames_to_sample para vídeos mais longos
            
            # Se o áudio foi gerado, salva-o temporariamente para servir na web
            if audio_fp:
                audio_filename = 'video_audio_description.mp3'
                audio_path = os.path.join(app.config['OUTPUT_FOLDER'], audio_filename)
                with open(audio_path, 'wb') as f:
                    f.write(audio_fp.read())
            
            # Remove o arquivo de vídeo original após o processamento
            os.remove(filepath)

            return render_template('video_index.html', description=description, audio_filename=audio_filename)

    return render_template('video_index.html', description=description)

# Rota para servir o arquivo de áudio temporário
@app.route('/audio/<filename>')
def serve_audio(filename):
    return send_file(os.path.join(app.config['OUTPUT_FOLDER'], filename), mimetype='audio/mp3')

if __name__ == '__main__':
    app.run(debug=True)
