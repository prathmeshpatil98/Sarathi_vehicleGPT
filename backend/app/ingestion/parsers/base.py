from typing import Any, List, Dict, Union, BinaryIO
from abc import ABC, abstractmethod


class BaseParser(ABC):
    """
    Abstract Base Class for all ingestion format parsers.
    Parsers are responsible for reading a raw file stream or path and outputting structured records.
    """

    @abstractmethod
    def parse(self, file_source: Union[str, BinaryIO], **kwargs: Any) -> List[Dict[str, Any]]:
        """
        Parses the file and returns a list of dictionaries representing records.
        For telemetry log parsers, returns standard signal readings:
            [{"timestamp": datetime/str, "name": str, "value": float/int/bool}]
        For DBC database parsers, returns metadata definitions:
            [{"name": str, "unit": str, "data_type": str, "description": str}]
        """
        pass
