import os
from show_score.services.image_conversions import file_2_cv2
from show_score.services.GridBasedFormExtractor import GridBasedFormExtractor

test_folder = "tests/fu_test_files"
image_files = os.listdir(test_folder)
print(image_files)
for image_file in image_files:
    rel_path = f"{test_folder}/{image_file}"
    img = file_2_cv2(rel_path)
    extractor = GridBasedFormExtractor(debug=True, target_width=1700)
    form_data = extractor.extract_form_data(img)
