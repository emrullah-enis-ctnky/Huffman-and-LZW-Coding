from PIL import Image
from collections import Counter
from pathlib import Path
import encoder

def load_image(image_path):
    image = Image.open(image_path)
    if image.mode != 'L':
        print("Resim RGB değil, grayscale'e dönüştürülüyor...")
        image = image.convert('L')  # Convert to grayscale if not already
    return image

def calculate_frequency(piksel_data):
    frequency = Counter(piksel_data)
    return frequency

isim = "coins.png"
orj_isim = isim[:-4]
input_resim = Path("data/input/" + isim)

def main():
    image = load_image(input_resim)
    piksel_data = image.tobytes()   
    frekans = calculate_frequency(piksel_data)
    encoder.encode(frekans, piksel_data, *image.size, orj_isim)  # Pass the image name without extension
    
if __name__ == "__main__":
    main()