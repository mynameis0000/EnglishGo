import cv2
import json
from PyQt5.QtWidgets import QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QFrame
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QImage, QPixmap
import os
import sqlite3
import datetime

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
try:
    client = genai.Client()
except Exception as e:
    print(f"Gemini 초기화 실패: {e}")


class CameraScreen(QWidget):
    analysis_finished = pyqtSignal(dict, str)

    def __init__(self, stacked_widget):
        super().__init__()
        self.stacked_widget = stacked_widget
        
        # 데이터 변수 초기화
        self.current_frame = None
        self.cap = None
        
        # UI 구축
        self.initUI()
        
        # OpenCV 타이머 세팅
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frame)

        # AI 결과 시그널 연결
        self.analysis_finished.connect(self.show_result_page)

    def initUI(self):
        self.setStyleSheet("background-color: white; border: 1px solid #E5E7EB; border-radius: 15px;")
        self.main_layout = QVBoxLayout()
        self.main_layout.setContentsMargins(15, 20, 15, 10)

        # =====================================================================
        # [공통] 상단 타이틀 바
        # =====================================================================
        title_box = QHBoxLayout()
        back_icon = QPushButton("◀", self)
        back_icon.setFixedSize(30, 30)
        back_icon.setStyleSheet("background: none; color: #9CA3AF; font-size: 18px; font-weight: bold; border: none;")
        back_icon.clicked.connect(self.go_back_to_main)
        
        self.title_label = QLabel("사물 Catch 대기 중... 📸", self)
        self.title_label.setFont(QFont('Arial', 18, QFont.Bold))
        self.title_label.setStyleSheet("color: #111827; border: none; margin-bottom: 10px;")
        
        title_box.addWidget(back_icon, alignment=Qt.AlignLeft)
        title_box.addWidget(self.title_label, alignment=Qt.AlignCenter)
        title_box.addStretch()
        self.main_layout.addLayout(title_box)

        # =====================================================================
        # 🟢 VIEW 1: 실시간 카메라 스트리밍 화면 (초기 상태)
        # =====================================================================
        self.camera_container = QWidget()
        cam_layout = QVBoxLayout(self.camera_container)
        cam_layout.setContentsMargins(0,0,0,0)

        self.cam_label = QLabel(self)
        self.cam_label.setAlignment(Qt.AlignCenter)
        self.cam_label.setFixedSize(360, 420)
        self.cam_label.setStyleSheet("border: 1px solid #D1D5DB; background-color: #111827;")
        
        self.catch_btn = QPushButton('Catch 🎯', self)
        self.catch_btn.setFixedSize(200, 55)
        self.catch_btn.setStyleSheet("""
            QPushButton { background-color: #EF4444; color: white; font-size: 18px; font-weight: bold; border-radius: 27px; margin-top: 15px; }
            QPushButton:hover { background-color: #DC2626; }
        """)
        self.catch_btn.clicked.connect(self.on_catch_click)
        
        cam_layout.addWidget(self.cam_label, alignment=Qt.AlignCenter)
        cam_layout.addWidget(self.catch_btn, alignment=Qt.AlignCenter)
        self.main_layout.addWidget(self.camera_container)

        # =====================================================================
        # 🔵 VIEW 2: AI 결과 및 배경 제거 확인 화면 (초기 숨김)
        # =====================================================================
        self.result_container = QWidget()
        res_layout = QVBoxLayout(self.result_container)
        res_layout.setContentsMargins(0,0,0,0)

        # 단어 레이아웃
        name_frame = QFrame(self)
        name_frame.setStyleSheet("background-color: #F3F4F6; border-radius: 10px;")
        name_layout = QVBoxLayout(name_frame)
        self.res_word_label = QLabel("WORD", self)
        self.res_word_label.setFont(QFont('Arial', 20, QFont.Bold))
        self.res_word_label.setStyleSheet("color: #111827; border: none;")
        self.res_word_label.setAlignment(Qt.AlignCenter)
        name_layout.addWidget(self.res_word_label)
        res_layout.addWidget(name_frame)

        # 문장 레이아웃
        sent_frame = QFrame(self)
        sent_frame.setStyleSheet("background-color: #EEF2FF; border-radius: 10px; margin-top: 5px;")
        sent_layout = QVBoxLayout(sent_frame)
        self.res_sentence_label = QLabel("English sentence layer", self)
        self.res_sentence_label.setFont(QFont('Arial', 12))
        self.res_sentence_label.setStyleSheet("color: #4F46E5; border: none;")
        self.res_sentence_label.setWordWrap(True)
        self.res_sentence_label.setAlignment(Qt.AlignCenter)
        sent_layout.addWidget(self.res_sentence_label)
        res_layout.addWidget(sent_frame)

        # 이미지 미리보기
        self.res_img_label = QLabel(self)
        self.res_img_label.setFixedSize(220, 220)
        self.res_img_label.setStyleSheet("border: 2px solid #E5E7EB; border-radius: 15px; background-color: white; margin-top: 15px;")
        self.res_img_label.setAlignment(Qt.AlignCenter)
        res_layout.addWidget(self.res_img_label, alignment=Qt.AlignCenter)

        # 5. 하단 버튼 영역 (다시 촬영 / 수집하기 2버튼 배열로 심플하게 변경)
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(15)
        btn_layout.addStretch()

        # [다시 촬영 🔄] 버튼
        self.retake_btn = QPushButton("다시 촬영 🔄", self)
        self.retake_btn.setFixedSize(140, 50) # 크기를 키워 터치하기 편하게 변경
        self.retake_btn.setStyleSheet("""
            QPushButton { background-color: #F3F4F6; color: #111827; font-size: 14px; font-weight: bold; border-radius: 12px; border: 1px solid #D1D5DB; }
            QPushButton:hover { background-color: #E5E7EB; }
        """)
        self.retake_btn.clicked.connect(self.reset_to_camera)

        # [수집하기 📥] 버튼 (여기서 AI 누끼 연산과 저장을 동시에 처리하게 됩니다)
        self.save_btn = QPushButton("수집하기 📥", self)
        self.save_btn.setFixedSize(140, 50)
        self.save_btn.setStyleSheet("""
            QPushButton { background-color: #10B981; color: white; font-size: 14px; font-weight: bold; border-radius: 12px; }
            QPushButton:hover { background-color: #059669; }
        """)
        self.save_btn.clicked.connect(self.on_save_click)

        # 레이아웃에 두 버튼 배치
        btn_layout.addWidget(self.retake_btn)
        btn_layout.addWidget(self.save_btn)
        btn_layout.addStretch()
        res_layout.addLayout(btn_layout)

        self.main_layout.addWidget(self.result_container)
        self.setLayout(self.main_layout)

        # 결과 컨테이너는 처음에 숨김 처리
        self.result_container.setVisible(False)


    def start_camera(self):
        print("📸 카메라 화면 초기화 및 준비...")
        self.reset_to_camera()
        
        # 웹캠 켜기
        if self.cap is None or not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0)
        self.timer.start(30) # 30ms 간격 프레임 갱신

    def stop_camera(self):
        self.timer.stop()
        if self.cap and self.cap.isOpened():
            self.cap.release()
            self.cap = None
        self.cam_label.clear()

    def update_frame(self):
        if self.cap is None:
            return
        ret, frame = self.cap.read()
        if ret:
            frame = cv2.flip(frame, 1)
            self.current_frame = frame.copy()
            
            h, w, _ = frame.shape
            self.box_size = 220
            self.x1 = int((w - self.box_size) / 2)
            self.y1 = int((h - self.box_size) / 2)
            
            cv2.rectangle(frame, (self.x1, self.y1), (self.x1+self.box_size, self.y1+self.box_size), (0, 255, 0), 2)
            
            rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            self.cam_label.setPixmap(QPixmap.fromImage(qt_image).scaled(360, 480, Qt.KeepAspectRatio))

    def on_catch_click(self):
        print("🎯 Catch 버튼 클릭! 분석 시작...")
        self.title_label.setText("AI 분석 중... 🧠")
        self.catch_btn.setEnabled(False)
        self.catch_btn.setText("분석 중...")
        
        # 별도 워커 스레드나 비동기로 처리하는 것이 이상적이나, 기존 구조 유지하여 연산 실행
        import threading
        threading.Thread(target=self.process_ai_analysis, daemon=True).start()

    def process_ai_analysis(self):
        if self.current_frame is None:
            self.analysis_finished.emit({"word": "ERROR", "sentence": "No camera frame detected."}, "")
            return
            
        # 💡 원본에서 박스 영역 크롭한 프레임을 메모리에 유지
        self.cropped_object = self.current_frame[self.y1:self.y1+self.box_size, self.x1:self.x1+self.box_size]
        
        # Gemini 전송을 위해 메모리 상에서 바로 JPG 바이트로 인코딩 (하드디스크 저장 X)
        ret, buf = cv2.imencode('.jpg', self.cropped_object)
        if not ret:
            self.analysis_finished.emit({"word": "ERROR", "sentence": "Encoding failed."}, "")
            return
            
        image_bytes = buf.tobytes()
        
        print("[AI] Gemini API 호출 시작...")
        try:
            image_part = types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
            prompt = (
                "Identify the main object in this cropped image. "
                "Return a JSON object with exactly two keys: "
                "'word' (the object name in capital English letters) and "
                "'sentence' (one simple useful daily life English sentence using that word for language learners)."
            )

            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=[image_part, prompt],
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            print("[AI] Gemini 응답 수신 완료!")
            ai_result = json.loads(response.text)
        except Exception as e:
            print(f"❌ API 실패 혹은 더미 데이터 주입: {e}")
            ai_result = {"word": "COFFEE CUP", "sentence": "I drink hot coffee in this cup every morning."}

        # 파일 경로 대신 빈 문자열이나 메모리 상태를 전달하도록 수정
        self.analysis_finished.emit(ai_result, "")


    def show_result_page(self, result, img_path):
        print("[UI] 결과 화면 렌더링 시작")
        self.stop_camera() 
        
        self.title_label.setText("Catch 완료! 📸")
        self.res_word_label.setText(result.get('word', 'UNKNOWN'))
        self.res_sentence_label.setText(result.get('sentence', 'No sentence available.'))
        
        # 💡 파일이 아니라 메모리에 저장된 cropped_object를 곧바로 화면에 뿌려줌
        if hasattr(self, 'cropped_object') and self.cropped_object is not None:
            rgb_image = cv2.cvtColor(self.cropped_object, cv2.COLOR_BGR2RGB)
            h, w, ch = rgb_image.shape
            bytes_per_line = ch * w
            qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
            self.res_img_label.setPixmap(QPixmap.fromImage(qt_image).scaled(200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        
        self.camera_container.setVisible(False)
        self.result_container.setVisible(True)

    def reset_to_camera(self):
        # 1. 상단 타이틀 및 촬영 버튼 상태 원복
        self.title_label.setText("사물 Catch 대기 중... 📸")
        self.catch_btn.setEnabled(True)
        self.catch_btn.setText("Catch 🎯")
        
        # 2. 수집하기 버튼 상태 원복 (기존 check_btn 관련 코드는 완전히 삭제)
        self.save_btn.setText("수집하기 📥")
        self.save_btn.setEnabled(True)
        self.retake_btn.setEnabled(True)
        
        # 3. 레이아웃 컨테이너 스위칭 (결과 숨기고 카메라 켜기)
        self.result_container.setVisible(False)
        self.camera_container.setVisible(True)
        
        # 4. 카메라 장치 및 타이머 다시 가동
        if self.cap is None or not self.cap.isOpened():
            self.cap = cv2.VideoCapture(0)
        self.timer.start(30)

    def on_check_click(self):
        import subprocess
        import sys
        
        print("⚙️ [추출 확인] 배경 제거 연산 시작...")
        self.check_btn.setText("확인 중... ⚙️")
        self.check_btn.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.repaint()

        # 외부 프로세스에 넘겨주기 위해 '잠시만' 임시로 원본 저장
        temp_path = "temp_raw_hold.jpg"
        if hasattr(self, 'cropped_object') and self.cropped_object is not None:
            cv2.imwrite(temp_path, self.cropped_object)
        else:
            print("⚠️ 크롭된 이미지 메모리가 비어있습니다.")
            self.check_btn.setText("추출 확인 ✨")
            self.check_btn.setEnabled(True)
            self.save_btn.setEnabled(True)
            return

        temp_transparent_path = "temp_transparent_hold.png"
        
        proc = subprocess.Popen([sys.executable, "image_processor.py", temp_path, temp_transparent_path])
        proc.communicate() 

        if os.path.exists(temp_transparent_path):
            pixmap = QPixmap(temp_transparent_path)
            self.res_img_label.setPixmap(pixmap.scaled(200, 200, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            print("🎉 추출 미리보기 로드 완료")
            
            # 💡 확인이 끝난 즉시 임시 원본 파일 삭제하여 디렉토리 클린 유지
            if os.path.exists(temp_path):
                os.remove(temp_path)
        else:
            print("❌ 배경 제거 파일 생성 실패.")

        self.check_btn.setText("추출 확인 ✨")
        self.check_btn.setEnabled(True)
        self.save_btn.setEnabled(True)

    def on_save_click(self):
        import subprocess
        import sys
        
        # UI 피드백: 연산 중 버튼 비활성화
        self.save_btn.setText("추출 중... ⚙️")
        self.save_btn.setEnabled(False)
        self.retake_btn.setEnabled(False)
        self.repaint() # UI 즉시 갱신

        word = self.res_word_label.text().strip().upper()
        sentence = self.res_sentence_label.text()
        
        # 저장 폴더 구성
        folder_name = "captured_images"
        if not os.path.exists(folder_name):
            os.makedirs(folder_name)
            
        now = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        final_img_path = os.path.join(folder_name, f"detected_{word}_{now}.png")
        
        # 1. 외부 AI 프로세서에 전달하기 위해 메모리 상의 크롭 이미지를 디스크에 잠시 홀드
        temp_path = "temp_raw_hold.jpg"
        if hasattr(self, 'cropped_object') and self.cropped_object is not None:
            cv2.imwrite(temp_path, self.cropped_object)
        else:
            print("⚠️ 크롭된 이미지 메모리가 비어있습니다.")
            self.save_btn.setText("수집하기 📥")
            self.save_btn.setEnabled(True)
            self.retake_btn.setEnabled(True)
            return

        # 2. 백그라운드에서 image_processor.py(rembg AI) 실행하여 누끼 따기 및 최종 경로에 바로 저장
        print("⏳ 수집 버튼 클릭: 백그라운드 AI 누끼 연산 가동...")
        proc = subprocess.Popen([sys.executable, "image_processor.py", temp_path, final_img_path])
        proc.communicate() # 연산 완료까지 대기 (약 0.5초)
        
        # 사용했던 임시 원본 파일은 흔적 없이 즉시 삭제
        if os.path.exists(temp_path):
            os.remove(temp_path)

        # 3. 데이터베이스(DB)에 최종 누끼 이미지 경로와 단어 정보 저장
        if os.path.exists(final_img_path):
            print(f"📸 AI 추출 버전 1개 저장 완료: {final_img_path}")
            
            conn = sqlite3.connect("english_go.db")
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS vocabulary (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, word TEXT, sentence TEXT, image_path TEXT
                )
            """)
            cursor.execute(
                "INSERT INTO vocabulary (word, sentence, image_path) VALUES (?, ?, ?)",
                (word, sentence, final_img_path)
            )
            conn.commit()
            conn.close()
            print(f"✅ {word} 도감 등록 성공!")
        else:
            print("❌ 배경 제거 이미지 생성 실패로 인해 DB 저장이 취소되었습니다.")

        # 버튼 상태 복구 후 메인 화면으로 이동
        self.save_btn.setText("수집하기 📥")
        self.save_btn.setEnabled(True)
        self.retake_btn.setEnabled(True)
        
        self.go_back_to_main()

    def go_back_to_main(self):
        self.stop_camera()
        # 임시 잔여 파일 청소
        for temp_f in ["temp_transparent.png", "detected_object.jpg", "temp_raw.jpg"]:
            if os.path.exists(temp_f):
                try: os.remove(temp_f)
                except: pass
        self.stacked_widget.setCurrentIndex(1)