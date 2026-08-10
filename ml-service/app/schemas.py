from pydantic import BaseModel


class ProcessRequest(BaseModel):
    analysis_id: int
    dataset_path: str
    title_column: str | None = None
    abstract_column: str | None = None
    year_column: str | None = None
    callback_url: str
    callback_token: str
    nr_topics: int = 50


class ExplainRequest(BaseModel):
    analysis_id: int
    title: str
