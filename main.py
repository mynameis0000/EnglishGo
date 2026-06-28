import cv2
import json
import os
import threading
from dotenv import load_dotenv
from google import genai
from google.genai import types
from gtts import gTTS

# 1. .env 파일의 환경변수 로드
load_dotenv()

# Gemini 클라이언트 초기화 (자동으로 환경변수의 GEMINI_API_KEY를 탐색합니다)
try:
    client = genai.Client()
except Exception as e:
    print(f"Gemini 클라이언트 초기화 실패. .env 파일을 확인하세요: {e}")

# 음성 재생 시 카메라 화면이 멈추지 않도록 비동기(Thread) 처리
def play_voice_async(text):
    def speak():
        try:
            tts = gTTS(text=text, lang='en')
            tts.save("response.mp3")
            # Windows 환경에서 백그라운드로 음성 재생 (창을 최소화하여 실행)
            os.system("start /min "" response.mp3")
        except Exception as e:
            print(f"음성 생성 및 재생 중 오류 발생: {e}")
    
    threading.Thread(target=speak, daemon=True).start()

# 잘려진 네모 박스 영역(이미지)만 Gemini API로 전송하는 함수
def analyze_box_with_ai(cropped_frame):
    image_path = "detected_object.jpg"
    cv2.imwrite(image_path, cropped_frame)
    
    print("\n[AI] Gemini 2.5 Flash 모델로 이미지를 전송하여 분석 중...")
    
    try:
        # 이미지를 바이너리로 읽어서 Gemini Part 객체로 변환
        with open(image_path, "rb") as f:
            image_bytes = f.read()
            
        image_part = types.Part.from_bytes(
            data=image_bytes,
            mime_type="image/jpeg",
        )

        # AI 가상융합 아카데미 맞춤형 프롬프트 (영어 학습 목적 명시)
        prompt = (
            "Identify the main object in this cropped image. "
            "Return a JSON object with exactly two keys: "
            "'word' (the object name in capital English letters) and "
            "'sentence' (one simple useful daily life English sentence using that word for language learners)."
        )

        # Gemini API 호출 (구조화된 JSON 결과 수신)
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[image_part, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
        
        # 텍스트 결과를 JSON 파싱
        result_json = json.loads(response.text)
        return result_json

    except Exception as e:
        print(f"Gemini API 호출 중 에러 발생: {e}")
        # 에러 발생 시 시스템이 멈추지 않도록 기본값 반환
        return {"word": "ERROR", "sentence": "Failed to analyze image due to API error."}

def start_box_guided_glass():
    print("1. 카메라 연결 시도 중...")
    cam = cv2.VideoCapture(0)
    
    if not cam.isOpened():
        print("❌ 카메라를 열 수 없습니다. 다른 앱이 카메라를 사용 중인지 확인하세요.")
        return
        
    print("2. 카메라 연결 성공!")

    print("\n====================================================")
    print("스마트 글래스 조준 박스 시뮬레이션이 시작되었습니다.")
    print("- 화면 중앙의 [초록색 네모 박스] 안에 물건을 맞추세요.")
    print("- 그 상태에서 [스페이스바]를 누르면 AI가 분석을 시작합니다.")
    print("- 종료하려면 카메라 창을 클릭한 뒤 [ESC]를 누르세요.")
    print("====================================================")

    while True:
        ret, frame = cam.read()
        if not ret:
            print("화면 프레임을 가져올 수 없습니다.")
            break
        
        # 거울 모드 적용 (좌우 반전)
        frame = cv2.flip(frame, 1)

        # 화면 중앙에 배치할 네모 박스 크기 설정 (가로세로 220px)
        height, width, _ = frame.shape
        box_size = 220
        
        x1 = int((width - box_size) / 2)
        y1 = int((height - box_size) / 2)
        x2 = x1 + box_size
        y2 = y1 + box_size

        # 화면 보존을 위해 복사본에만 HUD UI 드로잉
        display_frame = frame.copy()
        
        # 초록색 가이드 사각형 그리기
        cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        
        # HUD 텍스트 가이드 출력
        cv2.putText(display_frame, "ALIGN OBJECT & PRESS SPACE", (x1 - 40, y1 - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1, cv2.LINE_AA)

        # 최종 윈도우 창 표시
        cv2.imshow("AI Glass HUD View", display_frame)

        # 키보드 입력 체크
        key = cv2.waitKey(1) & 0xFF

        if key == 27:  # ESC 키 입력 시 종료
            print("\n프로그램을 종료합니다.")
            break
        
        elif key == 32:  # 스페이스바 입력 시 분석 트리거
            print("\n[스페이스바] 타깃 포착! 박스 안 영역을 분석합니다.")
            
            # 초록색 박스 안의 픽셀만 슬라이싱 (Crop)
            cropped_object = frame[y1:y2, x1:x2]
            
            # AI 분석 수행
            ai_result = analyze_box_with_ai(cropped_object)
            
            # 결과 가공 및 출력
            output_text = f"Object detected: {ai_result.get('word', 'Unknown')}. {ai_result.get('sentence', '')}"
            print(f"👉 [글래스 HUD 출력]: {output_text}")
            
            # 비동기 음성 안내 큐잉
            play_voice_async(output_text)

    # 카메라 및 창 리소스 완전 해제
    cam.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    start_box_guided_glass()