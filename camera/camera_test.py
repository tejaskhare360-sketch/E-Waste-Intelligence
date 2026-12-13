import cv2
import os

STREAM_URL = "http://192.168.1.6:8080/video"

os.makedirs("camera/captures", exist_ok=True)

cap = cv2.VideoCapture(STREAM_URL)

if not cap.isOpened():
    print("ERROR: Could not connect to phone camera.")
    exit()

print("Camera connected!")
print("Press S to save an image.")
print("Press Q to quit.")

while True:
    success, frame = cap.read()

    if not success:
        print("Unable to receive video frame.")
        break

    cv2.imshow("E-Waste Intelligence", frame)

    key = cv2.waitKey(1) & 0xFF

    if key == ord("s"):
        filename = "camera/captures/test_image.jpg"
        cv2.imwrite(filename, frame)
        print(f"Image saved: {filename}")

    elif key == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()