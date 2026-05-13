"""
Need transformers < 5.0
"""


from PIL import Image
from surya.foundation import FoundationPredictor
from surya.recognition import RecognitionPredictor
from surya.detection import DetectionPredictor

PIC_PATH = '../../assets/'


def main():
    examples = ("CNN.png", "TA75458P.PDF.png", "gost.gif")

    print('loading surya')
    foundation_predictor = FoundationPredictor()
    recognition_predictor = RecognitionPredictor(foundation_predictor)
    detection_predictor = DetectionPredictor()

    for pic in examples:
        try:
            image = Image.open(PIC_PATH + pic)
        except Exception as e:
            print(f'Fail to open pic {pic}: {e}' )
            continue

        predictions = recognition_predictor([image], det_predictor=detection_predictor)

        with open(f'{PIC_PATH}{pic}_surya.txt', 'w', encoding='UTF-8') as f:
            print(f'{pic}\n----')

            for prediction in predictions:
                text_lines = prediction.text_lines
                image_bbox = prediction.image_bbox
                for text in text_lines:
                    print(text.text)
                    f.write(text.text + '\n')
        print('----')


if __name__ == '__main__':
    main()