from dataclasses import dataclass, field
from typing import List
import uuid

@dataclass
class University:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    location: str = ""
    established_year: int = 0
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "location": self.location,
            "established_year": self.established_year
        }