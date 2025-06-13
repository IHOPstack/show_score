import json
import os
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from .models import (
    Show,
    Segment,
    Scorecard,
    Score,
    Performer,
    ShowSegment,
    ShowPerformer,
)


class Database:
    def __init__(self):
        self.data_dir = "show_score/data"
        self.image_dir = os.path.join(self.data_dir, "images")
        self.files = {
            "shows": os.path.join(self.data_dir, "shows.json"),
            "scores": os.path.join(self.data_dir, "scores.json"),
            "segments": os.path.join(self.data_dir, "segments.json"),
            "performers": os.path.join(self.data_dir, "performers.json"),
            "scorecards": os.path.join(self.data_dir, "scorecards.json"),
            "show_segments": os.path.join(self.data_dir, "showSegments.json"),
            "show_performers": os.path.join(self.data_dir, "showPerformers.json"),
        }
        # Ensure directories and files exist
        os.makedirs(self.image_dir, exist_ok=True)
        for file_path in self.files.values():
            if not os.path.exists(file_path):
                with open(file_path, "w") as f:
                    json.dump([], f)

    def _load_data(self, key: str) -> List[Dict[str, Any]]:
        with open(self.files[key], "r") as f:
            return json.load(f)

    def _save_data(self, key: str, data: List[Dict[str, Any]]):
        with open(self.files[key], "w") as f:
            json.dump(data, f, indent=2)

    ##############################
    #####  GENERIC HELPERS   #####
    ##############################

    # Create
    def _create(self, key: str, item: Dict[str, Any]):
        data = self._load_data(key)
        data.append(item)
        self._save_data(key, data)

    def _create_many(self, key: str, items: List[Dict[str, Any]]):
        data = self._load_data(key)
        data.extend(items)
        self._save_data(key, data)

    # Read
    def _get_all(self, key: str, model_class):
        data = self._load_data(key)
        return [model_class(**item) for item in data]

    def _get_by_id(self, key: str, id: str, model_class):
        data = self._load_data(key)
        for item in data:
            if item["id"] == id:
                return model_class(**item)
        return None

    def _get_by_field(self, key: str, field: str, value: Any, model_class):
        data = self._load_data(key)
        return [model_class(**item) for item in data if item.get(field) == value]

    # Update
    def _update(self, key: str, id: str, updated_fields: Dict[str, Any]):
        data = self._load_data(key)
        for item in data:
            if item["id"] == id:
                item.update(updated_fields)
                self._save_data(key, data)
                return True
        return False

    # Delete
    def _delete(self, key: str, id: str):
        data = self._load_data(key)
        new_data = [item for item in data if item["id"] != id]
        if len(new_data) < len(data):
            self._save_data(key, new_data)
            return True
        return False

    ##############################
    #####        SHOW        #####
    ##############################

    # Create
    def create_show(self, show: Show):
        self._create("shows", show.dict())

    def create_shows(self, shows: List[Show]):
        self._create_many("shows", [s.dict() for s in shows])

    # Read
    def get_shows(self) -> List[Show]:
        return self._get_all("shows", Show)

    def get_show(self, id: str) -> Optional[Show]:
        return self._get_by_id("shows", id, Show)

    def get_show_by_name(self, name: str) -> Optional[Show]:
        shows = self._get_by_field("shows", "name", name, Show)
        return shows[0] if shows else None

    def get_shows_by_host(self, host: str) -> List[Show]:
        return self._get_by_field("shows", "host", host, Show)
    
    # Update
    def update_show(self, id: str, updated_fields: Dict[str, Any]):
        return self._update("shows", id, updated_fields)
    
    # Delete
    def delete_show(self, id: str):
        return self._delete("shows", id)

    ##############################
    #####      SCORECARD     #####
    ##############################

    # Create
    def save_scorecard(
        self, judge_name: str, show_id: str, image_data: bytes
    ) -> Scorecard:
        id = str(uuid.uuid4())
        submission_date = datetime.now(timezone.utc).isoformat()
        image_filename = f"{id}.jpg"
        image_path = os.path.join(self.image_dir, image_filename)
        with open(image_path, "wb") as f:
            f.write(image_data)
        scorecard_dict = {
            "id": id,
            "showId": show_id,
            "judgeName": judge_name,
            "imageURL": f"images/{image_filename}",
            "submissionDate": submission_date,
        }
        self._create("scorecards", scorecard_dict)
        return Scorecard(**scorecard_dict)

    # Read
    def get_scorecards_by_show(self, show_id: str) -> List[Scorecard]:
        return self._get_by_field("scorecards", "showId", show_id, Scorecard)
    
    # Update

    # Delete

    ##############################
    #####        SCORE       #####
    ##############################

    # Create
    def save_scores(self, scorecard_id: str, scores_data: List[Dict[str, Any]]):
        for score in scores_data:
            score_dict = {
                "id": str(uuid.uuid4()),
                "scorecardId": scorecard_id,
                "segmentID": score["segmentId"],
                "score": score["score"],
            }


            self._create("scores", score_dict)

    # Read

    # Update

    # Delete


    ##############################
    #####       SEGMENT      #####
    ##############################

    # Create

    # Read
    def get_segment_by_name(self, title: str):
        segments = self._get_by_field("segments", "Title", title, Segment)
        return segments[0] if segments else None

    # Update

    # Delete


