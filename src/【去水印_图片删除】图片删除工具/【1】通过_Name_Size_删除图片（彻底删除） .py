import pymupdf
import os,sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils import batch_process_file_with_callback

def delete_images_by_name(
    input_path: str,
    output_path: str,
    names_to_delete: list[str],
    is_image_size_match
) -> dict:
    """
    根据图片内部名称删除 PDF 中的图片（支持批量）。

    参数:
        input_path: 输入 PDF 路径
        output_path: 输出 PDF 路径
        names_to_delete: 要删除的图片内部名称列表，例如 ["Im1", "Im3"]

    返回:
        dict: 统计信息，包含被删除的图片 xref 列表
    """
    doc = pymupdf.open(input_path)
    deleted_xrefs = []

    for page in doc:
        # get_images(full=True) 返回:
        # (xref, smask, width, height, bpc, colorspace, alt_colorspace, name, filter, referencer)
        # name 是第 8 个元素 (索引 7)
        for img_info in page.get_images(full=True):
            xref = img_info[0]
            img_name = img_info[7]  # 内部 name

            if img_name in names_to_delete and xref not in deleted_xrefs and is_image_size_match(doc, xref):
                try:
                    doc._deleteObject(xref)          # 替换为底层删除方法
                    deleted_xrefs.append(xref)
                    # print(f"[删除] 页面 {page.number + 1}: xref={xref}, name='{img_name}'")
                except Exception as e:
                    print(f"[跳过] 页面 {page.number + 1}: xref={xref}, name='{img_name}'，原因: {e}")

    # 使用 ez_save 或 garbage=3 + deflate 彻底清理
    doc.ez_save(output_path)
    doc.close()

    print(input_path)
    print(f"\n完成。共删除 {len(deleted_xrefs)} 张图片：{deleted_xrefs}")
    return {"deleted_xrefs": deleted_xrefs}


# ========== 使用示例 ==========
if __name__ == "__main__":
    input_pdf = "/Volumes/西数4T外置/百度网盘默认下载/9/001__去水印_去水印_Fm1_Fm2"

    # 要删除的图片内部名称（可多个）
    target_names = ["Im0"]

    def is_image_size_match(doc, xref):
        try:
            TARGET_WIDTH = 2481
            TARGET_HEIGHT = 3509
            TOLERANCE = 5

            img_info = doc.extract_image(xref)
            if not img_info:
                return False
                
            w = img_info.get("width", 0)
            h = img_info.get("height", 0)

            # 判断宽高是否在允许误差范围内
            width_ok = abs(w - TARGET_WIDTH) <= TOLERANCE
            height_ok = abs(h - TARGET_HEIGHT) <= TOLERANCE
            
            return width_ok and height_ok
        except Exception as e:
            print(f"[警告] 无法获取 xref {xref} 的尺寸信息: {e}")
            return False

    if os.path.isfile(input_pdf):
        output_pdf = input_pdf.replace('.pdf', '_删除图片.pdf')
        delete_images_by_name(
            input_pdf, 
            output_pdf, 
            target_names,
            is_image_size_match,
        )
    elif os.path.isdir(input_pdf):
        def callback_func(input_file, output_file):
            delete_images_by_name(
                input_file, 
                output_file, 
                target_names,
                is_image_size_match
            )

        input_dir = input_pdf
        output_dir = f"{input_dir}_删除图片"
        batch_process_file_with_callback(
            input_dir=input_dir, 
            output_dir=output_dir,
            callback_func=callback_func    
        )
    else:
        print(f"【错误】：输入路径既不是文件也不是目录 -> {input_pdf}")