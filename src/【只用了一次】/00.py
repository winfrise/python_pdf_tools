import fitz  # PyMuPDF
import re
import sys

def replace_all_internal_colors(input_pdf, output_pdf):
    doc = fitz.open(input_pdf)
    
    # 定义我们要匹配的原颜色代码
    # 你的原文件里：灰色是 /Cs1 cs 0.498 sc, 红色是 /Cs2 cs 1 0 0 sc
    # 同时预防其他常见的灰色/红色代码
    patterns = [
        # 原文件中的特定灰色
        (re.compile(rb"/Cs1\s+cs\s+0\.498\s+sc"), b"/Cs2 cs 0 1 0 sc"), 
        # 原文件中的特定红色
        (re.compile(rb"/Cs2\s+cs\s+1\s+0\s+0\s+sc"), b"/Cs2 cs 0 0 1 sc"),
        
        # 备用：常见的灰度 (例如 0.8 g, 0.5 g, 0.3 g)
        (re.compile(rb"(?<![\d.])0\.\d+\s+g\b"), b"0 1 0 g"),
        # 备用：常见的 RGB 灰色 (r=g=b)
        (re.compile(rb"(?<![\d.])([0-9.]+)\s+\1\s+\1\s+rg\b"), b"0 1 0 rg"),
        # 备用：常见的 RGB 红色
        (re.compile(rb"(?<![\d.])1\s+0\s+0\s+rg\b"), b"0 0 1 rg"),
    ]

    total_replaced = 0
    processed_xrefs = set()  # 避免重复处理同一个对象

    # 1. 先遍历所有页面，收集它们的 Contents
    xrefs_to_process = set()
    for page in doc:
        for xref in page.get_contents():
            xrefs_to_process.add(xref)
            
    # 2. 深度挖掘：找出页面里引用的所有 Form XObject（水印贴纸）
    # 这些对象可能不直接在 page.get_contents() 里，而是被 /Do 操作符调用
    # 但由于我们可以直接扫描整个 PDF 的流对象，我们可以暴力一点，遍历所有对象
    for xref in range(1, doc.xref_length()):
        if doc.xref_is_stream(xref):
            # 检查这个对象是不是页面内容流或者 Form XObject
            # 我们干脆把所有流都试一遍，反正能匹配到颜色代码就替换
            xrefs_to_process.add(xref)

    print(f"正在扫描 {len(xrefs_to_process)} 个内容流对象...")

    for xref in xrefs_to_process:
        if xref in processed_xrefs:
            continue
        processed_xrefs.add(xref)

        try:
            content = doc.xref_stream(xref)
            if not content:
                continue
                
            # 检查这个流是不是包含了颜色设置命令
            # 大部分内容流是文本类的，图片流 (二进制) 直接跳过
            if b"cs" not in content and b"rg" not in content and b" g" not in content and b"sc" not in content:
                continue
            
            new_content = content
            count_in_this_stream = 0
            
            # 依次应用所有替换规则
            for pattern, repl in patterns:
                new_content, n = pattern.subn(repl, new_content)
                count_in_this_stream += n

            if count_in_this_stream > 0:
                doc.update_stream(xref, new_content)
                total_replaced += count_in_this_stream
                print(f"  [成功] 在对象 xref {xref} 中替换了 {count_in_this_stream} 处颜色")
                
        except Exception as e:
            # 忽略无法处理的二进制流
            pass

    doc.save(output_pdf, clean=True)
    doc.close()

    print(f"\n处理完成！共替换了 {total_replaced} 处颜色。")
    print(f"文件已保存至: {output_pdf}")

if __name__ == "__main__":
    input_pdf = "/Volumes/西数4T外置/百度网盘默认下载/电分考研院校历年真题简答题汇总（2027版火哥整理）.pdf"
    output_pdf = "/Volumes/西数4T外置/百度网盘默认下载/未命名文件夹/华电简答题集合444.pdf"
    
    # 调用函数，目标颜色设为纯绿色 (0, 1, 0)
    replace_all_internal_colors(input_pdf, output_pdf)