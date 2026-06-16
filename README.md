# Ultimate Adapters - Hackathon Submission

The "Ultimate Adapters" is a Python Flask web application designed to streamline Alteryx workflow management within Databricks.

## How to Run the Application

This application runs locally. Please follow these steps to test it:

**1. Prerequisites:**
*   Python 3.7+ installed.
*   A Databricks workspace with Unity Catalog enabled.

**2. Clone the Repository:**
```bash
git clone <your-github-repo-url>
cd <your-repo-name>
```

**3. Install Dependencies:**
This project uses a few Python libraries. Install them using pip:
```bash
pip install Flask python-dotenv databricks-sdk
```

**4. Create the Environment File:**
You must create a file named `.env` in the root of the project folder. This file holds the secret token needed to connect to Databricks. The file should contain exactly one line:
```
DATABRICKS_ACCESS_TOKEN="your_databricks_personal_access_token"
```
*(Replace `your_databricks_personal_access_token` with your actual token).*

**5. Run the Application:**
Execute the following command in your terminal:
```bash
python app_web.py
```
This will start the local web server.

**6. Access the Website:**
Open your web browser and navigate to:
**http://127.0.0.1:5000**

You can now test the full application!
