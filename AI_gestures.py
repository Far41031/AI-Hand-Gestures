import cv2
import mediapipe as mp
import pyautogui
import time

# --- CONFIGURATION ---
cap = cv2.VideoCapture(0)
cap.set(3, 640)
cap.set(4, 480)

mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.8,
    min_tracking_confidence=0.8
)
mp_draw = mp.solutions.drawing_utils

# --- VARIABLES ---
prev_x = 0
last_gesture = "NONE"
mode = "STATIC" # Can be 'STATIC' or 'MOTION'

# Timers for Locking
lock_time = 0       # Global lock (stops everything)
swipe_cooldown = 0 # Specific lock for swipes

print("AI Player: FINAL CUSTOM VERSION Started.")

def count_fingers(lmList):
    fingers = []
    # 1. THUMB
    if lmList[4][0] > lmList[3][0]: 
        fingers.append(1)
    else:
        fingers.append(0)
    # 2. FINGERS
    tip_ids = [8, 12, 16, 20]
    for id in tip_ids:
        if lmList[id][2] < lmList[id - 2][2]:
            fingers.append(1)
        else:
            fingers.append(0)
    return fingers

while True:
    success, img = cap.read()
    if not success: break
    
    img = cv2.flip(img, 1)
    imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(imgRGB)
    
    status_text = "READY"
    
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            lmList = []
            for id, lm in enumerate(hand_landmarks.landmark):
                h, w, c = img.shape
                cx, cy = int(lm.x * w), int(lm.y * h)
                lmList.append([id, cx, cy])
            
            if lmList:
                fingers = count_fingers(lmList)
                total_fingers = fingers.count(1)
                
                # --- PHASE 1: MOVEMENT ANALYSIS ---
                current_x = lmList[9][1] # Palm Center
                velocity = 0
                if prev_x != 0:
                    velocity = current_x - prev_x
                prev_x = current_x

                if abs(velocity) > 25:
                    mode = "MOTION"
                else:
                    mode = "STATIC"

                # --- PHASE 2: EXECUTION ---

                # A. SWIPE LOGIC (Motion Mode)
                if mode == "MOTION" and time.time() > swipe_cooldown:
                    if total_fingers >= 3:
                        if velocity > 40: # Fast Right
                            status_text = "SWIPE >>"
                            pyautogui.press('right')
                            swipe_cooldown = time.time() + 0.6 
                            lock_time = time.time() + 0.6      
                        
                        elif velocity < -40: # Fast Left
                            status_text = "<< SWIPE"
                            pyautogui.press('left')
                            swipe_cooldown = time.time() + 0.6
                            lock_time = time.time() + 0.6

                # B. STATIC GESTURE LOGIC (Static Mode)
                elif mode == "STATIC" and time.time() > lock_time:
                    
                    # 1. PLAY / PAUSE (Toggle)
                    if total_fingers == 0: # FIST
                        if last_gesture != "FIST":
                            status_text = "PAUSE"
                            pyautogui.press('space')
                            last_gesture = "FIST"
                            lock_time = time.time() + 0.3 
                    
                    elif total_fingers == 5: # OPEN
                        if last_gesture != "OPEN":
                            status_text = "PLAY"
                            pyautogui.press('space')
                            last_gesture = "OPEN"
                            lock_time = time.time() + 0.3

                    # 2. VOLUME (Continuous)
                    # Index Up
                    elif fingers[1]==1 and fingers[2]==0 and fingers[3]==0:
                        status_text = "VOL +"
                        last_gesture = "VOL_UP"
                        pyautogui.press('volumeup')
                        time.sleep(0.05) 

                    # Index + Middle Up
                    elif fingers[1]==1 and fingers[2]==1 and fingers[3]==0:
                        status_text = "VOL -"
                        last_gesture = "VOL_DOWN"
                        pyautogui.press('volumedown')
                        time.sleep(0.05)

                    # 3. SCREEN TOGGLES (One-shot)
                    
                    # FULL SCREEN: Middle + Ring + Pinky (Index & Thumb DOWN)
                    # This is your requested "3 Fingers from Pinky side"
                    elif fingers[1]==0 and fingers[2]==1 and fingers[3]==1 and fingers[4]==1:
                        if last_gesture != "FULL_SCREEN":
                            status_text = "FULL SCREEN"
                            pyautogui.press('f')
                            last_gesture = "FULL_SCREEN"
                            lock_time = time.time() + 1.0 

                    # EXIT SCREEN: 4 Fingers (Index + Mid + Ring + Pinky)
                    # Logic: Index is now UP, differentiating it from Full Screen gesture
                    elif fingers[1]==1 and fingers[2]==1 and fingers[3]==1 and fingers[4]==1 and fingers[0]==0:
                        if last_gesture != "EXIT_SCREEN":
                            status_text = "EXIT SCREEN"
                            pyautogui.press('esc')
                            last_gesture = "EXIT_SCREEN"
                            lock_time = time.time() + 1.0

    # UI Feedback
    color = (0, 255, 0) # Green for Ready
    if time.time() < lock_time:
        color = (0, 0, 255) # Red for Locked
        
    cv2.rectangle(img, (0, 0), (640, 40), (0, 0, 0), cv2.FILLED)
    cv2.putText(img, f"Mode: {mode} | {status_text}", (10, 30), cv2.FONT_HERSHEY_PLAIN, 1.5, color, 2)
    cv2.imshow("Perfect AI Controller", img)
    
    if cv2.waitKey(1) == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()