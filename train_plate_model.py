# 车牌识别模型训练脚本
# 使用说明：
# 1. 准备数据集（按指定格式组织）
# 2. 安装依赖：pip install torch torchvision opencv-python numpy
# 3. 运行：python train_plate_model.py

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
import cv2
import numpy as np
import os
import glob
import random
import time

# ==================== 配置参数 ====================
config = {
    'image_dir': 'D:/plate_data/train/images',      # 训练图片目录
    'label_file': 'D:/plate_data/train/labels.txt', # 训练标签文件
    'val_image_dir': 'D:/plate_data/val/images',    # 验证图片目录
    'val_label_file': 'D:/plate_data/val/labels.txt',# 验证标签文件
    'model_save_path': 'models/my_custom_plate_model.pth',  # 模型保存到项目内models目录
    'batch_size': 48,                        # RTX 3060推荐48
    'epochs': 50,                            # 50个epoch足够
    'learning_rate': 0.01,                   # 提高学习率
    'input_size': (128, 128),                # 输入图片尺寸
    'num_classes': 67,                       # 字符类别数：33省份+24字母+10数字=67
    'max_plate_length': 8,                   # 支持7位蓝牌和8位绿牌
    'device': 'cuda' if torch.cuda.is_available() else 'cpu'
}

# ==================== 字符映射表 ====================
class CharMapper:
    def __init__(self, max_length=8):
        # 省份简称
        self.provinces = '京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领'
        # 字母数字（不含O和I，避免混淆）
        self.letters = 'ABCDEFGHJKLMNPQRSTUVWXYZ'
        self.digits = '0123456789'
        # 完整字符集
        self.chars = self.provinces + self.letters + self.digits
        # 创建映射
        self.char_to_idx = {c: i for i, c in enumerate(self.chars)}
        self.idx_to_char = {i: c for i, c in enumerate(self.chars)}
        self.max_length = max_length
    
    def encode(self, plate):
        """将车牌字符串编码为索引列表，支持7位蓝牌和8位绿牌"""
        indices = []
        for c in plate[:self.max_length]:
            idx = self.char_to_idx.get(c)
            if idx is not None and idx < len(self.chars):
                indices.append(idx)
            else:
                # 未知字符用0代替（京）
                indices.append(0)
        # 不足max_length位补0
        while len(indices) < self.max_length:
            indices.append(0)
        return indices
    
    def get_char_count(self):
        """返回字符集大小"""
        return len(self.chars)
    
    def decode(self, indices):
        """将索引列表解码为车牌字符串，支持7位蓝牌和8位绿牌"""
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
            return result[:valid_length] if valid_length > 0 else result[:7]
        elif valid_length == 8 and len(result) >= 3 and result[2] in green_plate_chars:
            return result[:8]  # 绿牌
        else:
            return result[:7]  # 蓝牌

