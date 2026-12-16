# -*- coding: utf-8 -*-
"""
清空指定的 Form XObject（可传单个名字或名字列表），使其不再绘制任何内容。
支持通过索引删除、删除全部、负数索引倒着删。

用法:
    # 按名字删除（原有功能）
    python F2删除.py input.pdf output.pdf
    
    # 按索引删除（target_name 传 int 或 list[int]）
    blank_fm2(input_pdf, output_pdf, target_name=[0, 1, -1])
    
    # 删除全部（target_name 传 "ALL" 或 "*"）
    blank_fm2(input_pdf, output_pdf, target_name="ALL")
"""

import sys, os
import fitz 
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import batch_process_file_with_callback


def _normalize_names(target_name):
    """把字符串 / 列表 / 元组 / 集合 统一成 set[str] 或 set[int]。"""
    if isinstance(target_name, str):
        return {target_name}
    elif isinstance(target_name, int):
        return {target_name}
    elif isinstance(target_name, (list, tuple, set, frozenset)):
        return set(target_name)
    else:
        raise TypeError(f"target_name 类型不支持: {type(target_name)!r}，"
                        f"请传入 str / int / list/tuple/set[str|int]")


def blank_fm2(input_pdf: str, output_pdf: str, target_name="Fm3", try_run=True):
    target_items = _normalize_names(target_name)
    if not target_items:
        print("target_name 为空，未做任何处理")
        return

    # 判断模式
    delete_all = ("ALL" in target_items or "*" in target_items)
    name_targets = {str(x) for x in target_items if isinstance(x, str) and x not in ("ALL", "*")}
    index_targets = {int(x) for x in target_items if isinstance(x, int)}

    # 用于描述输出
    desc_parts = []
    if delete_all:
        desc_parts.append("全部")
    if name_targets:
        desc_parts.append("名字:" + ",".join(sorted(name_targets)))
    if index_targets:
        desc_parts.append("索引:" + ",".join(map(str, sorted(index_targets))))
    name_desc = " | ".join(desc_parts)

    doc = fitz.open(input_pdf)
    found = 0

    for pno, page in enumerate(doc):
        xobjects = page.get_xobjects()  # 返回 (xref, name, ...) 列表
        total = len(xobjects)

        # 计算本页需要删除的索引集合
        indices_to_delete = set()
        if delete_all:
            indices_to_delete = set(range(total))
        else:
            for idx in index_targets:
                real_idx = idx if idx >= 0 else total + idx  # 负数倒着数
                if 0 <= real_idx < total:
                    indices_to_delete.add(real_idx)
                else:
                    print(f"page {pno+1}: 索引 {idx} 越界（共 {total} 个 XObject）", flush=True)

        for i, xo in enumerate(xobjects):
            xref, name = xo[0], xo[1]

            match = False
            if delete_all:
                match = True
            elif i in indices_to_delete:
                match = True
            elif name in name_targets:
                match = True

            if not match:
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
                # 用一个空流替换，变成什么都不画
                doc.update_stream(xref, b" ")

            found += 1

    if found == 0:
        print(f"未找到目标 [{name_desc}]，请检查名字/索引是否正确")
        # doc.close()
        # return

    print(f"共处理 {found} 个 XObject（目标: [{name_desc}]），开始保存 -> {output_pdf}")
    doc.save(output_pdf, garbage=4, deflate=True)
    doc.close()
    print("完成")


if __name__ == "__main__":

    # 用法
    # 删除第 1 个和最后一个
    # blank_fm2(input_pdf, output_pdf, target_name=[0, -1], try_run=False)

    # # 删除全部
    # blank_fm2(input_pdf, output_pdf, target_name="ALL", try_run=False)

    # # 按名字删除（原有）
    # blank_fm2(input_pdf, output_pdf, target_name=["Fm1", "Fm2"], try_run=False)

    # # 名字 + 索引混用
    # blank_fm2(input_pdf, output_pdf, target_name=["Fm1", 0, -1], try_run=False)

    input_path = "/Volumes/西数4T外置/百度网盘默认下载/解密/BST-BMI325-DS000-Tinno-05.pdf"
    target_name = ["ALL"]  # 支持 str / int / list；"ALL" 表示全部
    try_run = False

    output_suffix = "标记" if try_run else "去水印"
    # 生成输出文件名时把列表拼起来，避免出现非法字符
    if isinstance(target_name, (list, tuple, set)):
        name_tag = "_".join(map(str, target_name))
    else:
        name_tag = str(target_name)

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


