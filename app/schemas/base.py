from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """Base model that automatically converts snake_case to camelCase for wire JSON."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
