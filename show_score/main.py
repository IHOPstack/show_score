from fastapi import (
    FastAPI,
    File,
    UploadFile,
    Form,
    Depends,
    Request,
    Response,
    HTTPException,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List
import cv2
import numpy as np
import json
import os
import uuid
import base64
from datetime import datetime, timezone
from show_score.services.GridBasedFormExtractor import GridBasedFormExtractor

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def base64_2_cv2(base64_string):
    """Convert a base64 string to a cv2 image"""
    if "," in base64_string:
        base64_string = base64_string.split(",")[1]

    img_bytes = base64.b64decode(base64_string)
    nparr = np.frombuffer(img_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    return img


class DataStore:
    def __init__(self):
        self.data_dir = "./data"
        self.scorecards_file = f"{self.data_dir}/scorecards.json"
        self.scores_file = f"{self.data_dir}/scores.json"
        self.image_dir = f"{self.data_dir}/images"

        os.makedirs(self.data_dir, exist_ok=True)
        os.makedirs(self.image_dir, exist_ok=True)

        if not os.path.exists(self.scorecards_file):
            with open(self.scorecards_file, "w") as f:
                json.dump([], f)

        if not os.path.exists(self.scores_file):
            with open(self.scores_file, "w") as f:
                json.dump([], f)

    def save_scorecard(self, judge_name: str, show_id: str, image_data: bytes) -> dict:
        """Save a scorecard to storage and return the created record"""
        with open(self.scorecards_file, "r") as f:
            scorecards = json.load(f)

        scorecard_id = str(uuid.uuid4())

        submission_date = datetime.now(timezone.utc).isoformat()

        image_filename = f"{scorecard_id}.jpg"
        image_path = os.path.join(self.image_dir, image_filename)

        # Save JPEG image
        with open(image_path, "wb") as f:
            f.write(image_data)

        scorecard = {
            "id": scorecard_id,
            "showId": show_id,
            "judgeName": judge_name,
            "imageURL": f"images/{image_filename}",
            "submissionDate": submission_date,
        }

        scorecards.append(scorecard)
        with open(self.scorecards_file, "w") as f:
            json.dump(scorecards, f, indent=2)

        return scorecard

    def save_scores(self, scorecard_id: str, scores_data: List[dict]):
        """Save scores associated with a scorecard"""
        with open(self.scores_file, "r") as f:
            scores = json.load(f)

        for score_data in scores_data:
            score_entry = {
                "id": str(uuid.uuid4()),
                "scorecardId": scorecard_id,
                "segmentId": score_data["segmentId"],
                "score": score_data["score"],
            }
            scores.append(score_entry)

        with open(self.scores_file, "w") as f:
            json.dump(scores, f, indent=2)


class ScorecardService:
    def __init__(self, data_store: DataStore):
        self.data_store = data_store

    def process_scorecard(
        self, name: str, show_id: str, extracted_data: Dict[str, Any], image_data: bytes
    ) -> dict:
        """Process a single scorecard submission"""
        scorecard = self.data_store.save_scorecard(
            judge_name=name, show_id=show_id, image_data=image_data
        )

        scores_to_save = []
        for segment_id, value in extracted_data.items():
            if isinstance(value, (int, float)) and value != -1:
                scores_to_save.append({"segmentId": segment_id, "score": float(value)})

        if scores_to_save:
            self.data_store.save_scores(scorecard["id"], scores_to_save)

        return scorecard

    def process_multiple_scorecards(self, submissions: List[dict]) -> List[dict]:
        """Process multiple scorecard submissions"""
        results = []
        for submission in submissions:
            result = self.process_scorecard(
                name=submission["name"],
                show_id=submission["show_id"],
                extracted_data=submission["extracted_data"],
                image_data=submission["image_data"],
            )
            results.append(result)
        return results


data_store = DataStore()


def get_scorecard_service():
    return ScorecardService(data_store)


class ImageRequest(BaseModel):
    b64img: str


@app.post("/scorecards/evaluate")
async def process_pass(file: UploadFile = File(...)):
    # Read image as bytes
    image_data = await file.read()

    # Convert to numpy array for OpenCV processing
    nparr = np.frombuffer(image_data, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    # Use your existing GridBasedFormExtractor
    extractor = GridBasedFormExtractor(debug=False, target_width=1700)
    form_data = extractor.extract_form_data(img)

    # Convert verification image to JPEG bytes
    _, buffer = cv2.imencode(".jpg", form_data["verification_image"])

    # Prepare JSON metadata
    metadata = {
        "extracted_data": form_data["extracted_data"],
        "name": form_data.get("name", ""),
        "show_id": form_data.get("show_id", ""),
    }

    # Return the JPEG image with metadata in headers
    return Response(
        content=buffer.tobytes(),
        media_type="image/jpeg",
        headers={"X-Extracted-Data": json.dumps(metadata)},
    )


@app.post("/scorecards/submit")
async def submit_scorecard(
    image: UploadFile = File(...),
    data: str = Form(...),
    service: ScorecardService = Depends(get_scorecard_service),
):
    try:
        # Read the image data
        image_data = await image.read()

        # Parse the JSON data
        scorecard_data = json.loads(data)

        # Process the scorecard
        result = service.process_scorecard(
            name=scorecard_data.get("name", ""),
            show_id=scorecard_data.get("showId", ""),
            extracted_data=scorecard_data.get("extractedData", {}),
            image_data=image_data,
        )

        return result
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error processing scorecard: {str(e)}"
        )


@app.post("/scorecards/submit-batch")
async def submit_multiple_scorecards(
    request: Request, service: ScorecardService = Depends(get_scorecard_service)
):
    try:
        # Parse the multipart form data
        form_data = await request.form()

        # Get the count of scorecards
        count = int(form_data.get("count", "0"))

        submissions = []
        for i in range(count):
            # Get image file and data for each scorecard
            image_key = f"image_{i}"
            data_key = f"data_{i}"

            if image_key in form_data and data_key in form_data:
                # Read the image data
                image_file = form_data[image_key]
                image_data = await image_file.read()

                # Parse the JSON data
                scorecard_data = json.loads(form_data[data_key])

                submissions.append(
                    {
                        "name": scorecard_data.get("name", ""),
                        "show_id": scorecard_data.get("showId", ""),
                        "extracted_data": scorecard_data.get("extractedData", {}),
                        "image_data": image_data,
                    }
                )

        # Process all submissions
        results = service.process_multiple_scorecards(submissions)
        return results
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error processing scorecards: {str(e)}"
        )


import os
from show_score.services.image_conversions import file_2_cv2
from show_score.services.GridBasedFormExtractor import GridBasedFormExtractor

test_folder = "fu_test_files"
image_files = os.listdir(test_folder)
print(image_files)
for image_file in image_files:
    rel_path = f"{test_folder}/{image_file}"
    img = file_2_cv2(rel_path)
    extractor = GridBasedFormExtractor(debug=True, target_width=1700)
    form_data = extractor.extract_form_data(img)
