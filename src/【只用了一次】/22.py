import fitz
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import parse_page_range

def remove_vector_watermarks(pdf_path, output_path, pages):
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    target_pages = parse_page_range(pages, total_pages)

    for page_index in target_pages:
        page = doc[page_index]
        print(f"正在处理第 {page_index + 1} 页...")

        try:
            # 1. 先尝试通过清除或替换扩展图形状态来移除透明度
            # 水印常常被包裹在带透明度的 /ExtGState 中，比如 /Gs1 gs
            # 将其替换为不透明度为 0 的指令，或者在流中直接删掉这部分
            content_bytes = page.read_contents()
            if content_bytes:
                # 把可能的透明度设置改为极低，让形状不可见
                # 这里找到 /Gs1 gs 并替换为纯白色的填充状态或删除
                content_bytes = content_bytes.replace(b"/Gs1 gs", b"/Gs1 gs 1 w")
                # 把填充色改为白色
                content_bytes = content_bytes.replace(b"/Cs1 cs 0.498 sc", b"/Cs1 cs 1 sc")
                content_bytes = content_bytes.replace(b"/Cs2 cs 1 0 0 sc", b"/Cs2 cs 1 1 1 sc")
                
                content_xrefs = page.get_contents()
                if content_xrefs:
                    doc.update_stream(content_xrefs[0], content_bytes)

            # 2. 强力手段：使用 PyMuPDF 的 xobject 清理
            # 获取页面所有的 xobjects (往往水印会被封装在这里)
            xobjects = page.get_xobjects()
            for xobj in xobjects:
                xref = xobj[0]  # XObject 的 xref 编号
                # 获取 XObject 的流数据
                try:
                    xobj_stream = doc.xref_stream(xref)
                    if xobj_stream:
                        # 检查 XObject 流里是否包含水印的颜色指令
                        if b"0.498 sc" in xobj_stream or b"1 0 0 sc" in xobj_stream or b"0.5 g" in xobj_stream:
                            # 直接把该 XObject 的流覆盖为空白
                            doc.update_stream(xref, b"")
                            print(f"  ✅ 已清空包含水印的 XObject (xref: {xref})")
                except Exception as e:
                    pass

            # 3. 终极必杀：如果水印是直接画在页面上的，用页面绘图方法将其遮盖
            # （由于你已经确认它是形状，覆盖是最安全的做法）
            # 如果你希望白底覆盖，可以使用这个：
            # page.draw_rect(page.rect, color=(1, 1, 1), fill=(1, 1, 1), overlay=True)
            
        except Exception as e:
            print(f"  ❌ 处理第 {page_index + 1} 页时出错: {e}")

    doc.save(output_path, garbage=4, deflate=True)
    doc.close()
    print(f"\n处理完成！已保存为: {output_path}")

if __name__ == "__main__":
    input_pdf = "/Volumes/西数4T外置/百度网盘默认下载/未命名文件夹/华电简答题集合.pdf"
    output_pdf = "/Volumes/西数4T外置/百度网盘默认下载/未命名文件夹/华电简答题集合_已去水印.pdf"
    pages = "1-5" 
    
    remove_vector_watermarks(input_pdf, output_pdf, pages)