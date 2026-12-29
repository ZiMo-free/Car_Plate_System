provinces = '京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼使领'
letters = 'ABCDEFGHJKLMNPQRSTUVWXYZ'
digits = '0123456789'

chars = provinces + letters + digits
print(f"省: {len(provinces)}")
print(f"字母: {len(letters)}")
print(f"数字: {len(digits)}")
print(f"总共: {len(chars)}")

# 看看原来的模型保存的是多少类
import torch
import os

model_path = os.path.join(os.path.dirname(__file__), 'models', 'my_custom_plate_model.pth')
if os.path.exists(model_path):
    state_dict = torch.load(model_path)
    print(f"\n保存的模型最后一层 shape: {state_dict['fc_layers.6.weight'].shape}")
    # 计算 num_classes
    output_size = state_dict['fc_layers.6.weight'].shape[0]
    num_classes = output_size // 8  # max_plate_length=8
    print(f"推测保存时的 num_classes: {num_classes}")
