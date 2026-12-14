import fitz  # PyMuPDF
import re

def replace_colors(input_pdf, output_pdf):
    doc = fitz.open(input_pdf)

    # 匹配原颜色命令
    gray_pattern = re.compile(rb"/Cs1\s+cs\s+0\.498\s+sc")
    red_pattern = re.compile(rb"/Cs2\s+cs\s+1\s+0\s+0\s+sc")

    # 新颜色命令：灰色->绿色，红色->蓝色
    gray_repl = b"/Cs2 cs 0 1 0 sc"
    red_repl = b"/Cs2 cs 0 0 1 sc"

    gray_repl = b"/Cs2 cs 1 1 1 sc"
    red_repl = b"/Cs2 cs 1 1 1 sc"

    total_gray = 0
    total_red = 0

    for page in doc:
        # 获取页面所有内容流的 xref 列表
        contents_xrefs = page.get_contents()
        if not contents_xrefs:
            continue

        for xref in contents_xrefs:
            # 从对应 xref 读取解压后的内容流
            content = doc.xref_stream(xref)
            if not content:
                continue

            new_content, n_gray = gray_pattern.subn(gray_repl, content)
            new_content, n_red = red_pattern.subn(red_repl, new_content)

            if n_gray > 0 or n_red > 0:
                # 将修改后的内容流写回同一个 xref
                doc.update_stream(xref, new_content)
                total_gray += n_gray
                total_red += n_red
                print(f"第 {page.number + 1} 页, xref {xref}: 灰色->绿色 {n_gray} 处, 红色->蓝色 {n_red} 处")

    doc.save(output_pdf, clean=True)
    doc.close()

    print(f"\n完成。总计: 灰色->绿色 {total_gray} 处, 红色->蓝色 {total_red} 处。输出: {output_pdf}")
if __name__ == "__main__":
    input_pdf = "/Volumes/西数4T外置/百度网盘默认下载/电分考研院校历年真题简答题汇总（2027版火哥整理）_副本.pdf"
    output_pdf = "/Volumes/西数4T外置/百度网盘默认下载/电分考研院校历年真题简答题汇总（2027版火哥整理）_副本33.pdf"

    replace_colors(input_pdf, output_pdf)