# -*- coding: utf-8 -*-
"""
清空指定的 Form XObject（可传单个名字或名字列表），使其不再绘制任何内容。
用法:
    python F2删除.py input.pdf output.pdf
"""

import sys, os
import fitz 
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import batch_process_file_with_callback




def _normalize_names(target_name):
    """把字符串 / 列表 / 元组 / 集合 统一成 set[str]。"""
    if isinstance(target_name, str):
        return {target_name}
    elif isinstance(target_name, (list, tuple, set, frozenset)):
        return {str(n) for n in target_name}
    else:
        raise TypeError(f"target_name 类型不支持: {type(target_name)!r}，"
                        f"请传入 str 或 list/tuple/set[str]")


def blank_fm2(input_pdf: str, output_pdf: str, target_name="Fm3", try_run=True):
    target_names = _normalize_names(target_name)
    if not target_names:
        print("target_name 为空，未做任何处理")
        return

    name_desc = ", ".join(sorted(target_names))
    doc = fitz.open(input_pdf)
    found = 0

    for pno, page in enumerate(doc):
        # get_xobjects() 返回 (xref, name, ...) 的列表
        for xo in page.get_xobjects():
            xref, name = xo[0], xo[1]
            if name not in target_names:
                continue

            if try_run:
                rect_tuple = xo[3]
                xobject_rect = fitz.Rect(rect_tuple)
                page.draw_rect(
                    xobject_rect,
                    color=(0, 1, 0),  # 绿色边框
                    fill=(0, 1, 0),   # 绿色填充
                    width=2
                )
            else:
                # print(f"page {pno+1}: 找到 {name} (xref={xref})，清空其内容流", flush=True)
                # 用一个空流替换，变成什么都不画
                doc.update_stream(xref, b" ")

            found += 1

    if found == 0:
        print(f"未找到 [{name_desc}]，请检查名字是否正确")
        # doc.close()
        # return

    print(f"共处理 {found} 个 XObject（目标: [{name_desc}]），开始保存 -> {output_pdf}")
    doc.save(output_pdf, garbage=4, deflate=True)
    doc.close()
    print("完成")


if __name__ == "__main__":
    input_path = "/Volumes/西数4T外置/百度网盘默认下载/用所选项目新建的文件夹 2/初二语文培训班学习用书-秋下-全国版A加-讲义2-正文_删除图片.pdf"
    target_name = ["Fm1", "Fm2"]  # Fm1, Fm2, Fm0
    try_run = False

    output_suffix = "标记" if try_run else "去水印"
    # 生成输出文件名时把列表拼起来，避免出现非法字符
    name_tag = target_name if isinstance(target_name, str) else "_".join(map(str, target_name))

    if os.path.isfile(input_path):
        output_path = input_path.replace('.pdf', f'_去水印_{output_suffix}_{name_tag}.pdf')
        blank_fm2(
            input_path, 
            output_path, 
            target_name, 
            try_run=try_run
        )
    elif os.path.isdir(input_path):
        def callback_func(input_file, output_file):
            blank_fm2(
                input_file, 
                output_file, 
                target_name, 
                try_run=try_run
            )

        input_dir = input_path
        output_dir = f"{input_dir}__去水印_{output_suffix}_{name_tag}"
        batch_process_file_with_callback(
            input_dir=input_dir, 
            output_dir=output_dir,
            callback_func=callback_func    
        )
    else:
        print(f"【错误】：输入路径既不是文件也不是目录 -> {input_path}")