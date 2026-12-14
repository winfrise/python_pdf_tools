import fitz
import re
import os, sys
from collections import Counter
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import parse_page_range

def render_color(r, g, b):
    """直接接受 0-255 的 RGB 整数，渲染终端色块"""
    return f"\033[48;2;{r};{g};{b}m      \033[0m RGB({r:3d},{g:3d},{b:3d})"

def analyze_pdf_colors(pdf_path, pages):
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    target_pages = parse_page_range(pages, total_pages)

    for page_index in target_pages:
        print(f"\n正在分析第 {page_index + 1} 页...")
        page = doc[page_index]
        
        # ==========================================
        # 方案 A：底层内容流正则匹配 (抓取文字和矢量颜色)
        # ==========================================
        WS = r'[ \t\r\n]+'
        NUM = r'(?:\d+\.?\d*|\.\d+)' 
        
        # 改进的正则：不要求 cs 和 scn 紧挨着，同时支持 sc 和 scn，支持 k
        patterns = [
            re.compile(rf"({NUM}){WS}({NUM}){WS}({NUM}){WS}(rg|RG)\b"),  # RGB
            re.compile(rf"({NUM}){WS}(g|G)\b"),                          # Gray
            re.compile(rf"({NUM}){WS}({NUM}){WS}({NUM}){WS}({NUM}){WS}(k|K)\b"), # CMYK
            re.compile(rf"({NUM}){WS}({NUM}){WS}({NUM}){WS}(sc|SC|scn|SCN)\b") # 假设当前是 RGB 空间的 scn
        ]

        raw_counter = Counter()
        try:
            content_bytes = page.read_contents()
            if content_bytes:
                content_str = content_bytes.decode('latin-1')
                for pattern in patterns:
                    for match in pattern.finditer(content_str):
                        cmd = match.group(0)
                        parts = cmd.strip().split()
                        
                        # 统一转换为 0-255 整数 RGB
                        if parts[-1] in ['rg', 'RG', 'sc', 'scn', 'SC', 'SCN']:
                            # 如果包含 3 个数字，按 RGB 处理
                            if len(parts) >= 4: 
                                r, g, b = [int(float(x) * 255) for x in parts[:3]]
                                raw_counter[(r,g,b)] += 1
                        elif parts[-1] in ['g', 'G']:
                            val = int(float(parts[0]) * 255)
                            raw_counter[(val,val,val)] += 1
                        elif parts[-1] in ['k', 'K']:
                            # CMYK 简单近似转换为 RGB
                            c, m, y, k = [float(x) for x in parts[:4]]
                            r = int(255 * (1 - c) * (1 - k))
                            g = int(255 * (1 - m) * (1 - k))
                            b = int(255 * (1 - y) * (1 - k))
                            raw_counter[(r,g,b)] += 1
        except Exception as e:
            print(f"流解析异常: {e}")

        # ==========================================
        # 方案 B：像素级渲染提取 (抓取图片、底色、遮挡物)
        # ==========================================
        pixel_counter = Counter()
        try:
            # 将页面渲染为图像 (缩放系数 0.2，降低分辨率以加快统计速度)
            pix = page.get_pixmap(matrix=fitz.Matrix(0.2, 0.2))
            # 遍历像素点
            for y in range(0, pix.height, 2): # 每隔2个像素采样一次
                for x in range(0, pix.width, 2):
                    # 获取 RGBA 或 RGB
                    pixel = pix.pixel(x, y)
                    if len(pixel) >= 3:
                        r, g, b = pixel[0], pixel[1], pixel[2]
                        # 忽略纯白背景 (可选)
                        if (r, g, b) != (255, 255, 255):
                            pixel_counter[(r,g,b)] += 1
        except Exception as e:
            print(f"图像渲染异常: {e}")

        # ==========================================
        # 合并打印结果
        # ==========================================
        print("-" * 70)
        print(f"【方案 A：底层流解析提取】发现 {len(raw_counter)} 种颜色：")
        for rank, (color, count) in enumerate(raw_counter.most_common(10), 1): # 只看前10名
            r, g, b = color
            print(f"{rank:<3} | {render_color(r,g,b)} | 出现 {count} 次")

        print("\n")
        print(f"【方案 B：像素级（含图片/背景色）】提取前 10 种颜色：")
        for rank, (color, count) in enumerate(pixel_counter.most_common(10), 1):
            r, g, b = color
            print(f"{rank:<3} | {render_color(r,g,b)} | 包含 {count} 个像素块")

    doc.close()

if __name__ == "__main__":
    pdf_file = "/Volumes/西数4T外置/百度网盘默认下载/试卷/2026下半年省考第六季行测模考大赛（贵州卷）.pdf"
    pages = "1-5"
    analyze_pdf_colors(pdf_path=pdf_file, pages=pages)