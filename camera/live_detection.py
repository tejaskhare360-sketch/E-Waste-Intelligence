import cv2
import sys
import time
import requests
import numpy as np
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from ai.predict import model, class_names

STREAM_URL = input(
    "Enter your phone's IP Webcam URL: "
).strip()

API_URL = "http://127.0.0.1:5001/api/sort"

CONFIDENCE_THRESHOLD = 70.0
REQUIRED_STABLE_PREDICTIONS = 3
INFERENCE_INTERVAL = 0.5

# Connect camera
cap = cv2.VideoCapture(STREAM_URL)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

if not cap.isOpened():
    print("Camera connection failed!")
    sys.exit(1)

print("Camera connected!")
print("Automatic detection enabled.")
print("Keep the camera view empty initially.")
print("Press Q to quit.")

# Establish empty background
success, baseline_frame = cap.read()

if not success:
    print("Could not capture background reference.")
    cap.release()
    sys.exit(1)

baseline_gray = cv2.cvtColor(baseline_frame, cv2.COLOR_BGR2GRAY)

last_prediction_time = 0
stable_category = None
stable_count = 0

object_detected = False
event_recorded = False
empty_since = None

category = "Waiting..."
confidence = 0.0
status = "Waiting for object"


def object_is_present(frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    height, width = gray.shape

    # Focus on the central camera area
    y1, y2 = int(height * 0.15), int(height * 0.85)
    x1, x2 = int(width * 0.15), int(width * 0.85)

    current_roi = gray[y1:y2, x1:x2]
    baseline_roi = baseline_gray[y1:y2, x1:x2]

    difference = cv2.absdiff(current_roi, baseline_roi)

    _, changed = cv2.threshold(
        difference, 25, 255, cv2.THRESH_BINARY
    )

    changed_ratio = np.count_nonzero(changed) / changed.size

    return changed_ratio > 0.025


def predict(frame):
    resized = cv2.resize(frame, (224, 224))
    image = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)

    image_array = image.astype("float32").reshape(1, 224, 224, 3)

    predictions = model.predict(image_array, verbose=0)[0]

    index = int(np.argmax(predictions))

    return class_names[index], float(predictions[index]) * 100


def record_event(category, confidence):
    try:
        response = requests.post(
            API_URL,
            json={
                "category": category,
                "confidence": confidence
            },
            timeout=5
        )

        if response.status_code == 201:
            print(
                f"SUCCESS: {category} recorded "
                f"({confidence:.1f}%)",
                flush=True
            )
            return True

        print("Backend error:", response.text)
        return False

    except requests.RequestException as error:
        print("Backend connection failed:", error)
        return False


while True:
    success, frame = cap.read()

    if not success:
        print("Camera stream interrupted.")
        break

    current_time = time.time()
    present = object_is_present(frame)

    if present:
        empty_since = None

        if not object_detected:
            print("Object detected. Analysing...")
            object_detected = True
            event_recorded = False
            stable_category = None
            stable_count = 0

        if not event_recorded:
            if current_time - last_prediction_time >= INFERENCE_INTERVAL:

                category, confidence = predict(frame)

                if confidence >= CONFIDENCE_THRESHOLD:

                    if category == stable_category:
                        stable_count += 1
                    else:
                        stable_category = category
                        stable_count = 1

                    status = (
                        f"Confirming {category}: "
                        f"{stable_count}/{REQUIRED_STABLE_PREDICTIONS}"
                    )

                    print(
                        f"Detected: {category} | "
                        f"Confidence: {confidence:.1f}% | "
                        f"Stable: {stable_count}/"
                        f"{REQUIRED_STABLE_PREDICTIONS}",
                        flush=True
                    )

                    if stable_count >= REQUIRED_STABLE_PREDICTIONS:
                        if record_event(category, confidence):
                            event_recorded = True
                            status = f"Recorded: {category}"
                        else:
                            status = "Backend error"

                else:
                    stable_category = None
                    stable_count = 0
                    status = f"Low confidence: {confidence:.1f}%"

                last_prediction_time = current_time

    else:
        if object_detected:
            if empty_since is None:
                empty_since = current_time

            elif current_time - empty_since >= 1.5:
                print("Object removed. Ready for next item.")

                object_detected = False
                event_recorded = False
                stable_category = None
                stable_count = 0

                category = "Waiting..."
                confidence = 0.0
                status = "Waiting for object"

    # Display status
    cv2.putText(
        frame,
        f"{category}: {confidence:.1f}%",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2
    )

    cv2.putText(
        frame,
        status,
        (20, 80),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2
    )

    cv2.imshow("E-Waste Intelligence - Automatic Detection", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()

print("Camera stopped.")