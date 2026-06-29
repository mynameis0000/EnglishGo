# 📸 EnglishGO - AI 기반 사물 스캔 영어 도감 서비스

> **일상 속 사물을 카메라로 캐치(Catch)하여 나만의 영어 단어/문장 도감을 만드는 PyQt5 데스크톱 애플리케이션입니다.** > 최신 인공지능 멀티모달 기술(Gemini API)과 컴퓨터 비전 AI(RMBG)를 결합하여 언어 학습을 시각적이고 직관적으로 시뮬레이션합니다.

---

## 🌟 주요 기능 (Key Features)

* **실시간 인앱 카메라 가이드:** OpenCV를 활용한 실시간 스트리밍 프레임 제공 및 객체 타깃팅 가이드라인 마킹
* **Gemini API 기반 사물 인지:** 멀티모달 AI를 통해 촬영된 사물의 영어 이름(Word)과 일상 맞춤형 영어 예문(Sentence) 실시간 생성
* **원스톱 AI 누끼 (배경 제거):** 수집 시 백그라운드 프로세스에서 배경을 정교하게 도려내어 사물만 독립 추출
* **자동 정중앙 정렬 (Center Alignment):** 크롭 영역의 바운딩 박스를 계산해 투명 정사각형 캔버스의 정중앙에 배치하고 적절한 여백을 추가하는 후처리 연산 내장
* **메모리 버퍼 기반 데이터 관리:** 수집 확정 전까지 디스크 파일 쓰기를 제한하여 디렉토리 클린 유지 및 SQLite DB 바인딩

---

## 🛠️ 기술 스택 (Tech Stack)

* **Frontend / GUI:** Python 3, PyQt5
* **Computer Vision:** OpenCV (`opencv-python`)
* **Artificial Intelligence:** Google GenAI (`gemini-2.5-flash`), `rembg` (RMBG-1.4 AI Model), `onnxruntime`
* **Database:** SQLite3

---

## 🔬 기술적 도전 및 핵심 개선 사항 (Technical Pivot)

본 프로젝트는 프로토타입 단계의 고전 비전 기술 한계를 **현대적인 딥러닝 기반 AI 파이프라인**으로 전환하며 성능을 고도화했습니다.

### 1. 배경 분리 알고리즘 패러다임 시프트 (GrabCut ➡️ RMBG AI)
* **기존 문제점:** 초기 구현된 OpenCV `GrabCut` 및 오츠 이진화(Otsu Thresholding)는 픽셀 색상 값에 의존하여 배경과 사물의 색상이 유사하거나 그림자가 있으면 경계를 인식하지 못하고 연산 오류(`Assertion failed`)로 앱이 튕기는 취약점이 존재했습니다.
* **개선 방법:** 컴퓨터가 사물의 '형태 맥락'을 스스로 인지하는 경량 세그멘테이션 모델인 **RMBG 계열 인공지능(`rembg`)**으로 전면 교체했습니다. `onnxruntime` 추론 엔진을 연동하여 CPU 환경에서도 1초 미만의 고품질 누끼 가공 성능을 확보했습니다.

### 2. 가공 이미지 정중앙 패딩(Padding) 알고리즘 구현
* 사물이 화면 구석에서 촬영되더라도 일관된 도감 UI를 제공하기 위해 후처리 가공 연산을 추가했습니다.
* 알파 채널에서 사물의 유효 픽셀 범위를 계산(`Bounding Box`) ➡️ 순수 사물 영역만 크롭 ➡️ 사물의 최대 변 기준의 신규 투명 정사각형 캔버스 생성 ➡️ **캔버스 정중앙 배치(Center Alignment) 및 15% 여백 추가** 로직을 통해 도감 이미지의 시각적 밸런스를 통일했습니다.

### 3. 구조적 아키텍처 및 UX 개선
* 기존의 `[추출 확인]` 단계를 과감히 생략하고 `[수집하기 📥]` 버튼 하나로 연산을 흐름화하는 원스톱 파이프라인을 구축했습니다.
* 중간 과정에서는 디스크에 파일을 생성하지 않고 **In-Memory Buffer** 상태로 데이터를 다루다가, 최종 승인 시점에만 **단 1개의 고품질 투명 PNG 파일**만 로컬 저장소 및 SQLite DB에 깔끔하게 바인딩되도록 최적화했습니다.

---

## 🚀 시작하기 (Getting Started)

### 1. 필수 라이브러리 설치
```bash
pip install pyqt5 opencv-python google-genai rembg onnxruntime python-dotenv