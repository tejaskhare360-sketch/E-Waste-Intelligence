from pathlib import Path
import json
import sys
import numpy as np
import tensorflow as tf

PROJECT_ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = PROJECT_ROOT / "ai" / "e_waste_model.keras"
CLASS_PATH = PROJECT_ROOT / "ai" / "class_names.json"

print("Loading AI model...")

model = tf.keras.models.load_model(MODEL_PATH)

with open(CLASS_PATH, "r") as file:
    class_names = json.load(file)

print("AI model loaded successfully!")


def predict_image(image_path):
    image = tf.keras.utils.load_img(
        image_path,
        target_size=(224, 224)
    )

    image_array = tf.keras.utils.img_to_array(image)
    image_array = np.expand_dims(image_array, axis=0)

    predictions = model.predict(image_array, verbose=0)[0]

    index = int(np.argmax(predictions))
    category = class_names[index]
    confidence = float(predictions[index]) * 100

    print("\n--- E-WASTE DETECTION ---")
    print("Category:", category)
    print(f"Confidence: {confidence:.2f}%")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python ai/predict.py <image_path>")
        sys.exit(1)

    predict_image(sys.argv[1])