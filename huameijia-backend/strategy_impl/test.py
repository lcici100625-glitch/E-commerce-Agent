from PIL import Image

def resize_image(input_path: str, output_path: str, size: int):
    """
    将800*800 JPG图片缩放为指定尺寸的PNG图片
    
    参数:
        input_path: 输入JPG文件路径
        output_path: 输出PNG文件路径
        size: 目标尺寸(长宽像素)
    """
    with Image.open(input_path) as img:
        # 缩放图片并保存为PNG格式
        img.resize((size, size), Image.BICUBIC).save(
            output_path, 
            format='PNG',
            optimize=True,
            compress_level=9
        )

resize_image(r"C:\Users\Administrator\Downloads\花美家.jpg", r"C:\Users\Administrator\Downloads\108x108.png", 108)
