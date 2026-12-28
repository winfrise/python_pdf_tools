import pikepdf


def _in_ranges(container_index, ranges):
    """
    判断顶层容器序号（从 1 开始）是否在指定的 ranges 中。
    ranges 支持格式:
        None                  -> 全部
        3                     -> 第 3 个
        (2, 5)                -> 第 2 到第 5 个（含边界）
        [1, 3, (5, 7)]        -> 第 1、3、以及 5~7 个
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


def keep_q_containers(input_pdf, output_pdf, ranges=None):
    """
    按 ranges 保留顶层 q...Q 容器，其余顶层容器删除。

    参数:
        input_pdf:  输入 PDF 路径
        output_pdf: 输出 PDF 路径
        ranges:     要【保留】的顶层容器序号（从 1 开始）。
                    None 表示保留全部（即不删除任何容器）；
                    如果希望 None 表示“不保留/全删”，把下面 keep = ... 改为 False。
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

                # 关键逻辑：在 ranges 中则保留，否则删除
                # 注意：这里 ranges=None 时 _in_ranges 返回 True -> 全部保留。
                # 如果你想 None 表示“全部不保留/全删”，改为:
                # keep = (ranges is not None) and _in_ranges(container_idx, ranges)
                keep = _in_ranges(container_idx, ranges)

                if keep:
                    new_instructions.extend(instructions[i:j])
                else:
                    removed_here += 1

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
    output_pdf = input_pdf.replace(".pdf", "_保留指定容器.pdf")
    ranges = [3] # 2, 3不一样

    # 示例 1：只保留第 1 个顶层容器，其余删除
    # removed = keep_q_containers(input_pdf, output_pdf, ranges=1)

    # 示例 2：保留第 1 到第 2 个顶层容器，其余删除
    # removed = keep_q_containers(input_pdf, output_pdf, ranges=(1, 2))

    # 示例 3：保留第 1、3、以及 5~7 个，其余删除
    removed = keep_q_containers(
        input_pdf,
        output_pdf,
        ranges=ranges,  # [1, 3, (5, 7)]
    )

    print(f"共删除 {removed} 个容器")