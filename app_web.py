import os
import io
import getpass  # <-- NEW: To auto-detect your Windows username
from flask import Flask, render_template, request, jsonify
from databricks.sdk import WorkspaceClient
from dotenv import load_dotenv

# Load secret token from .env
load_dotenv()
raw_token = os.getenv("DATABRICKS_ACCESS_TOKEN")

# Clean token of any hidden quotes or spaces
ACCESS_TOKEN = raw_token.strip("\"' ") if raw_token else None

app = Flask(__name__)

@app.route('/')
def home():
    # Auto-detect local Windows username and pass it to the browser UI
    username = getpass.getuser()
    return render_template('index.html', username=username)

@app.route('/upload', methods=['POST'])
def upload_to_volume():
    if not ACCESS_TOKEN:
        return jsonify({"status": "error", "message": "Databricks Access Token not found in .env file."}), 500

    # Get connection details from the HTML form
    hostname = request.form.get('hostname')
    catalog = request.form.get('catalog')
    schema = request.form.get('schema')
    volume = request.form.get('volume')
    uploaded_file = request.files.get('file')

    # Automatically fetch the Windows username directly in the backend
    username = getpass.getuser()

    if not uploaded_file or uploaded_file.filename == '':
        return jsonify({"status": "error", "message": "No file selected."}), 400

    try:
        # Clean hostname
        clean_hostname = hostname.replace("https://", "").replace("http://", "").rstrip("/")
        db_host = f"https://{clean_hostname}"
        
        # --- THE DYNAMIC PATH ---
        clean_username = username.strip().lower() 
        volume_path = f"/Volumes/{catalog}/{schema}/{volume}/io/{clean_username}/input/{uploaded_file.filename}"

        # Read bytes and wrap them cleanly
        file_bytes = uploaded_file.read()
        file_stream = io.BytesIO(file_bytes)

        # Initialize Workspace Client
        w = WorkspaceClient(
            host=db_host, 
            token=ACCESS_TOKEN
        )

        # Upload the file stream to the volume
        w.files.upload(
            file_path=volume_path,
            contents=file_stream,
            overwrite=True
        )

        return jsonify({
            "status": "success", 
            "message": f"Successfully uploaded '{uploaded_file.filename}'!",
            "path": volume_path
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
