import time
import pymupdf

def remove_red_text(pdf_path, output_path, red_threshold=(0.8, 0.2, 0.2), print_every=10):
    """
    red_threshold: (R_min, G_max, B_max)，用于判断红色
    print_every: 每处理多少页打印一次进度
    """
    doc = pymupdf.open(pdf_path)
    total_pages = doc.page_count
    start = time.time()

    for i, page in enumerate(doc):
        t0 = time.time()

        text_blocks = page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]

        red_rects = []
        for block in text_blocks:
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    rgb = pymupdf.sRGB_to_rgb(span["color"])
                    if (rgb[0] > red_threshold[0] and
                        rgb[1] < red_threshold[1] and
                        rgb[2] < red_threshold[2]):
                        red_rects.append(span["bbox"])

        for rect in red_rects:
            page.add_redact_annot(rect)

        if red_rects:
            page.apply_redactions()

        # 按间隔打印进度（也保证最后一页一定打印）
        if (i + 1) % print_every == 0 or i == total_pages - 1:
            elapsed = time.time() - start
            done = i + 1
            percent = done / total_pages * 100
            # 按已完成页的平均速度估算剩余时间
            eta = elapsed / done * (total_pages - done)
            print(f"进度：{done}/{total_pages} ({percent:.1f}%)  "
                  f"本页命中 {len(red_rects)} 处红色文字  "
                  f"本页耗时 {time.time() - t0:.2f}s  "
                  f"已用 {elapsed:.1f}s  预计剩余 {eta:.1f}s",
                  flush=True)

    doc.save(output_path, garbage=4, deflate=True)
    doc.close()
    print(f"完成，已保存到：{output_path}  总耗时 {time.time() - start:.1f}s")



input_pdf="/Volumes/西数4T外置/百度网盘默认下载/2026年高一数学学科素养培优教师版.pdf"
output_pdf="/Volumes/西数4T外置/百度网盘默认下载/2026年高一数学学科素养培优教师版333.pdf"
remove_red_text(input_pdf, output_pdf)