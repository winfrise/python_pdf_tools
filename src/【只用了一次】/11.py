import fitz
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import parse_page_range

def remove_all_watermarks(pdf_path, output_path, pages):
    """
    读取 PDF，将红色和浅灰色水印的绘制指令替换为白色（隐藏）
    """
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    target_pages = parse_page_range(pages, total_pages)

    # 核心替换规则：通过匹配颜色空间指令和颜色值，把水印颜色改为纯白
    # 注意：指令之间可能带有换行符或多空格，这里覆盖常见的几种变体
    replacement_rules = {
        # 1. 针对红色水印 (/Cs2 cs 1 0 0 sc)
        b"/Cs2 cs 1 0 0 sc": b"/Cs2 cs 1 1 1 sc",
        b"/Cs2 cs 1 0 0 sc\n": b"/Cs2 cs 1 1 1 sc\n",
        
        # 2. 针对灰色水印 (/Cs1 cs 0.498 sc)
        b"/Cs1 cs 0.498 sc": b"/Cs1 cs 1 sc",
        b"/Cs1 cs 0.498 sc\n": b"/Cs1 cs 1 sc\n",
        
        # 3. 如果 PDF 中有显式的 RGB 水印（例如某些字体的着色指令）
        b"1 0 0 rg": b"1 1 1 rg", 
        
        # 4. 如果是显式设置的 Gray 水印（针对 0.498 变为白色）
        b"0.498 g": b"1 g",
    }

    for page_index in target_pages:
        page = doc[page_index]
        print(f"正在处理第 {page_index + 1} 页...")
        
        try:
            content_bytes = page.read_contents()
            if not content_bytes:
                print(f"  第 {page_index + 1} 页没有内容流，跳过。")
                continue
            
            # 执行字节级替换
            modified = False
            new_content = content_bytes
            
            for old_bytes, new_bytes in replacement_rules.items():
                if old_bytes in new_content:
                    new_content = new_content.replace(old_bytes, new_bytes)
                    modified = True
            
            if modified:
                # 获取页面的流引用
                content_xrefs = page.get_contents()
                if content_xrefs:
                    # 直接更新流
                    doc.update_stream(content_xrefs[0], new_content)
                    print(f"  ✅ 已成功替换水印颜色。")
                else:
                    page.clean_contents()
                    page.insert_stream(new_content)
                    print(f"  ✅ 已通过重新插入流的方式替换水印。")
            else:
                print(f"  ⚠️ 未检测到需要替换的水印特征。")
                
        except Exception as e:
            print(f"  ❌ 处理第 {page_index + 1} 页时出错: {e}")

    # 保存文件
    doc.save(output_path, garbage=3, deflate=True)
    doc.close()
    print(f"\n处理完成！已保存为: {output_path}")

if __name__ == "__main__":
    # 请替换为你实际的 PDF 路径
    input_pdf = "/Volumes/西数4T外置/百度网盘默认下载/未命名文件夹/华电简答题集合.pdf"
    output_pdf = "/Volumes/西数4T外置/百度网盘默认下载/未命名文件夹/华电简答题集合_已去水印.pdf"
    pages = "1-5" 
    
    remove_all_watermarks(input_pdf, output_pdf, pages)