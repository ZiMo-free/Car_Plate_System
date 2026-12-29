import os
import torch
import cv2
import numpy as np
import torchvision.transforms as transforms

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
model_dir = os.path.join(project_root, 'models')

import sys
sys.path.insert(0, project_root)

from models.plate_recognition_model import PlateRecognitionModel, CharMapper

class CustomPlateRecognizer:
    def __init__(self, model_path=None):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.max_plate_length = 8
        self.char_mapper = CharMapper(max_length=self.max_plate_length)
        
        self.model = PlateRecognitionModel(num_classes=len(self.char_mapper.chars), max_plate_length=self.max_plate_length)
        
        possible_models = [os.path.join(model_dir, 'my_custom_plate_model.pth')]
        
        if model_path is not None and not os.path.isabs(model_path):
            model_path = os.path.join(project_root, model_path)

        if model_path is None:
            model_path = next((mp for mp in possible_models if os.path.exists(mp)), None)

        if model_path is None or not os.path.exists(model_path):
            raise FileNotFoundError(f"Model file not found: {model_path or possible_models}")

        try:
            state_dict = torch.load(model_path, map_location=self.device, weights_only=True)
            self.model.load_state_dict(state_dict)
        except Exception as e:
            raise RuntimeError(f"模型加载失败，文件与当前网络不兼容: {model_path}") from e
        print(f"Loaded model from: {model_path}")
        
        self.model.to(self.device)
        self.model.eval()
        
        self.transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((128, 128)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                                std=[0.229, 0.224, 0.225])
        ])
    
    def recognize_image(self, image_path):
        image = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            return {'plate_number': '无法读取图像', 'confidence': 0.0}
        
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image = self.transform(image).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            output = self.model(image)
            probabilities = torch.softmax(output, dim=2)
            confidence_values, preds = torch.max(probabilities, dim=2)
            indices = preds[0].tolist()
            plate = self.char_mapper.decode(indices)
            confidence = float(confidence_values[0, :len(plate)].mean().item()) if plate else 0.0

        return {'plate_number': plate, 'confidence': confidence}
    
    def recognize_video(self, video_path, max_frames=30):
        cap = cv2.VideoCapture(video_path)
        results = []
        frame_count = 0
        
        while cap.isOpened() and frame_count < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image = self.transform(frame_rgb).unsqueeze(0).to(self.device)
            
            with torch.no_grad():
                output = self.model(image)
                probabilities = torch.softmax(output, dim=2)
                confidence_values, preds = torch.max(probabilities, dim=2)
                indices = preds[0].tolist()
                plate = self.char_mapper.decode(indices)
                confidence = float(confidence_values[0, :len(plate)].mean().item()) if plate else 0.0

            if plate:
                results.append({
                    'frame': frame_count,
                    'plate_number': plate,
                    'confidence': confidence
                })
            
            frame_count += 1
        
        cap.release()
        return results

if __name__ == '__main__':
    recognizer = CustomPlateRecognizer()
    test_image = 'test_plate.jpg'
    result = recognizer.recognize_image(test_image)
    print(f"识别结果: {result['plate_number']}")
    print(f"置信度: {result['confidence']}")
