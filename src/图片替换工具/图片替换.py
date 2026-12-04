from tools.generate_image_map import generate_image_map
from tools.replace_pdf_image_by_stream import replace_pdf_image_by_stream

if __name__ == "__main__":
    FOLDER_PATH = "/Volumes/西数4T外置/百度网盘默认下载/00300010771_0924e9f7__提取的图片_调色阶"  # 你的图片文件夹路径

    # 1. 生成 map
    my_image_map = generate_image_map(FOLDER_PATH)

    # 2. 直接传给替换函数
    input_pdf = "/Volumes/西数4T外置/百度网盘默认下载/00300010771_0924e9f7.pdf"
    output_pdf = input_pdf.replace('.pdf', '_替换图片.pdf')

    replace_pdf_image_by_stream(
        pdf_path=input_pdf,
        output_path= output_pdf,
        image_map = my_image_map
    )