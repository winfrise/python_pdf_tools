import pikepdf

def remove_all_q_containers(input_pdf, output_pdf):
    pdf = pikepdf.open(input_pdf)
    total_removed = 0

    for page_idx, page in enumerate(pdf.pages, 1):
        instructions = pikepdf.parse_content_stream(page)
        new_instructions = []
        depth = 0
        removed_here = 0
        i = 0
        n = len(instructions)

        while i < n:
            operands, op = instructions[i]
            op_str = str(op)

            if op_str == "q":
                # 开始一个容器：直接找到对应的 Q，跳过整段
                inner_depth = 1
                j = i + 1
                while j < n and inner_depth > 0:
                    next_op = str(instructions[j][1])
                    if next_op == "q":
                        inner_depth += 1
                    elif next_op == "Q":
                        inner_depth -= 1
                    j += 1
                # 跳过 [i, j) 整个容器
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
    output_pdf = input_pdf.replace('.pdf', '_删除容器.pdf')

    removed = remove_all_q_containers(
        input_pdf=input_pdf,
        output_pdf=output_pdf
    )
    print(f"共删除 {removed} 个容器")