import os
import tempfile
import unittest
from unittest.mock import patch

os.environ['DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['SECRET_KEY'] = 'test-secret-key-32-bytes-minimum-0000'
os.environ['JWT_SECRET_KEY'] = 'test-jwt-secret-key-32-bytes-minimum'

import cv2
import numpy as np
import torch
from app.services.custom_plate_recognizer import CustomPlateRecognizer
from models.plate_recognition_model import CharMapper


class FakeModel:
    def __init__(self, logits):
        self.logits = logits

    def __call__(self, image):
        return self.logits


class CustomRecognizerTestCase(unittest.TestCase):
    @patch('app.services.custom_plate_recognizer.PlateRecognitionModel')
    def test_missing_model_raises_error(self, model_class):
        with self.assertRaises(FileNotFoundError):
            CustomPlateRecognizer('models/definitely-missing-model.pth')

    def test_confidence_comes_from_softmax_probabilities(self):
        recognizer = CustomPlateRecognizer.__new__(CustomPlateRecognizer)
        recognizer.device = torch.device('cpu')
        recognizer.char_mapper = CharMapper(max_length=8)
        recognizer.transform = lambda image: torch.zeros(3, 2, 2)

        plate = '浙A12345'
        indices = [recognizer.char_mapper.char_to_idx[char] for char in plate] + [0]
        logits = torch.zeros(1, 8, len(recognizer.char_mapper.chars))
        for position, index in enumerate(indices):
            logits[0, position, index] = 2.0
        recognizer.model = FakeModel(logits)

        with tempfile.TemporaryDirectory() as temp_dir:
            image_path = os.path.join(temp_dir, 'plate.png')
            cv2.imwrite(image_path, np.zeros((24, 94, 3), dtype=np.uint8))
            result = recognizer.recognize_image(image_path)

        self.assertEqual(result['plate_number'], plate)
        self.assertGreater(result['confidence'], 0.0)
        self.assertLess(result['confidence'], 1.0)


if __name__ == '__main__':
    unittest.main()
