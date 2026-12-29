# CCPD数据集转换脚本
# 将CCPD数据集转换为训练所需的格式

import os
import glob
import shutil
import argparse

# CCPD原始编码字符集（用于解析CCPD文件名）
CCPD_PROVINCES = [
    '皖', '沪', '津', '渝', '冀', '晋', '蒙', '辽', '吉', '黑',
    '苏', '浙', '京', '闽', '赣', '鲁', '豫', '鄂', '湘', '粤',
    '桂', '琼', '川', '贵', '云', '陕', '甘', '青', '宁', '新',
    '使', '领'
]
CCPD_ALPHANUM = [
    'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'J', 'K',
    'L', 'M', 'N', 'P', 'Q', 'R', 'S', 'T', 'U', 'V',
    'W', 'X', 'Y', 'Z',
    '0', '1', '2', '3', '4', '5', '6', '7', '8', '9'
]

def parse_ccpd_filename(filename):
    """
    解析CCPD文件名，提取车牌信息
    CCPD编码规则：
    - 第1个字符（位置0）：省份索引（0-31）
    - 第2-7/8个字符：字母/数字索引（0-33，其中0-23是字母，24-33是数字）
    """
    basename = os.path.splitext(filename)[0]
    parts = basename.split('-')
    
    if len(parts) >= 5:
        char_part = parts[4]
        char_codes = char_part.split('_')
        
        if 7 <= len(char_codes) <= 8:
            plate = ''
            valid = True
            
            for i, code in enumerate(char_codes[:8]):
                try:
                    idx = int(code)
                    
                    if i == 0:
                        if 0 <= idx < len(CCPD_PROVINCES):
                            plate += CCPD_PROVINCES[idx]
                        else:
                            valid = False
                            break
                    else:
                        if 0 <= idx < len(CCPD_ALPHANUM):
                            plate += CCPD_ALPHANUM[idx]
                        else:
                            valid = False
                            break
                except ValueError:
                    valid = False
                    break
            
            if valid and 7 <= len(plate) <= 8:
                return plate
    
    return None

def load_images_from_dir(ccpd_dir, max_per_dir=30000):
    """
    从一个CCPD目录加载图片，最多加载max_per_dir张
    """
    all_images = []
    
    # 常用子目录列表（包括CCPD2019和CCPD2020）
    subdirs = ['ccpd_base', 'ccpd_blur', 'ccpd_challenge', 'ccpd_db', 
               'ccpd_fn', 'ccpd_np', 'ccpd_rotate', 'ccpd_tilt', 'ccpd_weather',
               'train', 'val', 'test', 'ccpd_green', 'green',
               'ccpd2020', 'ccpd_green_train', 'green_train', 'new_energy']
    
    for subdir in subdirs:
        subdir_path = os.path.join(ccpd_dir, subdir)
        if os.path.isdir(subdir_path):
            images = glob.glob(os.path.join(subdir_path, '*.jpg'))
            images += glob.glob(os.path.join(subdir_path, '*.png'))  # 支持png格式
            all_images.extend(images)
            print(f"  找到 {subdir}: {len(images)} 张")
    
    # 扫描根目录
    root_images = glob.glob(os.path.join(ccpd_dir, '*.jpg'))
    root_images += glob.glob(os.path.join(ccpd_dir, '*.png'))
    if root_images:
        all_images.extend(root_images)
        print(f"  找到根目录: {len(root_images)} 张")
    
    # 如果还是没找到，尝试递归扫描所有子目录
    if not all_images:
        print(f"  未在常用目录找到图片，尝试递归扫描...")
        for dirpath, dirnames, filenames in os.walk(ccpd_dir):
            # 跳过隐藏目录和系统目录
            if os.path.basename(dirpath).startswith('.'):
                continue
            for filename in filenames:
                if filename.lower().endswith(('.jpg', '.png')):
                    all_images.append(os.path.join(dirpath, filename))
        print(f"  递归扫描完成，找到 {len(all_images)} 张")
    
    # 如果还是没找到，检查是否有嵌套的同名目录
    if not all_images:
        nested_dir = os.path.join(ccpd_dir, os.path.basename(ccpd_dir))
        if os.path.isdir(nested_dir):
            print(f"  尝试嵌套目录: {nested_dir}")
            for dirpath, dirnames, filenames in os.walk(nested_dir):
                if os.path.basename(dirpath).startswith('.'):
                    continue
                for filename in filenames:
                    if filename.lower().endswith(('.jpg', '.png')):
                        all_images.append(os.path.join(dirpath, filename))
            print(f"  嵌套目录扫描完成，找到 {len(all_images)} 张")
    
    # 打乱并限制数量
    import random
    random.shuffle(all_images)
    if len(all_images) > max_per_dir:
        all_images = all_images[:max_per_dir]
        print(f"  限制为 {max_per_dir} 张")
    
    return all_images

