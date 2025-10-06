import os
import sys
from flask import Flask, send_from_directory, jsonify, request
from werkzeug.utils import secure_filename
from src.models.user import db
from src.routes.user import user_bp
from src.processa_estoque import processar_planilhas

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = 'asdf#FGSgvasgf$5$WGT'
app.config['UPLOAD_FOLDER'] = '/home/ubuntu/upload_temp'

# Ensure the upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

app.register_blueprint(user_bp, url_prefix='/api')

app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(os.path.dirname(__file__), 'database', 'app.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
with app.app_context():
    db.init_app(app)
    db.create_all()

@app.route('/upload', methods=['POST'])
def upload_files():
    if 'file_padrao' not in request.files or \
       'file_3ce' not in request.files or \
       'file_2sp' not in request.files or \
       'file_1sc' not in request.files:
        return jsonify({"status": "error", "message": "Todos os arquivos são obrigatórios."}), 400

    file_padrao = request.files['file_padrao']
    file_3ce = request.files['file_3ce']
    file_2sp = request.files['file_2sp']
    file_1sc = request.files['file_1sc']

    if file_padrao.filename == '' or \
       file_3ce.filename == '' or \
       file_2sp.filename == '' or \
       file_1sc.filename == '':
        return jsonify({"status": "error", "message": "Nenhum arquivo selecionado."}), 400

    try:
        filename_padrao = secure_filename(file_padrao.filename)
        filename_3ce = secure_filename(file_3ce.filename)
        filename_2sp = secure_filename(file_2sp.filename)
        filename_1sc = secure_filename(file_1sc.filename)

        path_padrao = os.path.join(app.config['UPLOAD_FOLDER'], filename_padrao)
        path_3ce = os.path.join(app.config['UPLOAD_FOLDER'], filename_3ce)
        path_2sp = os.path.join(app.config['UPLOAD_FOLDER'], filename_2sp)
        path_1sc = os.path.join(app.config['UPLOAD_FOLDER'], filename_1sc)

        file_padrao.save(path_padrao)
        file_3ce.save(path_3ce)
        file_2sp.save(path_2sp)
        file_1sc.save(path_1sc)

        # Call the processing function with the paths of the uploaded files
        caminho_saida = "/home/ubuntu/estoque_atualizado.csv"
        processar_planilhas(path_padrao, path_3ce, path_2sp, path_1sc, caminho_saida)

        return jsonify({"status": "success", "message": "Estoque processado com sucesso!", "output_file": caminho_saida}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/download_estoque')
def download_stock():
    try:
        return send_from_directory("/home/ubuntu/", "estoque_atualizado.csv", as_attachment=True)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
            return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

