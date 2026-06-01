import easyocr

# import numpy as np
# from PIL import Image

PIC_PATH = "../../assets/"


# def get_next_pic():
#     for i in range(10):
#         print('yield', i)
#         yield "gost.gif"


def main() -> None:
    # examples = (
    #     # "TA75458P.PDF.png",
    #     "gost.gif",
    #     "pr_LFV2B2CD8N5302605.pdf",
    # )

    print("loading easyocr")
    reader = easyocr.Reader(["en", "ru"], gpu=False)

    results = reader.readtext_batched(["../input/gost.png"] * 10)
    print(results)

    # for pic in examples:
    #     print('start', pic)
    #
    #     try:
    #         image = Image.open(PIC_PATH + pic)
    #     except Exception as e:
    #         print(f'Fail to open pic {pic}: {e}' )
    #         continue
    #
    #     image.convert('RGB')
    #     result = reader.readtext(np.array(image))
    #
    #     with open(f'{PIC_PATH}{pic}_easy.txt', 'w', encoding='UTF-8') as f:
    #         print(f'{pic}\n----')
    #
    #         for bbox, text, conf in result:
    #             print(f"{text} ({conf:.2%})")
    #             f.write(text + '\n')
    #     print('----')


if __name__ == "__main__":
    main()
