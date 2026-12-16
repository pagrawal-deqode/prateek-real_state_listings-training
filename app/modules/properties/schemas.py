from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.common.enums import ListingStatus, ListingType, PropertyCategory

class PropertyCreate(BaseModel):
    # listed_by: int = Field(gt=0)
    title: str = Field(min_length=5, max_length=200)
    description: str | None = None
    property_category: PropertyCategory
    listing_type: ListingType
    sale_price: Decimal | None = Field(default=None, gt=0)
    rent_amount: Decimal | None = Field(default=None, gt=0)
    area_sqft: Decimal = Field(gt=0)
    bedrooms: int | None = Field(default=None, ge=0)
    bathrooms: int | None = Field(default=None, ge=0)
    address: str = Field(min_length=3)
    city: str = Field(min_length=2)
    state: str = Field(min_length=2)
    pincode: str = Field(pattern=r"^[0-9]{6}$")

    @model_validator(mode="after")
    def validate_listing_amount(self):
        if self.listing_type == ListingType.SALE:
            if self.sale_price is None or self.rent_amount is not None:
                raise ValueError(
                    "SALE requires sale_price and must not have rent_amount"
                )

        if self.listing_type == ListingType.RENT:
            if self.rent_amount is None or self.sale_price is not None:
                raise ValueError(
                    "RENT requires rent_amount and must not have sale_price"
                )

        return self


class PropertyUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=5, max_length=200)
    description: str | None = None
    property_category: PropertyCategory | None = None
    listing_type: ListingType | None = None
    sale_price: Decimal | None = Field(default=None, gt=0)
    rent_amount: Decimal | None = Field(default=None, gt=0)
    area_sqft: Decimal | None = Field(default=None, gt=0)
    bedrooms: int | None = Field(default=None, ge=0)
    bathrooms: int | None = Field(default=None, ge=0)
    address: str | None = Field(default=None, min_length=3)
    city: str | None = Field(default=None, min_length=2)
    state: str | None = Field(default=None, min_length=2)
    pincode: str | None = Field(default=None, pattern=r"^[0-9]{6}$")


class PropertyStatusUpdate(BaseModel):
    status: ListingStatus


class PropertyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    listed_by: int
    title: str
    description: str | None
    property_category: PropertyCategory
    listing_type: ListingType
    sale_price: Decimal | None
    rent_amount: Decimal | None
    area_sqft: Decimal
    bedrooms: int | None
    bathrooms: int | None
    address: str
    city: str
    state: str
    pincode: str
    status: ListingStatus