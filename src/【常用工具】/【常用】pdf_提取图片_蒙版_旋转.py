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
        
        # 1. 获取整个页面的旋转角度 (PDF 阅读器显示时的旋转)
        # 如果页面本身被旋转了 90度 或 270度, 提取出来的原图大概率也是歪的
        page_rotation = page.rotation

        images = page.get_images(full=True)
        
        for img_index, img in enumerate(images):
            xref = img[0]
            
            try:
                # 过滤掉那些 60x60 的二维码或极小图标
                # img[2] 和 img[3] 是宽高 (如果原图里没记录,可以使用 extract_image 后判断)
                width, height = img[2], img[3]
                if width < 300 or height < 300:
                    print(f"[跳过小图标] 第 {page_num+1} 页 图 {img_index+1} 尺寸为 {width}x{height}")
                    continue

                base_image = doc.extract_image(xref)
                if not base_image:
                    continue
                    
                image_bytes = base_image["image"]
                image_ext = base_image["ext"]

                # 2. 处理蒙版 (原逻辑)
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
                        pass

                inner_name = img[7] 
                
                # 3. 将字节流转为 PIL 图像并应用页面旋转
                pil_img = Image.open(io.BytesIO(image_bytes))
                if pil_img.mode not in ("RGB", "RGBA"):
                    pil_img = pil_img.convert("RGB")

                if has_mask and pil_mask:
                    pil_img = pil_img.convert("RGB")
                    pil_img.putalpha(pil_mask)
                
                # ===== 核心: 根据页面旋转角度旋转图片 =====
                # PyMuPDF 的 page.rotation 可能是 0, 90, 180, 270
                # 我们让 PIL 图像做对应的逆向旋转即可纠正
                if page_rotation != 0:
                    # PIL.rotate 正数为逆时针, 负数为顺时针
                    # PDF 的 /Rotate 是顺时针, 所以要转回来
                    if page_rotation == 90:
                        pil_img = pil_img.rotate(-90, expand=True)
                    elif page_rotation == 180:
                        pil_img = pil_img.rotate(180, expand=True)
                    elif page_rotation == 270:
                        pil_img = pil_img.rotate(90, expand=True)

                # 4. 保存
                if has_mask and pil_mask:
                    output_path = os.path.join(output_dir, f"page{page_num+1}_img{img_index+1}_masked_{inner_name}.png")
                    pil_img.save(output_path, "PNG")
                    print(f"[蒙版原图+旋转] {output_path}")
                else:
                    # 如果有旋转或蒙版,建议统一存为 PNG 避免压缩失真
                    if page_rotation != 0 or has_mask:
                        output_path = os.path.join(output_dir, f"page{page_num+1}_img{img_index+1}_{inner_name}.png")
                        pil_img.save(output_path, "PNG")
                    else:
                        output_path = os.path.join(output_dir, f"page{page_num+1}_img{img_index+1}{inner_name}.{image_ext}")
                        with open(output_path, "wb") as f:
                            f.write(image_bytes)
                    print(f"[直接保存] {output_path} (页面旋转角度: {page_rotation}°)")

            except Exception as e:
                print(f"[严重错误] 第 {page_num+1} 页第 {img_index+1} 张图处理失败: {e}")

    doc.close()
    print("全部处理完成！")


if __name__ == "__main__":
    # 替换成你自己的路径
    INPUT_FILE = "/Volumes/西数4T外置/百度网盘默认下载/物理寒假营打印卷+(2) (1).pdf" 
    PAGE_RANGE = "1-1000"

    if os.path.isfile(INPUT_FILE):
        base_name, ext = os.path.splitext(INPUT_FILE)
        output_dir = f"{base_name}_images_masked_ratate"
        extract_pdf_images(pdf_path=INPUT_FILE, page_range=PAGE_RANGE, output_dir=output_dir)
    elif os.path.isdir(INPUT_FILE):
        def callback_func(input_file, output_file):
            base_name, ext = os.path.splitext(input_file)
            output_dir = f"{base_name}_images_masked_ratate"
            extract_pdf_images(pdf_path=input_file, page_range=PAGE_RANGE, output_dir=output_dir)
        batch_process_file_with_callback(input_dir=INPUT_FILE, output_dir="NO_SAVE", callback_func=callback_func)
    else:
        print(f"【错误】:输入路径既不是文件也不是目录 -> {INPUT_FILE}")