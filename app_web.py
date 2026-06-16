import os
import io
import getpass
from flask import Flask, render_template, request, jsonify
from databricks.sdk import WorkspaceClient
from dotenv import load_dotenv

# Load secret token from .env
load_dotenv()
raw_token = os.getenv("DATABRICKS_ACCESS_TOKEN")

# Clean token of any hidden quotes or spaces
ACCESS_TOKEN = raw_token.strip("\"' ") if raw_token else None

app = Flask(__name__, static_folder='assets')

@app.route('/')
def home():
    username = getpass.getuser()
    return render_template('index.html', username=username)

# --- NEW: API ROUTE FOR PROCESSES ---
@app.route('/api/processes', methods=['GET'])
def get_processes():
    if not ACCESS_TOKEN:
        return jsonify({"processes": [], "error": "No token found."}), 500

    catalog = "auddevdatabrickscatalogpoc01"
    schema = "saket_poc"
    volume = "adapters"
    # The base path to fetch processes from
    path = f"/Volumes/{catalog}/{schema}/{volume}/memory/"
    
    hostname = "adb-1567235398671990.10.azuredatabricks.net"
    db_host = f"https://{hostname}"

    try:
        w = WorkspaceClient(host=db_host, token=ACCESS_TOKEN)
        items = w.files.list_directory_contents(path)
        
        # Extract folder names
        processes = [item.path.rstrip('/').split('/')[-1] for item in items]
        return jsonify({"processes": processes})
    
    except Exception as e:
        return jsonify({"processes": [], "error": str(e)})

# --- UPDATED: API ROUTE FOR ROUTINES ---
@app.route('/api/routines', methods=['GET'])
def get_routines():
    if not ACCESS_TOKEN:
        return jsonify({"routines": [], "error": "No token found."}), 500
    
    process = request.args.get('process')
    if not process:
        return jsonify({"routines": [], "error": "No process provided"}), 400

    catalog = "auddevdatabrickscatalogpoc01"
    schema = "saket_poc"
    volume = "adapters"
    # Dynamically inject the selected process into the path
    path = f"/Volumes/{catalog}/{schema}/{volume}/memory/{process}/"
    
    hostname = "adb-1567235398671990.10.azuredatabricks.net"
    db_host = f"https://{hostname}"

    try:
        w = WorkspaceClient(host=db_host, token=ACCESS_TOKEN)
        items = w.files.list_directory_contents(path)
        
        # Extract folder names
        routines = [item.path.rstrip('/').split('/')[-1] for item in items]
        return jsonify({"routines": routines})
    
    except Exception as e:
        return jsonify({"routines": [], "error": str(e)})

@app.route('/upload', methods=['POST'])
def upload_to_volume():
    if not ACCESS_TOKEN:
        return jsonify({"status": "error", "message": "Databricks Access Token not found in .env file."}), 500

    hostname = request.form.get('hostname')
    catalog = request.form.get('catalog')
    schema = request.form.get('schema')
    volume = request.form.get('volume')
    
    pattern = request.form.get('pattern')
    process_val = request.form.get('process')
    routine = request.form.get('routine')
    
    uploaded_file = request.files.get('file')
    username = getpass.getuser()

    if not uploaded_file or uploaded_file.filename == '':
        return jsonify({"status": "error", "message": "No file selected."}), 400

    try:
        clean_hostname = hostname.replace("https://", "").replace("http://", "").rstrip("/")
        db_host = f"https://{clean_hostname}"
        
        # Always upload to the user's specific input folder
        clean_username = username.strip().lower() 
        volume_path = f"/Volumes/{catalog}/{schema}/{volume}/io/{clean_username}/input/{uploaded_file.filename}"

        file_bytes = uploaded_file.read()
        file_stream = io.BytesIO(file_bytes)

        w = WorkspaceClient(host=db_host, token=ACCESS_TOKEN)
        w.files.upload(
            file_path=volume_path,
            contents=file_stream,
            overwrite=True
        )

        extra_msg = f" (Pattern: {pattern})"
        if pattern == "Existing":
            extra_msg = f" (Routine: {process_val} > {routine})"

        return jsonify({
            "status": "success", 
            "message": f"Successfully uploaded '{uploaded_file.filename}'! {extra_msg}",
            "path": volume_path
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
