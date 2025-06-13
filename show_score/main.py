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
from datetime import datetime, timezone

from show_score.routers import shows, showSegments
from show_score.database.database import Database
from show_score.database.models import Scorecard

from show_score.services.GridBasedFormExtractor import GridBasedFormExtractor

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(shows.router)
app.include_router(showSegments.router)


class ScorecardService:
    def __init__(self, db: Database):
        self.db = db

    def process_scorecard(
        self, name: str, show_id: str, extracted_data: Dict[str, Any], image_data: bytes
    ) -> Scorecard:
        """Process a single scorecard submission"""
        scorecard = self.db.save_scorecard(
            judge_name=name, show_id=show_id, image_data=image_data
        )

        scores_to_save = []
        for segment_name, value in extracted_data.items():
            if isinstance(value, (int, float)) and value != -1:
                segment = db.get_segment_by_name(segment_name)
                if segment:
                    segment_id = segment.id 
                    scores_to_save.append({"segmentId": segment_id, "score": float(value)})
                else:
                    print(f"Warning: show with title '{segment_name}' not found in database")

        if scores_to_save:
            self.db.save_scores(scorecard.id, scores_to_save)

        return scorecard

    def process_multiple_scorecards(self, submissions: List[dict]) -> List[Scorecard]:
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


db = Database()


def get_scorecard_service():
    return ScorecardService(db)


class ImageRequest(BaseModel):
    b64img: str


@app.post("/scorecards/evaluate")
async def process_pass(file: UploadFile = File(...)):
    image_data = await file.read()

    nparr = np.frombuffer(image_data, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    extractor = GridBasedFormExtractor(debug=False, target_width=1700)
    form_data = extractor.extract_form_data(img)

    # Convert verification image to JPEG bytes
    _, buffer = cv2.imencode(".jpg", form_data["verification_image"])

    metadata = {
        "extracted_data": form_data["extracted_data"],
        "name": form_data.get("name", ""),
        "show_id": form_data.get("show_id", ""),
    }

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
        image_data = await image.read()
        scorecard_data = json.loads(data)

        result = service.process_scorecard(
            name=scorecard_data.get("name", ""),
            show_id=scorecard_data.get("showId", ""),
            extracted_data=scorecard_data.get("extracted_data", {}),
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
        form_data = await request.form()
        count = int(form_data.get("count", "0"))

        submissions = []
        for i in range(count):
            image_key = f"image_{i}"
            data_key = f"data_{i}"

            if image_key in form_data and data_key in form_data:
                image_file = form_data[image_key]
                image_data = await image_file.read()

                scorecard_data = json.loads(form_data[data_key])

                submissions.append(
                    {
                        "name": scorecard_data.get("name", ""),
                        "show_id": scorecard_data.get("showId", ""),
                        "extracted_data": scorecard_data.get("extractedData", {}),
                        "image_data": image_data,
                    }
                )

        results = service.process_multiple_scorecards(submissions)
        return results
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error processing scorecards: {str(e)}"
        )
