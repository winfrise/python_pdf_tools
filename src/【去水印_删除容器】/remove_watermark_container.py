import pikepdf
from pikepdf import Operator


def _find_do_indices(instructions, names=None):
    """names=None 表示匹配所有 Do 指令。"""
    result = []
    for i, (operands, op) in enumerate(instructions):
        if str(op) == "Do" and operands:
            if names is None or str(operands[0]) in names:
                result.append(i)
    return result


def _find_container_bounds(instructions, target_idx):
    depth = 0
    start_idx = None
    for i in range(target_idx, -1, -1):
        op = str(instructions[i][1])
        if op == "Q":
            depth += 1
        elif op == "q":
            if depth == 0:
                start_idx = i
                break
            depth -= 1
    if start_idx is None:
        return None

    depth = 0
    end_idx = None
    for i in range(start_idx, len(instructions)):
        op = str(instructions[i][1])
        if op == "q":
            depth += 1
        elif op == "Q":
            depth -= 1
            if depth == 0:
                end_idx = i
                break
    if end_idx is None:
        return None

    return start_idx, end_idx


def remove_watermark_containers(input_pdf, output_pdf, names=None):
    """
    names=None  -> 删除所有包含 Do 的 q...Q 容器
    names=("X16",) -> 只删包含 /X16 Do 的容器
    """
    name_set = None if names is None else {"/" + n.lstrip("/") for n in names}
    total = 0

    pdf = pikepdf.open(input_pdf)
    try:
        for page in pdf.pages:
            instructions = pikepdf.parse_content_stream(page)
            removed = 0

            while True:
                targets = _find_do_indices(instructions, name_set)
                if not targets:
                    break

                bounds = _find_container_bounds(instructions, targets[0])
                if bounds is None:
                    instructions[targets[0]] = ([], Operator("n"))
                    continue

                start_idx, end_idx = bounds
                instructions = instructions[:start_idx] + instructions[end_idx + 1:]
                removed += 1

            if removed:
                page.Contents = pdf.make_stream(
                    pikepdf.unparse_content_stream(instructions)
                )
                total += removed

        pdf.save(output_pdf, linearize=True)
    finally:
        pdf.close()

    return total


if __name__ == "__main__":

    input_pdf = "/Volumes/西数4T外置/Chrome下载目录/天哥事业编600题.pdf"
    output_pdf = input_pdf.replace('.pdf', '_删除容器.pdf')

    removed = remove_watermark_containers(
        input_pdf=input_pdf,
        output_pdf=output_pdf
    )
    print(f"共删除 {removed} 个容器")


    # # 最基本用法
    # removed = remove_watermark_containers("input.pdf", "output.pdf")
    # print(f"删除了 {removed} 个容器")

    # # 指定多个水印 XObject
    # removed = remove_watermark_containers(
    #     "input.pdf", "output.pdf",
    #     names=("X16", "X17"),
    # )

    # # 同时清理未引用资源
    # removed = remove_watermark_containers(
    #     "input.pdf", "output.pdf",
    #     names=("X16",),
    #     cleanup_unreferenced=True,
    # )