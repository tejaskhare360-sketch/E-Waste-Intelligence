# ♻️ E-Waste Intelligence

### AI-Powered E-Waste Detection, Classification and Smart Sorting System

E-Waste Intelligence is an AI-powered e-waste management system designed to identify electronic waste, classify it into categories, and support automated sorting and inventory management.

The project combines computer vision, deep learning, Python-based backend services, and a web dashboard to create an integrated e-waste management solution.

---

## 🎯 Project Objectives

- Detect electronic waste using a camera.
- Classify e-waste using a trained deep learning model.
- Identify the appropriate sorting destination.
- Integrate with ESP32-based sorting hardware.
- Maintain real-time inventory records.
- Provide an administrative dashboard for monitoring sorting activity.

## 🏗️ System Architecture

```text
        E-WASTE ITEM
             |
             ▼
       ANDROID CAMERA
        (IP Webcam)
             |
             ▼
      PYTHON + OPENCV
       Image Capture
             |
             ▼
       AI CLASSIFICATION
        (MobileNetV2)
             |
             ▼
       PREDICTED CATEGORY
             |
             ▼
       PYTHON BACKEND
           (Flask)
             |
       ┌─────┴─────┐
       ▼           ▼
  SORTING       DATABASE
  SYSTEM         (SQLite)
       |           |
       ▼           ▼
    ESP32       INVENTORY
   INTEGRATION   RECORDS
                   |
                   ▼
             ADMIN DASHBOARD
                (React)
```

*The sorting mechanism currently operates in simulation mode while physical ESP32 integration is under development.*

## 🧠 AI Model

The classification system uses **MobileNetV2**, a convolutional neural network architecture with pretrained ImageNet weights and a custom seven-class classification layer.

### Supported Categories

| Category | Description |
|---|---|
| Battery | Electronic batteries |
| Cable | Electronic cables and wires |
| Keyboard | Computer keyboards |
| Laptop | Laptop devices |
| Mobile | Mobile phones |
| Mouse | Computer mice |
| PCB | Printed circuit boards |

### Dataset

The model was trained using the E-Tadweer Image Dataset (ETID).

- Total images: 6,269
- Training: 70%
- Validation: 15%
- Testing: 15%
- Input image size: 224 × 224 pixels

### Model Performance

| Metric | Result |
|---|---:|
| Training Accuracy | 98.61% |
| Validation Accuracy | 97.55% |
| Test Accuracy | 97.68% |

These results represent performance on the dataset's held-out test set. Real-world performance may vary with lighting, camera quality, object positioning, and unfamiliar objects.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| AI Framework | TensorFlow / Keras |
| Computer Vision | OpenCV |
| Model Architecture | MobileNetV2 |
| Backend | Flask |
| API Communication | REST API |
| Database | SQLite |
| Frontend | React.js |
| Build Tool | Vite |
| Hardware Controller | ESP32 |
| Camera | Android IP Webcam |

## 📁 Project Structure

```text
E-Waste-Intelligence/
│
├── ai/
│   ├── e_waste_model.keras
│   ├── class_names.json
│   └── predict.py
│
├── backend/
│   ├── app.py
│   ├── database.py
│   └── sorting.py
│
├── camera/
│   ├── camera_test.py
│   ├── live_detection.py
│   └── captures/
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
│
├── esp32/
│
├── dataset/
│
├── tests/
│
├── requirements.txt
└── README.md
```

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.11 (recommended for the Windows setup)
- Node.js and npm
- Git
- Android smartphone
- ESP32 hardware for physical sorting integration

### 1. Clone the Repository

```bash
git clone https://github.com/tejaskhare360-sketch/E-Waste-Intelligence.git
```

```bash
cd E-Waste-Intelligence
```

### 2. Create a Python Virtual Environment

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

**Windows:**

```powershell
py -3.11 -m venv venv
venv\Scripts\activate
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the Camera

1. Install IP Webcam on an Android smartphone.
2. Connect the smartphone and computer to the same Wi-Fi network.
3. Start the IP Webcam server.
4. Note the camera streaming URL.

The application uses the following stream format:

```text
http://PHONE_IP:8080/video
```

### 5. Start the Backend

Open a terminal in the project root:

```bash
python backend/app.py
```

The backend runs at:

```text
http://127.0.0.1:5001
```

### 6. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local Vite URL displayed in the terminal, usually:

```text
http://localhost:5173
```

### 7. Run AI Classification

From the project root:

```bash
python ai/predict.py camera/captures/test_image.jpg
```

### 8. Run Live Camera Detection

From the project root:

```bash
python camera/live_detection.py
```

Enter the Android phone's IP Webcam URL when prompted.

Keep the backend running in a separate terminal.

## 🔌 Backend API

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | Backend information |
| `/api/status` | GET | Server status |
| `/api/inventory` | GET | Retrieve inventory |
| `/api/sort` | POST | Record a sorting event |
| `/api/history` | GET | Retrieve sorting history |

Example sorting request:

```json
{
  "category": "PCB",
  "confidence": 98.5
}
```

## 🔬 Current Development Status

| Component | Status |
|---|---|
| Dataset preparation | Completed |
| AI model training | Completed |
| Model evaluation | Completed |
| Local AI prediction | Working |
| Live camera integration | Working |
| Flask backend | Working |
| SQLite inventory | Working |
| Sorting simulation | Working |
| React admin dashboard | Implemented |
| ESP32 hardware integration | In development |
| Physical automated sorting | Pending integration |
| Customer-facing marketplace | Planned |

## ⚠️ Current Limitations

- AI predictions are limited to the seven trained categories.
- Dataset accuracy does not guarantee equivalent real-world accuracy.
- Sorting is currently simulated in the software backend.
- Physical sorting requires ESP32 hardware integration.
- The model classifies visible e-waste categories, not the precise chemical or material composition of an object.

## 🚀 Future Scope

- Complete ESP32-based automated sorting.
- Sensor-based object detection and conveyor control.
- Automated inventory synchronization.
- Customer-facing e-waste marketplace.
- Product listings, shopping cart, and order management.
- Improved model generalization using additional real-world images.
- Deployment for demonstration and wider accessibility.

## 👨‍💻 Project Repository

**GitHub:** https://github.com/tejaskhare360-sketch/E-Waste-Intelligence

## 📜 License

This project is currently developed for academic and educational purposes.