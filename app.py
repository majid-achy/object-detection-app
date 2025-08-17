import os
from flask import Flask, render_template, request, url_for, send_from_directory
from werkzeug.utils import secure_filename
from ultralytics import YOLO
import cv2
import numpy as np
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)

app = Flask(__name__)

# Define constants
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

# Load the trained YOLOv8 model
try:
    model = YOLO("model/best.pt")
    logging.info("Model loaded successfully.")
except Exception as e:
    logging.error(f"Error loading model: {e}")
    model = None

def allowed_file(filename):
    """Checks if the file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Renders the main upload page."""
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    """Handles image upload and object detection."""
    if model is None:
        return "Model not loaded. Please check the logs.", 500
        
    # Check if a file was uploaded
    if 'file' not in request.files:
        return render_template('index.html', error="No file part in the request.")

    file = request.files['file']
    if file.filename == '':
        return render_template('index.html', error="No selected file.")

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        # Save the original file
        file.save(filepath)

        # Perform object detection
        try:
            results = model.predict(source=filepath, save=True, project=UPLOAD_FOLDER, name='runs', exist_ok=True)
            
            # The ultralytics save function creates a new directory. Find the path to the annotated image.
            # The path will be something like static/uploads/runs/predict/image.jpg
            annotated_image_path = os.path.join(UPLOAD_FOLDER, 'runs', 'predict', os.path.basename(filepath))
            
            # Use url_for to generate the URL for the images
            original_url = url_for('static', filename=f'uploads/{filename}')
            result_url = url_for('static', filename=f'uploads/runs/predict/{filename}')

            return render_template('result.html', original_image=original_url, result_image=result_url)
        except Exception as e:
            logging.error(f"Error during prediction: {e}")
            return render_template('index.html', error="An error occurred during prediction.")

    return render_template('index.html', error="Invalid file type.")

if __name__ == '__main__':
    # Ensure the upload directory exists
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    
    # Run the Flask app
    app.run(debug=True, host='0.0.0.0', port=5000)