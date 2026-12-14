import cv2
import sys
import time
import threading
import requests
import numpy as np

from pathlib import Path

# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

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

CAMERA_RETRY_INTERVAL = 2.0
OBJECT_REMOVAL_DELAY = 1.5

BACKGROUND_ALPHA = 0.02
OBJECT_CHANGE_THRESHOLD = 0.025


# --------------------------------------------------
# SHARED CAMERA STATE
# --------------------------------------------------

latest_frame = None
camera_running = True
camera_connected = False

frame_lock = threading.Lock()

recording_in_progress = False
record_event_recorded = False
record_result = None

record_lock = threading.Lock()


# --------------------------------------------------
# CAMERA CONNECTION THREAD
# --------------------------------------------------

def camera_reader():

    global latest_frame
    global camera_running
    global camera_connected

    cap = None

    while camera_running:

        if cap is None or not cap.isOpened():

            camera_connected = False

            if cap is not None:
                cap.release()

            print("Connecting to camera...", flush=True)

            cap = cv2.VideoCapture(STREAM_URL)

            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            if not cap.isOpened():

                print(
                    "Camera connection failed. Retrying...",
                    flush=True
                )

                cap.release()
                cap = None

                time.sleep(CAMERA_RETRY_INTERVAL)
                continue

            camera_connected = True

            print("Camera connected successfully!", flush=True)

        success, frame = cap.read()

        if success and frame is not None:

            with frame_lock:
                latest_frame = frame.copy()

        else:

            print(
                "Camera stream interrupted. Reconnecting...",
                flush=True
            )

            camera_connected = False

            cap.release()
            cap = None

            time.sleep(CAMERA_RETRY_INTERVAL)

    if cap is not None:
        cap.release()

    camera_connected = False


# --------------------------------------------------
# GET LATEST CAMERA FRAME
# --------------------------------------------------

def get_latest_frame():

    with frame_lock:

        if latest_frame is None:
            return None

        return latest_frame.copy()


# --------------------------------------------------
# OBJECT DETECTION
# --------------------------------------------------

def object_is_present(frame, background_gray):

    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )

    height, width = gray.shape

    y1 = int(height * 0.15)
    y2 = int(height * 0.85)

    x1 = int(width * 0.15)
    x2 = int(width * 0.85)

    current_roi = gray[y1:y2, x1:x2]

    background_roi = background_gray[y1:y2, x1:x2]

    difference = cv2.absdiff(
        current_roi,
        background_roi
    )

    _, changed = cv2.threshold(
        difference,
        25,
        255,
        cv2.THRESH_BINARY
    )

    changed_ratio = (
        np.count_nonzero(changed) / changed.size
    )

    return changed_ratio > OBJECT_CHANGE_THRESHOLD, gray


# --------------------------------------------------
# AI PREDICTION
# --------------------------------------------------

def predict(frame):

    resized = cv2.resize(
        frame,
        (224, 224)
    )

    image = cv2.cvtColor(
        resized,
        cv2.COLOR_BGR2RGB
    )

    image_array = image.astype(
        "float32"
    ).reshape(
        1, 224, 224, 3
    )

    predictions = model.predict(
        image_array,
        verbose=0
    )[0]

    index = int(np.argmax(predictions))

    category = class_names[index]

    confidence = float(
        predictions[index]
    ) * 100

    return category, confidence


# --------------------------------------------------
# BACKEND REQUEST THREAD
# --------------------------------------------------

def record_event(category, confidence):

    global recording_in_progress
    global record_event_recorded
    global record_result

    success = False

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

            success = True

        else:

            print(
                "Backend error:",
                response.text,
                flush=True
            )

    except requests.RequestException as error:

        print(
            "Backend connection failed:",
            error,
            flush=True
        )

    finally:

        with record_lock:

            record_event_recorded = success

            recording_in_progress = False

            record_result = (
                f"Recorded: {category}"
                if success
                else "Backend error - retry available"
            )


# --------------------------------------------------
# START CAMERA
# --------------------------------------------------

print("\nStarting E-Waste Intelligence camera...")

camera_thread = threading.Thread(
    target=camera_reader,
    daemon=True
)

camera_thread.start()

print("Waiting for camera connection...")

while not camera_connected:

    time.sleep(0.2)

    if not camera_running:
        sys.exit(1)


print("\nCamera system ready!")
print("Keep the camera view empty initially.")
print("Press Q to quit.\n")


