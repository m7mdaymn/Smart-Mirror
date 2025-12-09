import cv2
import numpy as np
import pyttsx3
import time
from skimage.metrics import structural_similarity as ssim
import threading

# -----------------------
# Text-to-Speech Setup
# -----------------------
engine = pyttsx3.init()
engine.setProperty('rate', 150)
engine.setProperty('volume', 1.0)

# Female voice
voices = engine.getProperty('voices')
female_voice_id = None
for voice in voices:
    if any(keyword in voice.name.lower() for keyword in ['zira', 'catherine', 'susan', 'hazel', 'heera', 'female']):
        female_voice_id = voice.id
        break
if female_voice_id is None and voices:
    female_voice_id = voices[0].id
engine.setProperty('voice', female_voice_id)

def speak_text(text):
    threading.Thread(target=lambda: engine.say(text) or engine.runAndWait()).start()

# -----------------------
# Face Detection
# -----------------------
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

# -----------------------
# Optimized Skin Analysis Functions
# -----------------------
def analyze_skin(face_img):
    # Resize face for speed
    face_small = cv2.resize(face_img, (150,150))
    hsv = cv2.cvtColor(face_small, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(face_small, cv2.COLOR_BGR2LAB)
    gray = cv2.cvtColor(face_small, cv2.COLOR_BGR2GRAY)

    h, s, v = cv2.split(hsv)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
    v_enh = clahe.apply(v)
    brightness = np.mean(v_enh)
    saturation = np.mean(s)

    # Cheek area for R/G ratio
    h_f, w_f = face_small.shape[:2]
    cheek = face_small[int(h_f*0.4):int(h_f*0.8), int(w_f*0.2):int(w_f*0.8)]
    r_mean = np.mean(cheek[:,:,2])
    g_mean = np.mean(cheek[:,:,1])
    rg_ratio = r_mean / (g_mean+1e-6)

    # Skin type
    if brightness > 180 and rg_ratio > 1.15 and saturation > 65:
        skin_type = "Oily Skin"
    elif brightness < 110 or saturation < 40:
        skin_type = "Dry Skin"
    elif rg_ratio > 1.08 and brightness > 140:
        skin_type = "Combination Skin"
    else:
        skin_type = "Normal Skin"

    # Redness
    redness_val = np.mean(cheek[:,:,2]) - np.mean(cheek[:,:,1])
    if redness_val > 40:
        redness = "High Redness"
    elif redness_val > 20:
        redness = "Moderate Redness"
    else:
        redness = "Normal Redness"

    # Smoothness
    lap_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    if lap_var > 400:
        smoothness = "Rough Texture"
    elif lap_var > 180:
        smoothness = "Moderate Texture"
    else:
        smoothness = "Very Smooth"

    # Dark spots
    l = lab[:,:,0]
    dark_ratio = np.sum(l<80)/l.size
    if dark_ratio > 0.1:
        dark_spots = "Visible Dark Spots"
    elif dark_ratio > 0.03:
        dark_spots = "Light Spots"
    else:
        dark_spots = "No Significant Dark Spots"

    # Wrinkles
    edges = cv2.Canny(gray,50,150)
    edge_density = np.sum(edges>0)/edges.size
    if edge_density>0.08:
        wrinkles = "Visible Wrinkles"
    elif edge_density>0.03:
        wrinkles = "Mild Fine Lines"
    else:
        wrinkles = "Smooth & Firm"

    # Age/Gender heuristic
    h_orig, w_orig = face_img.shape[:2]
    area = h_orig*w_orig
    if area>30000:
        age="Adult"
    elif area>15000:
        age="Young Adult/Teen"
    else:
        age="Child"
    aspect = w_orig/h_orig
    gender="Female" if aspect<0.95 else "Male"

    return {
        "Gender": gender,
        "Age": age,
        "Skin Type": skin_type,
        "Brightness": round(brightness,1),
        "Redness": redness,
        "Smoothness": smoothness,
        "Dark Spots": dark_spots,
        "Wrinkles": wrinkles
    }

def faces_are_similar(face1, face2):
    if face1 is None or face2 is None:
        return False
    f1 = cv2.resize(cv2.cvtColor(face1, cv2.COLOR_BGR2GRAY),(100,100))
    f2 = cv2.resize(cv2.cvtColor(face2, cv2.COLOR_BGR2GRAY),(100,100))
    score,_ = ssim(f1,f2,full=True)
    return score>0.85

# -----------------------
# Camera & Control
# -----------------------
cap = cv2.VideoCapture(0)
last_face=None
last_analysis_time=0
COOLDOWN_SECONDS=10
FRAME_SKIP=2
frame_count=0

print("Smart SkinCare Mirror Started - Press ESC to exit")

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame_count+=1
    if frame_count % FRAME_SKIP !=0:
        cv2.imshow("Smart SkinCare Mirror", frame)
        if cv2.waitKey(1)==27:
            break
        continue

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray,1.3,5)
    current_time = time.time()

    if len(faces)>0:
        x,y,w,h=faces[0]
        face_img=frame[y:y+h,x:x+w]

        if not faces_are_similar(face_img,last_face) or (current_time-last_analysis_time>COOLDOWN_SECONDS):
            result=analyze_skin(face_img)
            last_face=face_img.copy()
            last_analysis_time=current_time

            # Print result
            print("\n"+"="*40)
            print(" SKIN ANALYSIS RESULT")
            print("="*40)
            for k,v in result.items():
                print(f"{k:15}: {v}")
            print("="*40+"\n")

            # Speak asynchronously
            speech=f"Hello! You are a {result['Gender']} {result['Age']}. Your skin type is {result['Skin Type']}. {result['Redness']}. Skin smoothness: {result['Smoothness']}. {result['Dark Spots']}. {result['Wrinkles']}."
            speak_text(speech)

        cv2.rectangle(frame,(x,y),(x+w,y+h),(0,255,100),2)
        cv2.putText(frame,"Analyzing...",(x,y-10),cv2.FONT_HERSHEY_SIMPLEX,0.7,(0,255,100),2)
    else:
        if last_face is not None:
            print("Face lost - waiting for new face...")
            last_face=None

    cv2.imshow("Smart SkinCare Mirror", frame)
    if cv2.waitKey(1)==27:
        break

cap.release()
cv2.destroyAllWindows()
print("Smart Mirror closed. Goodbye!")
