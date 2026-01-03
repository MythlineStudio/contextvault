from dataclasses import dataclass
from typing import Optional, List, Dict


@dataclass
class Record:
    id: str
    created_at: str
    text: Optional[str]
    metadata: Dict
    tags: List[str]
    source: Optional[str]
    external_ref: Optional[str]