# --------------------------------------------------
# INITIAL BACKGROUND CAPTURE
# --------------------------------------------------

baseline_frame = None

while baseline_frame is None:

    baseline_frame = get_latest_frame()

    time.sleep(0.1)

baseline_gray = cv2.cvtColor(
    baseline_frame,
    cv2.COLOR_BGR2GRAY
)


# --------------------------------------------------
# DETECTION STATE
# --------------------------------------------------

last_prediction_time = 0

stable_category = None
stable_count = 0

object_detected = False
empty_since = None

category = "Waiting..."
confidence = 0.0

status = "Waiting for object"


# --------------------------------------------------
# MAIN CAMERA LOOP
# --------------------------------------------------

try:

    while True:

        frame = get_latest_frame()

        if frame is None:

            status = "Waiting for camera..."

            time.sleep(0.05)
            continue

        if not camera_connected:

            status = "Reconnecting camera..."

        else:

            current_time = time.time()

            present, current_gray = object_is_present(
                frame,
                baseline_gray
            )

            # --------------------------------------
            # OBJECT PRESENT
            # --------------------------------------

            if present:

                empty_since = None

                if not object_detected:

                    print(
                        "\nObject detected. Analysing...",
                        flush=True
                    )

                    object_detected = True

                    stable_category = None
                    stable_count = 0

                    with record_lock:

                        record_event_recorded = False
                        recording_in_progress = False
                        record_result = None

                with record_lock:

                    already_recorded = record_event_recorded
                    currently_recording = recording_in_progress

                    if record_result is not None:
                        status = record_result

                if not already_recorded and not currently_recording:

                    if (
                        current_time - last_prediction_time
                        >= INFERENCE_INTERVAL
                    ):

                        category, confidence = predict(frame)

                        last_prediction_time = current_time

                        if confidence >= CONFIDENCE_THRESHOLD:

                            if category == stable_category:

                                stable_count += 1

                            else:

                                stable_category = category
                                stable_count = 1

                            status = (
                                f"Confirming {category}: "
                                f"{stable_count}/"
                                f"{REQUIRED_STABLE_PREDICTIONS}"
                            )

                            print(
                                f"Detected: {category} | "
                                f"Confidence: {confidence:.1f}% | "
                                f"Stable: {stable_count}/"
                                f"{REQUIRED_STABLE_PREDICTIONS}",
                                flush=True
                            )

                            if (
                                stable_count
                                >= REQUIRED_STABLE_PREDICTIONS
                            ):

                                with record_lock:

                                    if (
                                        not recording_in_progress
                                        and not record_event_recorded
                                    ):

                                        recording_in_progress = True

                                        threading.Thread(
                                            target=record_event,
                                            args=(
                                                category,
                                                confidence
                                            ),
                                            daemon=True
                                        ).start()

                                status = f"Recording: {category}"

                        else:

                            stable_category = None
                            stable_count = 0

                            status = (
                                f"Low confidence: "
                                f"{confidence:.1f}%"
                            )

                elif already_recorded:

                    status = f"Recorded: {category}"

                elif currently_recording:

                    status = f"Saving: {category}"

            # --------------------------------------
            # OBJECT REMOVED
            # --------------------------------------

            else:

                # Slowly adjust the background only
                # when no object is present.

                cv2.accumulateWeighted(
                    current_gray,
                    baseline_gray,
                    BACKGROUND_ALPHA
                )

                if object_detected:

                    if empty_since is None:

                        empty_since = current_time

                    elif (
                        current_time - empty_since
                        >= OBJECT_REMOVAL_DELAY
                    ):

                        print(
                            "\nObject removed. "
                            "Ready for next item.",
                            flush=True
                        )

                        object_detected = False

                        stable_category = None
                        stable_count = 0

                        category = "Waiting..."
                        confidence = 0.0

                        status = "Waiting for next object"

                        empty_since = None

                else:

                    status = "Waiting for object"

        # ------------------------------------------
        # DISPLAY CAMERA
        # ------------------------------------------

        display_frame = frame.copy()

        cv2.putText(
            display_frame,
            f"{category}: {confidence:.1f}%",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

        cv2.putText(
            display_frame,
            status,
            (20, 80),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2
        )

        cv2.imshow(
            "E-Waste Intelligence - Live Detection",
            display_frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break


except KeyboardInterrupt:

    print("\nStopping camera...")


finally:

    camera_running = False

    camera_thread.join(timeout=3)

    cv2.destroyAllWindows()

    print("Camera stopped.")