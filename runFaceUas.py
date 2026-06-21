import dlib
import cv2
import numpy as np
from flask import Flask, request, jsonify
import joblib
from jose import JWTError, jwt
import datetime

SHAPE_PREDICTOR = "shape_predictor_68_face_landmarks.dat"
FACE_RECOG_MODEL = "dlib_face_recognition_resnet_model_v1.dat"
SECRET_KEY = "kunci_rahasia_makanan"
DISTANCE_THRESHOLD = 0.45
MIN_CONFIDENCE_DISPLAY = 0.0

detector = dlib.get_frontal_face_detector()
predictor = dlib.shape_predictor(SHAPE_PREDICTOR)
face_rec_model = dlib.face_recognition_model_v1(FACE_RECOG_MODEL)

knn = joblib.load("knn_modeluas.pkl")
le = joblib.load("label_encoderuas.pkl")
X_train = np.load("face_encodingsuas.npy")
N_NEIGHBORS = min(3, len(X_train))


def get_face_encoding(image, face):
    shape = predictor(image, face)
    return np.array(face_rec_model.compute_face_descriptor(image, shape))


def generate_token(user_id):
    """Generate JWT token dengan key 'id' sesuai backend Node.js."""
    payload = {
        "id": user_id,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1)
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
    return token


def verify_token(token):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload["id"]
    except JWTError:
        return None


def get_best_face_result(rgb_image, faces):
    """Mendeteksi wajah terbaik (distance paling kecil) dari semua wajah yang ditemukan."""
    results = []

    for face in faces:
        encoding = get_face_encoding(rgb_image, face)
        encoding_2d = encoding.reshape(1, -1)

        pred_encoded = knn.predict(encoding_2d)[0]
        pred_name = le.inverse_transform([pred_encoded])[0]

        distances, indices = knn.kneighbors(
            encoding_2d,
            n_neighbors=N_NEIGHBORS
        )

        nearest_distance = float(distances[0][0])
        confidence = 1 / (1 + nearest_distance)

        label = pred_name if nearest_distance <= DISTANCE_THRESHOLD else "Unknown"

        x1 = int(face.left())
        y1 = int(face.top())
        x2 = int(face.right())
        y2 = int(face.bottom())

        result = {
            "label": label,
            "predicted_name": pred_name,
            "confidence": round(float(confidence), 4),
            "confidence_percent": round(float(confidence * 100), 2),
            "distance": round(nearest_distance, 4),
            "threshold": DISTANCE_THRESHOLD,
            "box": {
                "left": x1,
                "top": y1,
                "right": x2,
                "bottom": y2
            }
        }

        results.append(result)

        print("=================================")
        print("Prediksi awal :", pred_name)
        print("Distance      :", nearest_distance)
        print("Confidence    :", confidence)
        print("Label akhir   :", label)
        print("=================================")

    best_result = min(results, key=lambda item: item["distance"])
    return best_result, results


app = Flask(__name__)


@app.route("/", methods=["GET"])
def health_check():
    return jsonify({
        "status": "ok",
        "message": "Face Recognition UAS API is running",
        "labels": list(le.classes_),
        "distance_threshold": DISTANCE_THRESHOLD,
        "total_training_data": int(len(X_train))
    })


@app.route("/recognize-face", methods=["POST"])
def recognize_face():
    """Menerima gambar wajah, mengembalikan hasil prediksi + token jika dikenali."""
    try:
        if "image" not in request.files:
            return jsonify({
                "status": "fail",
                "message": "Field image diperlukan."
            }), 400

        file = request.files["image"]

        if file.filename == "":
            return jsonify({
                "status": "fail",
                "message": "File gambar kosong."
            }), 400

        img_array = np.asarray(bytearray(file.read()), dtype=np.uint8)
        image = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

        if image is None:
            return jsonify({
                "status": "fail",
                "message": "Gambar tidak valid."
            }), 400

        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        rgb = np.ascontiguousarray(rgb, dtype=np.uint8)
        faces = detector(rgb)

        if len(faces) == 0:
            return jsonify({
                "status": "fail",
                "message": "Tidak ada wajah terdeteksi.",
                "faces": []
            }), 400

        best_result, results = get_best_face_result(rgb, faces)

        if best_result["label"] == "Unknown":
            return jsonify({
                "status": "fail",
                "message": "Wajah tidak dikenali.",
                "faces": results,
                "best_result": best_result
            }), 401

        token = generate_token(best_result["label"])

        return jsonify({
            "status": "success",
            "message": "Wajah berhasil dikenali.",
            "name": best_result["label"],
            "confidence": best_result["confidence"],
            "confidence_percent": best_result["confidence_percent"],
            "distance": best_result["distance"],
            "threshold": DISTANCE_THRESHOLD,
            "faces": results,
            "token": token
        }), 200

    except Exception as e:
        print("ERROR:", str(e))
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


if __name__ == "__main__":
    app.run(
        debug=True,
        host="0.0.0.0",
        port=5000
    )