# ==================== 数据集类 ====================
class PlateDataset(Dataset):
    def __init__(self, image_dir, label_file, transform=None):
        self.image_dir = image_dir
        self.transform = transform
        self.char_mapper = CharMapper(max_length=config['max_plate_length'])
        
        # 读取标签文件
        self.data = []
        if os.path.exists(label_file):
            with open(label_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        parts = line.split()
                        if len(parts) >= 2:
                            filename = parts[0]
                            plate = parts[1].upper()  # 转大写
                            self.data.append((filename, plate))
        
        print(f"Loaded {len(self.data)} samples from {label_file}")
    
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        img_name, plate = self.data[idx]
        img_path = os.path.join(self.image_dir, img_name)
        
        # 读取图片（支持中文路径）
        image = None
        try:
            # 方法1：尝试使用cv2.imdecode读取中文路径
            image = cv2.imdecode(np.fromfile(img_path, dtype=np.uint8), cv2.IMREAD_COLOR)
        except Exception as e:
            pass
        
        if image is None:
            try:
                # 方法2：尝试直接读取
                image = cv2.imread(img_path)
            except Exception as e:
                pass
        
        if image is None:
            # 如果读取失败，返回一个随机图片
            image = torch.randn(3, config['input_size'][0], config['input_size'][1])
            label = torch.zeros(config['max_plate_length'], dtype=torch.long)
            return image, label, 7  # 默认蓝牌长度
        
        # BGR转RGB
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # 数据增强
        if self.transform:
            image = self.transform(image)
        
        # 编码标签
        label = torch.tensor(self.char_mapper.encode(plate), dtype=torch.long)
        
        # 记录原始车牌长度（7=蓝牌, 8=绿牌）
        plate_length = min(len(plate), self.char_mapper.max_length)
        
        return image, label, plate_length

# ==================== 模型定义 ====================
class PlateRecognitionModel(nn.Module):
    def __init__(self, num_classes=68):
        super(PlateRecognitionModel, self).__init__()
        
        # 卷积层
        self.conv_layers = nn.Sequential(
            # 第一层
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            
            # 第二层
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            
            # 第三层
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            
            # 第四层
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(),
            nn.MaxPool2d(2, 2)
        )
        
        # 全连接层
        self.fc_layers = nn.Sequential(
            nn.Linear(256 * 8 * 8, 1024),  # 128/16=8
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(1024, 512),
            nn.ReLU(),
            nn.Dropout(0.5),
            nn.Linear(512, num_classes * config['max_plate_length'])  # 支持7位蓝牌和8位绿牌
        )
    
    def forward(self, x):
        # 卷积层前向传播
        x = self.conv_layers(x)
        
        # 展平
        x = x.view(-1, 256 * 8 * 8)
        
        # 全连接层
        x = self.fc_layers(x)
        
        # 重塑为 (batch_size, max_plate_length, num_classes)
        x = x.view(-1, config['max_plate_length'], config['num_classes'])
        
        return x

# ==================== 训练函数 ====================
def train(model, train_loader, criterion, optimizer, device, epoch):
    model.train()
    total_loss = 0.0
    correct = 0
    total = 0
    char_correct_total = 0
    char_total_total = 0
    
    start_time = time.time()
    
    for batch_idx, (images, labels, plate_lengths) in enumerate(train_loader):
        images, labels = images.to(device), labels.to(device)
        plate_lengths = plate_lengths.to(device)
        
        # 确保标签值在有效范围内
        labels = torch.clamp(labels, 0, config['num_classes'] - 1)
        
        optimizer.zero_grad()
        
        # 前向传播
        outputs = model(images)
        
        # 计算损失（对每个字符位置计算交叉熵）
        loss = 0.0
        for i in range(config['max_plate_length']):
            loss += criterion(outputs[:, i, :], labels[:, i])
        
        # 反向传播
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item()
        
        # 计算准确率（支持蓝绿牌混合：只比较有效字符长度）
        preds = torch.argmax(outputs, dim=2)
        for i in range(len(plate_lengths)):
            length = plate_lengths[i].item()
            if torch.all(preds[i, :length] == labels[i, :length]):
                correct += 1
        
        # 计算字符级准确率（只统计有效字符位置）
        for i in range(len(plate_lengths)):
            length = plate_lengths[i].item()
            char_correct_total += (preds[i, :length] == labels[i, :length]).sum().item()
            char_total_total += length
        
        total += labels.size(0)
        
        # 打印进度
        if (batch_idx + 1) % 10 == 0:
            elapsed = time.time() - start_time
            char_acc = char_correct_total / char_total_total if char_total_total > 0 else 0
            print(f"Epoch [{epoch+1}/{config['epochs']}] "
                  f"Batch [{batch_idx+1}/{len(train_loader)}] "
                  f"Loss: {loss.item():.4f} "
                  f"Acc: {100.*correct/total:.2f}% "
                  f"CharAcc: {100.*char_acc:.2f}% "
                  f"Time: {elapsed:.2f}s")
    
    avg_loss = total_loss / len(train_loader)
    avg_acc = correct / total
    
    return avg_loss, avg_acc

# ==================== 验证函数 ====================
def validate(model, val_loader, criterion, device):
    model.eval()
    total_loss = 0.0
    correct = 0
    total = 0
    
    with torch.no_grad():
        for images, labels, plate_lengths in val_loader:
            images, labels = images.to(device), labels.to(device)
            plate_lengths = plate_lengths.to(device)
            
            # 确保标签值在有效范围内
            labels = torch.clamp(labels, 0, config['num_classes'] - 1)
            
            outputs = model(images)
            
            # 计算损失
            loss = 0.0
            for i in range(config['max_plate_length']):
                loss += criterion(outputs[:, i, :], labels[:, i])
            total_loss += loss.item()
            
            # 计算准确率（支持蓝绿牌混合：只比较有效字符长度）
            preds = torch.argmax(outputs, dim=2)
            for i in range(len(plate_lengths)):
                length = plate_lengths[i].item()
                if torch.all(preds[i, :length] == labels[i, :length]):
                    correct += 1
            total += labels.size(0)
    
    avg_loss = total_loss / len(val_loader)
    avg_acc = correct / total
    
    return avg_loss, avg_acc

# ==================== 数据准备辅助函数 ====================
def prepare_dataset(source_dir, train_ratio=0.8):
    """
    自动划分数据集为训练集和验证集
    :param source_dir: 包含所有图片的目录
    :param train_ratio: 训练集比例
    """
    # 获取所有图片文件
    image_files = glob.glob(os.path.join(source_dir, '*.jpg'))
    image_files += glob.glob(os.path.join(source_dir, '*.png'))
    image_files += glob.glob(os.path.join(source_dir, '*.jpeg'))
    
    # 随机打乱
    random.shuffle(image_files)
    
    # 划分
    split_idx = int(len(image_files) * train_ratio)
    train_files = image_files[:split_idx]
    val_files = image_files[split_idx:]
    
    # 创建目录结构
    os.makedirs('data/train/images', exist_ok=True)
    os.makedirs('data/val/images', exist_ok=True)
    
    # 复制文件并生成标签
    def write_labels(files, output_dir, label_file):
        labels = []
        for filepath in files:
            filename = os.path.basename(filepath)
            # 假设文件名格式为：车牌号_xxx.jpg
            plate = filename.split('_')[0].upper()
            # 复制文件
            os.system(f'copy "{filepath}" "{os.path.join(output_dir, filename)}"')
            labels.append(f"{filename} {plate}")
        
        with open(label_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(labels))
    
    write_labels(train_files, 'data/train/images', 'data/train/labels.txt')
    write_labels(val_files, 'data/val/images', 'data/val/labels.txt')
    
    print(f"数据集准备完成！训练集: {len(train_files)} 验证集: {len(val_files)}")

# ==================== 主函数 ====================
def main():
    print("="*60)
    print("    车牌识别模型训练脚本")
    print("="*60)
    print(f"使用设备: {config['device']}")
    print(f"训练轮数: {config['epochs']}")
    print(f"批次大小: {config['batch_size']}")
    print(f"学习率: {config['learning_rate']}")
    print("="*60)
    
    # 数据预处理（车牌不适合水平翻转）
    transform = transforms.Compose([
        transforms.ToPILImage(),
        transforms.Resize(config['input_size']),
        transforms.ColorJitter(brightness=0.1, contrast=0.1, saturation=0.1),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], 
                             std=[0.229, 0.224, 0.225])
    ])
    
    # 加载数据集
    train_dataset = PlateDataset(
        config['image_dir'], 
        config['label_file'], 
        transform=transform
    )
    val_dataset = PlateDataset(
        config['val_image_dir'], 
        config['val_label_file'], 
        transform=transform
    )
    
    train_loader = DataLoader(train_dataset, batch_size=config['batch_size'], shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=config['batch_size'], shuffle=False)
    
    # 初始化模型
    model = PlateRecognitionModel(num_classes=config['num_classes']).to(config['device'])
    print(f"模型参数数量: {sum(p.numel() for p in model.parameters())}")
    
    # 损失函数和优化器
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=config['learning_rate'])
    scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=20, gamma=0.5)
    
    # 训练循环
    best_acc = 0.0
    train_losses = []
    val_losses = []
    train_accs = []
    val_accs = []
    
    for epoch in range(config['epochs']):
        print(f"\n=== 第 {epoch+1} 轮训练 ===")
        
        train_loss, train_acc = train(model, train_loader, criterion, optimizer, config['device'], epoch)
        val_loss, val_acc = validate(model, val_loader, criterion, config['device'])
        
        scheduler.step()
        
        # 记录
        train_losses.append(train_loss)
        val_losses.append(val_loss)
        train_accs.append(train_acc)
        val_accs.append(val_acc)
        
        # 打印结果
        print(f"\n训练集 - Loss: {train_loss:.4f}, Acc: {train_acc*100:.2f}%")
        print(f"验证集 - Loss: {val_loss:.4f}, Acc: {val_acc*100:.2f}%")
        
        # 保存最佳模型
        if val_acc > best_acc:
            best_acc = val_acc
            # 确保保存目录存在
            model_dir = os.path.dirname(config['model_save_path'])
            if model_dir:
                os.makedirs(model_dir, exist_ok=True)
            torch.save(model.state_dict(), config['model_save_path'])
            print(f"✓ 保存新的最佳模型！准确率: {best_acc*100:.2f}%")
    
    # 训练完成
    print("\n" + "="*60)
    print("训练完成！")
    print(f"最佳验证准确率: {best_acc*100:.2f}%")
    print(f"模型已保存到: {config['model_save_path']}")
    print("="*60)

# ==================== 命令行接口 ====================
if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='车牌识别模型训练')
    parser.add_argument('--prepare', type=str, help='准备数据集的源目录')
    parser.add_argument('--train', action='store_true', help='开始训练')
    
    args = parser.parse_args()
    
    if args.prepare:
        prepare_dataset(args.prepare)
    elif args.train:
        main()
    else:
        parser.print_help()
        print("\n示例用法:")
        print("  1. 准备数据集: python train_plate_model.py --prepare ./dataset")
        print("  2. 开始训练: python train_plate_model.py --train")
