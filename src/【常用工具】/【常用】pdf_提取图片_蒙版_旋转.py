import fitz  # PyMuPDF
from PIL import Image
import io
import os, sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from utils import parse_page_range, batch_process_file_with_callback
except ImportError:
    def parse_page_range(p_range, total):
        if not p_range: return range(total)
        start, end = p_range.split('-')
        return range(int(start)-1, min(int(end), total))
    def batch_process_file_with_callback(*args, **kwargs): pass


def extract_pdf_images(pdf_path, output_dir, page_range):
    os.makedirs(output_dir, exist_ok=True)
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    target_pages = parse_page_range(page_range, total_pages)

    for page_num in target_pages:
        page = doc[page_num]
        page_rotation = page.rotation

        images = page.get_images(full=True)
        
        for img_index, img in enumerate(images):
            xref = img[0]
            
            try:
                # 提取图片元数据中的宽高
                width, height = img[2], img[3]
                # 过滤极小图标(如 60x60 的二维码)
                if width < 300 or height < 300:
                    continue

                base_image = doc.extract_image(xref)
                if not base_image:
                    continue
                    
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]

                smask_xref = img[1] 
                mask_xref = img[2]   
                target_mask_xref = smask_xref if smask_xref > 0 else mask_xref
                
                has_mask = False
                pil_mask = None
                
                if target_mask_xref > 0:
                    try:
                        mask_base = doc.extract_image(target_mask_xref)
                        if mask_base and "image" in mask_base:
                            mask_bytes = mask_base["image"]
                            pil_mask = Image.open(io.BytesIO(mask_bytes)).convert("L")
                            has_mask = True
                    except Exception:
                        has_mask = False

                inner_name = img[7] 
                
                pil_img = Image.open(io.BytesIO(image_bytes))
                if pil_img.mode not in ("RGB", "RGBA"):
                    pil_img = pil_img.convert("RGB")

                # ===== 核心逻辑: 尺寸不一致,直接放弃蒙版 =====
                if has_mask and pil_mask:
                    if pil_img.size != pil_mask.size:
                        print(f"  [提示] 第 {page_num+1} 页图 {img_index+1} 蒙版尺寸不一致 ({pil_img.size} vs {pil_mask.size}),已放弃使用蒙版。")
                        has_mask = False
                    else:
                        pil_img = pil_img.convert("RGBA")
                        pil_img.putalpha(pil_mask)
                        # 可选:如果你希望透明部分变成白色,可以加下面这两行
                        # white_bg = Image.new("RGBA", pil_img.size, (255, 255, 255, 255))
                        # pil_img = Image.alpha_composite(white_bg, pil_img).convert("RGB")
                
                # ===== 应用页面旋转 =====
                if page_rotation != 0:
                    if page_rotation == 90:
                        pil_img = pil_img.rotate(-90, expand=True)
                    elif page_rotation == 180:
                        pil_img = pil_img.rotate(180, expand=True)
                    elif page_rotation == 270:
                        pil_img = pil_img.rotate(90, expand=True)

                # ===== 保存逻辑 =====
                if has_mask:
                    output_path = os.path.join(output_dir, f"page{page_num+1}_img{img_index+1}_masked_{inner_name}.png")
                    pil_img.save(output_path, "PNG")
                    print(f"[蒙版合成] {output_path}")
                else:
                    # 如果经过了旋转,必须要用 PIL 保存,否则直接写原字节流
                    if page_rotation != 0:
                        output_path = os.path.join(output_dir, f"page{page_num+1}_img{img_index+1}_{inner_name}.png")
                        pil_img.save(output_path, "PNG")
                    else:
                        output_path = os.path.join(output_dir, f"page{page_num+1}_img{img_index+1}{inner_name}.{image_ext}")
                        with open(output_path, "wb") as f:
                            f.write(image_bytes)
                    print(f"[直接保存] {output_path}")

            except Exception as e:
                print(f"[严重错误] 第 {page_num+1} 页第 {img_index+1} 张图处理失败: {e}")

    doc.close()
    print("全部处理完成！")

if __name__ == "__main__":
    INPUT_FILE = "/Volumes/西数4T外置/Chrome下载目录/过磅单+14.pdf" 
    PAGE_RANGE = "1-1000"

    if os.path.isfile(INPUT_FILE):
        base_name, ext = os.path.splitext(INPUT_FILE)
        output_dir = f"{base_name}_extracted_images"
        extract_pdf_images(pdf_path=INPUT_FILE, page_range=PAGE_RANGE, output_dir=output_dir)
    elif os.path.isdir(INPUT_FILE):
        def callback_func(input_file, output_file):
            base_name, ext = os.path.splitext(input_file)
            output_dir = f"{base_name}_extracted_images"
            extract_pdf_images(pdf_path=input_file, page_range=PAGE_RANGE, output_dir=output_dir)
        batch_process_file_with_callback(input_dir=INPUT_FILE, output_dir="NO_SAVE", callback_func=callback_func)
    else:
        print(f"【错误】:输入路径既不是文件也不是目录 -> {INPUT_FILE}")