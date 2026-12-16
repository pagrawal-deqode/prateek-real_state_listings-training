from pydantic import BaseModel, ConfigDict

from app.modules.properties.schemas import PropertyResponse


class FavoriteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    property_id: int
    property: PropertyResponse