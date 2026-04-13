from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enum import Enum
from typing import Any, Set, List, Literal, TypeVar
from collections.abc import Callable

import pytz
import uuid

from pydantic import BaseModel
from sqlalchemy import select, update, and_, func, desc, asc, or_, ARRAY, cast, RowMapping, Time, Numeric, BigInteger, \
    JSON, not_, delete, text, any_, literal, exists
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import SQLAlchemyError, ProgrammingError
from sqlalchemy.orm import DeclarativeMeta, aliased

from core.logger import get_logger, timed
from db.pg_base_service import BaseService
from db.postgres_session import async_session
from schemas.base_schema import BaseListSchema
from schemas.pagination_schema import PaginationParams, Pagination

logger = get_logger()

from sqlalchemy.ext.asyncio import AsyncSession

ModelType = TypeVar("ModelType", bound=DeclarativeMeta)


class PostgresService(BaseService):
    """Сервис базы данных"""

    async def base_create(
        self,
        model: type[ModelType],
        data: dict[str, Any],
        schema: type[BaseModel] | None = None,
    ):
        async with self.get_session() as session:
            try:
                obj = model(**data)
                session.add(obj)
                await session.commit()
                await session.refresh(obj)
                return schema.from_orm(obj) if schema else obj
            except SQLAlchemyError as e:
                logger.exception(f"{e}")
                await session.rollback()
                raise e
            except Exception as e:
                logger.exception(f"{e}")
                await session.rollback()
                raise e

    @asynccontextmanager
    async def get_session(self) -> AsyncSession:
        if self._session_factory is None:
            raise ValueError("Session factory is not provided")
        async with self._session_factory() as session:
            yield session


    async def base_list_create(
            self,
            model: type[ModelType],
            data_list: list[dict],
            schema: type | None = None,
    ):
        async with self.get_session() as session:
            try:
                objects = [model(**data) for data in data_list]
                session.add_all(objects)

                async with timed("Коммит добавления списка:"):
                    await session.commit()
                for obj in objects:
                    await session.refresh(obj)
                # Если задан schema — возвращаем Pydantic-обёртку
                if schema:
                    result = [schema.from_orm(obj) for obj in objects]
                    return BaseListSchema(items=result)
                return True

            except SQLAlchemyError as e:
                logger.exception(f"{e}")
                await session.rollback()
                raise e

            except Exception as e:
                logger.exception(f"{e}")
                raise e

    async def base_get_by_attrs(
            self,
            model: type[ModelType],
            filters: dict[str, Any],
            schema=None,
            _list: bool = False,
            pagination: PaginationParams | None = None,
            order_by: str | None = None,
            limit: int | None = None,
    ):
        """Базовый метод получения с фильтрацией, пагинацией и возможностью вернуть ORM-модели, если schema не указана."""
        try:
            async with self.get_session() as session:
                conditions = []
                if isinstance(filters, dict):
                    for key, value in filters.items():
                        column_attr = getattr(model, key, None)
                        if column_attr is None:
                            raise ValueError(f"Invalid attribute '{key}' for {model.__name__}")
                        if value is not None:
                            if isinstance(value, (list, tuple, set)):
                                conditions.append(column_attr.in_(value))
                            else:
                                conditions.append(column_attr == value)
                elif isinstance(filters, list):
                    # Проверим, что это SQLAlchemy выражения
                    conditions.extend(filters)

                query = select(model).where(and_(*conditions))

                # Сортировка
                if order_by:
                    descending = order_by.startswith("-")
                    field_name = order_by.lstrip("-")
                    column = getattr(model, field_name, None)
                    if column is None:
                        raise ValueError(f"Invalid order_by field '{field_name}' for {model.__name__}")
                    query = query.order_by(desc(column) if descending else asc(column))

                # Пагинация
                if pagination:
                    count_query = select(func.count()).select_from(query.subquery())
                    total_result = await session.execute(count_query)
                    total_count = total_result.scalar_one()

                    offset = (pagination.page - 1) * pagination.page_size
                    query = query.offset(offset).limit(pagination.page_size)

                    result = await session.execute(query)
                    items = result.scalars().all()

                    return Pagination(
                        count=total_count,
                        page_size=pagination.page_size,
                        next=pagination.page + 1 if offset + pagination.page_size < total_count else None,
                        prev=pagination.page - 1 if pagination.page > 1 else None,
                        items=[schema.from_orm(obj) for obj in items] if schema else items,
                    )

                # Без пагинации
                if limit:
                    query = query.limit(limit)

                result = await session.execute(query)
                scalars = result.scalars()

                if _list:
                    items = scalars.all()
                    if schema:
                        result = [schema.from_orm(obj) for obj in items]
                        return BaseListSchema(items=result)
                    else:
                        return items  # Возвращаем список ORM объектов

                else:
                    obj = scalars.first()
                    if not obj:
                        return None
                    return schema.from_orm(obj) if schema else obj
        except Exception as e:
            logger.exception(f"{e}")
            await session.rollback()
            raise e

    async def base_update(
            self,
            model: type[ModelType],
            patch_data: dict,
            filters: dict[str, Any],
            schema: type[BaseModel] | None = None,
    ):
        """Обновление всех записей, удовлетворяющих фильтру. Поддерживает списки в фильтрах.
        Если schema не указана — возвращаются ORM модели.
        """
        try:
            async with self.get_session() as session:
                # WHERE-условие (поддержка списков значений)
                where_clause = and_(
                    or_(
                        getattr(model, key) == value
                        if not isinstance(value, list)
                        else getattr(model, key).in_(value)
                    )
                    for key, value in filters.items()
                )

                # Получаем все объекты для обновления
                query = select(model).where(where_clause)
                result = await session.execute(query)
                items = result.scalars().all()

                if not items:
                    return []

                updated = []

                for item in items:
                    item_dict = {
                        c.name: getattr(item, c.name)
                        for c in model.__table__.columns
                    }

                    # Фильтруем только реально изменившиеся значения
                    update_data = {
                        key: (value.value if isinstance(value, Enum) else value)
                        for key, value in patch_data.items()
                        if item_dict.get(key) != value and value is not None
                    }

                    if not update_data:
                        updated.append(schema(**item_dict) if schema else item)
                        continue

                    # WHERE по первичному ключу
                    pk_columns = model.__table__.primary_key.columns
                    pk_clause = and_(
                        *[
                            getattr(model, col.name) == getattr(item, col.name)
                            for col in pk_columns
                        ]
                    )

                    stmt = (
                        update(model)
                        .where(pk_clause)
                        .values(**update_data)
                        .returning(model)
                    )
                    res = await session.execute(stmt)
                    updated_item = res.scalars().first()

                    updated.append(
                        schema.from_orm(updated_item) if schema else updated_item
                    )

                await session.commit()
                return updated

        except Exception as e:
            logger.exception(f"{e}")
            await session.rollback()
            raise e

    async def base_delete(
            self,
            model: type[ModelType],
            filters: dict[str, Any],
    ):
        """
        Удаление всех записей, удовлетворяющих фильтру. Поддерживает списки в фильтрах.
        Возвращает количество удалённых строк.
        """
        async with self.get_session() as session:
            where_clause = and_(
                or_(
                    getattr(model, key) == value
                    if not isinstance(value, list)
                    else getattr(model, key).in_(value)
                )
                for key, value in filters.items()
            )

            stmt = delete(model).where(where_clause)

            result = await session.execute(stmt)
            await session.commit()

            return result.rowcount or 0


postgres_service = PostgresService(session_factory=async_session)
