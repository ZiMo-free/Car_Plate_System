import torch
import torch.nn as nn

class CharMapper:
    def __init__(self, max_length=8):
        self.provinces = '京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领'
        self.letters = 'ABCDEFGHJKLMNPQRSTUVWXYZ'
        self.digits = '0123456789'
        self.chars = self.provinces + self.letters + self.digits
        self.char_to_idx = {c: i for i, c in enumerate(self.chars)}
        self.idx_to_char = {i: c for i, c in enumerate(self.chars)}
        self.max_length = max_length
    
    def encode(self, plate):
        indices = []
        for c in plate[:self.max_length]:
            indices.append(self.char_to_idx.get(c, 0))
        while len(indices) < self.max_length:
            indices.append(0)
        return indices
    
    def decode(self, indices):
        result = ''.join([self.idx_to_char.get(i, '') for i in indices])
        
        # 第一步：检测有效字符长度（去除尾部连续的填充字符）
        # 填充字符是索引0（京）
        valid_length = len(result)
        for i in range(len(result) - 1, -1, -1):
            if indices[i] == 0:
                valid_length = i
            else:
                break
        
        # 绿牌第3位可能的字母集合
        green_plate_chars = {'D', 'F', 'A', 'B', 'C', 'E', 'G', 'H', 'J', 'K'}
        
        # 第二步：根据有效字符长度和格式判断
        if valid_length <= 7:
            # 规则1：7位及以下 → 一律蓝牌
            return result[:valid_length] if valid_length > 0 else result[:7]
        elif valid_length == 8 and len(result) >= 3 and result[2] in green_plate_chars:
            # 规则2：8位 + 第3位是绿牌字母 → 绿牌
            return result[:8]
        else:
            # 不满足绿牌条件 → 按蓝牌处理
            return result[:7]

class PlateRecognitionModel(nn.Module):
    def __init__(self, num_classes=67, max_plate_length=8):
        super(PlateRecognitionModel, self).__init__()
        self.max_plate_length = max_plate_length
        self.num_classes = num_classes
        
        self.conv_layers = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(),
            nn.MaxPool2d(2, 2)
        )
        
        self.fc_layers = nn.Sequential(
            nn.Linear(256 * 8 * 8, 1024),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(1024, 512),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(512, num_classes * self.max_plate_length)
        )
    
    def forward(self, x):
        x = self.conv_layers(x)
        x = x.view(-1, 256 * 8 * 8)
        x = self.fc_layers(x)
        x = x.view(-1, self.max_plate_length, self.num_classes)
        return x

def create_model(num_classes=67, max_plate_length=8):
    return PlateRecognitionModel(num_classes, max_plate_length)