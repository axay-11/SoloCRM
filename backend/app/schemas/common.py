from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class InputModel(BaseModel):
    """Base for request bodies: trims strings and treats blank strings as null."""

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("*", mode="before")
    @classmethod
    def _blank_to_none(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value


class PatchModel(InputModel):
    """Base for PATCH bodies: every field is optional, but the fields listed in
    `non_nullable` may not be explicitly set to null."""

    non_nullable: ClassVar[tuple[str, ...]] = ()

    @model_validator(mode="after")
    def _reject_nulls(self) -> "PatchModel":
        for name in self.non_nullable:
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be empty")
        return self
