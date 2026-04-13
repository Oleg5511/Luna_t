from typing import TypeVar, Generic

from schemas.base_schema import BaseSchema


T = TypeVar("T")


class Pagination(BaseSchema, Generic[T]):
    count: int
    page_size: int
    next: int | None = None
    prev: int | None = None
    items: list[T]


class PaginationParams(BaseSchema):
    page: int = 1
    page_size: int = 100
