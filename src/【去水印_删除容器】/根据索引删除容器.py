import pikepdf


def _in_ranges(container_index, ranges):
    """
    判断顶层容器序号（从 1 开始）是否在指定的 ranges 中。
    ranges 支持格式:
        None                  -> 全部删除
        3                     -> 只删第 3 个
        (2, 5)                -> 删除第 2 到第 5 个（含边界）
        [1, 3, (5, 7)]        -> 删除第1、3、以及5~7
    """
    if ranges is None:
        return True

    if isinstance(ranges, int):
        ranges = [ranges]

    for r in ranges:
        if isinstance(r, int):
            if container_index == r:
                return True
        elif isinstance(r, (tuple, list)) and len(r) == 2:
            start, end = r
            if start <= container_index <= end:
                return True
    return False


def remove_q_containers(input_pdf, output_pdf, ranges=None):
    """
    删除 PDF 内容流中的顶层 q...Q 容器。

    参数:
        input_pdf:  输入 PDF 路径
        output_pdf: 输出 PDF 路径
        ranges:     要删除的顶层容器序号（从 1 开始）。
                    None 表示删除全部；可传 int、tuple(start, end) 或它们的列表。
    返回:
        实际删除的容器总数
    """
    pdf = pikepdf.open(input_pdf)
    total_removed = 0

    for page_idx, page in enumerate(pdf.pages, 1):
        instructions = pikepdf.parse_content_stream(page)
        new_instructions = []
        removed_here = 0
        container_idx = 0  # 当前页顶层容器计数器（从 1 开始）
        i = 0
        n = len(instructions)

        while i < n:
            operands, op = instructions[i]
            op_str = str(op)

            if op_str == "q":
                container_idx += 1
                # 找到对应的 Q
                inner_depth = 1
                j = i + 1
                while j < n and inner_depth > 0:
                    next_op = str(instructions[j][1])
                    if next_op == "q":
                        inner_depth += 1
                    elif next_op == "Q":
                        inner_depth -= 1
                    j += 1

                # 判断当前顶层容器是否需要删除
                if _in_ranges(container_idx, ranges):
                    removed_here += 1
                    i = j  # 跳过整个容器
                    continue
                else:
                    # 保留该容器内的所有指令（不递归拆解）
                    new_instructions.extend(instructions[i:j])
                    i = j
                    continue

            # 非 q 指令保留
            new_instructions.append((operands, op))
            i += 1

        if removed_here:
            page.Contents = pdf.make_stream(
                pikepdf.unparse_content_stream(new_instructions)
            )
            print(f"第 {page_idx} 页: 删除 {removed_here} 个顶层 q...Q 容器")
            total_removed += removed_here

    pdf.save(output_pdf, linearize=True)
    pdf.close()
    return total_removed


if __name__ == "__main__":
    input_pdf = "/Volumes/西数4T外置/Chrome下载目录/天哥事业编600题.pdf"
    output_pdf = input_pdf.replace(".pdf", "_删除容器.pdf")

    # 示例 1：删除所有顶层容器
    # removed = remove_q_containers(input_pdf, output_pdf, ranges=None)

    # 示例 2：只删除第 2 个顶层容器
    # removed = remove_q_containers(input_pdf, output_pdf, ranges=2)

    # 示例 3：删除第 1 到第 3 个，以及第 5 个顶层容器
    removed = remove_q_containers(input_pdf, output_pdf, ranges=[(1, 3), 5])

    print(f"共删除 {removed} 个容器")