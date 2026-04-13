import enum
from typing import NewType, Any

import uuid
from pydantic import BaseModel

PyModel = NewType("PyModel", BaseModel)


class BaseSchema(BaseModel):
    class Config:
        from_attributes = True

    def excluding_dict(self):
        return self.dict(exclude_unset=True, exclude_none=True, exclude_defaults=True)

    def to_dict(self) -> dict[str, Any]:
        """Преобразует модель в словарь, превращая UUID в строку и Enum в их значения."""
        return {
            key: (
                str(value)
                if isinstance(value, uuid.UUID)
                else value.value
                if isinstance(value, enum.Enum)
                else value
            )
            for key, value in self.dict().items()
        }


class BaseListSchema(BaseModel):
    items: list[Any]
