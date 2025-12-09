import cv2
import numpy as np
import pyttsx3

# -----------------------
# Text-to-Speech Engine
# -----------------------
engine = pyttsx3.init()
engine.setProperty('rate', 130)   # Slower voice
engine.setProperty('volume', 1.0)


# -----------------------
# Skin Analysis Function
# -----------------------
def analyze_skin(face_img):
    """
    Fast skin analysis without AI models.
    Returns detailed skin information.
    """

    result = {}

    # ============================
    # 1. Estimate Age & Gender (simple heuristic)
    # ============================
    h, w, _ = face_img.shape

    if h * w > 15000:
        gender = "Male"
        age_group = "Adult"
    else:
        gender = "Female"
        age_group = "Young"

    # ============================
    # 2. Skin Brightness (Oil / Dry Indicator)
    # ============================
    hsv = cv2.cvtColor(face_img, cv2.COLOR_BGR2HSV)
    _, _, v = cv2.split(hsv)

    brightness = np.mean(v)

    if brightness > 165:
        skin_type = "Oily Skin"
    elif brightness < 95:
        skin_type = "Dry Skin"
    else:
        skin_type = "Normal / Combination Skin"

    # ============================
    # 3. Redness Detection
    # ============================
    mean_r = np.mean(face_img[:, :, 2])
    if mean_r > 155:
        redness = "High Redness (Possible Irritation)"
    else:
        redness = "Normal Redness Level"

    # ============================
    # 4. Smoothness (Texture)
    # ============================
    gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()

    if laplacian_var < 100:
        smoothness = "Smooth Skin"
    elif laplacian_var < 250:
        smoothness = "Moderate Texture"
    else:
        smoothness = "Rough Skin / Visible Pores"

    # ============================
    # Save all results
    # ============================
    result["age_group"] = age_group
    result["gender"] = gender
    result["skin_type"] = skin_type
    result["brightness"] = round(brightness, 2)
    result["redness"] = redness
    result["smoothness"] = smoothness

    return result


# -----------------------
# Camera Setup
# -----------------------
cap = cv2.VideoCapture(0)

# To avoid repeating voice every frame
last_voice_text = ""


while True:
    ret, frame = cap.read()
    if not ret:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)

    for (x, y, w, h) in faces:
        face_img = frame[y:y + h, x:x + w]

        # Draw detection box
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

        # Analyze the face
        result = analyze_skin(face_img)

        # ----------------------------------
        # Print Output in Terminal
        # ----------------------------------
        print("\n===== Skin Analysis Result =====")
        print(f"Gender: {result['gender']}")
        print(f"Age Group: {result['age_group']}")
        print(f"Skin Type: {result['skin_type']}")
        print(f"Brightness Value: {result['brightness']}")
        print(f"Redness Level: {result['redness']}")
        print(f"Texture / Smoothness: {result['smoothness']}")
        print("================================\n")

        # ----------------------------------
        # Display on screen
        # ----------------------------------
        cv2.putText(frame,
                    f"{result['gender']}, {result['age_group']}",
                    (x, y - 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)

        cv2.putText(frame,
                    f"Skin: {result['skin_type']}",
                    (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        # ----------------------------------
        # Voice Output (updates only when face changes)
        # ----------------------------------
        voice_text = (
            f"{result['gender']}, {result['age_group']}. "
            f"Skin type is {result['skin_type']}. "
            f"{result['redness']}. "
            f"Texture: {result['smoothness']}."
        )

        # Speak only if changed
        if voice_text != last_voice_text:
            engine.say(voice_text)
            engine.runAndWait()
            last_voice_text = voice_text

    cv2.imshow("Smart Mirror - SkinCare", frame)
    if cv2.waitKey(1) == 27:  # ESC
        break

cap.release()
cv2.destroyAllWindows()
