#!/usr/bin/env python3
"""
生成新光标主题
基于 dark-sense 参考光标，修改颜色生成新主题
"""

import os
import struct

# 路径配置
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.join(BASE_DIR, "dark-sense", "cursors")
OUT_DIR = os.path.join(BASE_DIR, "NewTheme", "cursors")

# 图像数据块头长度
IMAGE_HEADER_SIZE = 36

# 新主题颜色配置 (RGB)
# 根据主题风格设置填充色和边框色
FILL_COLOR = (R, G, B)      # 填充颜色
BORDER_COLOR = (R, G, B)    # 边框颜色

def convert_pixel(a, b, g, r):
    """
    将像素颜色转换为新主题颜色

    注意：Xcursor 使用 BGRA 格式，输入参数顺序为 (Alpha, Blue, Green, Red)
    """
    if a == 0:
        return (a, b, g, r)  # 保持透明

    # 计算亮度 (使用RGB值)
    brightness = (r + g + b) / 3

    # 根据亮度决定颜色转换策略
    # 深色区域 -> 边框色
    # 浅色区域 -> 填充色
    # 中等亮度 -> 混合色

    if brightness < 80:  # 深色 -> 边框
        new_r = int(BORDER_COLOR[0] * brightness / 80)
        new_g = int(BORDER_COLOR[1] * brightness / 80)
        new_b = int(BORDER_COLOR[2] * brightness / 80)
    elif brightness > 180:  # 浅色 -> 填充
        blend = brightness / 255
        new_r = int(FILL_COLOR[0] * blend)
        new_g = int(FILL_COLOR[1] * blend)
        new_b = int(FILL_COLOR[2] * blend)
    else:  # 中等亮度 -> 渐变
        ratio = (brightness - 80) / 100
        new_r = int(BORDER_COLOR[0] + (FILL_COLOR[0] - BORDER_COLOR[0]) * ratio)
        new_g = int(BORDER_COLOR[1] + (FILL_COLOR[1] - BORDER_COLOR[1]) * ratio)
        new_b = int(BORDER_COLOR[2] + (FILL_COLOR[2] - BORDER_COLOR[2]) * ratio)

    # 确保值在范围内
    new_r = max(0, min(255, new_r))
    new_g = max(0, min(255, new_g))
    new_b = max(0, min(255, new_b))

    # 返回 BGRA 格式：(Alpha, Blue, Green, Red)
    return (a, new_b, new_g, new_r)

def generate_cursor(cursor_name):
    """生成单个光标文件"""
    ref_path = os.path.join(REF_DIR, cursor_name)
    out_path = os.path.join(OUT_DIR, cursor_name)

    if not os.path.exists(ref_path):
        print(f"参考文件不存在: {cursor_name}")
        return False

    with open(ref_path, 'rb') as f:
        data = f.read()

    # 验证格式
    if data[0:4] != b'Xcur':
        print(f"非 Xcursor 文件: {cursor_name}")
        return False

    # 解析 TOC
    ntoc = struct.unpack('<I', data[12:16])[0]
    toc_entries = []
    for i in range(ntoc):
        offset = 16 + i * 12
        toc_entries.append({
            'type': struct.unpack('<I', data[offset:offset+4])[0],
            'size': struct.unpack('<I', data[offset+4:offset+8])[0],
            'position': struct.unpack('<I', data[offset+8:offset+12])[0]
        })

    # 复制原始结构，修改像素颜色
    new_data = bytearray(data)

    for entry in toc_entries:
        pos = entry['position']
        size = entry['size']
        pixel_start = pos + IMAGE_HEADER_SIZE
        pixel_size = size * size * 4

        for i in range(pixel_start, pixel_start + pixel_size, 4):
            # 正确读取 BGRA 格式：byte0=B, byte1=G, byte2=R, byte3=A
            b, g, r, a = data[i], data[i+1], data[i+2], data[i+3]
            new_a, new_b, new_g, new_r = convert_pixel(a, b, g, r)
            # 正确写入 BGRA 格式：B, G, R, A
            new_data[i] = new_b      # Blue
            new_data[i+1] = new_g    # Green
            new_data[i+2] = new_r    # Red
            new_data[i+3] = new_a    # Alpha

    with open(out_path, 'wb') as f:
        f.write(new_data)

    print(f"生成: {cursor_name}")
    return True

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    cursor_files = [f for f in os.listdir(REF_DIR)
                    if os.path.isfile(os.path.join(REF_DIR, f))]

    print(f"开始生成 {len(cursor_files)} 个光标文件...")

    success = 0
    for name in sorted(cursor_files):
        try:
            if generate_cursor(name):
                success += 1
        except Exception as e:
            print(f"错误: {name} - {e}")

    print(f"完成! 成功生成 {success}/{len(cursor_files)} 个文件")

if __name__ == '__main__':
    main()
