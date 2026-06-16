import os
import io
import getpass
from flask import Flask, render_template, request, jsonify
from databricks.sdk import WorkspaceClient
from dotenv import load_dotenv

# --- CONFIGURATION ---
load_dotenv()
raw_token = os.getenv("DATABRICKS_ACCESS_TOKEN")
ACCESS_TOKEN = raw_token.strip("\"' ") if raw_token else None
ALLOWED_WORKFLOW_EXTENSIONS = {'.yxmd', '.xml', '.yxwz'}
ALLOWED_INPUT_EXTENSIONS = {'.xlsx', '.csv', '.txt'}

app = Flask(__name__, static_folder='assets')

# --- HELPER FUNCTION ---
def is_allowed(filename, allowed_extensions):
    return os.path.splitext(filename)[1].lower() in allowed_extensions

# --- MAIN & API ROUTES ---
@app.route('/')
def home():
    username = getpass.getuser()
    return render_template('index.html', username=username)

@app.route('/api/processes', methods=['GET'])
def get_processes():
    if not ACCESS_TOKEN: return jsonify({"processes": [], "error": "No token found."}), 500
    
    catalog, schema, volume = "auddevdatabrickscatalogpoc01", "saket_poc", "adapters"
    path = f"/Volumes/{catalog}/{schema}/{volume}/memory/"
    db_host = "https://adb-1567235398671990.10.azuredatabricks.net"

    try:
        w = WorkspaceClient(host=db_host, token=ACCESS_TOKEN)
        items = w.files.list_directory_contents(path)
        processes = [item.path.rstrip('/').split('/')[-1] for item in items]
        return jsonify({"processes": processes})
    except Exception as e:
        return jsonify({"processes": [], "error": str(e)})

@app.route('/api/routines', methods=['GET'])
def get_routines():
    if not ACCESS_TOKEN: return jsonify({"routines": [], "error": "No token found."}), 500
    process = request.args.get('process')
    if not process: return jsonify({"routines": [], "error": "No process provided"}), 400

    catalog, schema, volume = "auddevdatabrickscatalogpoc01", "saket_poc", "adapters"
    path = f"/Volumes/{catalog}/{schema}/{volume}/memory/{process}/"
    db_host = "https://adb-1567235398671990.10.azuredatabricks.net"

    try:
        w = WorkspaceClient(host=db_host, token=ACCESS_TOKEN)
        items = w.files.list_directory_contents(path)
        routines = [{"display_name": os.path.splitext(item.path.split('/')[-1])[0], "full_name": item.path.split('/')[-1]} for item in items]
        return jsonify({"routines": routines})
    except Exception as e:
        return jsonify({"routines": [], "error": str(e)})

# --- UPDATED & SPLIT UPLOAD ENDPOINTS ---
@app.route('/upload/workflow', methods=['POST'])
def upload_workflow():
    if not ACCESS_TOKEN: return jsonify({"status": "error", "message": "Access Token not found."}), 500

    # Get file and metadata from form
    uploaded_file = request.files.get('file')
    new_routine_name = request.form.get('new_routine_name', '').strip()

    if not uploaded_file or uploaded_file.filename == '':
        return jsonify({"status": "error", "message": "No file selected."}), 400

    # 1. HARD LOCK: Validate file extension
    original_filename = uploaded_file.filename
    ext = os.path.splitext(original_filename)[1].lower()
    if not is_allowed(original_filename, ALLOWED_WORKFLOW_EXTENSIONS):
        return jsonify({"status": "error", "message": f"Invalid file type. Allowed workflow types are: {', '.join(ALLOWED_WORKFLOW_EXTENSIONS)}"}), 400

    # 2. RENAMING LOGIC: Determine the final filename
    final_filename = new_routine_name + ext if new_routine_name else original_filename
    
    # Get other config from form
    hostname = request.form.get('hostname')
    catalog = request.form.get('catalog')
    schema = request.form.get('schema')
    volume = request.form.get('volume')
    username = getpass.getuser()

    try:
        db_host = f"https://{hostname.replace('https://', '').rstrip('/')}"
        volume_path = f"/Volumes/{catalog}/{schema}/{volume}/io/{username.strip().lower()}/input/{final_filename}"
        
        file_bytes = uploaded_file.read()
        file_stream = io.BytesIO(file_bytes)

        w = WorkspaceClient(host=db_host, token=ACCESS_TOKEN)
        w.files.upload(file_path=volume_path, contents=file_stream, overwrite=True)

        return jsonify({"status": "success", "message": f"Workflow '{final_filename}' uploaded successfully."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/upload/input', methods=['POST'])
def upload_input_file():
    if not ACCESS_TOKEN: return jsonify({"status": "error", "message": "Access Token not found."}), 500

    uploaded_file = request.files.get('file')
    if not uploaded_file or uploaded_file.filename == '':
        return jsonify({"status": "error", "message": "No file selected."}), 400
        
    # 1. HARD LOCK: Validate file extension for input files
    if not is_allowed(uploaded_file.filename, ALLOWED_INPUT_EXTENSIONS):
        return jsonify({"status": "error", "message": f"Invalid file type. Allowed input types are: {', '.join(ALLOWED_INPUT_EXTENSIONS)}"}), 400
        
    hostname = request.form.get('hostname')
    catalog = request.form.get('catalog')
    schema = request.form.get('schema')
    volume = request.form.get('volume')
    username = getpass.getuser()

    try:
        db_host = f"https://{hostname.replace('https://', '').rstrip('/')}"
        volume_path = f"/Volumes/{catalog}/{schema}/{volume}/io/{username.strip().lower()}/input/{uploaded_file.filename}"
        
        file_bytes = uploaded_file.read()
        file_stream = io.BytesIO(file_bytes)

        w = WorkspaceClient(host=db_host, token=ACCESS_TOKEN)
        w.files.upload(file_path=volume_path, contents=file_stream, overwrite=True)

        return jsonify({"status": "success", "message": f"Input file '{uploaded_file.filename}' uploaded."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
