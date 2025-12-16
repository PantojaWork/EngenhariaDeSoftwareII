# Instalar Tesseract OCR no seu sistema operacional (não é um pacote pip)
# Instalar as bibliotecas Python
# pip install Flask pillow pytesseract gTTS

import os
from flask import Flask, render_template, request, send_file
from PIL import Image
import pytesseract
from gtts import gTTS
import io

# Configuração do Flask e pasta de uploads
app = Flask(__name__)
UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Opcional: Se o tesseract não estiver no seu PATH, defina-o aqui:
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def image_to_audio_description(image_path):
    """
    Extrai texto da imagem (via OCR) e o converte em áudio.
    """
    try:
        # 1. Extração de Texto (OCR)
        img = Image.open(image_path)
        # Tenta extrair texto da imagem. Se for uma foto (não documento), a saída pode ser ruim.
        extracted_text = pytesseract.image_to_string(img, lang='por') # 'por' para português

        if not extracted_text.strip():
            # Se o OCR falhar, fornece uma descrição padrão (você pode integrar um modelo de Image Captioning aqui)
            description = "Nenhum texto claro detectado. É necessário um modelo de descrição de imagem mais avançado para esta foto."
        else:
            description = f"Texto extraído da imagem: {extracted_text}"

        # 2. Conversão de Texto para Fala (TTS)
        tts = gTTS(text=description, lang='pt')
        
        # Salva o áudio em um objeto BytesIO em memória
        audio_fp = io.BytesIO()
        tts.write_to_fp(audio_fp)
        audio_fp.seek(0)
        
        return description, audio_fp

    except Exception as e:
        print(f"Erro no processamento: {e}")
        return f"Erro ao processar a imagem: {e}", None

@app.route('/', methods=['GET', 'POST'])
def upload_file():
    description = None
    audio_filename = None
    
    if request.method == 'POST':
        # Verifica se a parte do arquivo está no request
        if 'file' not in request.files:
            return render_template('index.html', error='Nenhum arquivo enviado.')
        
        file = request.files['file']
        
        # Verifica se o nome do arquivo está vazio
        if file.filename == '':
            return render_template('index.html', error='Nenhum arquivo selecionado.')
            
        if file:
            # Salva o arquivo temporariamente
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
            file.save(filepath)
            
            # Processa a imagem para gerar a descrição e o áudio
            description, audio_fp = image_to_audio_description(filepath)
            
            # Se o áudio foi gerado, salva-o temporariamente para servir na web
            if audio_fp:
                audio_filename = 'audio_description.mp3'
                audio_path = os.path.join(app.config['UPLOAD_FOLDER'], audio_filename)
                with open(audio_path, 'wb') as f:
                    f.write(audio_fp.read())
            
            # Remove o arquivo de imagem após o processamento
            os.remove(filepath)

            return render_template('index.html', description=description, audio_filename=audio_filename)

    return render_template('index.html', description=description)

# Rota para servir o arquivo de áudio temporário
@app.route('/audio/<filename>')
def serve_audio(filename):
    return send_file(os.path.join(app.config['UPLOAD_FOLDER'], filename), mimetype='audio/mp3')

if __name__ == '__main__':
    app.run(debug=True)
