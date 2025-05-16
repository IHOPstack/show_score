import cv2
import numpy as np
import pandas as pd
import pytesseract
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass
import matplotlib.pyplot as plt
from thefuzz import fuzz


@dataclass
class FormGrid:
    horizontal_lines: List[int]
    vertical_lines: List[int]


class GridBasedFormExtractor:
    def __init__(self, debug=True, target_width=1700):
        self.debug = debug
        self.target_width = target_width

    def extract_form_data(self, img: np.ndarray) -> Dict:
        normalized_img, scale_factor = self._normalize_image(img)

        if self.debug:
            print(f"Original dimensions: {img.shape}")
            print(f"Normalized dimensions: {normalized_img.shape}")
            plt.figure(figsize=(10, 8))
            plt.subplot(2, 2, 1)
            plt.imshow(cv2.cvtColor(normalized_img, cv2.COLOR_BGR2RGB))
            plt.title("Normalized Image")

        # TODO
        # Implement name/show_id extraction
        name = ""
        show_id = ""

        grid = self._detect_grid(normalized_img)

        grid_orig = FormGrid(
            horizontal_lines=[int(y / scale_factor) for y in grid.horizontal_lines],
            vertical_lines=[int(x / scale_factor) for x in grid.vertical_lines],
        )

        if self.debug:
            print(f"Detected horizontal lines: {len(grid.horizontal_lines)}")
            print(f"Detected vertical lines: {len(grid.vertical_lines)}")

            img_lines = img.copy()
            for y in grid_orig.horizontal_lines:
                cv2.line(img_lines, (0, y), (img.shape[1], y), (0, 255, 0), 2)
            for x in grid_orig.vertical_lines:
                cv2.line(img_lines, (x, 0), (x, img.shape[0]), (255, 0, 0), 2)

            plt.subplot(2, 2, 2)
            plt.imshow(cv2.cvtColor(img_lines, cv2.COLOR_BGR2RGB))
            plt.title("Detected Grid Lines")

        selections, verification_image = self._detect_selections_in_grid(img, grid_orig)

        if self.debug:
            print(f"Detected selections: {selections}")
            plt.tight_layout()
            plt.show()

        return {
            "extracted_data": selections,
            "verification_image": verification_image,
            "name": name,
            "show_id": show_id,
        }

    def _normalize_image(self, image: np.ndarray) -> Tuple[np.ndarray, float]:
        height, width = image.shape[:2]

        scale_factor = self.target_width / width

        new_width = self.target_width
        new_height = int(height * scale_factor)

        resized = cv2.resize(
            image, (new_width, new_height), interpolation=cv2.INTER_AREA
        )

        return resized, scale_factor

    def _detect_grid(self, image: np.ndarray) -> FormGrid:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        height, width = gray.shape

        if self.debug:
            plt.subplot(2, 2, 3)
            plt.imshow(gray, cmap="gray")
            plt.title("Grayscale")

        _, binary = cv2.threshold(gray, 220, 255, cv2.THRESH_BINARY_INV)

        horizontal_kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT, (int(width / 20), 1)
        )
        vertical_kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT, (1, int(height / 20))
        )

        horizontal_lines_img = cv2.morphologyEx(
            binary, cv2.MORPH_OPEN, horizontal_kernel, iterations=2
        )
        vertical_lines_img = cv2.morphologyEx(
            binary, cv2.MORPH_OPEN, vertical_kernel, iterations=2
        )

        if self.debug:
            plt.subplot(2, 2, 4)
            combined_lines = cv2.bitwise_or(horizontal_lines_img, vertical_lines_img)
            plt.imshow(combined_lines, cmap="gray")
            plt.title("Detected Lines")

        horizontal_lines = []
        contours, _ = cv2.findContours(
            horizontal_lines_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            if w > width * 0.6:
                horizontal_lines.append(y + h // 2)

        vertical_lines = []
        contours, _ = cv2.findContours(
            vertical_lines_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            if h > height * 0.6:
                vertical_lines.append(x + w // 2)

        horizontal_lines = sorted(horizontal_lines)
        vertical_lines = sorted(vertical_lines)

        if self.debug:
            print(
                f"Before merging: {len(horizontal_lines)} horizontal, {len(vertical_lines)} vertical"
            )

        horizontal_lines = self._merge_nearby_lines(horizontal_lines, gap=30)
        vertical_lines = self._merge_nearby_lines(vertical_lines, gap=30)

        if self.debug:
            print(
                f"After merging: {len(horizontal_lines)} horizontal, {len(vertical_lines)} vertical"
            )

        cells = []
        for i in range(len(horizontal_lines) - 2):
            row = []
            for j in range(len(vertical_lines)):
                row.append(False)
            cells.append(row)

        print(FormGrid(horizontal_lines, vertical_lines))
        return FormGrid(horizontal_lines, vertical_lines)

    def _merge_nearby_lines(self, lines: List[int], gap: int) -> List[int]:
        if not lines:
            return []

        merged = [lines[0]]
        for line in lines[1:]:
            if line - merged[-1] > gap:
                merged.append(line)
            else:
                merged[-1] = (merged[-1] + line) // 2

        return merged

    def _detect_selections_in_grid(
        self, image: np.ndarray, grid: FormGrid
    ) -> Tuple[Dict, np.ndarray]:
        self.class_values = pd.read_csv(
            "show_score/data/_A FU 1 Show list - Sheet1.csv"
        )["Class"].tolist()
        remaining_classes = self.class_values.copy()

        verification_image = image.copy()

        selections = {}

        leftmost_column_cells = self._get_leftmost_column_cells(grid)

        for cell_boundaries in reversed(leftmost_column_cells):
            if not remaining_classes:
                break

            cell_text = self._extract_text_from_cell(image, cell_boundaries)

            if cell_text:
                matched_class = self._find_matching_class(cell_text, remaining_classes)

                if matched_class:
                    lines = {
                        "top": cell_boundaries["top"],
                        "bottom": cell_boundaries["bottom"],
                        "left": cell_boundaries["left"],
                        "right": cell_boundaries["right"],
                    }

                    if self.debug:
                        print(
                            f"Class '{matched_class}' found in cell at row {cell_boundaries['row_index']}"
                        )
                        self.visualize_class_lines(
                            verification_image, lines, matched_class
                        )

                    answer_idx = self.evaluate_answer_cell_markings(image, grid, lines)

                    if self.debug:
                        print(
                            f"Selected answer for '{matched_class}': {answer_idx + 1 if answer_idx != -1 else 'None'}"
                        )

                    self.visualize_answer_selections(
                        verification_image, grid, lines, answer_idx, matched_class
                    )

                    selections[matched_class] = answer_idx

                    remaining_classes.remove(matched_class)

        if self.debug and remaining_classes:
            print(f"Warning: The following classes were not found: {remaining_classes}")

        if self.debug:
            cv2.imshow("Form Grid Analysis - Classes & Selections", verification_image)
            cv2.waitKey(0)
            cv2.destroyAllWindows()

        print("SELECTIONS: ", selections)
        return selections, verification_image

    def _get_leftmost_column_cells(self, grid: FormGrid) -> List[Dict]:
        cells = []

        vertical_lines = grid.vertical_lines
        horizontal_lines = grid.horizontal_lines

        if len(vertical_lines) < 2 or len(horizontal_lines) < 2:
            return cells

        left_col_left = vertical_lines[0]
        left_col_right = vertical_lines[1]

        for i in range(len(horizontal_lines) - 1):
            cells.append(
                {
                    "top": horizontal_lines[i],
                    "bottom": horizontal_lines[i + 1],
                    "left": left_col_left,
                    "right": left_col_right,
                    "row_index": i,
                }
            )

        return cells

    def _extract_text_from_cell(self, image: np.ndarray, cell_boundaries: Dict) -> str:
        # TODO
        # Remove extraneous cv2 conversions
        padding = 5
        x1, y1 = max(0, int(cell_boundaries["left"]) - padding), max(
            0, int(cell_boundaries["top"]) - padding
        )
        x2, y2 = (
            int(cell_boundaries["right"]) + padding,
            int(cell_boundaries["bottom"]) + padding,
        )

        cell_region = image[y1:y2, x1:x2]

        if len(cell_region.shape) == 3:
            gray_cell = cv2.cvtColor(cell_region, cv2.COLOR_BGR2GRAY)
        else:
            gray_cell = cell_region

        _, binary_cell = cv2.threshold(
            gray_cell, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )

        text = pytesseract.image_to_string(binary_cell, config="--psm 6").strip()

        return text

    def _find_matching_class(
        self, extracted_text: str, remaining_classes: List[str]
    ) -> Optional[str]:
        extracted_text = extracted_text.lower().strip()

        best_match = None
        best_score = 0

        for class_value in remaining_classes:
            if class_value.lower().strip() == extracted_text:
                return class_value

            score = fuzz.ratio(class_value.lower(), extracted_text)
            if score > best_score:
                best_score = score
                best_match = class_value

        return best_match

    def evaluate_answer_cell_markings(
        self, image: np.ndarray, grid: FormGrid, question_box: dict
    ) -> int:
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image

        _, thresholded = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)

        vertical_lines = grid.vertical_lines
        question_center_x = (question_box["left"] + question_box["right"]) / 2
        question_index = -1

        for i in range(len(vertical_lines) - 1):
            if vertical_lines[i] <= question_center_x < vertical_lines[i + 1]:
                question_index = i
                break

        if question_index == -1:
            if self.debug:
                print(
                    f"Warning: Could not locate answer cells for question at {question_box}"
                )
            return -1

        top_line = question_box["top"]
        bottom_line = question_box["bottom"]
        answer_cells = []
        margin = 5

        avg_cell_width = sum(
            vertical_lines[i + 1] - vertical_lines[i]
            for i in range(len(vertical_lines) - 1)
        ) / (len(vertical_lines) - 1)

        for i in range(3):
            cell_index = question_index + i + 1

            # Handle forms with far right grid edge cut off
            if cell_index + 1 < len(vertical_lines):
                cell_left = vertical_lines[cell_index]
                cell_right = vertical_lines[cell_index + 1]
            else:
                cell_left = (
                    vertical_lines[cell_index]
                    if cell_index < len(vertical_lines)
                    else vertical_lines[-1]
                    + avg_cell_width * (cell_index - len(vertical_lines) + 1)
                )
                cell_right = cell_left + avg_cell_width

            cell_roi = thresholded[
                int(top_line + margin) : int(bottom_line - margin),
                int(cell_left + margin) : int(cell_right - margin),
            ]

            if cell_roi.size == 0:
                if self.debug:
                    print(f"Warning: Invalid ROI for answer cell {i+1}")
                answer_cells.append(0)
                continue

            total_pixels = cell_roi.size
            dark_pixels = np.sum(cell_roi > 0)
            filling_level = (dark_pixels / total_pixels) * 100
            answer_cells.append(filling_level)

            if self.debug:
                print(f"Answer cell {i+1} filling level: {filling_level:.2f}%")

        if max(answer_cells) - min(answer_cells) <= 1:
            if self.debug:
                print("All cells have similar filling levels - no answer selected")
            return -1

        if max(answer_cells) < 5:
            if self.debug:
                print("No answer cell appears to be marked")
            return -1

        selected_index = answer_cells.index(max(answer_cells))
        return selected_index

    def visualize_answer_selections(
        self,
        image: np.ndarray,
        grid: FormGrid,
        question_box: dict,
        selected_answer: int,
        class_value: str,
    ):
        if selected_answer == -1:
            return

        vertical_lines = grid.vertical_lines
        question_center_x = (question_box["left"] + question_box["right"]) / 2
        question_index = -1

        for i in range(len(vertical_lines) - 1):
            if vertical_lines[i] <= question_center_x < vertical_lines[i + 1]:
                question_index = i
                break

        if question_index == -1:
            return

        answer_cell_idx = question_index + selected_answer + 1
        if answer_cell_idx + 1 >= len(vertical_lines):
            return

        cell_left = vertical_lines[answer_cell_idx]
        cell_right = vertical_lines[answer_cell_idx + 1]
        cell_top = question_box["top"]
        cell_bottom = question_box["bottom"]

        center_x = int((cell_left + cell_right) / 2)
        center_y = int((cell_top + cell_bottom) / 2)
        radius = int(min((cell_right - cell_left), (cell_bottom - cell_top)) / 4)

        cv2.circle(image, (center_x, center_y), radius, (0, 255, 0), 3)

    def visualize_class_lines(self, image, lines, class_value):
        if lines is None:
            return

        color = (0, 0, 255)
        thickness = 2

        cv2.line(
            image,
            (lines["left"], lines["top"]),
            (lines["right"], lines["top"]),
            color,
            thickness,
        )
        cv2.line(
            image,
            (lines["left"], lines["bottom"]),
            (lines["right"], lines["bottom"]),
            color,
            thickness,
        )
        cv2.line(
            image,
            (lines["left"], lines["top"]),
            (lines["left"], lines["bottom"]),
            color,
            thickness,
        )
        cv2.line(
            image,
            (lines["right"], lines["top"]),
            (lines["right"], lines["bottom"]),
            color,
            thickness,
        )

        cv2.putText(
            image,
            f"Class: {class_value}",
            (lines["left"] + 5, lines["top"] - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2,
        )
