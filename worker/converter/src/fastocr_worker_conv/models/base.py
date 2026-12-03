from typing import Any, Dict

from pydantic import BaseModel


class DictDumpMixin:
    def to_dict(self) -> Dict[str, Any]:
        if isinstance(self, BaseModel):
            return self.model_dump(mode="json")
        return self.__dict__