def process_ccpd_dataset(ccpd_dirs, output_dir, train_ratio=0.8, max_per_dir=30000):
    """
    处理多个CCPD数据集目录
    :param ccpd_dirs: 多个CCPD目录列表
    :param output_dir: 输出目录
    :param train_ratio: 训练集比例
    :param max_per_dir: 每个目录最多加载的图片数
    """
    all_images = []
    
    for i, ccpd_dir in enumerate(ccpd_dirs):
        print(f"处理目录 {i+1}/{len(ccpd_dirs)}: {ccpd_dir}")
        images = load_images_from_dir(ccpd_dir, max_per_dir)
        all_images.extend(images)
        print(f"  本目录加载 {len(images)} 张\n")
    
    print(f"\n共找到 {len(all_images)} 张图片")
    
    if not all_images:
        print("错误: 没有找到任何图片！")
        return
    
    # 打乱所有图片
    import random
    random.shuffle(all_images)
    
    # 划分训练集和验证集
    split_idx = int(len(all_images) * train_ratio)
    train_images = all_images[:split_idx]
    val_images = all_images[split_idx:]
    
    print(f"训练集: {len(train_images)} 张")
    print(f"验证集: {len(val_images)} 张")
    
    # 创建输出目录
    train_image_dir = os.path.join(output_dir, 'train', 'images')
    val_image_dir = os.path.join(output_dir, 'val', 'images')
    
    # 清空旧目录
    if os.path.exists(train_image_dir):
        shutil.rmtree(train_image_dir)
    if os.path.exists(val_image_dir):
        shutil.rmtree(val_image_dir)
    
    os.makedirs(train_image_dir, exist_ok=True)
    os.makedirs(val_image_dir, exist_ok=True)
    
    # 处理训练集
    train_labels = []
    failed_train = 0
    for i, img_path in enumerate(train_images):
        filename = os.path.basename(img_path)
        plate = parse_ccpd_filename(filename)
        
        if plate and 7 <= len(plate) <= 8:
            # 使用纯ASCII文件名，避免中文编码问题
            new_filename = f"plate_{i:08d}.jpg"
            new_path = os.path.join(train_image_dir, new_filename)
            shutil.copy(img_path, new_path)
            train_labels.append(f"{new_filename} {plate}")
        else:
            failed_train += 1
            if failed_train <= 3:
                print(f"解析失败: {filename}")
    
    # 处理验证集
    val_labels = []
    failed_val = 0
    for i, img_path in enumerate(val_images):
        filename = os.path.basename(img_path)
        plate = parse_ccpd_filename(filename)
        
        if plate and 7 <= len(plate) <= 8:
            # 使用纯ASCII文件名，避免中文编码问题
            new_filename = f"plate_{i:08d}.jpg"
            new_path = os.path.join(val_image_dir, new_filename)
            shutil.copy(img_path, new_path)
            val_labels.append(f"{new_filename} {plate}")
        else:
            failed_val += 1
    
    # 保存标签文件
    os.makedirs(os.path.join(output_dir, 'train'), exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'val'), exist_ok=True)
    
    with open(os.path.join(output_dir, 'train', 'labels.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(train_labels))
    
    with open(os.path.join(output_dir, 'val', 'labels.txt'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(val_labels))
    
    print(f"\n数据集转换完成！")
    print(f"训练集标签: {len(train_labels)} 条 (失败: {failed_train} 条)")
    print(f"验证集标签: {len(val_labels)} 条 (失败: {failed_val} 条)")
    print(f"输出目录: {output_dir}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='CCPD数据集转换工具')
    parser.add_argument('--input', required=True, nargs='+', help='CCPD数据集根目录（支持多个目录）')
    parser.add_argument('--output', default='D:/plate_data', help='输出目录')
    parser.add_argument('--ratio', type=float, default=0.8, help='训练集比例')
    parser.add_argument('--max_per_dir', type=int, default=30000, help='每个输入目录最多加载的图片数')
    
    args = parser.parse_args()
    
    process_ccpd_dataset(args.input, args.output, args.ratio, args.max_per_dir)