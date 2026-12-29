import cv2
import numpy as np
import os
import hyperlpr3 as lpr3

class PlateRecognizer:
    def __init__(self):
        # 初始化HyperLPR3识别器
        self.catcher = lpr3.LicensePlateCatcher(detect_level=lpr3.DETECT_LEVEL_HIGH)
        self.confidence_threshold = 0.5
    
    def recognize_image(self, image_path):
        image = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            return {'plate_number': '无法读取图像', 'confidence': 0.0}
        
        # 使用HyperLPR3进行识别
        try:
            results = self.catcher(image)
            
            if results:
                # 处理识别结果
                for code, confidence, type_idx, box in results:
                    # 检查置信度
                    if confidence > self.confidence_threshold:
                        return {
                            'plate_number': code,
                            'confidence': float(confidence)
                        }
            
            # 没有识别到车牌或置信度不足
            return {'plate_number': '未识别到车牌', 'confidence': 0.0}
        except Exception as e:
            print(f"Recognition failed: {e}")
            return {'plate_number': '识别失败', 'confidence': 0.0}
    
    def recognize_video(self, video_path):
        # 视频识别逻辑
        cap = cv2.VideoCapture(video_path)
        results = []
        
        frame_count = 0
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            
            # 使用HyperLPR3进行识别
            frame_results = self.catcher(frame)
            
            if frame_results:
                for code, confidence, type_idx, box in frame_results:
                    if confidence > self.confidence_threshold:
                        results.append({
                            'frame': frame_count,
                            'plate_number': code,
                            'confidence': float(confidence)
                        })
            
            frame_count += 1
            
            # 限制处理帧数
            if frame_count > 30:  # 最多处理30帧
                break
        
        cap.release()
        
        return results
