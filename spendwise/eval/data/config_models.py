from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator

PaymentMethod = Literal["upi", "card", "cash", "netbanking", "other"]


class ConfigModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------- Catalog ----------


class AmountRange(ConfigModel):
    min: StrictInt = Field(gt=0)
    median: StrictInt = Field(gt=0)
    max: StrictInt = Field(gt=0)

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if not self.min <= self.median <= self.max:
            raise ValueError("Expected min <= median <= max")
        return self


class MerchantConfig(ConfigModel):
    name: str = Field(min_length=1)
    aliases: list[str]
    amount: AmountRange
    weight: StrictInt = Field(gt=0)
    payment_methods: list[PaymentMethod] = Field(min_length=1)


class CategoryConfig(ConfigModel):
    name: str = Field(min_length=1)
    merchants: list[MerchantConfig] = Field(min_length=1)


class DescriptionStyle(ConfigModel):
    id: str = Field(min_length=1)
    template: str = Field(min_length=1)


class CatalogConfig(ConfigModel):
    categories: list[CategoryConfig] = Field(min_length=1)
    description_styles: list[DescriptionStyle] = Field(min_length=40)

    @model_validator(mode="after")
    def validate_unique_names(self) -> Self:
        category_names = [category.name for category in self.categories]

        if len(category_names) != len(set(category_names)):
            raise ValueError("Duplicate category names")

        style_ids = [style.id for style in self.description_styles]

        if len(style_ids) != len(set(style_ids)):
            raise ValueError("Duplicate description style IDs")

        return self


# ---------- Personas ----------


class MonthlySpend(ConfigModel):
    min_rupees: StrictInt = Field(gt=0)
    median_rupees: StrictInt = Field(gt=0)
    max_rupees: StrictInt = Field(gt=0)

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if not self.min_rupees <= self.median_rupees <= self.max_rupees:
            raise ValueError("Expected min_rupees <= median_rupees <= max_rupees")
        return self


class FrequencyConfig(ConfigModel):
    average_expenses_per_day: float = Field(gt=0)
    weekday_multiplier: float = Field(gt=0)
    weekend_multiplier: float = Field(gt=0)
    payday_multiplier: float = Field(gt=0)
    payday_day: int = Field(ge=1, le=28)
    irregularity: float = Field(default=0.0, ge=0, le=1)


class RecurringItem(ConfigModel):
    merchant: str = Field(min_length=1)
    category: str = Field(min_length=1)
    amount_rupees: StrictInt = Field(gt=0)
    day_of_month: int = Field(ge=1, le=28)


class PersonaConfig(ConfigModel):
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    email: str = Field(pattern=r"^[^@\s]+@example\.test$")
    timezone: str = Field(min_length=1)
    categories: list[str] = Field(min_length=1)
    catalog_share: float = Field(gt=0, le=1)
    monthly_spend: MonthlySpend
    frequency: FrequencyConfig
    category_weights: dict[str, StrictInt]
    recurring_items: list[RecurringItem]
    empty_months: list[str] = []

    @model_validator(mode="after")
    def validate_category_weights(self) -> Self:
        if set(self.categories) != set(self.category_weights):
            raise ValueError("category_weights must match categories exactly")

        if any(weight <= 0 for weight in self.category_weights.values()):
            raise ValueError("Category weights must be positive")

        for item in self.recurring_items:
            if item.category not in self.categories:
                raise ValueError(f"Recurring category {item.category!r} is not enabled")

        return self


class PersonasConfig(ConfigModel):
    personas: list[PersonaConfig] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_unique_personas(self) -> Self:
        ids = [persona.id for persona in self.personas]
        emails = [persona.email for persona in self.personas]

        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate persona IDs")

        if len(emails) != len(set(emails)):
            raise ValueError("Duplicate persona emails")

        return self
