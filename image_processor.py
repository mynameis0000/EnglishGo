import sys
import os
import cv2
import numpy as np
from rembg import remove

def improve_object_segmentation(input_path, output_path):
    # 1. 원본 이미지 로드
    src_img = cv2.imread(input_path)
    if src_img is None:
        print("Error: 이미지 파일을 로드할 수 없습니다.")
        return False
        
    print("🧠 AI 모델을 활용하여 배경 제거 및 정중앙 정렬을 시작합니다...")
    
    try:
        # 2. rembg로 기본 인공지능 누끼 따기 (BGRA 이미지 반환)
        rgba_img = remove(src_img)
        
        # 3. 💡 [핵심] 사물을 찾아내서 정중앙에 정렬하는 알고리즘
        # 알파 채널(투명도 담당 채널)만 분리
        alpha = rgba_img[:, :, 3]
        
        # 투명하지 않은(사물이 존재하는) 픽셀들의 좌표 추출
        pts = np.argwhere(alpha > 0)
        
        if len(pts) > 0:
            # 사물이 있는 최소/최대 경계 범위(Bounding Box) 구하기
            y_min, x_min = pts.min(axis=0)
            y_max, x_max = pts.max(axis=0)
            
            # 사물 영역만 순수하게 크롭(Crop)
            cropped_object = rgba_img[y_min:y_max+1, x_min:x_max+1]
            obj_h, obj_w = cropped_object.shape[:2]
            
            # 🎯 최종 저장될 정사각형 캔버스 크기 결정 (사물의 긴 변 기준 + 여백 제공)
            # 여기서는 도감에 예쁘게 담기도록 사물 크기보다 15% 정도 큰 정사각형 캔버스를 만듭니다.
            max_side = max(obj_h, obj_w)
            canvas_size = int(max_side * 1.15)
            
            # 완전히 투명한 새 정사각형 캔버스 생성 (값은 모두 0)
            center_canvas = np.zeros((canvas_size, canvas_size, 4), dtype=np.uint8)
            
            # 새 캔버스의 중앙 좌표 계산
            cx = canvas_size // 2
            cy = canvas_size // 2
            
            # 사물이 캔버스 중앙에 놓일 시작 x, y 위치 계산
            start_x = cx - (obj_w // 2)
            start_y = cy - (obj_h // 2)
            
            # 캔버스 정중앙에 크롭한 사물 조립하기
            center_canvas[start_y:start_y+obj_h, start_x:start_x+obj_w] = cropped_object
            final_img = center_canvas
            print("✨ 사물을 이미지 정중앙으로 정렬 완료했습니다.")
        else:
            # 만약 탐지된 사물이 아예 없다면 기존 결과 사용
            final_img = rgba_img

        # 4. 임시 파일 안전 저장 후 교체
        temp_output = output_path.replace(".png", "_temp.png")
        cv2.imwrite(temp_output, final_img)
        
        if os.path.exists(temp_output):
            if os.path.exists(output_path):
                os.remove(output_path)
            os.rename(temp_output, output_path)
            print(f"🎉 AI 정중앙 누끼 가공 및 최종 저장 성공: {output_path}")
            return True
            
    except Exception as e:
        print(f"❌ AI 누끼/정렬 연산 중 오류 발생: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) > 2:
        in_p = sys.argv[1]
        out_p = sys.argv[2]
        improve_object_segmentation(in_p, out_p)