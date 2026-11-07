from pydantic import BaseModel

class ColumnSchema(BaseModel):
    name: str
    data_type: str
    is_nullable: bool
    is_primary_key: bool


class ForeignKeySchema(BaseModel):
    table: str
    from_column: str
    to_column: str
    on_update: str
    on_delete: str


class TableSchema(BaseModel):
    name: str
    columns: list[ColumnSchema]
    foreign_keys: list[ForeignKeySchema]
    sample_rows: list[dict] = []