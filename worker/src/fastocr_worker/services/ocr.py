import easyocr
import numpy as np
from PIL import Image

reader = easyocr.Reader(["en", "ru"], gpu=False)


def ocr_file(fileIn: str, fileOut: str):
    # try:
    image = Image.open(fileIn)
    # except Exception as e:
    #     print(f'Fail to open pic {pic}: {e}')

    image.convert("RGB")
    result = reader.readtext(np.array(image))

    with open(f"{fileIn}_easy.txt", "w", encoding="UTF-8") as f:

        for bbox, text, conf in result:
            print(f"{text} ({conf:.2%})")
            f.write(text + "\n")
