from pydantic import BaseModel

class Show(BaseModel):
    id: str
    name: str
    date: str
    theme: str
    host: str


class Segment(BaseModel):
    id: str
    Title: str
    Genre: str
    Time: str


class Scorecard(BaseModel):
    id: str
    showId: str
    judgeName: str
    imageURL: str
    submissionDate: str


class Score(BaseModel):
    id: str
    scorecardId: str
    segmentId: str
    score: float


class Performer(BaseModel):
    id: str
    name: str


class ShowSegment(BaseModel):
    id: str
    showId: str
    segmentId: str
    performanceOrder: int


class ShowPerformer(BaseModel):
    id: str
    show_id: str
    performer_id: str
