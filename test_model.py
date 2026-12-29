import os
import sys
import torch
import cv2
import torchvision.transforms as transforms

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from models.plate_recognition_model import PlateRecognitionModel, CharMapper

def test_model():
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    max_plate_length = 8
    char_mapper = CharMapper(max_length=max_plate_length)
    model = PlateRecognitionModel(num_classes=len(char_mapper.chars), max_plate_length=max_plate_length)
    
    model_path = os.path.join(current_dir, 'models', 'my_custom_plate_model.pth')
    if os.path.exists(model_path):
        try:
            model.load_state_dict(torch.load(model_path, map_location=device, weights_only=True))
            print(f"Successfully loaded model from: {model_path}")
        except Exception as e:
            print(f"Failed to load model: {e}")
            sys.exit(1)
    else:
        print(f"Model not found at: {model_path}")
        sys.exit(1)
    
    model.to(device)
    model.eval()
    
    transform = transforms.Compose([
        transforms.ToPILImage(),
        transforms.Resize((128, 128)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                           std=[0.229, 0.224, 0.225])
    ])
    
    uploads_dir = os.path.join(current_dir, 'backend', 'uploads')
    test_images = [f for f in os.listdir(uploads_dir) if f.lower().endswith(('.jpg', '.png'))]
    test_images = test_images[:5]
    
    print(f"\nTesting with {len(test_images)} images...")
    print("="*60)
    
    for img_name in test_images:
        img_path = os.path.join(uploads_dir, img_name)
        image = cv2.imread(img_path)
        
        if image is None:
            print(f"Failed to read: {img_name}")
            continue
        
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        input_tensor = transform(image_rgb).unsqueeze(0).to(device)
        
        with torch.no_grad():
            output = model(input_tensor)
            preds = torch.argmax(output, dim=2)
            plate = char_mapper.decode(preds[0].tolist())
        
        print(f"Image: {img_name}")
        print(f"Predicted: {plate}")
        print("-"*60)
    
    print("\nTest completed!")

if __name__ == '__main__':
    test_model()
