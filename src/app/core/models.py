from typing import Any, Dict

from sqlalchemy import inspect


class DictDumpMixin:
    def to_dict(self) -> Dict[str, Any]:
        return {c.key: getattr(self, c.key) for c in inspect(self).mapper.column_attrs}
