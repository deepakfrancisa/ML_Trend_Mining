from pydantic import BaseModel


class ProcessRequest(BaseModel):
    analysis_id: int
    dataset_path: str
    title_column: str | None = None
    abstract_column: str | None = None
    year_column: str | None = None
    callback_url: str
    callback_token: str
    # "auto" lets BERTopic derive the number of topics from the dataset
    # itself (see pipeline/topic_modeling.py) instead of a fixed count; an
    # int is still accepted for callers that want to force a specific count.
    nr_topics: int | str = "auto"


class ExplainRequest(BaseModel):
    analysis_id: int
    title: str


class ArxivCollectRequest(BaseModel):
    dataset_id: int
    category: str
    start_year: int
    end_year: int
    sample_size_per_year: int | None = None
    callback_url: str
    callback_token: str
